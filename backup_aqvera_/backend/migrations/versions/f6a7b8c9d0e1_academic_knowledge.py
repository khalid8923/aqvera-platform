"""academic knowledge registry, evidence, and AI usage

Revision ID: f6a7b8c9d0e1
Revises: ba3d038bd546
Create Date: 2026-12-09 09:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'f6a7b8c9d0e1'
down_revision: Union[str, Sequence[str], None] = 'ba3d038bd546'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(inspector, name: str) -> bool:
    return name in inspector.get_table_names()


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not _has_table(inspector, "academic_sources"):
        op.create_table(
            "academic_sources",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("source_key", sa.String(length=128), nullable=False),
            sa.Column("title", sa.String(length=512), nullable=False),
            sa.Column("authors", sa.JSON(), nullable=True),
            sa.Column("publisher", sa.String(length=255), nullable=True),
            sa.Column("year", sa.Integer(), nullable=True),
            sa.Column("edition", sa.String(length=128), nullable=True),
            sa.Column("doi", sa.String(length=255), nullable=True),
            sa.Column("url", sa.String(length=1024), nullable=True),
            sa.Column("domain", sa.String(length=64), nullable=False),
            sa.Column("topics", sa.JSON(), nullable=True),
            sa.Column("language", sa.String(length=16), nullable=False),
            sa.Column("source_type", sa.String(length=64), nullable=False),
            sa.Column("license_name", sa.String(length=255), nullable=True),
            sa.Column("license_url", sa.String(length=512), nullable=True),
            sa.Column("commercial_use_allowed", sa.Boolean(), nullable=True),
            sa.Column("ingestion_status", sa.String(length=32), nullable=False),
            sa.Column("verification_status", sa.String(length=32), nullable=False),
            sa.Column("verification_notes", sa.Text(), nullable=True),
            sa.Column("file_reference", sa.String(length=1024), nullable=True),
            sa.Column("content_sha256", sa.String(length=64), nullable=True),
            sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_academic_sources_id"), "academic_sources", ["id"], unique=False)
        op.create_index(op.f("ix_academic_sources_source_key"), "academic_sources", ["source_key"], unique=True)
        op.create_index(op.f("ix_academic_sources_domain"), "academic_sources", ["domain"], unique=False)
        op.create_index(op.f("ix_academic_sources_ingestion_status"), "academic_sources", ["ingestion_status"], unique=False)
        op.create_index(op.f("ix_academic_sources_verification_status"), "academic_sources", ["verification_status"], unique=False)

    if not _has_table(inspector, "academic_source_versions"):
        op.create_table(
            "academic_source_versions",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("source_id", sa.Integer(), nullable=False),
            sa.Column("version_label", sa.String(length=128), nullable=False),
            sa.Column("file_path", sa.String(length=1024), nullable=True),
            sa.Column("content_sha256", sa.String(length=64), nullable=False),
            sa.Column("page_count", sa.Integer(), nullable=False),
            sa.Column("extraction_method", sa.String(length=64), nullable=False),
            sa.Column("extraction_status", sa.String(length=32), nullable=False),
            sa.Column("is_current", sa.Boolean(), nullable=False),
            sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.ForeignKeyConstraint(["source_id"], ["academic_sources.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_academic_source_versions_id"), "academic_source_versions", ["id"], unique=False)
        op.create_index(op.f("ix_academic_source_versions_source_id"), "academic_source_versions", ["source_id"], unique=False)
        op.create_index(op.f("ix_academic_source_versions_content_sha256"), "academic_source_versions", ["content_sha256"], unique=False)
        op.create_index(op.f("ix_academic_source_versions_is_current"), "academic_source_versions", ["is_current"], unique=False)

    if not _has_table(inspector, "source_pages"):
        op.create_table(
            "source_pages",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("source_id", sa.Integer(), nullable=False),
            sa.Column("version_id", sa.Integer(), nullable=False),
            sa.Column("page_number", sa.Integer(), nullable=False),
            sa.Column("text", sa.Text(), nullable=False),
            sa.Column("text_sha256", sa.String(length=64), nullable=False),
            sa.Column("char_count", sa.Integer(), nullable=False),
            sa.Column("extraction_method", sa.String(length=64), nullable=False),
            sa.Column("extraction_status", sa.String(length=32), nullable=False),
            sa.Column("requires_human_verification", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.ForeignKeyConstraint(["source_id"], ["academic_sources.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["version_id"], ["academic_source_versions.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("version_id", "page_number", name="uq_source_pages_version_page"),
        )
        op.create_index(op.f("ix_source_pages_id"), "source_pages", ["id"], unique=False)
        op.create_index(op.f("ix_source_pages_source_id"), "source_pages", ["source_id"], unique=False)
        op.create_index(op.f("ix_source_pages_version_id"), "source_pages", ["version_id"], unique=False)

    if not _has_table(inspector, "source_chunks"):
        op.create_table(
            "source_chunks",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("source_id", sa.Integer(), nullable=False),
            sa.Column("version_id", sa.Integer(), nullable=False),
            sa.Column("chunk_index", sa.Integer(), nullable=False),
            sa.Column("page", sa.Integer(), nullable=True),
            sa.Column("section", sa.String(length=255), nullable=True),
            sa.Column("heading", sa.String(length=512), nullable=True),
            sa.Column("text", sa.Text(), nullable=False),
            sa.Column("char_start", sa.Integer(), nullable=False),
            sa.Column("char_end", sa.Integer(), nullable=False),
            sa.Column("text_sha256", sa.String(length=64), nullable=False),
            sa.Column("word_count", sa.Integer(), nullable=False),
            sa.Column("extraction_method", sa.String(length=64), nullable=False),
            sa.Column("extraction_status", sa.String(length=32), nullable=False),
            sa.Column("requires_human_verification", sa.Boolean(), nullable=False),
            sa.Column("embedding", sa.JSON(), nullable=True),
            sa.Column("embedding_model", sa.String(length=128), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.ForeignKeyConstraint(["source_id"], ["academic_sources.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["version_id"], ["academic_source_versions.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("version_id", "chunk_index", name="uq_source_chunks_version_index"),
        )
        op.create_index(op.f("ix_source_chunks_id"), "source_chunks", ["id"], unique=False)
        op.create_index(op.f("ix_source_chunks_source_id"), "source_chunks", ["source_id"], unique=False)
        op.create_index(op.f("ix_source_chunks_version_id"), "source_chunks", ["version_id"], unique=False)
        op.create_index(op.f("ix_source_chunks_page"), "source_chunks", ["page"], unique=False)
        op.create_index(op.f("ix_source_chunks_text_sha256"), "source_chunks", ["text_sha256"], unique=False)
        op.create_index("ix_source_chunks_version_chunk", "source_chunks", ["version_id", "chunk_index"], unique=False)

    if not _has_table(inspector, "source_ingestion_runs"):
        op.create_table(
            "source_ingestion_runs",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("source_id", sa.Integer(), nullable=False),
            sa.Column("version_id", sa.Integer(), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("pages_total", sa.Integer(), nullable=False),
            sa.Column("pages_extracted", sa.Integer(), nullable=False),
            sa.Column("pages_empty", sa.Integer(), nullable=False),
            sa.Column("chunks_created", sa.Integer(), nullable=False),
            sa.Column("warnings", sa.JSON(), nullable=True),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(["source_id"], ["academic_sources.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["version_id"], ["academic_source_versions.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_source_ingestion_runs_id"), "source_ingestion_runs", ["id"], unique=False)
        op.create_index(op.f("ix_source_ingestion_runs_source_id"), "source_ingestion_runs", ["source_id"], unique=False)
        op.create_index(op.f("ix_source_ingestion_runs_version_id"), "source_ingestion_runs", ["version_id"], unique=False)

    if not _has_table(inspector, "source_evidence"):
        op.create_table(
            "source_evidence",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("source_id", sa.Integer(), nullable=False),
            sa.Column("version_id", sa.Integer(), nullable=False),
            sa.Column("page_id", sa.Integer(), nullable=True),
            sa.Column("chunk_id", sa.Integer(), nullable=True),
            sa.Column("kind", sa.String(length=16), nullable=False),
            sa.Column("quote_text", sa.Text(), nullable=False),
            sa.Column("quote_sha256", sa.String(length=64), nullable=False),
            sa.Column("char_start", sa.Integer(), nullable=False),
            sa.Column("char_end", sa.Integer(), nullable=False),
            sa.Column("page", sa.Integer(), nullable=True),
            sa.Column("section", sa.String(length=255), nullable=True),
            sa.Column("heading", sa.String(length=512), nullable=True),
            sa.Column("url", sa.String(length=1024), nullable=True),
            sa.Column("verification_method", sa.String(length=64), nullable=False),
            sa.Column("verified", sa.Boolean(), nullable=False),
            sa.Column("created_by_user_id", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.ForeignKeyConstraint(["source_id"], ["academic_sources.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["version_id"], ["academic_source_versions.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["page_id"], ["source_pages.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["chunk_id"], ["source_chunks.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("chunk_id", "char_start", "char_end", "quote_sha256", name="uq_source_evidence_span"),
        )
        op.create_index(op.f("ix_source_evidence_id"), "source_evidence", ["id"], unique=False)
        op.create_index(op.f("ix_source_evidence_source_id"), "source_evidence", ["source_id"], unique=False)
        op.create_index(op.f("ix_source_evidence_version_id"), "source_evidence", ["version_id"], unique=False)
        op.create_index(op.f("ix_source_evidence_page_id"), "source_evidence", ["page_id"], unique=False)
        op.create_index(op.f("ix_source_evidence_chunk_id"), "source_evidence", ["chunk_id"], unique=False)
        op.create_index(op.f("ix_source_evidence_quote_sha256"), "source_evidence", ["quote_sha256"], unique=False)

    if not _has_table(inspector, "course_source_links"):
        op.create_table(
            "course_source_links",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("course_id", sa.Integer(), nullable=False),
            sa.Column("lesson_id", sa.Integer(), nullable=True),
            sa.Column("topic_id", sa.Integer(), nullable=True),
            sa.Column("module_id", sa.Integer(), nullable=True),
            sa.Column("source_id", sa.Integer(), nullable=False),
            sa.Column("topic_label", sa.String(length=255), nullable=True),
            sa.Column("page_start", sa.Integer(), nullable=True),
            sa.Column("page_end", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["lesson_id"], ["lessons.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["topic_id"], ["topics.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["source_id"], ["academic_sources.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_course_source_links_id"), "course_source_links", ["id"], unique=False)
        op.create_index(op.f("ix_course_source_links_course_id"), "course_source_links", ["course_id"], unique=False)
        op.create_index(op.f("ix_course_source_links_lesson_id"), "course_source_links", ["lesson_id"], unique=False)
        op.create_index(op.f("ix_course_source_links_topic_id"), "course_source_links", ["topic_id"], unique=False)
        op.create_index(op.f("ix_course_source_links_module_id"), "course_source_links", ["module_id"], unique=False)
        op.create_index(op.f("ix_course_source_links_source_id"), "course_source_links", ["source_id"], unique=False)
        op.create_index("ix_course_source_links_course_lesson", "course_source_links", ["course_id", "lesson_id"], unique=False)

    if not _has_table(inspector, "ai_usage_events"):
        op.create_table(
            "ai_usage_events",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("request_id", sa.String(length=64), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("provider", sa.String(length=64), nullable=False),
            sa.Column("model", sa.String(length=191), nullable=False),
            sa.Column("task_type", sa.String(length=64), nullable=False),
            sa.Column("input_tokens", sa.Integer(), nullable=False),
            sa.Column("output_tokens", sa.Integer(), nullable=False),
            sa.Column("cached_input_tokens", sa.Integer(), nullable=False),
            sa.Column("total_tokens", sa.Integer(), nullable=False),
            sa.Column("retrieval_tokens", sa.Integer(), nullable=False),
            sa.Column("estimated_cost_usd", sa.Float(), nullable=False),
            sa.Column("first_token_latency_ms", sa.Integer(), nullable=True),
            sa.Column("total_latency_ms", sa.Integer(), nullable=False),
            sa.Column("success", sa.Boolean(), nullable=False),
            sa.Column("fallback_used", sa.Boolean(), nullable=False),
            sa.Column("fallback_from", sa.String(length=64), nullable=True),
            sa.Column("error_category", sa.String(length=64), nullable=True),
            sa.Column("metadata_json", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_ai_usage_events_id"), "ai_usage_events", ["id"], unique=False)
        op.create_index(op.f("ix_ai_usage_events_request_id"), "ai_usage_events", ["request_id"], unique=True)
        op.create_index(op.f("ix_ai_usage_events_user_id"), "ai_usage_events", ["user_id"], unique=False)
        op.create_index(op.f("ix_ai_usage_events_provider"), "ai_usage_events", ["provider"], unique=False)
        op.create_index(op.f("ix_ai_usage_events_task_type"), "ai_usage_events", ["task_type"], unique=False)
        op.create_index("ix_ai_usage_events_user_created", "ai_usage_events", ["user_id", "created_at"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for table in (
        "ai_usage_events",
        "course_source_links",
        "source_evidence",
        "source_ingestion_runs",
        "source_chunks",
        "source_pages",
        "academic_source_versions",
        "academic_sources",
    ):
        if _has_table(inspector, table):
            op.drop_table(table)
