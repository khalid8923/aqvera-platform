"""Add mastery_recorded flag to comprehension_questions

Revision ID: i1j2k3l4m5n6
Revises: h9i0j1k2l3m4
Create Date: 2026-12-10 02:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'i1j2k3l4m5n6'
down_revision: Union[str, Sequence[str], None] = 'h9i0j1k2l3m4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(inspector, table: str, column: str) -> bool:
    return column in {c["name"] for c in inspector.get_columns(table)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not _column_exists(inspector, "comprehension_questions", "mastery_recorded"):
        op.add_column(
            "comprehension_questions",
            sa.Column("mastery_recorded", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if _column_exists(inspector, "comprehension_questions", "mastery_recorded"):
        op.drop_column("comprehension_questions", "mastery_recorded")
