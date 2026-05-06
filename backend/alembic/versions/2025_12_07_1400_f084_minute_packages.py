"""F084: Add minute_packages table and deprecate payment_methods

Revision ID: f084_minute_packages
Revises: f082_annual_subscriptions, f083_subscriptions
Create Date: 2025-12-07

This migration merges the f082 and f083 branches and adds support for
F084: A La Carte Minute Packages feature.

Tables Created:
- minute_packages: Configurable minute bundles for a la carte purchases

Changes:
- Adds deprecation comment to payment_methods table (use Stripe Portal instead)

See: docs/design/DD-F084-Minute-Packages.md
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "f084_minute_packages"
down_revision = ("f082_annual_subscriptions", "f083_subscriptions")  # Merge heads
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create minute_packages table and add deprecation comment to payment_methods."""

    # 1. Create minute_packages table
    op.create_table(
        "minute_packages",
        sa.Column("package_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("display_name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("minutes", sa.Integer(), nullable=False),
        sa.Column("price_cents", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="usd"),
        sa.Column("savings_percent", sa.Integer(), nullable=True),
        sa.Column("is_popular", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("expires_months", sa.Integer(), nullable=False, server_default="12"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("stripe_price_id", sa.String(100), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("package_id"),
        sa.UniqueConstraint("name"),
        sa.CheckConstraint("minutes > 0", name="ck_minute_packages_minutes_positive"),
        sa.CheckConstraint("price_cents > 0", name="ck_minute_packages_price_positive"),
        sa.CheckConstraint(
            "expires_months > 0", name="ck_minute_packages_expires_positive"
        ),
        sa.CheckConstraint(
            "savings_percent IS NULL OR (savings_percent >= 0 AND savings_percent <= 100)",
            name="ck_minute_packages_savings_range",
        ),
    )

    # 2. Create partial index for active packages
    op.create_index(
        "idx_minute_packages_active",
        "minute_packages",
        ["is_active", "sort_order"],
        postgresql_where=sa.text("is_active = true"),
    )

    # 3. Insert default packages
    op.execute("""
        INSERT INTO minute_packages (name, display_name, description, minutes, price_cents, savings_percent, is_popular, sort_order)
        VALUES
            ('starter', '30 Minutes', 'Try it out', 30, 1500, NULL, false, 1),
            ('standard', '100 Minutes', 'Most popular choice', 100, 4000, 20, true, 2),
            ('bulk', '250 Minutes', 'Best value for power users', 250, 8750, 30, false, 3)
    """)

    # 4. Add table comment
    op.execute(
        "COMMENT ON TABLE minute_packages IS 'F084: Configurable minute bundles for a la carte purchases'"
    )

    # 5. Add deprecation comment to payment_methods table
    op.execute("""
        COMMENT ON TABLE payment_methods IS
        'DEPRECATED (F084): Use Stripe Customer Portal for payment methods. Table retained for historical data.';
    """)


def downgrade() -> None:
    """Remove minute_packages table and deprecation comment."""

    # Remove deprecation comment
    op.execute("COMMENT ON TABLE payment_methods IS NULL;")

    # Drop minute_packages table
    op.drop_index("idx_minute_packages_active", table_name="minute_packages")
    op.drop_table("minute_packages")
