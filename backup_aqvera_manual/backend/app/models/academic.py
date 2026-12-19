"""Academic knowledge infrastructure models.

The registry stores bibliographic metadata for external academic sources,
immutable versions of ingested content, page-preserving text chunks, and
deterministic evidence records. A source is only marked ``verified`` after its
origin, edition, content, and license have been confirmed and recorded here.

Nothing in this module stores provider secrets or student PII beyond the
owning user id required to scope usage records.
"""

from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class AcademicSource(Base):
    """Bibliographic and licensing record for one academic source."""

    __tablename__ = "academic_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True, index=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    authors: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    publisher: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    edition: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    doi: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    domain: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    topics: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    license_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    license_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    commercial_use_allowed: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    ingestion_status: Mapped[str] = mapped_column(
        String(32), default="not_ingested", nullable=False, index=True
    )
    verification_status: Mapped[str] = mapped_column(
        String(32), default="NEEDS_VERIFICATION", nullable=False, index=True
    )
    verification_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    file_reference: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    content_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    last_verified_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    versions: Mapped[list["AcademicSourceVersion"]] = relationship(
        "AcademicSourceVersion",
        back_populates="source",
        cascade="all, delete-orphan",
        order_by="AcademicSourceVersion.id",
    )


class AcademicSourceVersion(Base):
    """One immutable ingested version of a source."""

    __tablename__ = "academic_source_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_label: Mapped[str] = mapped_column(String(128), nullable=False)
    file_path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    page_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extraction_method: Mapped[str] = mapped_column(String(64), default="pypdf", nullable=False)
    extraction_status: Mapped[str] = mapped_column(
        String(32), default="pending", nullable=False
    )
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    verified_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    source: Mapped["AcademicSource"] = relationship("AcademicSource", back_populates="versions")


class SourcePage(Base):
    """Immutable extracted text for a single page of a source version.

    Page boundaries are never merged. The exact extracted text is retained so
    quotations can be located and shown without depending on chunk boundaries.
    """

    __tablename__ = "source_pages"
    __table_args__ = (
        UniqueConstraint("version_id", "page_number", name="uq_source_pages_version_page"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("academic_source_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    text_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    char_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extraction_method: Mapped[str] = mapped_column(String(64), default="pypdf", nullable=False)
    extraction_status: Mapped[str] = mapped_column(
        String(32), default="extracted", nullable=False
    )
    requires_human_verification: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    source: Mapped["AcademicSource"] = relationship("AcademicSource")
    version: Mapped["AcademicSourceVersion"] = relationship("AcademicSourceVersion")


class SourceChunk(Base):
    """Exact, page-preserving text segment extracted from one source version.

    ``text`` is an exact substring of the stored page text. ``char_start`` and
    ``char_end`` are offsets into that page text, so any quotation can be
    verified deterministically without re-extracting the original file.
    """

    __tablename__ = "source_chunks"
    __table_args__ = (
        Index("ix_source_chunks_version_chunk", "version_id", "chunk_index"),
        UniqueConstraint("version_id", "chunk_index", name="uq_source_chunks_version_index"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("academic_source_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    page: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    section: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    heading: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    char_start: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    char_end: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    text_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    word_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extraction_method: Mapped[str] = mapped_column(String(64), default="pypdf", nullable=False)
    extraction_status: Mapped[str] = mapped_column(
        String(32), default="extracted", nullable=False
    )
    requires_human_verification: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    embedding: Mapped[Optional[list[float]]] = mapped_column(JSON, nullable=True)
    embedding_model: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    version: Mapped["AcademicSourceVersion"] = relationship("AcademicSourceVersion")
    source: Mapped["AcademicSource"] = relationship("AcademicSource")


class SourceIngestionRun(Base):
    """Audit record for one ingestion attempt, including warnings."""

    __tablename__ = "source_ingestion_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("academic_source_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(32), default="running", nullable=False)
    pages_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    pages_extracted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    pages_empty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    chunks_created: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    warnings: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class SourceEvidence(Base):
    """A deterministic evidence record tied to an exact stored text span.

    ``kind`` is ``quote`` for a span the student or tutor asked to verify, and
    ``excerpt`` for a retrieved excerpt shown in the evidence panel. Records are
    immutable: verification never mutates an existing row.
    """

    __tablename__ = "source_evidence"
    __table_args__ = (
        UniqueConstraint(
            "chunk_id",
            "char_start",
            "char_end",
            "quote_sha256",
            name="uq_source_evidence_span",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("academic_source_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    page_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("source_pages.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    chunk_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("source_chunks.id", ondelete="SET NULL"), nullable=True, index=True
    )
    kind: Mapped[str] = mapped_column(String(16), default="quote", nullable=False)
    quote_text: Mapped[str] = mapped_column(Text, nullable=False)
    quote_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    char_start: Mapped[int] = mapped_column(Integer, nullable=False)
    char_end: Mapped[int] = mapped_column(Integer, nullable=False)
    page: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    section: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    heading: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    verification_method: Mapped[str] = mapped_column(
        String(64), default="exact_substring", nullable=False
    )
    verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    source: Mapped["AcademicSource"] = relationship("AcademicSource")
    page_record: Mapped[Optional["SourcePage"]] = relationship("SourcePage")
    chunk: Mapped[Optional["SourceChunk"]] = relationship("SourceChunk")


class CourseSourceLink(Base):
    """Maps an existing course lesson/topic to a verified academic source."""

    __tablename__ = "course_source_links"
    __table_args__ = (
        Index("ix_course_source_links_course_lesson", "course_id", "lesson_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lesson_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("lessons.id", ondelete="CASCADE"), nullable=True, index=True
    )
    topic_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=True, index=True
    )
    module_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    source_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("academic_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_label: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    page_start: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    page_end: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    source: Mapped["AcademicSource"] = relationship("AcademicSource")


class AIUsageEvent(Base):
    """Per-request AI usage and cost accounting (no secrets, no email)."""

    __tablename__ = "ai_usage_events"
    __table_args__ = (
        Index("ix_ai_usage_events_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    request_id: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    model: Mapped[str] = mapped_column(String(191), nullable=False)
    task_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cached_input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retrieval_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    first_token_latency_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    total_latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    success: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fallback_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fallback_from: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    error_category: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    metadata_json: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
