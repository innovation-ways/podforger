"""DD-F007 Phase 2: Quality & Operations Features

Revision ID: ddf007_phase2_quality_ops
Revises: ddf007_phase1_voice_storage
Create Date: 2025-11-08 12:00:00.000000

Changes:
- Add progress_percent to tts_jobs (0-100 tracking)
- Add priority to tts_jobs (1-10, lower = higher priority)
- Add validation_attempts to tts_jobs (auto-retry tracking)
- Add worker_id to tts_jobs (track which worker processing)
- Create tts_workers table (worker registration and monitoring)
- Add indexes for priority queue and monitoring

This enables:
- Real-time progress tracking
- Priority-based job processing
- Worker health monitoring
- Automatic retry on validation failure
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'ddf007_phase2_quality_ops'
down_revision = 'ddf007_phase1_voice_storage'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add Phase 2 quality and operations features"""

    # ===============================================
    # tts_jobs enhancements
    # ===============================================

    # Add progress tracking
    op.add_column(
        'tts_jobs',
        sa.Column(
            'progress_percent',
            sa.Integer(),
            nullable=False,
            server_default='0'
        )
    )

    op.create_check_constraint(
        'check_progress_percent',
        'tts_jobs',
        'progress_percent >= 0 AND progress_percent <= 100'
    )

    # Add priority (1 = highest, 10 = lowest)
    op.add_column(
        'tts_jobs',
        sa.Column(
            'priority',
            sa.Integer(),
            nullable=False,
            server_default='5'
        )
    )

    op.create_check_constraint(
        'check_priority',
        'tts_jobs',
        'priority >= 1 AND priority <= 10'
    )

    # Add validation attempts (for auto-retry)
    op.add_column(
        'tts_jobs',
        sa.Column(
            'validation_attempts',
            sa.Integer(),
            nullable=False,
            server_default='0'
        )
    )

    # Add worker tracking
    op.add_column(
        'tts_jobs',
        sa.Column('worker_id', sa.String(100), nullable=True)
    )

    # Add index for priority queue
    op.create_index(
        'idx_tts_jobs_priority_queue',
        'tts_jobs',
        ['status', 'priority', 'submitted_at'],
        postgresql_where=sa.text("status = 'pending'")
    )

    # ===============================================
    # tts_workers table
    # ===============================================

    op.create_table(
        'tts_workers',
        sa.Column('worker_id', sa.String(100), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='idle'),
        sa.Column('current_job_id', sa.Integer(), nullable=True),
        sa.Column('last_heartbeat', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('gpu_memory_used_mb', sa.Integer(), nullable=True),
        sa.Column('gpu_memory_total_mb', sa.Integer(), nullable=True),
        sa.Column('jobs_completed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('jobs_failed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('registered_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('worker_id')
    )

    # Add check constraint for worker status
    op.create_check_constraint(
        'check_worker_status',
        'tts_workers',
        "status IN ('idle', 'processing', 'offline', 'error')"
    )

    # Add index for worker monitoring
    op.create_index(
        'idx_tts_workers_status_heartbeat',
        'tts_workers',
        ['status', 'last_heartbeat']
    )

    # Add foreign key from jobs to workers
    op.create_foreign_key(
        'fk_tts_jobs_worker',
        'tts_jobs',
        'tts_workers',
        ['worker_id'],
        ['worker_id'],
        ondelete='SET NULL'
    )


def downgrade() -> None:
    """Rollback Phase 2 features"""

    # Remove foreign key
    op.drop_constraint('fk_tts_jobs_worker', 'tts_jobs')

    # Drop tts_workers table
    op.drop_index('idx_tts_workers_status_heartbeat', 'tts_workers')
    op.drop_constraint('check_worker_status', 'tts_workers')
    op.drop_table('tts_workers')

    # Remove tts_jobs enhancements
    op.drop_index('idx_tts_jobs_priority_queue', 'tts_jobs')
    op.drop_column('tts_jobs', 'worker_id')
    op.drop_column('tts_jobs', 'validation_attempts')
    op.drop_constraint('check_priority', 'tts_jobs')
    op.drop_column('tts_jobs', 'priority')
    op.drop_constraint('check_progress_percent', 'tts_jobs')
    op.drop_column('tts_jobs', 'progress_percent')
