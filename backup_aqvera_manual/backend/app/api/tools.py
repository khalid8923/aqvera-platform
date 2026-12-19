"""API for the deterministic academic tool catalog and execution."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db_session
from app.models.course import User
from app.schemas.tool import (
    ToolCapability,
    ToolCatalogResponse,
    ToolExecuteRequest,
    ToolExecuteResponse,
    ToolResultRead,
)
from app.services import tools as tools_service
from app.tools.registry import DOMAINS, LEVELS
from app.tools.types import ToolInputError

router = APIRouter(prefix="/tools", tags=["tools"])


@router.get("/catalog", response_model=ToolCatalogResponse)
def get_catalog(
    domain: Optional[str] = Query(None),
    level: Optional[str] = Query(None),
    query: Optional[str] = Query(None),
):
    if domain and domain not in {item["id"] for item in DOMAINS}:
        raise HTTPException(status_code=422, detail="Unknown tool domain")
    if level and level not in LEVELS:
        raise HTTPException(status_code=422, detail="Unknown tool level")
    return tools_service.catalog(domain=domain, level=level, query=query)


@router.get("/results", response_model=List[ToolResultRead])
def get_results(
    conversation_id: int = Query(...),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    if not tools_service.conversation_owned_by(db, conversation_id, current_user.id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return tools_service.list_results(
        db, conversation_id=conversation_id, user_id=current_user.id, limit=limit
    )


@router.post("/execute", response_model=ToolExecuteResponse)
def execute(
    request: ToolExecuteRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    if request.conversation_id is not None and not tools_service.conversation_owned_by(
        db, request.conversation_id, current_user.id
    ):
        raise HTTPException(status_code=404, detail="Conversation not found")
    try:
        result, result_id, persisted = tools_service.execute_and_record(
            db,
            tool_id=request.tool_id,
            inputs=request.input,
            user_id=current_user.id,
            conversation_id=request.conversation_id,
        )
    except ToolInputError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "result_id": result_id,
        "tool_id": result["tool_id"],
        "status": result["status"],
        "output": result["output"],
        "error_message": result.get("error_message"),
        "visualization_data": result.get("visualization_data"),
        "available": result["available"],
        "unavailable_reason": result.get("unavailable_reason"),
        "execution_time_ms": result.get("execution_time_ms"),
        "persisted": persisted,
    }


@router.get("/{tool_id}", response_model=ToolCapability)
def get_tool_detail(tool_id: str):
    catalog = tools_service.catalog()
    match = next((tool for tool in catalog["tools"] if tool["id"] == tool_id), None)
    if not match:
        raise HTTPException(status_code=404, detail="Tool not found")
    return match
