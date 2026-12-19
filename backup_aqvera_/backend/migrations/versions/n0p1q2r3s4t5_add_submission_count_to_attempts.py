"""Add submission_count and last_submitted_at to assessment_attempts.

Adds columns needed for practice attempt tracking:
- submission_count: number of code submissions in an attempt
- last_submitted_at: timestamp of the most recent submission

Both columns are additive and nullable; existing data is preserved.

Revision ID: n0p1q2r3s4t5
Revises: m9n0o1p2q3r4
Create Date: 2026-12-17
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'n0p1q2r3s4t5'
down_revision: Union[str, Sequence[str], None] = 'm9n0o1p2q3r4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'assessment_attempts',
        sa.Column('submission_count', sa.Integer(), nullable=False, server_default='0'),
    )
    op.add_column(
        'assessment_attempts',
        sa.Column('last_submitted_at', sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('assessment_attempts', 'last_submitted_at')
    op.drop_column('assessment_attempts', 'submission_count')
