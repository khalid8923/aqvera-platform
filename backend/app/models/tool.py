from typing import Any, Optional
from sqlalchemy import JSON, String, Text, ForeignKey, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base


class ToolResult(Base):
    __tablename__ = "tool_results"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    tool_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    conversation_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("conversations.id"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    input: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    output: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)  # success | error | unavailable
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    visualization_data: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
