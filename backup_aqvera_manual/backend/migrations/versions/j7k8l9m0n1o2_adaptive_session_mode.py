"""Add mode column to adaptive_sessions

Revision ID: j7k8l9m0n1o2
Revises: i1j2k3l4m5n6
Create Date: 2026-12-10 03:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'j7k8l9m0n1o2'
down_revision: Union[str, Sequence[str], None] = 'i1j2k3l4m5n6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(inspector, table: str, column: str) -> bool:
    return column in {c["name"] for c in inspector.get_columns(table)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not _column_exists(inspector, "adaptive_sessions", "mode"):
        op.add_column(
            "adaptive_sessions",
            sa.Column("mode", sa.String(32), nullable=False, server_default="standard"),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if _column_exists(inspector, "adaptive_sessions", "mode"):
        op.drop_column("adaptive_sessions", "mode")
