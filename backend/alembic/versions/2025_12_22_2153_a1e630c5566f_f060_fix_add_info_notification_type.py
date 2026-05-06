"""f060_fix_add_info_notification_type

Revision ID: a1e630c5566f
Revises: f095_description_llm
Create Date: 2025-12-22 21:53:52.831744

Fix user_notifications check constraint to include 'info' type.
The model defines TYPE_INFO but the original F060 migration didn't include it.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a1e630c5566f'
down_revision = 'f095_description_llm'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add 'info' to notification_type check constraint."""
    # Drop old constraint
    op.drop_constraint(
        'ck_user_notifications_notification_type',
        'user_notifications',
        type_='check'
    )

    # Create new constraint with 'info' added
    op.create_check_constraint(
        'ck_user_notifications_notification_type',
        'user_notifications',
        "notification_type IN ('schedule_paused', 'quota_insufficient', 'episode_failed', 'episode_completed', 'info')"
    )


def downgrade() -> None:
    """Remove 'info' from notification_type check constraint."""
    # Drop new constraint
    op.drop_constraint(
        'ck_user_notifications_notification_type',
        'user_notifications',
        type_='check'
    )

    # Restore original constraint (without 'info')
    op.create_check_constraint(
        'ck_user_notifications_notification_type',
        'user_notifications',
        "notification_type IN ('schedule_paused', 'quota_insufficient', 'episode_failed', 'episode_completed')"
    )
