"""Fix schedule_run_history run_status check constraint

Revision ID: fix_run_status_constraint
Revises: f060_schedule_enhancement
Create Date: 2025-11-28

The original constraint was missing 'running' status which is needed
when starting a scheduled task execution before completion.
"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'fix_run_status_constraint'
down_revision: Union[str, None] = 'f060_schedule_enhancement'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add 'running' to the run_status check constraint."""
    # Drop the old constraint
    op.drop_constraint(
        'ck_schedule_run_history_run_status',
        'schedule_run_history',
        type_='check'
    )

    # Create new constraint with 'running' included
    op.create_check_constraint(
        'ck_schedule_run_history_run_status',
        'schedule_run_history',
        "run_status IN ('running', 'success', 'failed', 'skipped_quota', 'skipped_paused')"
    )


def downgrade() -> None:
    """Revert to original constraint without 'running'."""
    # Drop the new constraint
    op.drop_constraint(
        'ck_schedule_run_history_run_status',
        'schedule_run_history',
        type_='check'
    )

    # Recreate original constraint
    op.create_check_constraint(
        'ck_schedule_run_history_run_status',
        'schedule_run_history',
        "run_status IN ('success', 'failed', 'skipped_quota', 'skipped_paused')"
    )
