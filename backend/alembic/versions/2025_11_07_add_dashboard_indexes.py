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
    # Index for recent activity feed (audit logs ordered by created_date DESC)
    # Note: Column is 'created_date' not 'created_at'
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_audit_logs_created_date_desc
        ON audit_logs (created_date DESC)
    """)

    # Index for task queue status filtering
    # Note: Column is 'created_date' not 'created_at'
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_task_queue_status_created_date
        ON task_queue (status, created_date DESC)
    """)

    # Index for episode status filtering
    # Note: Column is 'created_date' not 'created_at' (but check episodes table schema)
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_episodes_status_created_date
        ON episodes (status, created_date DESC)
    """)

    # Partial index for active podcasts (where archived_at IS NULL)
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_podcasts_status_archived
        ON podcasts(status, archived_at)
        WHERE archived_at IS NULL
    """)


def downgrade() -> None:
    """Remove dashboard performance indexes"""
    op.execute("DROP INDEX IF EXISTS idx_audit_logs_created_date_desc")
    op.execute("DROP INDEX IF EXISTS idx_task_queue_status_created_date")
    op.execute("DROP INDEX IF EXISTS idx_episodes_status_created_date")
    op.execute("DROP INDEX IF EXISTS idx_podcasts_status_archived")
