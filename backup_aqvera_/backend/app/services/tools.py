"""Execution and persistence for deterministic academic tools."""

from __future__ import annotations

import math
from typing import Any, Optional
from uuid import uuid4

import numpy as np
from sqlalchemy.orm import Session

from app.models.chat import Conversation
from app.models.tool import ToolResult
from app.tools.registry import execute_tool, get_tool, tool_catalog
from app.tools.types import ToolInputError


def json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, np.ndarray):
        return [json_safe(item) for item in value.tolist()]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def catalog(*, domain: Optional[str] = None, level: Optional[str] = None, query: Optional[str] = None) -> dict:
    return tool_catalog(domain=domain, level=level, query=query)


def conversation_owned_by(db: Session, conversation_id: int, user_id: int) -> bool:
    return (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.owner_id == user_id)
        .first()
        is not None
    )


def execute_and_record(
    db: Session,
    *,
    tool_id: str,
    inputs: dict[str, Any],
    user_id: int,
    conversation_id: Optional[int] = None,
) -> tuple[dict[str, Any], str, bool]:
    if not get_tool(tool_id):
        raise ToolInputError(f"Unknown tool: {tool_id}")
    if conversation_id is not None and not conversation_owned_by(db, conversation_id, user_id):
        raise PermissionError("Conversation not found")

    result = execute_tool(tool_id, inputs)
    result["output"] = json_safe(result.get("output") or {})
    result["visualization_data"] = json_safe(result.get("visualization_data"))
    result_id = uuid4().hex
    persisted = conversation_id is not None
    if persisted:
        record = ToolResult(
            id=result_id,
            tool_id=tool_id,
            conversation_id=conversation_id,
            user_id=user_id,
            input=json_safe(inputs),
            output=result["output"],
            status=result["status"],
            error_message=result.get("error_message"),
            visualization_data=result.get("visualization_data"),
        )
        db.add(record)
        db.commit()
    return result, result_id, persisted


def list_results(db: Session, *, conversation_id: int, user_id: int, limit: int = 50) -> list[ToolResult]:
    return (
        db.query(ToolResult)
        .filter(ToolResult.conversation_id == conversation_id, ToolResult.user_id == user_id)
        .order_by(ToolResult.created_at.desc())
        .limit(limit)
        .all()
    )
