"""add_email_event_types_for_password_reset_and_notifications

Revision ID: 3e8bbc09b6b6
Revises: a1e630c5566f
Create Date: 2025-12-23 09:18:03.008046

Add password_reset_email_sent, quota_insufficient_email_sent, and
schedule_paused_email_sent event types to email_verification_events table.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '3e8bbc09b6b6'
down_revision = 'a1e630c5566f'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add password reset and notification event types to check constraint."""
    # Drop the existing check constraint
    op.drop_constraint(
        'ck_email_verification_events_event_type',
        'email_verification_events',
        type_='check'
    )

    # Create the new check constraint with additional event types
    op.create_check_constraint(
        'ck_email_verification_events_event_type',
        'email_verification_events',
        "event_type IN ('verification_email_sent', 'verification_email_resent', "
        "'verification_completed', 'verification_failed', 'email_change_verification_sent', "
        "'email_change_notification_sent', 'email_change_completed', 'email_change_cancelled', "
        "'password_reset_email_sent', 'quota_insufficient_email_sent', 'schedule_paused_email_sent')"
    )


def downgrade() -> None:
    """Remove password reset and notification event types from check constraint."""
    # Drop the updated check constraint
    op.drop_constraint(
        'ck_email_verification_events_event_type',
        'email_verification_events',
        type_='check'
    )

    # Restore the original check constraint
    op.create_check_constraint(
        'ck_email_verification_events_event_type',
        'email_verification_events',
        "event_type IN ('verification_email_sent', 'verification_email_resent', "
        "'verification_completed', 'verification_failed', 'email_change_verification_sent', "
        "'email_change_notification_sent', 'email_change_completed', 'email_change_cancelled')"
    )
