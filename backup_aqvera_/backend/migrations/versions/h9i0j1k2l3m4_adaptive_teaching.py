"""Add adaptive teaching loop models

Revision ID: h9i0j1k2l3m4
Revises: g7h8i9j0k1l2
Create Date: 2026-12-10 01:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'h9i0j1k2l3m4'
down_revision: Union[str, Sequence[str], None] = 'g7h8i9j0k1l2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(inspector, name: str) -> bool:
    return name in inspector.get_table_names()


def _column_exists(inspector, table: str, column: str) -> bool:
    return column in {c["name"] for c in inspector.get_columns(table)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not _has_table(inspector, "adaptive_sessions"):
        op.create_table(
            "adaptive_sessions",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("course_id", sa.Integer(), nullable=True),
            sa.Column("lesson_id", sa.Integer(), nullable=True),
            sa.Column("topic_id", sa.Integer(), nullable=True),
            sa.Column("current_phase", sa.String(length=32), nullable=False),
            sa.Column("current_question_id", sa.Integer(), nullable=True),
            sa.Column("diagnosis", sa.String(length=32), nullable=True),
            sa.Column("diagnosis_explanation", sa.Text(), nullable=True),
            sa.Column("adaptation_count", sa.Integer(), nullable=False),
            sa.Column("max_adaptations", sa.Integer(), nullable=False),
            sa.Column("completed", sa.Boolean(), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("session_data", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["lesson_id"], ["lessons.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["topic_id"], ["topics.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_adaptive_sessions_id"), "adaptive_sessions", ["id"], unique=False)
        op.create_index(op.f("ix_adaptive_sessions_user_id"), "adaptive_sessions", ["user_id"], unique=False)
        op.create_index(op.f("ix_adaptive_sessions_course_id"), "adaptive_sessions", ["course_id"], unique=False)
        op.create_index(op.f("ix_adaptive_sessions_lesson_id"), "adaptive_sessions", ["lesson_id"], unique=False)
        op.create_index(op.f("ix_adaptive_sessions_topic_id"), "adaptive_sessions", ["topic_id"], unique=False)
        op.create_index(op.f("ix_adaptive_sessions_current_question_id"), "adaptive_sessions", ["current_question_id"], unique=False)

    if not _has_table(inspector, "comprehension_questions"):
        op.create_table(
            "comprehension_questions",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("session_id", sa.Integer(), nullable=False),
            sa.Column("assessment_question_id", sa.Integer(), nullable=True),
            sa.Column("question_text", sa.Text(), nullable=False),
            sa.Column("question_type", sa.String(length=32), nullable=False),
            sa.Column("options", sa.JSON(), nullable=True),
            sa.Column("correct_answer", sa.Text(), nullable=True),
            sa.Column("rubric", sa.JSON(), nullable=True),
            sa.Column("source_evidence_ids", sa.JSON(), nullable=True),
            sa.Column("points", sa.Float(), nullable=False),
            sa.Column("order_index", sa.Integer(), nullable=False),
            sa.Column("is_ai_generated", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.ForeignKeyConstraint(["assessment_question_id"], ["assessment_questions.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["session_id"], ["adaptive_sessions.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_comprehension_questions_id"), "comprehension_questions", ["id"], unique=False)
        op.create_index(op.f("ix_comprehension_questions_session_id"), "comprehension_questions", ["session_id"], unique=False)
        op.create_index(op.f("ix_comprehension_questions_assessment_question_id"), "comprehension_questions", ["assessment_question_id"], unique=False)

    if not _has_table(inspector, "diagnosis_results"):
        op.create_table(
            "diagnosis_results",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("session_id", sa.Integer(), nullable=False),
            sa.Column("question_id", sa.Integer(), nullable=True),
            sa.Column("answer_text", sa.Text(), nullable=True),
            sa.Column("is_correct", sa.Boolean(), nullable=True),
            sa.Column("is_partial", sa.Boolean(), nullable=False),
            sa.Column("issue_type", sa.String(length=32), nullable=True),
            sa.Column("explanation", sa.Text(), nullable=True),
            sa.Column("recommended_action", sa.Text(), nullable=True),
            sa.Column("source_grounded", sa.Boolean(), nullable=False),
            sa.Column("attempt_id", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.ForeignKeyConstraint(["attempt_id"], ["assessment_attempts.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["question_id"], ["comprehension_questions.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["session_id"], ["adaptive_sessions.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_diagnosis_results_id"), "diagnosis_results", ["id"], unique=False)
        op.create_index(op.f("ix_diagnosis_results_session_id"), "diagnosis_results", ["session_id"], unique=False)
        op.create_index(op.f("ix_diagnosis_results_question_id"), "diagnosis_results", ["question_id"], unique=False)
        op.create_index(op.f("ix_diagnosis_results_attempt_id"), "diagnosis_results", ["attempt_id"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if _has_table(inspector, "diagnosis_results"):
        op.drop_table("diagnosis_results")
    if _has_table(inspector, "comprehension_questions"):
        op.drop_table("comprehension_questions")
    if _has_table(inspector, "adaptive_sessions"):
        op.drop_table("adaptive_sessions")
