"""Add dashboard performance indexes

Revision ID: add_dashboard_idx
Revises: add_idx_user_id
Create Date: 2025-11-07

Changes:
- Add index idx_audit_logs_created_at_desc on audit_logs(created_at DESC)
- Add index idx_task_queue_status_created_at on task_queue(status, created_at DESC)
- Add index idx_episodes_status_created_at on episodes(status, created_at DESC)
- Add partial index idx_podcasts_status_archived on podcasts(status, archived_at) WHERE archived_at IS NULL
"""
from alembic import op

# revision identifiers, used by Alembic.
revision = 'add_dashboard_idx'
down_revision = 'add_idx_user_id'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add dashboard performance indexes"""
    # Index for recent activity feed (audit logs ordered by created_at DESC)
    op.create_index(
        'idx_audit_logs_created_at_desc',
        'audit_logs',
        ['created_at'],
        postgresql_ops={'created_at': 'DESC'}
    )

    # Index for task queue status filtering
    op.create_index(
        'idx_task_queue_status_created_at',
        'task_queue',
        ['status', 'created_at'],
        postgresql_ops={'created_at': 'DESC'}
    )

    # Index for episode status filtering
    op.create_index(
        'idx_episodes_status_created_at',
        'episodes',
        ['status', 'created_at'],
        postgresql_ops={'created_at': 'DESC'}
    )

    # Partial index for active podcasts (where archived_at IS NULL)
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_podcasts_status_archived
        ON podcasts(status, archived_at)
        WHERE archived_at IS NULL
    """)


def downgrade() -> None:
    """Remove dashboard performance indexes"""
    op.drop_index('idx_audit_logs_created_at_desc', table_name='audit_logs')
    op.drop_index('idx_task_queue_status_created_at', table_name='task_queue')
    op.drop_index('idx_episodes_status_created_at', table_name='episodes')
    op.execute("DROP INDEX IF EXISTS idx_podcasts_status_archived")
