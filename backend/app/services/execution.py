"""Docker-based execution orchestration for student code.

FastAPI is responsible for authentication, authorization, workspace ownership,
and quotas. This service layer executes student code inside isolated Docker
containers managed by the Docker SDK. Student code never executes in the
FastAPI process.

The previous implementation delegated to a separate Rust execution service
over HTTP. That service has been removed; execution is now orchestrated
directly from the FastAPI backend through Docker.

All compilation/execution commands are fixed argument arrays executed directly
(never through a shell). Student input never reaches a shell command line.
"""

from __future__ import annotations

import asyncio
import io
import re
import tarfile
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import docker
from docker.errors import APIError, DockerException, ImageNotFound, NotFound
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.course import User
from app.models.execution import ExecutionJob
from app.schemas.execution import (
    CapabilityRegistryRead,
    CompilationResultRead,
    DiagnosticRead,
    ExecutionCancelResponse,
    ExecutionJobRead,
    ExecutionOutputRead,
    ExecutionResultRead,
    ExecutionSubmitRequest,
    FileEntry,
    LanguageCapabilityRead,
    ResourceUsageRead,
)

WORKDIR = "/workspace"
TERMINAL_STATUSES = {"SUCCEEDED", "FAILED", "TIMED_OUT", "CANCELLED", "REJECTED"}

# In-memory map of execution_id -> container id for active jobs. Used to
# support cancellation and timeout killing without re-querying Docker.
_ACTIVE_CONTAINERS: dict[str, str] = {}


def new_execution_id() -> str:
    return uuid.uuid4().hex


