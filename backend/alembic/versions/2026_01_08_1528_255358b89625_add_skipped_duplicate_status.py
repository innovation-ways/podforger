"""add_skipped_duplicate_status

Revision ID: 255358b89625
Revises: f108_fish_speech_provider
Create Date: 2026-01-08 15:28:51.914237

Add 'skipped_duplicate' to schedule_run_history run_status allowed values.
This status is used when an episode is already being generated for a podcast.
"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '255358b89625'
down_revision = 'f108_fish_speech_provider'
branch_labels = None
depends_on = None

# Old constraint values
OLD_STATUSES = ['running', 'success', 'failed', 'skipped_quota', 'skipped_paused']
# New constraint values with skipped_duplicate added
NEW_STATUSES = ['running', 'success', 'failed', 'skipped_quota', 'skipped_paused', 'skipped_duplicate']

CONSTRAINT_NAME = 'ck_schedule_run_history_ck_schedule_run_history_run_status'


def upgrade() -> None:
    # Drop the old constraint using raw SQL (constraint name is exact from DB)
    op.execute(f'ALTER TABLE schedule_run_history DROP CONSTRAINT IF EXISTS "{CONSTRAINT_NAME}"')

    # Create new constraint with skipped_duplicate added
    statuses_sql = ", ".join(f"'{s}'" for s in NEW_STATUSES)
    op.execute(
        f'ALTER TABLE schedule_run_history ADD CONSTRAINT "{CONSTRAINT_NAME}" '
        f'CHECK (run_status IN ({statuses_sql}))'
    )


def downgrade() -> None:
    # Drop the new constraint
    op.execute(f'ALTER TABLE schedule_run_history DROP CONSTRAINT IF EXISTS "{CONSTRAINT_NAME}"')

    # Recreate old constraint (note: will fail if skipped_duplicate records exist)
    statuses_sql = ", ".join(f"'{s}'" for s in OLD_STATUSES)
    op.execute(
        f'ALTER TABLE schedule_run_history ADD CONSTRAINT "{CONSTRAINT_NAME}" '
        f'CHECK (run_status IN ({statuses_sql}))'
    )
