"""Add admin role and media job infrastructure.

Adds:
- users.role (student | instructor | editor | admin), default student.
- media_jobs table for asynchronous video/podcast generation job tracking
  (queued -> processing -> completed / failed / cancelled).

All changes are additive; no existing table or column is modified. Existing
student records and content are preserved.

Revision ID: a2b3c4d5e6f7
Revises: a1b2c3d4e5f6
Create Date: 2026-12-12
"""

from typing import Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a2b3c4d5e6f7'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, None] = None
depends_on: Union[str, None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'users',
        sa.Column(
            'role',
            sa.String(length=32),
            nullable=False,
            server_default='student',
            index=True,
        ),
    )

    op.create_table(
        'media_jobs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False, index=True),
        sa.Column('job_type', sa.String(length=32), nullable=False, index=True),
        sa.Column('domain_key', sa.String(length=64), nullable=True, index=True),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False,
                  server_default='queued', index=True),
        sa.Column('progress', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('result_payload', sa.JSON(), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('max_retries', sa.Integer(), nullable=False, server_default='3'),
        sa.Column('idempotency_key', sa.String(length=255), nullable=True, index=True),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_media_jobs_user_id'), 'media_jobs', ['user_id'], unique=False)
    op.create_index(op.f('ix_media_jobs_status'), 'media_jobs', ['status'], unique=False)
    op.create_index(op.f('ix_media_jobs_job_type'), 'media_jobs', ['job_type'], unique=False)
    op.create_index(op.f('ix_media_jobs_domain_key'), 'media_jobs', ['domain_key'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_media_jobs_domain_key'), table_name='media_jobs')
    op.drop_index(op.f('ix_media_jobs_job_type'), table_name='media_jobs')
    op.drop_index(op.f('ix_media_jobs_status'), table_name='media_jobs')
    op.drop_index(op.f('ix_media_jobs_user_id'), table_name='media_jobs')
    op.drop_table('media_jobs')
    op.drop_column('users', 'role')
