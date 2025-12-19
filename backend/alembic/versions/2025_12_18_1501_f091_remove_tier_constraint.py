"""F091: Remove tier constraint from subscriptions

Revision ID: f091e5f6g7h8
Revises: f091a1b2c3d4
Create Date: 2025-12-18 15:01:00.000000

Removes the restrictive 'valid_tier' CHECK constraint from subscriptions table
to allow flexible tier management via database only. This enables adding new
tiers (e.g., "pro_plus", "enterprise") without code changes.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f091e5f6g7h8'
down_revision = 'f091a1b2c3d4'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Remove the restrictive tier constraint to allow any tier value
    # Using raw SQL with IF EXISTS to handle cases where constraint may not exist
    conn = op.get_bind()

    # Known possible constraint names from different naming conventions
    constraint_names = [
        'valid_tier',  # Explicit name in model
        'ck_subscriptions_valid_tier',  # With naming convention prefix
        'subscriptions_tier_check',  # Alternative naming
    ]

    for name in constraint_names:
        conn.execute(sa.text(f'ALTER TABLE subscriptions DROP CONSTRAINT IF EXISTS "{name}"'))


def downgrade() -> None:
    # Restore constraint (NOTE: may fail if non-conforming data exists)
    # First check if any non-conforming data exists
    conn = op.get_bind()
    result = conn.execute(
        sa.text("SELECT COUNT(*) FROM subscriptions WHERE tier NOT IN ('free', 'pro')")
    )
    count = result.scalar()

    if count > 0:
        # Update non-conforming tiers to 'pro' before restoring constraint
        conn.execute(
            sa.text("UPDATE subscriptions SET tier = 'pro' WHERE tier NOT IN ('free', 'pro')")
        )

    # Restore the original constraint
    op.create_check_constraint(
        'valid_tier',
        'subscriptions',
        "tier IN ('free', 'pro')"
    )
