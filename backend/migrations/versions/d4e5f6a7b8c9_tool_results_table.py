"""tool results table

Revision ID: d4e5f6a7b8c9
Revises: c3a7f9e2b1d4
Create Date: 2026-12-07 09:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'd4e5f6a7b8c9'
down_revision: Union[str, Sequence[str], None] = 'c3a7f9e2b1d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "tool_results" not in inspector.get_table_names():
        op.create_table(
            "tool_results",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("tool_id", sa.String(length=128), nullable=False),
            sa.Column("conversation_id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("input", sa.JSON(), nullable=True),
            sa.Column("output", sa.JSON(), nullable=True),
            sa.Column("status", sa.String(length=16), nullable=False),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("visualization_data", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
            sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_tool_results_id"), "tool_results", ["id"], unique=False)
        op.create_index(op.f("ix_tool_results_tool_id"), "tool_results", ["tool_id"], unique=False)
        op.create_index(op.f("ix_tool_results_conversation_id"), "tool_results", ["conversation_id"], unique=False)
        op.create_index(op.f("ix_tool_results_user_id"), "tool_results", ["user_id"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_tool_results_user_id"), table_name="tool_results")
    op.drop_index(op.f("ix_tool_results_conversation_id"), table_name="tool_results")
    op.drop_index(op.f("ix_tool_results_tool_id"), table_name="tool_results")
    op.drop_index(op.f("ix_tool_results_id"), table_name="tool_results")
    op.drop_table("tool_results")
