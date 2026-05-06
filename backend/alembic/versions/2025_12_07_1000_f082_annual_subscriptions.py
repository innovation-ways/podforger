"""F082: Add annual subscription support

Adds plan_group_id column to subscription_plans for linking monthly/annual variants.
Creates pro_annual plan with 17% discount ($100/year vs $120/year).

Revision ID: f082_annual_subscriptions
Revises: f081_consumption_records
Create Date: 2025-12-07

See: docs/design/DD-F082-Annual-Subscriptions.md
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f082_annual_subscriptions'
down_revision = 'f081_consumption_records'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add plan_group_id column to subscription_plans
    op.add_column(
        "subscription_plans",
        sa.Column("plan_group_id", sa.Integer(), nullable=True)
    )

    # Add partial index for efficient grouping queries
    op.create_index(
        "idx_subscription_plans_group",
        "subscription_plans",
        ["plan_group_id"],
        postgresql_where=sa.text("plan_group_id IS NOT NULL")
    )

    # Update existing pro plan to be pro_monthly and set plan_group_id = 1
    op.execute("""
        UPDATE subscription_plans
        SET name = 'pro_monthly',
            plan_group_id = 1
        WHERE name = 'pro'
    """)

    # Insert annual pro plan (same group as pro_monthly)
    op.execute("""
        INSERT INTO subscription_plans (
            name, display_name, description, price_cents, currency,
            billing_interval, monthly_minutes, plan_group_id, is_active
        ) VALUES (
            'pro_annual',
            'Pro (Annual)',
            'Pro tier with annual billing - save 17%!',
            10000,
            'USD',
            'year',
            240,
            1,
            true
        )
        ON CONFLICT (name) DO NOTHING
    """)

    # Add table comment
    op.execute("""
        COMMENT ON COLUMN subscription_plans.plan_group_id IS
        'Groups monthly and annual variants of the same tier (F082)'
    """)


def downgrade() -> None:
    # Remove annual plan
    op.execute("DELETE FROM subscription_plans WHERE name = 'pro_annual'")

    # Revert pro_monthly back to pro
    op.execute("""
        UPDATE subscription_plans
        SET name = 'pro',
            plan_group_id = NULL
        WHERE name = 'pro_monthly'
    """)

    # Drop index and column
    op.drop_index("idx_subscription_plans_group", table_name="subscription_plans")
    op.drop_column("subscription_plans", "plan_group_id")
