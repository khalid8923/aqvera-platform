"""Add execution_jobs table for Rust sandbox orchestration.

Revision ID: a7b8c9d0e1f2
Revises: 50265a751c02
Create Date: 2026-12-19 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a7b8c9d0e1f2'
down_revision: Union[str, Sequence[str], None] = '50265a751c02'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "execution_jobs" not in inspector.get_table_names():
        op.create_table(
            "execution_jobs",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("owner_id", sa.Integer(), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(length=128), nullable=True, index=True),
            sa.Column("language", sa.String(length=32), nullable=False),
            sa.Column("entry_file", sa.String(length=255), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, index=True),
            sa.Column("execution_service_id", sa.String(length=128), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("exit_code", sa.Integer(), nullable=True),
            sa.Column("stdout", sa.Text(), nullable=True),
            sa.Column("stderr", sa.Text(), nullable=True),
            sa.Column("diagnostics", sa.JSON(), nullable=True),
            sa.Column("resource_usage", sa.JSON(), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("retention_expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_execution_jobs_owner_id"), "execution_jobs", ["owner_id"], unique=False)
        op.create_index(op.f("ix_execution_jobs_status"), "execution_jobs", ["status"], unique=False)
        op.create_index(op.f("ix_execution_jobs_execution_service_id"), "execution_jobs", ["execution_service_id"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_execution_jobs_execution_service_id"), table_name="execution_jobs")
    op.drop_index(op.f("ix_execution_jobs_status"), table_name="execution_jobs")
    op.drop_index(op.f("ix_execution_jobs_owner_id"), table_name="execution_jobs")
    op.drop_table("execution_jobs")
