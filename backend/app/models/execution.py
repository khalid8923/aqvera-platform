"""Execution job model for tracking student code execution through Docker sandbox jobs.

Persistence stores the minimum necessary execution metadata. Source code and
execution output are subject to an explicit retention policy and are not
permanently retained unless required by an approved student-workspace feature.
"""

from datetime import datetime
from typing import Any, Optional
from sqlalchemy import String, Text, Integer, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base


class ExecutionJob(Base):
    """Metadata for a student code execution job orchestrated by Docker sandbox jobs.

    The actual source code and output are handled by the Docker execution
    manager; this table tracks job lifecycle, ownership, and result references
    for the FastAPI-backed student-facing API.
    """

    __tablename__ = "execution_jobs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    owner_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    workspace_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    language: Mapped[str] = mapped_column(String(32), nullable=False)
    entry_file: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # ACCEPTED | QUEUED | ... | REJECTED
    execution_service_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=None, nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    exit_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    stdout: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    stderr: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    diagnostics: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    resource_usage: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retention_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
