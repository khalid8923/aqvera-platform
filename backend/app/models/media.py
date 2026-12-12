"""Media job models: asynchronous video/podcast generation job tracking.

Jobs follow the lifecycle queued -> processing -> completed / failed /
cancelled. All media-generation work is tracked here so students can poll
status and retry failed jobs without blocking normal API requests.
"""

from typing import Optional

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    func,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.course import User


class MediaJob(Base):
    """One asynchronous media-generation job owned by a student.

    job_type is one of: video | podcast | transcript | synthesis.
    status is one of: queued | processing | completed | failed | cancelled.
    """

    __tablename__ = "media_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_type: Mapped[str] = mapped_column(
        String(32), nullable=False, index=True
    )  # video | podcast | transcript | synthesis
    domain_key: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="queued", index=True
    )
    progress: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )  # 0-100
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    result_payload: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    retry_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )
    max_retries: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="3"
    )
    idempotency_key: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, index=True
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    started_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["User"] = relationship("User")

    __table_args__ = (
        Index("ix_media_jobs_user_status", "user_id", "status"),
    )
