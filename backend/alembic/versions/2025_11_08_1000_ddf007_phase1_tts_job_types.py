"""DD-F007 Phase 1: TTS Job Types and Episode Concatenation

Revision ID: ddf007_phase1_job_types
Revises: add_dashboard_idx
Create Date: 2025-11-08 10:00:00.000000

Changes:
- Add job_type column to tts_jobs (segment_generation vs episode_concatenation)
- Add episode_id column to tts_jobs (for concatenation jobs)
- Make segment_id nullable (concatenation jobs don't have segment_id)
- Add check constraint for job_type values
- Add check constraint for job references (segment_id OR episode_id required)
- Add index for episode completion checks

This enables automatic episode concatenation when all segments complete.
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'ddf007_phase1_job_types'
down_revision = 'add_dashboard_idx'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Apply Phase 1 schema changes for job types"""

    # ===============================================
    # tts_jobs table modifications
    # ===============================================

    # Add job_type column
    op.add_column(
        'tts_jobs',
        sa.Column(
            'job_type',
            sa.String(50),
            nullable=False,
            server_default='segment_generation'
        )
    )

    # Add episode_id column (nullable for segment jobs)
    op.add_column(
        'tts_jobs',
        sa.Column('episode_id', sa.Integer(), nullable=True)
    )
    op.create_foreign_key(
        'fk_tts_jobs_episode',
        'tts_jobs',
        'episodes',
        ['episode_id'],
        ['episode_id'],
        ondelete='CASCADE'
    )

    # Make segment_id nullable (concatenation jobs don't have segment_id)
    op.alter_column(
        'tts_jobs',
        'segment_id',
        existing_type=sa.Integer(),
        nullable=True
    )

    # Add check constraint for job_type values
    op.create_check_constraint(
        'check_job_type',
        'tts_jobs',
        "job_type IN ('segment_generation', 'episode_concatenation')"
    )

    # Add check constraint: either segment_id OR episode_id required
    op.create_check_constraint(
        'check_job_references',
        'tts_jobs',
        """
        (job_type = 'segment_generation' AND segment_id IS NOT NULL) OR
        (job_type = 'episode_concatenation' AND episode_id IS NOT NULL AND segment_id IS NULL)
        """
    )

    # Add index for episode completion checks
    op.create_index(
        'idx_tts_jobs_episode_status',
        'tts_jobs',
        ['episode_id', 'status'],
        postgresql_where=sa.text("job_type = 'segment_generation'")
    )


def downgrade() -> None:
    """Rollback Phase 1 schema changes"""

    # Remove index
    op.drop_index('idx_tts_jobs_episode_status', 'tts_jobs')

    # Remove constraints
    op.drop_constraint('check_job_references', 'tts_jobs')
    op.drop_constraint('check_job_type', 'tts_jobs')

    # Make segment_id NOT NULL again
    op.alter_column(
        'tts_jobs',
        'segment_id',
        existing_type=sa.Integer(),
        nullable=False
    )

    # Remove foreign key and episode_id column
    op.drop_constraint('fk_tts_jobs_episode', 'tts_jobs')
    op.drop_column('tts_jobs', 'episode_id')

    # Remove job_type column
    op.drop_column('tts_jobs', 'job_type')
