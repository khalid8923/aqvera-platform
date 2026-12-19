"""Add tracks table for academic specializations.

Creates the tracks table (Domain -> Track relationship). All tables are
additive; no existing table or column is modified.

Revision ID: k3l4m5n6o7p8
Revises: a1b2c3d4e5f6
Create Date: 2026-12-17
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'k3l4m5n6o7p8'
down_revision: Union[str, Sequence[str], None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'tracks',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('domain_id', sa.Integer(), nullable=False),
        sa.Column('key', sa.String(length=64), nullable=False),
        sa.Column('label', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('difficulty_level', sa.String(length=32), nullable=True),
        sa.Column('estimated_hours', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['domain_id'], ['academic_domains.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('domain_id', 'key', name='uq_tracks_domain_key'),
    )
    op.create_index(op.f('ix_tracks_domain_id'), 'tracks', ['domain_id'], unique=False)
    op.create_index(op.f('ix_tracks_is_active'), 'tracks', ['is_active'], unique=False)
    op.create_index(op.f('ix_tracks_key'), 'tracks', ['key'], unique=False)
    op.create_index(op.f('ix_tracks_status'), 'tracks', ['status'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_tracks_status'), table_name='tracks')
    op.drop_index(op.f('ix_tracks_key'), table_name='tracks')
    op.drop_index(op.f('ix_tracks_is_active'), table_name='tracks')
    op.drop_index(op.f('ix_tracks_domain_id'), table_name='tracks')
    op.drop_table('tracks')
