"""Unit tests for the Docker-based execution manager.

These tests exercise pure logic and mocked Docker interactions. They do NOT
require a running Docker daemon and must not execute untrusted code on the host.
"""

import asyncio
from types import SimpleNamespace
from unittest import mock

import pytest

from app.services import execution as execution_service
from app.services.execution import ExecutionManager, TERMINAL_STATUSES
from app.models.execution import ExecutionJob
from app.db.session import engine, SessionLocal
from app.models.base import Base


@pytest.fixture(scope="function")
def db():
    """Provide a SQLAlchemy session with the execution_jobs table ensured."""
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def user():
    return SimpleNamespace(id=1)


@pytest.fixture
def manager(db, user):
    return ExecutionManager(db=db, current_user=user)


def _mock_container(exit_code=0, stdout=b"", stderr=b"", raise_on_exec=False):
    container = mock.MagicMock()
    if raise_on_exec:
        container.exec_run = mock.MagicMock(side_effect=Exception("exec failed"))
    else:
        container.exec_run = mock.MagicMock(return_value=(exit_code, (stdout, stderr)))
    container.start = mock.MagicMock()
    container.put_archive = mock.MagicMock()
    container.kill = mock.MagicMock()
    container.remove = mock.MagicMock()
    return container


class TestLanguageValidation:
    def test_unsupported_language_rejected(self, manager):
        req = execution_service.ExecutionSubmitRequest(
            language="fortran", entry_file="main.f", files=[]
        )
        with pytest.raises(ValueError, match="unsupported language"):
            asyncio.run(manager.submit(req))

    def test_non_executable_language_rejected(self, manager):
        for lang in ("sql", "html", "css"):
            req = execution_service.ExecutionSubmitRequest(
                language=lang, entry_file="main." + lang, files=[]
            )
            with pytest.raises(ValueError, match="not executable server-side"):
                asyncio.run(manager.submit(req))

    def test_sql_html_css_unavailable_in_capabilities(self, manager):
        with mock.patch.object(ExecutionManager, "docker_available", return_value=False):
            caps = asyncio.run(manager.capabilities())
        ids = {l.id for l in caps.languages}
        for lang in ("sql", "html", "css"):
            entry = next(l for l in caps.languages if l.id == lang)
            assert entry.available is False
            assert entry.is_executable is False


class TestSourceValidation:
    def test_too_many_files_rejected(self, manager):
        files = [{"path": f"f{i}.py", "content": "x"} for i in range(20)]
        req = execution_service.ExecutionSubmitRequest(
            language="python", entry_file="main.py", files=files
        )
        with pytest.raises(ValueError, match="too many files"):
            manager._validate_request(req)

    def test_payload_too_large_rejected(self, manager):
        files = [{"path": "main.py", "content": "x" * 70000}]
        req = execution_service.ExecutionSubmitRequest(
            language="python", entry_file="main.py", files=files
        )
        with pytest.raises(ValueError, match="payload too large"):
            manager._validate_request(req)

    def test_absolute_path_rejected(self, manager):
        req = execution_service.ExecutionSubmitRequest(
            language="python",
            entry_file="/etc/passwd",
            files=[{"path": "/etc/passwd", "content": "x"}],
        )
        with pytest.raises(ValueError, match="unsafe file path"):
            manager._validate_request(req)

    def test_traversal_path_rejected(self, manager):
        req = execution_service.ExecutionSubmitRequest(
            language="python",
            entry_file="main.py",
            files=[{"path": "../../secret.py", "content": "x"}],
        )
        with pytest.raises(ValueError, match="unsafe file path"):
            manager._validate_request(req)

    def test_safe_paths_accepted(self, manager):
        files = [{"path": "src/main.py", "content": "print(1)"}]
        req = execution_service.ExecutionSubmitRequest(
            language="python", entry_file="src/main.py", files=files
        )
        manager._validate_request(req)  # should not raise


class TestCommandBuilding:
    def test_build_command_substitutes_placeholders(self, manager):
        cmd = manager._build_language_command(
            ["g++", "-std=c++17", "-O2", "-o", "{output}", "{entry_file}"],
            "main.cpp",
            "cpp",
        )
        assert cmd == [
            "g++", "-std=c++17", "-O2", "-o", "/workspace/main.out",
            "/workspace/main.cpp",
        ]

    def test_build_command_java_main_class(self, manager):
        cmd = manager._build_language_command(["java", "{main_class}"], "Main.java", "java")
        assert cmd == ["java", "Main"]

    def test_build_command_rejects_metacharacters(self, manager):
        with pytest.raises(ValueError, match="metacharacter"):
            execution_service._build_command(
                ["sh", "-c", "{entry_file}"], {"entry_file": "main.py; rm -rf /"}
            )

    def test_build_command_rejects_unresolved_placeholder(self, manager):
        with pytest.raises(ValueError, match="unresolved placeholder"):
            execution_service._build_command(["{missing}"], {})


