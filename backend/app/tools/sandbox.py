"""Isolated code execution for programming tools.

Execution is only available through a disposable Docker container. The host
process never executes student code. Images are never pulled automatically: an
operator must pre-install one of the allow-listed images. When Docker is not
running or no approved image exists, execution tools report themselves as
unavailable instead of weakening isolation.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from typing import Optional

PYTHON_IMAGE_CANDIDATES = ("python:3.14-slim", "python:3.13-slim", "python:3.12-slim")
NODE_IMAGE_CANDIDATES = ("node:22-alpine", "node:20-alpine")
MAX_OUTPUT_BYTES = 32_000
TIMEOUT_SECONDS = 6


@dataclass
class SandboxStatus:
    available: bool
    reason: Optional[str] = None
    python_image: Optional[str] = None
    node_image: Optional[str] = None


_cached_status: Optional[SandboxStatus] = None


def _docker() -> Optional[str]:
    return shutil.which("docker")


def _daemon_running() -> bool:
    docker = _docker()
    if not docker:
        return False
    try:
        completed = subprocess.run(
            [docker, "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return completed.returncode == 0


def _local_image(image: str) -> bool:
    docker = _docker()
    if not docker:
        return False
    try:
        completed = subprocess.run(
            [docker, "image", "inspect", image],
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return completed.returncode == 0


def sandbox_status(refresh: bool = False) -> SandboxStatus:
    global _cached_status
    if _cached_status is not None and not refresh:
        return _cached_status
    if not _docker():
        _cached_status = SandboxStatus(False, "Docker is not installed, so code execution is unavailable.")
        return _cached_status
    if not _daemon_running():
        _cached_status = SandboxStatus(
            False,
            "The Docker daemon is not running, so code execution is unavailable.",
        )
        return _cached_status
    python_image = next((img for img in PYTHON_IMAGE_CANDIDATES if _local_image(img)), None)
    node_image = next((img for img in NODE_IMAGE_CANDIDATES if _local_image(img)), None)
    if not python_image and not node_image:
        _cached_status = SandboxStatus(
            False,
            "No approved sandbox image is installed locally. Code execution is unavailable "
            "and AQVERA will not pull arbitrary images.",
        )
        return _cached_status
    _cached_status = SandboxStatus(
        True,
        None,
        python_image=python_image,
        node_image=node_image,
    )
    return _cached_status


def run_python(code: str) -> dict:
    status = sandbox_status()
    if not status.available or not status.python_image:
        return {
            "status": "unavailable",
            "reason": status.reason or "Python execution is unavailable.",
        }
    return _run_container(status.python_image, ["python", "-I", "-"], code)


def run_javascript(code: str) -> dict:
    status = sandbox_status()
    if not status.available or not status.node_image:
        return {
            "status": "unavailable",
            "reason": status.reason or "JavaScript execution is unavailable.",
        }
    return _run_container(status.node_image, ["node", "-"], code)


def _run_container(image: str, command: list[str], code: str) -> dict:
    docker = _docker()
    assert docker is not None
    args = [
        docker,
        "run",
        "--rm",
        "-i",
        "--network",
        "none",
        "--memory",
        "256m",
        "--cpus",
        "0.5",
        "--pids-limit",
        "64",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=16m",
        "--security-opt",
        "no-new-privileges",
        "--cap-drop",
        "ALL",
        "-u",
        "65534:65534",
        image,
        *command,
    ]
    try:
        completed = subprocess.run(
            args,
            input=code,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "status": "error",
            "reason": f"Execution exceeded the {TIMEOUT_SECONDS}s sandbox timeout.",
            "stdout": "",
            "stderr": "",
        }
    except OSError as exc:
        return {"status": "error", "reason": f"Sandbox failed to start: {exc}", "stdout": "", "stderr": ""}
    stdout = (completed.stdout or "")[:MAX_OUTPUT_BYTES]
    stderr = (completed.stderr or "")[:MAX_OUTPUT_BYTES]
    return {
        "status": "success" if completed.returncode == 0 else "error",
        "reason": None if completed.returncode == 0 else f"Process exited with code {completed.returncode}.",
        "stdout": stdout,
        "stderr": stderr,
        "exit_code": completed.returncode,
    }
