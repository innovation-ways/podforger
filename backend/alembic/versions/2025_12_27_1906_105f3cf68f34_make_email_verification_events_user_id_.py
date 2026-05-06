"""make email_verification_events user_id nullable for failed attempts

Revision ID: 105f3cf68f34
Revises: fb77ad8c9d4a
Create Date: 2025-12-27 19:06:30.819223

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '105f3cf68f34'
down_revision = 'fb77ad8c9d4a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Make user_id nullable to allow logging failed verification attempts
    # when user is unknown (security auditing)
    op.alter_column(
        'email_verification_events',
        'user_id',
        existing_type=sa.Integer(),
        nullable=True
    )


def downgrade() -> None:
    # Revert user_id to NOT NULL
    # Note: This will fail if there are NULL values in user_id
    op.alter_column(
        'email_verification_events',
        'user_id',
        existing_type=sa.Integer(),
        nullable=False
    )