class TestDiagnosticParsing:
    def test_cpp_diagnostics_parsed(self, manager):
        out = 'main.cpp:5:10: error: expected semicolone before \'}\' token'
        diags = execution_service._parse_diagnostics("cpp", out)
        assert len(diags) == 1
        assert diags[0].file_path == "main.cpp"
        assert diags[0].line == 5
        assert diags[0].column == 10
        assert diags[0].severity == "error"

    def test_python_diagnostics_parsed(self, manager):
        out = 'File "main.py", line 3, in <module>\n    foo()\nNameError: name \'foo\' is not defined'
        diags = execution_service._parse_diagnostics("python", out)
        assert len(diags) == 1
        assert diags[0].file_path == "main.py"
        assert diags[0].line == 3

    def test_rust_diagnostics_parsed(self, manager):
        out = (
            "error[E0425]: cannot find name `x`\n"
            "  --> main.rs:2:9\n"
            "   |\n2 |     x\n   |         ^\n"
        )
        diags = execution_service._parse_diagnostics("rust", out)
        assert len(diags) == 1
        assert diags[0].file_path == "main.rs"
        assert diags[0].line == 2


class TestTruncation:
    def test_truncate_under_limit_unchanged(self, manager):
        assert execution_service._truncate("hello", 100) == "hello"

    def test_truncate_over_limit(self, manager):
        result = execution_service._truncate("x" * 100, 10)
        assert result.endswith("...output truncated...")
        assert len(result.encode("utf-8", errors="replace")) <= 10 + len("\n...output truncated...") + 5


class TestDeriveHelpers:
    def test_derive_output(self, manager):
        assert execution_service._derive_output("main.cpp") == "/workspace/main.out"
        assert execution_service._derive_output("src/solution.rs") == "/workspace/solution.out"

    def test_derive_main_class(self, manager):
        assert execution_service._derive_main_class("Main.java") == "Main"
        assert execution_service._derive_main_class("src/Solution.java") == "Solution"


class TestJobLifecycle:
    def test_submit_creates_queued_job(self, manager, db):
        # Clear any stale non-terminal jobs for this owner left by prior runs
        # (the background task is no-op'd in this test, so jobs never terminalize
        # on their own and would otherwise accumulate against the concurrency cap).
        db.query(ExecutionJob).filter(
            ExecutionJob.owner_id == 1, ExecutionJob.status.notin_(list(TERMINAL_STATUSES))
        ).delete(synchronize_session=False)
        db.commit()

        req = execution_service.ExecutionSubmitRequest(
            language="python", entry_file="main.py",
            files=[{"path": "main.py", "content": "print(1)"}],
        )
        # Mock docker client to be available and image present.
        mock_client = mock.MagicMock()
        mock_client.ping.return_value = True
        mock_client.images.get.return_value = mock.MagicMock()
        # The background execution task must not flip the status before we
        # assert the QUEUED record; no-op it for this submission-flow test.
        with mock.patch.object(ExecutionManager, "_client", return_value=mock_client), \
             mock.patch.object(ExecutionManager, "_execute_job", new=mock.AsyncMock()):
            result = asyncio.run(manager.submit(req))

        assert result["status"] == "QUEUED"
        assert "execution_id" in result
        job = execution_service.get_job_locally(db, result["execution_id"], 1)
        assert job is not None
        assert job.status == "QUEUED"
        assert job.language == "python"
        assert job.owner_id == 1
        # Terminalise so it does not count toward concurrency in later tests.
        execution_service.update_job_locally(db, result["execution_id"], status="SUCCEEDED")

    def test_submit_docker_unavailable_rejected(self, manager, db):
        with mock.patch.object(ExecutionManager, "docker_available", return_value=False):
            req = execution_service.ExecutionSubmitRequest(
                language="python", entry_file="main.py",
                files=[{"path": "main.py", "content": "print(1)"}],
            )
            result = asyncio.run(manager.submit(req))
        assert result["status"] == "REJECTED"
        assert "Docker daemon" in result["message"]
        job = execution_service.get_job_locally(db, result["execution_id"], 1)
        assert job.status == "REJECTED"

    def test_cross_user_cannot_get_job(self, manager, db):
        execution_id = execution_service.new_execution_id()
        execution_service.record_job_locally(
            db, execution_id=execution_id, owner_id=1, language="python",
            entry_file="main.py", status="SUCCEEDED",
        )
        # Owner can retrieve.
        job = execution_service.get_job_locally(db, execution_id, 1)
        assert job is not None
        # Another user cannot.
        other = execution_service.get_job_locally(db, execution_id, 2)
        assert other is None

    def test_cancel_kills_container(self, manager, db):
        execution_id = execution_service.new_execution_id()
        execution_service.record_job_locally(
            db, execution_id=execution_id, owner_id=1, language="python",
            entry_file="main.py", status="RUNNING",
        )
        execution_service._ACTIVE_CONTAINERS[execution_id] = "container-abc"
        mock_client = mock.MagicMock()
        mock_container = mock.MagicMock()
        mock_client.containers.get.return_value = mock_container
        with mock.patch.object(ExecutionManager, "_client", return_value=mock_client):
            result = asyncio.run(manager.cancel(execution_id))
        assert result["status"] == "cancellation_requested"
        mock_container.kill.assert_called_once()
        job = execution_service.get_job_locally(db, execution_id, 1)
        assert job.status == "CANCELLED"

    def test_cancel_nonexistent_returns_error(self, manager):
        with pytest.raises(ValueError, match="execution not found"):
            asyncio.run(manager.cancel("does-not-exist"))


