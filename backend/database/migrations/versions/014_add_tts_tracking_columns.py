"""Add TTS progress tracking columns to episode_segments

Revision ID: 014
Revises: 013
Create Date: 2025-10-29
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic
revision = '014'
down_revision = '013'
branch_labels = None
depends_on = None


def upgrade():
    """Add progress tracking columns for TTS service."""

    # Add new columns for progress tracking
    op.add_column('episode_segments',
        sa.Column('processing_stage', sa.String(50), server_default='queued', nullable=False)
    )
    op.add_column('episode_segments',
        sa.Column('progress_percent', sa.Integer, server_default='0', nullable=False)
    )
    op.add_column('episode_segments',
        sa.Column('retry_count', sa.Integer, server_default='0', nullable=False)
    )
    op.add_column('episode_segments',
        sa.Column('last_updated', sa.TIMESTAMP, server_default=sa.func.now(), nullable=False)
    )
    op.add_column('episode_segments',
        sa.Column('error_message', sa.Text, nullable=True)
    )

    # Add check constraint for progress_percent
    op.create_check_constraint(
        'ck_episode_segments_progress_percent_range',
        'episode_segments',
        'progress_percent >= 0 AND progress_percent <= 100'
    )

    # Add indexes for efficient querying
    op.create_index(
        'idx_episode_segments_pending',
        'episode_segments',
        ['status', 'created_at'],
        postgresql_where=sa.text("status = 'pending'")
    )

    op.create_index(
        'idx_episode_segments_episode_status',
        'episode_segments',
        ['episode_id', 'status']
    )

    # Add index for last_updated (for monitoring stuck segments)
    op.create_index(
        'idx_episode_segments_last_updated',
        'episode_segments',
        ['last_updated'],
        postgresql_where=sa.text("status = 'generating'")
    )


def downgrade():
    """Remove TTS progress tracking columns."""

    # Drop indexes
    op.drop_index('idx_episode_segments_last_updated', table_name='episode_segments')
    op.drop_index('idx_episode_segments_episode_status', table_name='episode_segments')
    op.drop_index('idx_episode_segments_pending', table_name='episode_segments')

    # Drop check constraint
    op.drop_constraint('ck_episode_segments_progress_percent_range', 'episode_segments')

    # Drop columns
    op.drop_column('episode_segments', 'error_message')
    op.drop_column('episode_segments', 'last_updated')
    op.drop_column('episode_segments', 'retry_count')
    op.drop_column('episode_segments', 'progress_percent')
    op.drop_column('episode_segments', 'processing_stage')
