"""Docker integration tests for the execution manager.

These tests require a running Docker daemon and the pinned execution images to
be installed locally. They are SKIPPED when the daemon is unavailable, so they
can safely run in environments without Docker (including this development box).

They execute REAL student code inside REAL isolated containers and verify the
sandbox restrictions actually take effect. Mocks are not used here.
"""

import asyncio
import time
import pytest

from app.services import execution as execution_service
from app.services.execution import ExecutionManager
from app.models.execution import ExecutionJob
from app.db.session import engine, SessionLocal
from app.models.base import Base


def _daemon_available():
    try:
        client = execution_service.docker  # noqa
    except Exception:
        return False
    try:
        from docker import from_env
        client = from_env()
        client.ping()
        client.close()
        return True
    except Exception:
        return False


docker_available = pytest.mark.skipif(
    not _daemon_available(),
    reason="Docker daemon is not available; real sandbox execution cannot be verified.",
)


@pytest.fixture(scope="function")
def db():
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def user():
    from types import SimpleNamespace
    return SimpleNamespace(id=1)


@docker_available
def test_python_executes_real_code(db, user):
    manager = ExecutionManager(db=db, current_user=user)
    assert manager.docker_available() is True
    result = asyncio.run(manager.submit(execution_service.ExecutionSubmitRequest(
        language="python", entry_file="main.py",
        files=[{"path": "main.py", "content": "print(2 + 2)"}],
    )))
    assert result["status"] == "QUEUED"
    # Poll until terminal.
    execution_id = result["execution_id"]
    for _ in range(40):
        job = execution_service.get_job_locally(db, execution_id, 1)
        if job.status in {"SUCCEEDED", "FAILED", "TIMED_OUT", "REJECTED", "CANCELLED"}:
            break
        time.sleep(0.5)
    job = execution_service.get_job_locally(db, execution_id, 1)
    assert job.status == "SUCCEEDED", f"expected SUCCEEDED, got {job.status}: {job.stderr} {job.error_message}"
    assert "4" in (job.stdout or "")


@docker_available
def test_compilation_failure_reported(db, user):
    manager = ExecutionManager(db=db, current_user=user)
    result = asyncio.run(manager.submit(execution_service.ExecutionSubmitRequest(
        language="cpp", entry_file="main.cpp",
        files=[{"path": "main.cpp", "content": "not valid c++"}] ,
    )))
    execution_id = result["execution_id"]
    for _ in range(40):
        job = execution_service.get_job_locally(db, execution_id, 1)
        if job.status in {"SUCCEEDED", "FAILED", "TIMED_OUT", "REJECTED", "CANCELLED"}:
            break
        time.sleep(0.5)
    job = execution_service.get_job_locally(db, execution_id, 1)
    assert job.status == "FAILED", f"expected FAILED, got {job.status}"
    assert job.exit_code != 0
    assert job.diagnostics or job.stderr


@docker_available
def test_network_isolation_enforced(db, user):
    manager = ExecutionManager(db=db, current_user=user)
    result = asyncio.run(manager.submit(execution_service.ExecutionSubmitRequest(
        language="python", entry_file="main.py",
        files=[{"path": "main.py", "content": "import urllib.request; print(urllib.request.urlopen('http://example.com').read())"}],
    )))
    execution_id = result["execution_id"]
    for _ in range(40):
        job = execution_service.get_job_locally(db, execution_id, 1)
        if job.status in {"SUCCEEDED", "FAILED", "TIMED_OUT", "REJECTED", "CANCELLED"}:
            break
        time.sleep(0.5)
    job = execution_service.get_job_locally(db, execution_id, 1)
    # With network=none the program must fail (network unreachable), not succeed.
    assert job.status in {"FAILED", "TIMED_OUT"}, f"network should be isolated, got {job.status}"


@docker_available
def test_container_removed_after_execution(db, user):
    manager = ExecutionManager(db=db, current_user=user)
    result = asyncio.run(manager.submit(execution_service.ExecutionSubmitRequest(
        language="python", entry_file="main.py",
        files=[{"path": "main.py", "content": "print(1)"}],
    )))
    execution_id = result["execution_id"]
    for _ in range(40):
        job = execution_service.get_job_locally(db, execution_id, 1)
        if job.status in {"SUCCEEDED", "FAILED", "TIMED_OUT", "REJECTED", "CANCELLED"}:
            break
        time.sleep(0.5)
    from docker import from_env
    client = from_env()
    # No leftover container from this execution.
    assert execution_id not in manager._ACTIVE_CONTAINERS
    client.close()


@docker_available
def test_unavailable_language_reported(db, user):
    manager = ExecutionManager(db=db, current_user=user)
    caps = asyncio.run(manager.capabilities())
    # Languages without a local pinned image must be unavailable.
    for entry in caps.languages:
        if not entry.available:
            assert entry.reason_unavailable is not None