class TestDockerExecute:
    def test_docker_execute_runs_success(self, manager):
        mock_container = _mock_container(exit_code=0, stdout=b"hello\n", stderr=b"")
        mock_client = mock.MagicMock()
        mock_client.ping.return_value = True
        mock_client.images.get.return_value = mock.MagicMock()
        mock_client.containers.create.return_value = mock_container
        with mock.patch.object(ExecutionManager, "_client", return_value=mock_client):
            result = asyncio.run(manager._docker_execute(
                "job-1", "python",
                execution_service.settings.DOCKER_LANGUAGE_COMMANDS["python"],
                "python:3.14-slim",
                [{"path": "main.py", "content": "print('hello')"}],
                "main.py",
            ))
        assert result.status == "ok"
        assert result.exit_code == 0
        assert result.stdout == "hello\n"
        assert result.timed_out is False
        mock_container.remove.assert_called_once()

    def test_docker_execute_compilation_failure(self, manager):
        mock_container = _mock_container(exit_code=1, stdout=b"", stderr=b"main.cpp:1: error: x")
        mock_client = mock.MagicMock()
        mock_client.ping.return_value = True
        mock_client.images.get.return_value = mock.MagicMock()
        mock_client.containers.create.return_value = mock_container
        cfg = execution_service.settings.DOCKER_LANGUAGE_COMMANDS["cpp"]
        with mock.patch.object(ExecutionManager, "_client", return_value=mock_client):
            result = asyncio.run(manager._docker_execute(
                "job-2", "cpp", cfg, "gcc:13",
                [{"path": "main.cpp", "content": "#include <iostream>"}],
                "main.cpp",
            ))
        # compile step failed
        assert result.status == "failed"
        assert result.exit_code == 1
        assert "error" in result.stderr

    def test_docker_execute_timeout(self, manager):
        mock_container = mock.MagicMock()
        mock_container.start = mock.MagicMock()
        mock_container.put_archive = mock.MagicMock()
        mock_container.exec_run = mock.MagicMock(side_effect=asyncio.TimeoutError())
        mock_container.kill = mock.MagicMock()
        mock_client = mock.MagicMock()
        mock_client.ping.return_value = True
        mock_client.images.get.return_value = mock.MagicMock()
        mock_client.containers.create.return_value = mock_container
        cfg = execution_service.settings.DOCKER_LANGUAGE_COMMANDS["python"]
        with mock.patch.object(ExecutionManager, "_client", return_value=mock_client):
            result = asyncio.run(manager._docker_execute(
                "job-3", "python", cfg, "python:3.14-slim",
                [{"path": "main.py", "content": "while True: pass"}],
                "main.py",
            ))
        assert result.status == "timed_out"
        assert result.timed_out is True
        mock_container.kill.assert_called_once()

    def test_image_not_installed_rejected(self, manager):
        mock_client = mock.MagicMock()
        mock_client.ping.return_value = True
        from docker.errors import ImageNotFound
        mock_client.images.get.side_effect = ImageNotFound("not found")
        with mock.patch.object(ExecutionManager, "_client", return_value=mock_client):
            result = asyncio.run(manager._docker_execute(
                "job-4", "python",
                execution_service.settings.DOCKER_LANGUAGE_COMMANDS["python"],
                "python:3.14-slim",
                [{"path": "main.py", "content": "print(1)"}],
                "main.py",
            ))
        assert result.status == "error"
        assert "not installed locally" in result.stderr