def record_job_locally(
    db: Session,
    *,
    execution_id: str,
    owner_id: int,
    language: str,
    entry_file: str,
    status: str,
    workspace_id: Optional[str] = None,
    service_job_id: Optional[str] = None,
    error_message: Optional[str] = None,
) -> ExecutionJob:
    """Persist minimal execution metadata in AQVERA's database.

    Source code and execution output are subject to the configured retention
    policy and are not permanently retained unless required by an approved
    student-workspace feature.
    """
    expires_at = datetime.now(timezone.utc) + timedelta(
        days=getattr(settings, "DOCKER_JOB_RETENTION_DAYS", 7)
    )
    job = ExecutionJob(
        id=execution_id,
        owner_id=owner_id,
        workspace_id=workspace_id,
        language=language,
        entry_file=entry_file,
        status=status,
        created_at=datetime.now(timezone.utc),
        execution_service_id=service_job_id,
        error_message=error_message,
        retention_expires_at=expires_at,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def update_job_locally(
    db: Session,
    execution_id: str,
    **fields: Any,
) -> Optional[ExecutionJob]:
    job = db.query(ExecutionJob).filter(ExecutionJob.id == execution_id).first()
    if not job:
        return None
    for key, value in fields.items():
        if hasattr(job, key):
            setattr(job, key, value)
    db.commit()
    db.refresh(job)
    return job


def get_job_locally(db: Session, execution_id: str, owner_id: int) -> Optional[ExecutionJob]:
    """Retrieve a job only if it belongs to the given owner (cross-student protection)."""
    return (
        db.query(ExecutionJob)
        .filter(ExecutionJob.id == execution_id, ExecutionJob.owner_id == owner_id)
        .first()
    )


def list_jobs_locally(db: Session, owner_id: int, limit: int = 50) -> list[ExecutionJob]:
    return (
        db.query(ExecutionJob)
        .filter(ExecutionJob.owner_id == owner_id)
        .order_by(ExecutionJob.created_at.desc())
        .limit(limit)
        .all()
    )


def _is_terminal(status: str) -> bool:
    return status.upper() in TERMINAL_STATUSES


@dataclass
class _ContainerResult:
    status: str  # ok | failed | timed_out | cancelled | skipped | error
    exit_code: Optional[int]
    stdout: str
    stderr: str
    duration_ms: Optional[int] = None
    timed_out: bool = False
    killed: bool = False


def _make_tar(files: list[dict[str, str]]) -> bytes:
    """Build a tar archive (in memory) of the authorized source files."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for f in files:
            data = f["content"].encode("utf-8")
            info = tarfile.TarInfo(name=f["path"])
            info.size = len(data)
            info.mode = 0o644
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def _truncate(text: str, max_bytes: int) -> str:
    encoded = text.encode("utf-8", errors="replace")
    if len(encoded) <= max_bytes:
        return text
    return encoded[:max_bytes].decode("utf-8", errors="replace") + "\n...output truncated..."


def _build_command(template: list[str], replacements: dict[str, str]) -> list[str]:
    """Substitute placeholders in a fixed command template.

    Never executes through a shell. Rejects unresolved placeholders and shell
    metacharacters so student-controlled input cannot alter the command shape.
    """
    cmd: list[str] = []
    for part in template:
        for key, val in replacements.items():
            part = part.replace("{" + key + "}", val)
        if "{" in part or "}" in part:
            raise ValueError(f"unresolved placeholder in command part: {part!r}")
        if any(ch in part for ch in "&|;`$()<>\n\r"):
            raise ValueError(f"unsafe shell metacharacter in command part: {part!r}")
        cmd.append(part)
    return cmd


def _derive_output(entry_file: str) -> str:
    """Derive a fixed output binary path inside the container workspace."""
    base = entry_file.rsplit("/", 1)[-1]
    if "." in base:
        base = base.rsplit(".", 1)[0]
    return f"{WORKDIR}/{base}.out"


def _derive_main_class(entry_file: str) -> str:
    """Derive the Java main class from the entry file basename."""
    base = entry_file.rsplit("/", 1)[-1]
    if base.endswith(".java"):
        base = base[: -len(".java")]
    return base


# Diagnostic parsing patterns (Python re). Groups: (file, line, column, message).
_DIAGNOSTIC_PATTERNS: dict[str, list[dict[str, Any]]] = {
    "python": [
        {
            "re": re.compile(
                r'^File "([^"]+)", line (\d+), in ([^\n]+)\n(?:[^\n]*\n)?(?:\s+)?(.+)',
                re.MULTILINE,
            ),
            "severity": "error",
            "groups": (1, 2, None, 4),
        },
    ],
    "javascript": [
        {
            "re": re.compile(r"^([^\n]+):(\d+):(\d+)\s*-\s*(.+)", re.MULTILINE),
            "severity": "error",
            "groups": (1, 2, 3, 4),
        },
    ],
    "typescript": [
        {
            "re": re.compile(
                r"^([^\n]+)\((\d+),(\d+)\):\s*(?:error|warning)\s+TS\d+:\s*(.+)",
                re.MULTILINE,
            ),
            "severity": "error",
            "groups": (1, 2, 3, 4),
        },
    ],
    "cpp": [
        {
            "re": re.compile(r"^([^\n]+):(\d+):(\d+):\s*(?:error|warning):\s*(.+)", re.MULTILINE),
            "severity": "error",
            "groups": (1, 2, 3, 4),
        },
    ],
    "java": [
        {
            "re": re.compile(r"^([^\n]+):(\d+):\s*(?:error|warning):\s*(.+)", re.MULTILINE),
            "severity": "error",
            "groups": (1, 2, None, 4),
        },
    ],
    "rust": [
        {
            "re": re.compile(
                r"^error\[([^\]]+)\]: (.+)\n\s*-->\s*([^\n]+):(\d+):(\d+)",
                re.MULTILINE,
            ),
            "severity": "error",
            "groups": (3, 4, 5, 2),
        },
    ],
}


def _parse_diagnostics(language: str, output: str) -> list[DiagnosticRead]:
    """Parse compiler/runtime output into structured diagnostics."""
    patterns = _DIAGNOSTIC_PATTERNS.get(language, [])
    diagnostics: list[DiagnosticRead] = []
    counter = 0
    for pat in patterns:
        for m in pat["re"].finditer(output):
            groups = pat["groups"]
            file_path = m.group(groups[0]) if groups[0] else ""
            line_no = int(m.group(groups[1])) if groups[1] else 1
            column = int(m.group(groups[2])) if groups[2] else 1
            message = m.group(groups[3]) if groups[3] else m.group(0)
            counter += 1
            diagnostics.append(
                DiagnosticRead(
                    id=f"diag-{counter}",
                    file_path=file_path,
                    line=line_no,
                    column=column,
                    end_line=line_no,
                    end_column=column + len(message),
                    severity=pat["severity"],
                    code=None,
                    message=message,
                    source=None,
                )
            )
    return diagnostics


class ExecutionManager:
    """Orchestrates student code execution inside isolated Docker containers."""

    def __init__(self, db: Session, current_user: User):
        self.db = db
        self.current_user = current_user
        self._docker_client: Optional[docker.DockerClient] = None

    # ------------------------------------------------------------------ client
    def _client(self) -> docker.DockerClient:
        if self._docker_client is None:
            self._docker_client = docker.from_env()
        return self._docker_client

    def docker_available(self) -> bool:
        """Return True if the Docker daemon is reachable."""
        try:
            self._client().ping()
            return True
        except (DockerException, APIError, Exception):  # noqa: BLE001
            return False

    # ---------------------------------------------------------------- public API

    async def capabilities(self) -> CapabilityRegistryRead:
        """Return the supported-language capability registry.

        Languages whose pinned image is not installed locally (or whose runtime
        is not executable) are reported as unavailable. The frontend must not
        enable a Run button for those languages.
        """
        available = self.docker_available()
        languages: list[LanguageCapabilityRead] = []
        for lang_id, cfg in settings.DOCKER_LANGUAGE_COMMANDS.items():
            if not cfg.get("is_executable", False):
                languages.append(
                    LanguageCapabilityRead(
                        id=lang_id,
                        name=_lang_name(lang_id),
                        available=False,
                        is_executable=False,
                        extensions=cfg.get("extensions", []),
                        entry_files=cfg.get("entry_files", []),
                        compile_available=cfg.get("compile_available", False),
                        version_pinned_image=settings.DOCKER_IMAGES.get(lang_id),
                        reason_unavailable=(
                            "not executed server-side"
                            if lang_id in ("sql", "html", "css")
                            else "runtime unavailable"
                        ),
                    )
                )
                continue
            image = settings.DOCKER_IMAGES.get(lang_id)
            image_present = False
            if available and image:
                try:
                    self._client().images.get(image)
                    image_present = True
                except (ImageNotFound, DockerException, APIError):
                    image_present = False
            languages.append(
                LanguageCapabilityRead(
                    id=lang_id,
                    name=_lang_name(lang_id),
                    available=available and image_present,
                    is_executable=True,
                    extensions=cfg.get("extensions", []),
                    entry_files=cfg.get("entry_files", []),
                    compile_available=cfg.get("compile_available", False),
                    version_pinned_image=image,
                    reason_unavailable=(
                        None
                        if (available and image_present)
                        else ("Docker daemon unavailable" if not available else f"image {image} not installed")
                    ),
                )
            )
        languages.sort(key=lambda l: l.id)
        return CapabilityRegistryRead(
            languages=languages,
            sandbox_backend="docker",
            sandbox_hardened=False,
            limitations=[
                "Docker provides process/filesystem isolation but is not a hardened security boundary against kernel exploits.",
                "The host kernel is shared with containers; kernel exploits may escape the container.",
                "Side-channel attacks cross container boundaries.",
                "No hardware-enforced isolation (unlike gVisor or microVMs).",
            ],
        )

    async def submit(self, req: ExecutionSubmitRequest) -> dict[str, Any]:
        """Submit a new execution job and start it in a Docker container.

        Returns {execution_id, status, message}.
        """
        self._validate_request(req)

        language = req.language
        cfg = settings.DOCKER_LANGUAGE_COMMANDS.get(language)
        if not cfg:
            raise ValueError(f"unsupported language: {language}")
        if not cfg.get("is_executable", False):
            raise ValueError(f"language not executable server-side: {language}")

        image = settings.DOCKER_IMAGES.get(language)
        if not image:
            raise ValueError(f"no execution image configured for {language}")

        if not self.docker_available():
            execution_id = new_execution_id()
            record_job_locally(
                self.db,
                execution_id=execution_id,
                owner_id=self.current_user.id,
                language=language,
                entry_file=req.entry_file,
                status="REJECTED",
                workspace_id=req.workspace_id,
                error_message="Docker daemon is unavailable; execution is disabled (fail closed).",
            )
            return {
                "execution_id": execution_id,
                "status": "REJECTED",
                "message": "Execution service unavailable: Docker daemon is not running.",
            }

        # Concurrency limits.
        active_user = self._count_active(self.current_user.id)
        if active_user >= getattr(settings, "DOCKER_MAX_CONCURRENT_PER_USER", 3):
            raise ValueError(
                f"Per-user concurrent job limit ({getattr(settings, 'DOCKER_MAX_CONCURRENT_PER_USER')}) reached"
            )
        active_global = self._count_active_global()
        if active_global >= getattr(settings, "DOCKER_MAX_CONCURRENT_GLOBAL", 20):
            raise ValueError(
                f"Global concurrent job limit ({getattr(settings, 'DOCKER_MAX_CONCURRENT_GLOBAL')}) reached"
            )

        execution_id = new_execution_id()
        record_job_locally(
            self.db,
            execution_id=execution_id,
            owner_id=self.current_user.id,
            language=language,
            entry_file=req.entry_file,
            status="QUEUED",
            workspace_id=req.workspace_id,
        )

        files = [{"path": f.path, "content": f.content} for f in req.files]

        # Fire-and-forget background execution; the client polls /executions/{id}.
        asyncio.create_task(self._execute_job(execution_id, language, cfg, image, files, req.entry_file))

        return {
            "execution_id": execution_id,
            "status": "QUEUED",
            "message": "Execution accepted and queued.",
        }

    async def get_job(self, execution_id: str) -> Optional[dict[str, Any]]:
        job = get_job_locally(self.db, execution_id, self.current_user.id)
        if not job:
            return None
        return self._job_to_dict(job)

    async def get_output(self, execution_id: str) -> Optional[dict[str, Any]]:
        job = get_job_locally(self.db, execution_id, self.current_user.id)
        if not job:
            return None
        return {
            "execution_id": execution_id,
            "stdout": job.stdout or "",
            "stderr": job.stderr or "",
            "exit_code": job.exit_code,
            "status": job.status,
        }

    async def get_diagnostics(self, execution_id: str) -> list[dict[str, Any]]:
        job = get_job_locally(self.db, execution_id, self.current_user.id)
        if not job:
            return []
        return job.diagnostics or []

    async def cancel(self, execution_id: str) -> dict[str, Any]:
        job = get_job_locally(self.db, execution_id, self.current_user.id)
        if not job:
            raise ValueError("execution not found")
        if _is_terminal(job.status):
            raise ValueError("job is already terminal")

        container_id = _ACTIVE_CONTAINERS.get(execution_id)
        if container_id:
            try:
                client = self._client()
                container = client.containers.get(container_id)
                container.kill()
            except (NotFound, DockerException, APIError):
                pass  # container already gone

        update_job_locally(self.db, execution_id, status="CANCELLED")
        return {"execution_id": execution_id, "status": "cancellation_requested"}

    # ------------------------------------------------------------ internal

    def _validate_request(self, req: ExecutionSubmitRequest) -> None:
        if len(req.files) > getattr(settings, "DOCKER_MAX_FILES_PER_JOB", 16):
            raise ValueError("too many files per job")
        total_bytes = sum(len(f.content) for f in req.files)
        if total_bytes > getattr(settings, "DOCKER_MAX_INPUT_BYTES", 65536):
            raise ValueError("source payload too large")
        for f in req.files:
            path = f.path.replace("\\", "/")
            if path.startswith("/") or ".." in path or path == ".":
                raise ValueError(f"unsafe file path: {f.path}")

    def _count_active(self, owner_id: int) -> int:
        return (
            self.db.query(ExecutionJob)
            .filter(ExecutionJob.owner_id == owner_id, ~ExecutionJob.status.in_(list(TERMINAL_STATUSES)))
            .count()
        )

    def _count_active_global(self) -> int:
        return (
            self.db.query(ExecutionJob)
            .filter(~ExecutionJob.status.in_(list(TERMINAL_STATUSES)))
            .count()
        )

    async def _execute_job(
        self,
        execution_id: str,
        language: str,
        cfg: dict[str, Any],
        image: str,
        files: list[dict[str, str]],
        entry_file: str,
    ) -> None:
        """Background task: compile and execute the job inside a container."""
        update_job_locally(self.db, execution_id, status="STARTING")
        try:
            result = await self._docker_execute(
                execution_id, language, cfg, image, files, entry_file
            )
        except Exception as exc:  # noqa: BLE001
            update_job_locally(
                self.db,
                execution_id,
                status="FAILED",
                error_message=f"infrastructure failure: {exc}",
                finished_at=datetime.now(timezone.utc),
            )
            return

        update_fields: dict[str, Any] = {
            "finished_at": datetime.now(timezone.utc),
            "stdout": _truncate(result.stdout, getattr(settings, "DOCKER_MAX_OUTPUT_BYTES", 32768)),
            "stderr": _truncate(result.stderr, getattr(settings, "DOCKER_MAX_OUTPUT_BYTES", 32768)),
            "exit_code": result.exit_code,
        }
        if result.diagnostics is not None:
            update_fields["diagnostics"] = result.diagnostics
        if result.resource_usage is not None:
            update_fields["resource_usage"] = result.resource_usage

        if result.timed_out:
            update_fields["status"] = "TIMED_OUT"
            update_fields["error_message"] = "execution timed out"
        elif result.killed:
            update_fields["status"] = "CANCELLED"
            update_fields["error_message"] = "execution cancelled"
        elif result.status == "error":
            update_fields["status"] = "FAILED"
            update_fields["error_message"] = result.stderr or "execution failed"
        elif result.status == "failed":
            update_fields["status"] = "FAILED"
        else:
            update_fields["status"] = "SUCCEEDED"

        update_job_locally(self.db, execution_id, **update_fields)

    async def _docker_execute(
        self,
        execution_id: str,
        language: str,
        cfg: dict[str, Any],
        image: str,
        files: list[dict[str, str]],
        entry_file: str,
    ) -> _ContainerResult:
        client = self._client()
        # Verify the pinned image is installed locally. Never auto-pull arbitrary images.
        try:
            client.images.get(image)
        except ImageNotFound:
            return _ContainerResult(
                "error", None, "", f"execution image '{image}' is not installed locally.",
            )

        mem_limit = f"{cfg.get('memory_mb', 256)}m"
        cpu_cores = float(cfg.get("cpu_cores", 0.5))
        cpu_quota = int(cpu_cores * 100000)
        cpu_period = 100000
        max_pids = int(cfg.get("max_pids", 64))
        tmpfs_size = getattr(settings, "DOCKER_TMPFS_SIZE_MB", 16)

        container = client.containers.create(
            image=image,
            user=settings.DOCKER_CONTAINER_USER,
            network=settings.DOCKER_EXECUTION_NETWORK,
            network_disabled=True,
            read_only=settings.DOCKER_READONLY_ROOTFS,
            cap_drop=["ALL"],
            security_opt=["no-new-privileges"],
            mem_limit=mem_limit,
            cpu_quota=cpu_quota,
            cpu_period=cpu_period,
            pids_limit=max_pids,
            tmpfs={WORKDIR: f"rw,noexec,nosuid,size={tmpfs_size}m"},
            working_dir=WORKDIR,
            stdin=False,
            tty=False,
            detach=True,
        )
        _ACTIVE_CONTAINERS[execution_id] = container.id

        try:
            container.start()

            # Transfer authorized source files into the isolated workspace.
            tar_bytes = _make_tar(files)
            container.put_archive(WORKDIR, tar_bytes)

            compile_result: Optional[_ContainerResult] = None
            if cfg.get("compile_available", False):
                compile_cmd = self._build_language_command(
                    cfg.get("compile_cmd") or [], entry_file, language
                )
                compile_result = await self._exec_in_container(
                    container, compile_cmd, float(cfg.get("max_compilation_seconds", 60))
                )
                if compile_result.status != "ok":
                    return _ContainerResult(
                        "failed",
                        compile_result.exit_code,
                        compile_result.stdout,
                        compile_result.stderr,
                        compile_result.duration_ms,
                        compile_result.timed_out,
                        compile_result.killed,
                    )

            run_cmd = self._build_language_command(
                cfg.get("run_cmd") or [], entry_file, language
            )
            exec_result = await self._exec_in_container(
                container, run_cmd, float(cfg.get("timeout_seconds", 30))
            )
            return exec_result
        finally:
            try:
                container.remove(force=True)
            except (NotFound, DockerException, APIError):
                pass
            _ACTIVE_CONTAINERS.pop(execution_id, None)

    def _build_language_command(
        self, template: list[str], entry_file: str, language: str
    ) -> list[str]:
        replacements: dict[str, str] = {
            "entry_file": f"{WORKDIR}/{entry_file}",
            "workdir": WORKDIR,
        }
        if language == "java":
            replacements["main_class"] = _derive_main_class(entry_file)
        replacements["output"] = _derive_output(entry_file)
        return _build_command(template, replacements)

    async def _exec_in_container(
        self, container: docker.models.containers.Container, cmd: list[str], timeout_secs: float
    ) -> _ContainerResult:
        """Run a command inside the running container with a hard timeout."""
        loop = asyncio.get_event_loop()

        def _run():
            exit_code, output = container.exec_run(
                cmd,
                stdout=True,
                stderr=True,
                demux=True,
            )
            if isinstance(output, tuple):
                stdout_bytes, stderr_bytes = output
            else:
                stdout_bytes, stderr_bytes = output, b""
            return exit_code, stdout_bytes or b"", stderr_bytes or b""

        start = datetime.now(timezone.utc)
        try:
            exit_code, stdout_bytes, stderr_bytes = await asyncio.wait_for(
                loop.run_in_executor(None, _run), timeout=timeout_secs
            )
        except asyncio.TimeoutError:
            try:
                container.kill()
            except (DockerException, APIError, NotFound):
                pass
            elapsed = (datetime.now(timezone.utc) - start).total_seconds() * 1000
            return _ContainerResult(
                "timed_out",
                None,
                "",
                "execution timed out",
                duration_ms=int(elapsed),
                timed_out=True,
            )
        elapsed = (datetime.now(timezone.utc) - start).total_seconds() * 1000
        stdout = stdout_bytes.decode("utf-8", errors="replace")
        stderr = stderr_bytes.decode("utf-8", errors="replace")
        status = "ok" if exit_code == 0 else "failed"
        return _ContainerResult(
            status,
            exit_code,
            stdout,
            stderr,
            duration_ms=int(elapsed),
        )

    # ---------------------------------------------------------------- helpers

    def _job_to_dict(self, job: ExecutionJob) -> dict[str, Any]:
        return {
            "id": job.id,
            "owner_id": job.owner_id,
            "workspace_id": job.workspace_id,
            "language": job.language,
            "entry_file": job.entry_file,
            "status": job.status,
            "created_at": job.created_at.isoformat() if job.created_at else None,
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "finished_at": job.finished_at.isoformat() if job.finished_at else None,
            "exit_code": job.exit_code,
            "stdout": job.stdout,
            "stderr": job.stderr,
            "diagnostics": job.diagnostics or [],
            "resource_usage": job.resource_usage,
            "error_message": job.error_message,
        }


def _lang_name(lang_id: str) -> str:
    names = {
        "python": "Python",
        "javascript": "JavaScript",
        "typescript": "TypeScript",
        "cpp": "C++",
        "java": "Java",
        "rust": "Rust",
        "sql": "SQL",
        "html": "HTML",
        "css": "CSS",
    }
    return names.get(lang_id, lang_id)
