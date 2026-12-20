"""API router for student code execution.

Endpoints are authenticated: FastAPI resolves the current user, enforces
ownership and quotas, then executes through the local Docker-based execution
manager. The browser never talks to Docker directly. The previous Rust
execution service has been removed; this backend manages execution directly.
"""

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db_session
from app.models.course import User
from app.schemas.execution import (
    CapabilityRegistryRead,
    ExecutionCancelResponse,
    ExecutionJobRead,
    ExecutionOutputRead,
    ExecutionSubmitRequest,
)
from app.services import execution as execution_service

router = APIRouter(prefix="/executions", tags=["execution"])


@router.get("/capabilities", response_model=CapabilityRegistryRead)
async def get_capabilities(
    current_user: User = Depends(get_current_user),
) -> Any:
    """Return the supported-language capability registry.

    Languages whose pinned image is not installed locally (or whose runtime is
    not executable) are reported as unavailable; the frontend must not enable
    a Run button for those languages.
    """
    manager = execution_service.ExecutionManager(db=None, current_user=current_user)
    try:
        return await manager.capabilities()
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=ExecutionJobRead)
async def submit_execution(
    request: ExecutionSubmitRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Submit a student code execution job for Docker-based execution.

    Validates the request locally (file count, payload size, path safety),
    persists minimal metadata, and runs the job inside an isolated Docker
    container. Student code never executes in the FastAPI process.
    """
    manager = execution_service.ExecutionManager(db=db, current_user=current_user)

    # Local pre-validation before crossing to the Docker manager.
    if len(request.files) > 16:
        raise HTTPException(status_code=413, detail="Too many files per job")
    total_bytes = sum(len(f.content) for f in request.files)
    if total_bytes > 65536:
        raise HTTPException(status_code=413, detail="Source payload too large")

    for f in request.files:
        path = f.path.replace("\\", "/")
        if path.startswith("/") or ".." in path:
            raise HTTPException(status_code=400, detail=f"Unsafe file path: {f.path}")

    try:
        result = await manager.submit(request)
    except ValueError as exc:
        msg = str(exc)
        if "unavailable" in msg.lower() or "not running" in msg.lower():
            # Mark rejected locally, do not fall back to host execution.
            execution_id = execution_service.new_execution_id()
            execution_service.record_job_locally(
                db,
                execution_id=execution_id,
                owner_id=current_user.id,
                language=request.language,
                entry_file=request.entry_file,
                status="REJECTED",
                workspace_id=request.workspace_id,
                error_message=msg,
            )
            raise HTTPException(status_code=503, detail=msg)
        raise HTTPException(status_code=400, detail=msg)

    job = execution_service.get_job_locally(db, result["execution_id"], current_user.id)
    if not job:
        raise HTTPException(status_code=500, detail="Failed to record execution job")
    return job


@router.get("/{execution_id}", response_model=ExecutionJobRead)
async def get_execution(
    execution_id: str,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get execution status. Owner-only: one student cannot read another's job."""
    manager = execution_service.ExecutionManager(db=db, current_user=current_user)
    job = await manager.get_job(execution_id)
    if not job:
        raise HTTPException(status_code=404, detail="Execution not found")
    return job


@router.get("/{execution_id}/output", response_model=ExecutionOutputRead)
async def get_execution_output(
    execution_id: str,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Retrieve stdout/stderr for an execution. Owner-only."""
    manager = execution_service.ExecutionManager(db=db, current_user=current_user)
    out = await manager.get_output(execution_id)
    if not out:
        raise HTTPException(status_code=404, detail="Execution not found")
    return out


@router.get("/{execution_id}/diagnostics", response_model=list[Any])
async def get_execution_diagnostics(
    execution_id: str,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Retrieve structured compilation diagnostics. Owner-only."""
    manager = execution_service.ExecutionManager(db=db, current_user=current_user)
    return await manager.get_diagnostics(execution_id)


@router.post("/{execution_id}/cancel", response_model=ExecutionCancelResponse)
async def cancel_execution(
    execution_id: str,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Cancel a running/queued execution. Owner-only. Kills the sandbox container."""
    manager = execution_service.ExecutionManager(db=db, current_user=current_user)
    try:
        return await manager.cancel(execution_id)
    except ValueError as exc:
        msg = str(exc)
        if msg == "execution not found":
            raise HTTPException(status_code=404, detail="Execution not found")
        if msg == "job is already terminal":
            raise HTTPException(status_code=409, detail=msg)
        raise HTTPException(status_code=503, detail=msg)
