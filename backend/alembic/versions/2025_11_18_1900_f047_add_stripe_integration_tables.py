"""Add Stripe integration tables

Revision ID: f047_stripe
Revises: 021emailverif
Create Date: 2025-11-18 19:00:00.000000

F047: Stripe Integration (Part 1 - Database Schema)
Creates 6 new tables for subscription management, payment processing,
and a la carte minute purchases with Stripe integration.
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

# revision identifiers, used by Alembic.
revision = "f047_stripe"
down_revision = "021emailverif"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Add tables for Stripe payment integration.

    This migration creates:
    1. subscription_plans - Pricing configuration (Free, Pro tiers)
    2. subscriptions - User subscription records
    3. payment_methods - Payment method metadata
    4. invoices - Invoice metadata
    5. usage_records - A la carte purchases and consumption
    6. stripe_webhook_events - Webhook event audit log

    Performance: Estimated <10 seconds (no data migration, only DDL)
    Downtime: Zero (new tables not yet used by application)
    """

    # ===================================================================
    # 1. Create subscription_plans table
    # ===================================================================
    # Purpose: Define available subscription tiers with pricing configuration
    # Expected volume: 2-10 rows (Free, Pro, future tiers)
    op.create_table(
        "subscription_plans",
        sa.Column("plan_id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column("name", sa.String(50), nullable=False, unique=True),
        sa.Column("display_name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("price_cents", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("currency", sa.String(3), nullable=False, server_default=sa.text("'USD'")),
        sa.Column(
            "billing_interval", sa.String(20), nullable=False, server_default=sa.text("'month'")
        ),
        sa.Column("monthly_minutes", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("stripe_price_id", sa.String(255)),
        sa.Column("stripe_product_id", sa.String(255)),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint("price_cents >= 0", name="price_non_negative"),
        sa.CheckConstraint("monthly_minutes >= 0", name="minutes_non_negative"),
        sa.CheckConstraint("currency ~ '^[A-Z]{3}$'", name="valid_currency"),
        sa.CheckConstraint("billing_interval IN ('month', 'year')", name="valid_interval"),
    )
    op.create_index("idx_subscription_plans_name", "subscription_plans", ["name"])
    op.create_index("idx_subscription_plans_active", "subscription_plans", ["is_active"])

    # Seed data: Free and Pro tiers
    op.execute("""
        INSERT INTO subscription_plans (name, display_name, description, price_cents, monthly_minutes)
        VALUES
            ('free', 'Free Tier', 'Get started with 10 minutes per month', 0, 10),
            ('pro', 'Pro Tier', 'Power users with 60 minutes per month', 2000, 60);
    """)

    # ===================================================================
    # 2. Create subscriptions table
    # ===================================================================
    # Purpose: Track user subscription state and Stripe references
    # Expected volume: ~10K rows (1 per user)
    # Unique constraint: One subscription per user
    op.create_table(
        "subscriptions",
        sa.Column(
            "subscription_id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.user_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "plan_id",
            sa.Integer(),
            sa.ForeignKey("subscription_plans.plan_id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("stripe_subscription_id", sa.String(255), unique=True),
        sa.Column("stripe_customer_id", sa.String(255), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, server_default=sa.text("'active'")),
        sa.Column("tier", sa.String(20), nullable=False, server_default=sa.text("'free'")),
        sa.Column("current_period_start", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("current_period_end", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column(
            "cancel_at_period_end", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column("canceled_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("locked_price_cents", sa.Integer()),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint(
            "status IN ('active', 'past_due', 'canceled', 'incomplete', 'trialing', 'unpaid')",
            name="valid_status",
        ),
        sa.CheckConstraint("tier IN ('free', 'pro')", name="valid_tier"),
        sa.CheckConstraint("current_period_end > current_period_start", name="period_dates_valid"),
    )
    op.create_index("idx_subscriptions_user", "subscriptions", ["user_id"], unique=True)
    op.create_index("idx_subscriptions_stripe_customer", "subscriptions", ["stripe_customer_id"])
    op.create_index("idx_subscriptions_status", "subscriptions", ["status"])
    op.create_index("idx_subscriptions_period_end", "subscriptions", ["current_period_end"])

    # ===================================================================
    # 3. Create payment_methods table
    # ===================================================================
    # Purpose: Store payment method metadata (NOT card details - Stripe handles that)
    # Expected volume: ~10K rows (1 per user, some may have multiple)
    # PCI Compliance: NEVER store full card numbers, CVV, or raw card data
    op.create_table(
        "payment_methods",
        sa.Column(
            "payment_method_id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.user_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("stripe_payment_method_id", sa.String(255), nullable=False, unique=True),
        sa.Column("card_brand", sa.String(20)),
        sa.Column("card_last4", sa.String(4)),
        sa.Column("card_exp_month", sa.Integer()),
        sa.Column("card_exp_year", sa.Integer()),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint("card_last4 ~ '^\\d{4}$'", name="card_last4_format"),
        sa.CheckConstraint("card_exp_month BETWEEN 1 AND 12", name="exp_month_valid"),
        sa.CheckConstraint("card_exp_year >= 2025", name="exp_year_valid"),
    )
    op.create_index("idx_payment_methods_user", "payment_methods", ["user_id"])
    op.create_index(
        "idx_payment_methods_default",
        "payment_methods",
        ["user_id", "is_default"],
        postgresql_where=sa.text("is_default = true"),
    )
    op.create_index(
        "idx_payment_methods_expiring",
        "payment_methods",
        ["card_exp_year", "card_exp_month"],
        postgresql_where=sa.text("is_active = true"),
    )

    # ===================================================================
    # 4. Create invoices table
    # ===================================================================
    # Purpose: Store invoice metadata (Stripe reference for full details)
    # Expected volume: ~100K rows (12/year per paid user)
    # Note: PDF URLs NOT stored (expire after 30 days) - fetch on-demand from Stripe API
    op.create_table(
        "invoices",
        sa.Column(
            "invoice_id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.user_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "subscription_id",
            sa.Integer(),
            sa.ForeignKey("subscriptions.subscription_id", ondelete="SET NULL"),
        ),
        sa.Column("stripe_invoice_id", sa.String(255), nullable=False, unique=True),
        sa.Column(
            "invoice_type", sa.String(20), nullable=False, server_default=sa.text("'subscription'")
        ),
        sa.Column("amount_total_cents", sa.Integer(), nullable=False),
        sa.Column("amount_subtotal_cents", sa.Integer(), nullable=False),
        sa.Column("amount_tax_cents", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("currency", sa.String(3), nullable=False, server_default=sa.text("'USD'")),
        sa.Column("status", sa.String(50), nullable=False, server_default=sa.text("'draft'")),
        sa.Column("period_start", sa.TIMESTAMP(timezone=True)),
        sa.Column("period_end", sa.TIMESTAMP(timezone=True)),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column("paid_at", sa.TIMESTAMP(timezone=True)),
        sa.CheckConstraint(
            "invoice_type IN ('subscription', 'a_la_carte')", name="valid_invoice_type"
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'open', 'paid', 'void', 'uncollectible')", name="valid_status"
        ),
        sa.CheckConstraint("amount_total_cents >= 0", name="amount_non_negative"),
    )
    op.create_index("idx_invoices_user", "invoices", ["user_id"])
    op.create_index("idx_invoices_subscription", "invoices", ["subscription_id"])
    op.create_index("idx_invoices_status", "invoices", ["status"])
    op.create_index("idx_invoices_created", "invoices", [sa.text("created_at DESC")])
    op.create_index(
        "idx_invoices_paid",
        "invoices",
        [sa.text("paid_at DESC")],
        postgresql_where=sa.text("paid_at IS NOT NULL"),
    )

    # ===================================================================
    # 5. Create usage_records table
    # ===================================================================
    # Purpose: Track a la carte minute purchases and consumption
    # Expected volume: ~50K rows (purchases + consumption entries)
    # Note: F049 will handle consumption logic (FIFO order)
    op.create_table(
        "usage_records",
        sa.Column(
            "usage_record_id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.user_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "invoice_id", sa.Integer(), sa.ForeignKey("invoices.invoice_id", ondelete="SET NULL")
        ),
        sa.Column("record_type", sa.String(20), nullable=False),
        sa.Column("minutes", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.TIMESTAMP(timezone=True)),
        sa.Column(
            "episode_id", sa.Integer(), sa.ForeignKey("episodes.episode_id", ondelete="SET NULL")
        ),
        sa.Column("description", sa.Text()),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint(
            "record_type IN ('purchase', 'consumption', 'monthly_quota', 'expired')",
            name="valid_record_type",
        ),
        sa.CheckConstraint(
            "(record_type = 'consumption' AND minutes < 0) OR (record_type != 'consumption' AND minutes > 0)",
            name="consumption_negative",
        ),
    )
    op.create_index("idx_usage_records_user", "usage_records", ["user_id"])
    op.create_index("idx_usage_records_type", "usage_records", ["record_type"])
    op.create_index(
        "idx_usage_records_expires",
        "usage_records",
        ["expires_at"],
        postgresql_where=sa.text("expires_at IS NOT NULL"),
    )
    op.create_index("idx_usage_records_created", "usage_records", [sa.text("created_at DESC")])

    # ===================================================================
    # 6. Create stripe_webhook_events table
    # ===================================================================
    # Purpose: Audit log for all Stripe webhook events (idempotency + debugging)
    # Expected volume: ~500K rows (8+ events per subscription)
    # Retention: Consider archiving events older than 90 days (cron job)
    op.create_table(
        "stripe_webhook_events",
        sa.Column("webhook_event_id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column("stripe_event_id", sa.String(255), nullable=False, unique=True),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("api_version", sa.String(20)),
        sa.Column("payload", JSONB, nullable=False),
        sa.Column("processed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("processed_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("processing_error", sa.Text()),
        sa.Column(
            "received_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.CheckConstraint(
            "(processed = true AND processed_at IS NOT NULL) OR (processed = false AND processed_at IS NULL)",
            name="processing_logic",
        ),
    )
    op.create_index(
        "idx_webhook_events_stripe_id", "stripe_webhook_events", ["stripe_event_id"], unique=True
    )
    op.create_index("idx_webhook_events_type", "stripe_webhook_events", ["event_type"])
    op.create_index(
        "idx_webhook_events_processed", "stripe_webhook_events", ["processed", "received_at"]
    )
    op.create_index(
        "idx_webhook_events_received", "stripe_webhook_events", [sa.text("received_at DESC")]
    )
    op.create_index(
        "idx_webhook_events_error",
        "stripe_webhook_events",
        ["processing_error"],
        postgresql_where=sa.text("processing_error IS NOT NULL"),
    )


def downgrade() -> None:
    """
    Remove Stripe integration tables.

    WARNING: This will delete all subscription, payment, and invoice data.
    Safe to run: Only in development (NOT in production after users subscribe)
    Data loss: All subscription records, invoices, payment methods
    Downtime: Zero (if no users have subscribed yet)
    """

    # Drop tables in reverse order (handle foreign key constraints)
    op.drop_table("stripe_webhook_events")
    op.drop_table("usage_records")
    op.drop_table("invoices")
    op.drop_table("payment_methods")
    op.drop_table("subscriptions")
    op.drop_table("subscription_plans")
