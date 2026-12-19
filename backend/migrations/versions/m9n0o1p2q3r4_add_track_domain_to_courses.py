"""Add track_id and domain_key to courses table.

Adds a nullable foreign key from courses to tracks (ADR-06), plus a
denormalized domain_key for discovery queries. Both columns are additive
and nullable; no existing data is modified or dropped.

Revision ID: m9n0o1p2q3r4
Revises: k3l4m5n6o7p8
Create Date: 2026-12-17
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'm9n0o1p2q3r4'
down_revision: Union[str, Sequence[str], None] = 'k3l4m5n6o7p8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'courses',
        sa.Column('track_id', sa.Integer(), nullable=True),
    )
    op.add_column(
        'courses',
        sa.Column('domain_key', sa.String(length=64), nullable=True),
    )
    op.create_index(op.f('ix_courses_track_id'), 'courses', ['track_id'], unique=False)
    op.create_index(op.f('ix_courses_domain_key'), 'courses', ['domain_key'], unique=False)
    op.create_foreign_key(
        'fk_courses_track_id_tracks',
        'courses',
        'tracks',
        ['track_id'],
        ['id'],
        ondelete='SET NULL',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('fk_courses_track_id_tracks', 'courses', type_='foreignkey')
    op.drop_index(op.f('ix_courses_domain_key'), table_name='courses')
    op.drop_index(op.f('ix_courses_track_id'), table_name='courses')
    op.drop_column('courses', 'domain_key')
    op.drop_column('courses', 'track_id')
