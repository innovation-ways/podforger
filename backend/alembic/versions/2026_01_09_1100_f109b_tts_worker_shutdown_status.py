"""F109b: Add shutdown status to tts_workers

Revision ID: f109b_shutdown_status
Revises: f109_dia_tts_provider
Create Date: 2026-01-09

Adds 'shutdown' to the allowed worker status values in tts_workers table.
This is required for graceful shutdown of TTS workers.

The tts_common library sets status to 'shutdown' during worker shutdown
to indicate the worker is gracefully shutting down and should not receive
new jobs.
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "f109b_shutdown_status"
down_revision = "f109_dia_tts_provider"
branch_labels = None
depends_on = None

# Old status values (without shutdown)
OLD_STATUSES = "('idle', 'processing', 'offline', 'error', 'starting')"

# New status values (with shutdown)
NEW_STATUSES = "('idle', 'processing', 'offline', 'error', 'starting', 'shutdown')"


def upgrade() -> None:
    """Add shutdown to worker status constraint."""

    # Drop all existing status constraints (handle both naming patterns)
    op.execute(
        "ALTER TABLE tts_workers DROP CONSTRAINT IF EXISTS ck_tts_workers_check_worker_status"
    )
    op.execute(
        "ALTER TABLE tts_workers DROP CONSTRAINT IF EXISTS ck_tts_workers_status"
    )
    op.execute(
        "ALTER TABLE tts_workers DROP CONSTRAINT IF EXISTS ck_tts_workers_ck_tts_workers_status"
    )
    op.execute(
        "ALTER TABLE tts_workers DROP CONSTRAINT IF EXISTS check_worker_status"
    )

    # Create new constraint with shutdown status
    op.create_check_constraint(
        "ck_tts_workers_status", "tts_workers", f"status IN {NEW_STATUSES}"
    )


def downgrade() -> None:
    """Remove shutdown from worker status constraint."""

    # First, update any 'shutdown' statuses to 'offline'
    op.execute(
        "UPDATE tts_workers SET status = 'offline' WHERE status = 'shutdown'"
    )

    # Drop new constraint
    op.execute(
        "ALTER TABLE tts_workers DROP CONSTRAINT IF EXISTS ck_tts_workers_status"
    )
    op.execute(
        "ALTER TABLE tts_workers DROP CONSTRAINT IF EXISTS ck_tts_workers_ck_tts_workers_status"
    )

    # Create old constraint without shutdown
    op.create_check_constraint(
        "ck_tts_workers_status", "tts_workers", f"status IN {OLD_STATUSES}"
    )
