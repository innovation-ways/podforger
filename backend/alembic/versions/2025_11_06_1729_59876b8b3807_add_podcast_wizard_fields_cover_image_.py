"""Add podcast wizard fields: cover image, status, segment mix, scheduling

Revision ID: 59876b8b3807
Revises: 0208a9ac0c9a
Create Date: 2025-11-06 17:29:29.568149

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '59876b8b3807'
down_revision = '0208a9ac0c9a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Helper function to check if column exists
    from sqlalchemy import inspect
    bind = op.get_bind()
    inspector = inspect(bind)
    columns = {col['name'] for col in inspector.get_columns('podcasts')}

    # Add cover image storage columns (if not exists)
    if 'cover_image' not in columns:
        op.add_column('podcasts', sa.Column('cover_image', sa.LargeBinary(), nullable=True))
    if 'cover_image_content_type' not in columns:
        op.add_column('podcasts', sa.Column('cover_image_content_type', sa.String(50), nullable=True))

    # Add status column (active/archived) - if not exists
    if 'status' not in columns:
        op.add_column('podcasts', sa.Column('status', sa.String(20), server_default='active', nullable=False))
    else:
        # Update existing status column to ensure it's NOT NULL with default
        op.execute("UPDATE podcasts SET status = 'active' WHERE status IS NULL")
        op.alter_column('podcasts', 'status', nullable=False, server_default='active')

    # Add segment configuration (JSON) - if not exists
    if 'segment_mix' not in columns:
        op.add_column('podcasts', sa.Column('segment_mix', postgresql.JSONB(astext_type=sa.Text()), nullable=True))

    # Add episode scheduling columns - if not exists
    if 'episode_frequency' not in columns:
        op.add_column('podcasts', sa.Column('episode_frequency', sa.String(20), server_default='manual', nullable=False))
    if 'publication_schedule' not in columns:
        op.add_column('podcasts', sa.Column('publication_schedule', postgresql.JSONB(astext_type=sa.Text()), nullable=True))

    # Add archival timestamp - if not exists
    if 'archived_at' not in columns:
        op.add_column('podcasts', sa.Column('archived_at', sa.TIMESTAMP(timezone=True), nullable=True))

    # Add check constraints (use try/except to handle existing constraints)
    try:
        op.create_check_constraint(
            'ck_podcasts_status',
            'podcasts',
            "status IN ('active', 'archived')"
        )
    except Exception:
        pass  # Constraint already exists

    try:
        op.create_check_constraint(
            'ck_podcasts_episode_frequency',
            'podcasts',
            "episode_frequency IN ('daily', 'weekly', 'manual')"
        )
    except Exception:
        pass  # Constraint already exists

    try:
        op.create_check_constraint(
            'ck_podcasts_cover_image_content_type',
            'podcasts',
            "cover_image_content_type IN ('image/jpeg', 'image/png', 'image/webp') OR cover_image_content_type IS NULL"
        )
    except Exception:
        pass  # Constraint already exists


def downgrade() -> None:
    # Drop check constraints first
    op.drop_constraint('ck_podcasts_cover_image_content_type', 'podcasts', type_='check')
    op.drop_constraint('ck_podcasts_episode_frequency', 'podcasts', type_='check')
    op.drop_constraint('ck_podcasts_status', 'podcasts', type_='check')

    # Drop columns in reverse order
    op.drop_column('podcasts', 'archived_at')
    op.drop_column('podcasts', 'publication_schedule')
    op.drop_column('podcasts', 'episode_frequency')
    op.drop_column('podcasts', 'segment_mix')
    op.drop_column('podcasts', 'status')
    op.drop_column('podcasts', 'cover_image_content_type')
    op.drop_column('podcasts', 'cover_image')
