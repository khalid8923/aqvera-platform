"""Extend student_profiles with full academic onboarding fields

Revision ID: g7h8i9j0k1l2
Revises: f6a7b8c9d0e1
Create Date: 2026-12-10 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'g7h8i9j0k1l2'
down_revision: Union[str, Sequence[str], None] = 'f6a7b8c9d0e1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(inspector, table: str, column: str) -> bool:
    return column in {c["name"] for c in inspector.get_columns(table)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not _column_exists(inspector, "student_profiles", "education_level"):
        op.add_column("student_profiles", sa.Column("education_level", sa.String(length=32), nullable=True))
    if not _column_exists(inspector, "student_profiles", "country"):
        op.add_column("student_profiles", sa.Column("country", sa.String(length=64), nullable=True))
    if not _column_exists(inspector, "student_profiles", "institution_type"):
        op.add_column("student_profiles", sa.Column("institution_type", sa.String(length=32), nullable=True))
    if not _column_exists(inspector, "student_profiles", "institution_name"):
        op.add_column("student_profiles", sa.Column("institution_name", sa.String(length=255), nullable=True))
    if not _column_exists(inspector, "student_profiles", "faculty"):
        op.add_column("student_profiles", sa.Column("faculty", sa.String(length=255), nullable=True))
    if not _column_exists(inspector, "student_profiles", "department"):
        op.add_column("student_profiles", sa.Column("department", sa.String(length=255), nullable=True))
    if not _column_exists(inspector, "student_profiles", "academic_year"):
        op.add_column("student_profiles", sa.Column("academic_year", sa.String(length=32), nullable=True))
    if not _column_exists(inspector, "student_profiles", "subjects"):
        op.add_column("student_profiles", sa.Column("subjects", sa.JSON(), nullable=True))
    if not _column_exists(inspector, "student_profiles", "learning_goals_list"):
        op.add_column("student_profiles", sa.Column("learning_goals_list", sa.JSON(), nullable=True))
    if not _column_exists(inspector, "student_profiles", "learning_difficulties"):
        op.add_column("student_profiles", sa.Column("learning_difficulties", sa.JSON(), nullable=True))
    if not _column_exists(inspector, "student_profiles", "explanation_preferences"):
        op.add_column("student_profiles", sa.Column("explanation_preferences", sa.JSON(), nullable=True))
    if not _column_exists(inspector, "student_profiles", "teaching_interaction_pref"):
        op.add_column("student_profiles", sa.Column("teaching_interaction_pref", sa.String(length=32), nullable=True))
    if not _column_exists(inspector, "student_profiles", "daily_study_time"):
        op.add_column("student_profiles", sa.Column("daily_study_time", sa.String(length=32), nullable=True))
    if not _column_exists(inspector, "student_profiles", "study_plan_preference"):
        op.add_column("student_profiles", sa.Column("study_plan_preference", sa.String(length=32), nullable=True))
    if not _column_exists(inspector, "student_profiles", "onboarding_completed"):
        op.add_column("student_profiles", sa.Column("onboarding_completed", sa.Boolean(), nullable=False, server_default=sa.text("0")))
    if not _column_exists(inspector, "student_profiles", "onboarding_step"):
        op.add_column("student_profiles", sa.Column("onboarding_step", sa.String(length=32), nullable=True))
    if not _column_exists(inspector, "student_profiles", "profile_updated_at"):
        op.add_column("student_profiles", sa.Column("profile_updated_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    for column in (
        "profile_updated_at",
        "onboarding_step",
        "onboarding_completed",
        "study_plan_preference",
        "daily_study_time",
        "teaching_interaction_pref",
        "explanation_preferences",
        "learning_difficulties",
        "learning_goals_list",
        "subjects",
        "academic_year",
        "department",
        "faculty",
        "institution_name",
        "institution_type",
        "country",
        "education_level",
    ):
        if _column_exists(inspector, "student_profiles", column):
            op.drop_column("student_profiles", column)
