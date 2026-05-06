"""add_episode_completed_email_sent_event_type

Revision ID: fb77ad8c9d4a
Revises: 3e8bbc09b6b6
Create Date: 2025-12-26 19:49:27.768754

Add episode_completed_email_sent event type to email_verification_events table
for tracking episode completion notification emails (F097).
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'fb77ad8c9d4a'
down_revision = '3e8bbc09b6b6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add episode_completed_email_sent event type to check constraint."""
    # Drop the existing check constraint
    op.drop_constraint(
        'ck_email_verification_events_event_type',
        'email_verification_events',
        type_='check'
    )

    # Create the new check constraint with episode_completed_email_sent
    op.create_check_constraint(
        'ck_email_verification_events_event_type',
        'email_verification_events',
        "event_type IN ('verification_email_sent', 'verification_email_resent', "
        "'verification_completed', 'verification_failed', 'email_change_verification_sent', "
        "'email_change_notification_sent', 'email_change_completed', 'email_change_cancelled', "
        "'password_reset_email_sent', 'quota_insufficient_email_sent', 'schedule_paused_email_sent', "
        "'episode_completed_email_sent')"
    )


def downgrade() -> None:
    """Remove episode_completed_email_sent event type from check constraint."""
    # Drop the updated check constraint
    op.drop_constraint(
        'ck_email_verification_events_event_type',
        'email_verification_events',
        type_='check'
    )

    # Restore the previous check constraint without episode_completed_email_sent
    op.create_check_constraint(
        'ck_email_verification_events_event_type',
        'email_verification_events',
        "event_type IN ('verification_email_sent', 'verification_email_resent', "
        "'verification_completed', 'verification_failed', 'email_change_verification_sent', "
        "'email_change_notification_sent', 'email_change_completed', 'email_change_cancelled', "
        "'password_reset_email_sent', 'quota_insufficient_email_sent', 'schedule_paused_email_sent')"
    )
