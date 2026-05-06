"""
Billing and subscription models for Stripe integration.

This module contains SQLAlchemy models for:
- SubscriptionPlan: Pricing configuration (Free, Pro tiers)
- TierConfiguration: Feature limits and capabilities per tier (F048)
- Subscription: User subscription records
- PaymentMethod: Payment method metadata
- Invoice: Invoice metadata
- UsageRecord: A la carte purchases and consumption
- StripeWebhookEvent: Webhook event audit log
"""

from datetime import datetime
from typing import TYPE_CHECKING, Any

import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.consumption_record import ConsumptionRecord
    from app.models.episode import Episode
    from app.models.user import User


class SubscriptionPlan(Base):
    """
    Subscription plan configuration (Free, Pro tiers).

    Defines pricing, features, and Stripe product mapping for each tier.
    Expected volume: 2-10 rows (low cardinality, cached in application).

    F082: Added plan_group_id to link monthly/annual variants of the same tier.
    """

    __tablename__ = "subscription_plans"

    plan_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price_cents: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="USD")
    billing_interval: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="month"
    )
    monthly_minutes: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    stripe_price_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    stripe_product_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true", index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # F082: Plan grouping for monthly/annual variants
    # NULL for standalone plans (e.g., free tier)
    plan_group_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Relationships
    subscriptions: Mapped[list["Subscription"]] = relationship(
        "Subscription", back_populates="plan"
    )

    # Check constraints
    __table_args__ = (
        CheckConstraint("price_cents >= 0", name="price_non_negative"),
        CheckConstraint("monthly_minutes >= 0", name="minutes_non_negative"),
        CheckConstraint("currency ~ '^[A-Z]{3}$'", name="valid_currency"),
        CheckConstraint("billing_interval IN ('month', 'year')", name="valid_interval"),
        Index("idx_subscription_plans_name", "name"),
        Index("idx_subscription_plans_active", "is_active"),
        # F082: Partial index for efficient grouping queries
        Index(
            "idx_subscription_plans_group",
            "plan_group_id",
            postgresql_where=sa.text("plan_group_id IS NOT NULL"),
        ),
    )

    def __repr__(self) -> str:
        return f"<SubscriptionPlan(name='{self.name}', price=${self.price_cents / 100:.2f})>"


class TierConfiguration(Base):
    """
    Tier-based feature limits and capabilities configuration (F048).

    Stores quota limits and feature gates for each subscription tier.
    Separates feature limits from pricing (SubscriptionPlan handles pricing).
    Expected volume: 3-5 rows (free, pro, creator, etc.).
    """

    __tablename__ = "tier_configurations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tier_name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Quota Limits
    monthly_minutes_quota: Mapped[int] = mapped_column(Integer, nullable=False)
    max_podcasts: Mapped[int | None] = mapped_column(Integer, nullable=True)  # NULL = unlimited
    max_episode_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    retention_days: Mapped[int] = mapped_column(Integer, nullable=False)

    # Feature Gates (Pro-only features)
    can_publish_publicly: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    has_analytics: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    has_youtube_integration: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    has_rss_feeds: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    # Metadata
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true", index=True
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Check constraints and indexes
    __table_args__ = (
        Index("idx_tier_configurations_tier_name", "tier_name"),
        Index("idx_tier_configurations_is_active", "is_active"),
        Index("idx_tier_configurations_sort_order", "sort_order"),
    )

    def __repr__(self) -> str:
        return f"<TierConfiguration(tier_name='{self.tier_name}', monthly_minutes={self.monthly_minutes_quota})>"


class Subscription(Base):
    """
    User subscription record with Stripe synchronization.

    Tracks user's current subscription tier, billing period, and Stripe IDs.
    One subscription per user (enforced by unique constraint on user_id).
    Expected volume: ~10K rows (1 per user).
    """

    __tablename__ = "subscriptions"

    subscription_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    plan_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("subscription_plans.plan_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    stripe_subscription_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True, unique=True, index=True
    )
    stripe_customer_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, server_default="active")
    tier: Mapped[str] = mapped_column(String(20), nullable=False, server_default="free", index=True)
    current_period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    current_period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    cancel_at_period_end: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    locked_price_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="subscription")
    plan: Mapped["SubscriptionPlan"] = relationship(
        "SubscriptionPlan", back_populates="subscriptions"
    )
    invoices: Mapped[list["Invoice"]] = relationship("Invoice", back_populates="subscription")
    payment_methods: Mapped[list["PaymentMethod"]] = relationship(
        "PaymentMethod", back_populates="subscription"
    )

    # Check constraints
    # NOTE: F091 removed CheckConstraint("tier IN ('free', 'pro')", name="valid_tier")
    # to allow flexible tier management via database. New tiers can be added without code changes.
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'past_due', 'canceled', 'incomplete', 'trialing', 'unpaid')",
            name="valid_status",
        ),
        CheckConstraint("current_period_end > current_period_start", name="period_dates_valid"),
        Index("idx_subscriptions_user", "user_id"),
        Index("idx_subscriptions_plan", "plan_id"),
        Index("idx_subscriptions_stripe_sub", "stripe_subscription_id"),
        Index("idx_subscriptions_stripe_cust", "stripe_customer_id"),
        Index("idx_subscriptions_tier", "tier"),
    )

    def __repr__(self) -> str:
        return f"<Subscription(user_id={self.user_id}, tier='{self.tier}', status='{self.status}')>"


class PaymentMethod(Base):
    """
    Payment method metadata (Stripe PaymentMethod reference).

    Stores card brand, last 4 digits, expiration for display purposes.
    NO full card numbers or CVV (PCI DSS compliant).
    Expected volume: ~20K rows (2-3 per user with Pro subscription).
    """

    __tablename__ = "payment_methods"

    payment_method_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    subscription_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("subscriptions.subscription_id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    stripe_payment_method_id: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    payment_type: Mapped[str] = mapped_column(String(50), nullable=False, server_default="card")
    card_brand: Mapped[str | None] = mapped_column(String(50), nullable=True)
    card_last4: Mapped[str | None] = mapped_column(String(4), nullable=True)
    card_exp_month: Mapped[int | None] = mapped_column(Integer, nullable=True)
    card_exp_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="payment_methods")
    subscription: Mapped["Subscription | None"] = relationship(
        "Subscription", back_populates="payment_methods"
    )

    # Check constraints
    __table_args__ = (
        CheckConstraint(
            "payment_type IN ('card', 'bank_account', 'paypal')", name="valid_payment_type"
        ),
        CheckConstraint("card_last4 ~ '^[0-9]{4}$' OR card_last4 IS NULL", name="valid_last4"),
        CheckConstraint(
            "card_exp_month >= 1 AND card_exp_month <= 12 OR card_exp_month IS NULL",
            name="valid_exp_month",
        ),
        Index("idx_payment_methods_user", "user_id"),
        Index("idx_payment_methods_subscription", "subscription_id"),
        Index("idx_payment_methods_stripe_pm", "stripe_payment_method_id"),
    )

    def __repr__(self) -> str:
        return f"<PaymentMethod({self.card_brand} ****{self.card_last4})>"


class Invoice(Base):
    """
    Invoice metadata (Stripe Invoice reference).

    Records subscription payments and a la carte purchases.
    Links to Stripe invoice for full details.
    Expected volume: ~120K rows/year (1 per user per month + a la carte).
    """

    __tablename__ = "invoices"

    invoice_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    subscription_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("subscriptions.subscription_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    stripe_invoice_id: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    invoice_type: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default="subscription"
    )
    amount_total_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    amount_subtotal_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    amount_tax_cents: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="USD")
    status: Mapped[str] = mapped_column(String(50), nullable=False, server_default="open")
    period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="invoices")
    subscription: Mapped["Subscription | None"] = relationship(
        "Subscription", back_populates="invoices"
    )

    # Check constraints
    __table_args__ = (
        CheckConstraint(
            "invoice_type IN ('subscription', 'a_la_carte', 'refund')", name="valid_invoice_type"
        ),
        CheckConstraint(
            "status IN ('draft', 'open', 'paid', 'void', 'uncollectible', 'refunded', 'partially_refunded', 'disputed_lost')",
            name="valid_invoice_status",
        ),
        CheckConstraint("amount_total_cents >= 0", name="amount_non_negative"),
        CheckConstraint("currency ~ '^[A-Z]{3}$'", name="valid_currency_format"),
        Index("idx_invoices_user", "user_id"),
        Index("idx_invoices_subscription", "subscription_id"),
        Index("idx_invoices_stripe", "stripe_invoice_id"),
        Index("idx_invoices_status", "status"),
        Index("idx_invoices_created", "created_at"),
    )

    def __repr__(self) -> str:
        return (
            f"<Invoice({self.invoice_type}, ${self.amount_total_cents / 100:.2f}, {self.status})>"
        )


class UsageRecord(Base):
    """
    Usage tracking for monthly quota and a la carte minutes.

    Tracks five types of records (F049):
    - 'monthly_quota': Granted minutes at period start (positive)
    - 'purchase': A la carte minutes purchased (positive)
    - 'consumption': Minutes used for episode generation (negative)
    - 'expired': Expired a la carte minutes (negative)
    - 'manual_grant': Admin-granted minutes (positive)

    Expected volume: ~500K rows/year (quota + purchases + consumption).
    """

    __tablename__ = "usage_records"

    usage_record_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )
    invoice_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("invoices.invoice_id", ondelete="SET NULL"), nullable=True
    )
    record_type: Mapped[str] = mapped_column(String(20), nullable=False)
    minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    episode_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("episodes.episode_id", ondelete="SET NULL"), nullable=True
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="usage_records")
    invoice: Mapped["Invoice | None"] = relationship("Invoice", foreign_keys=[invoice_id])
    episode: Mapped["Episode | None"] = relationship("Episode", foreign_keys=[episode_id])

    # F081: Consumption source breakdown
    consumption_breakdown: Mapped[list["ConsumptionRecord"]] = relationship(
        "ConsumptionRecord",
        foreign_keys="ConsumptionRecord.usage_record_id",
        back_populates="usage_record",
        cascade="all, delete-orphan",
    )

    # Check constraints and indexes (F049 optimized)
    __table_args__ = (
        CheckConstraint(
            "record_type IN ('monthly_quota', 'purchase', 'consumption', 'expired', 'manual_grant')",
            name="valid_record_type",
        ),
        CheckConstraint(
            "(record_type IN ('consumption', 'expired') AND minutes < 0) OR (record_type NOT IN ('consumption', 'expired') AND minutes > 0)",
            name="consumption_negative",
        ),
        # Composite index for quota queries (F049)
        Index("idx_usage_records_user_type", "user_id", "record_type"),
        # Partial index for expiration queries
        Index(
            "idx_usage_records_expires_at",
            "expires_at",
            postgresql_where=sa.text("expires_at IS NOT NULL"),
        ),
        # Partial index for idempotency checks
        Index(
            "idx_usage_records_episode_id",
            "episode_id",
            postgresql_where=sa.text("episode_id IS NOT NULL"),
        ),
        # Created timestamp index for history queries
        Index("idx_usage_records_created", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<UsageRecord({self.record_type}, {self.minutes} min)>"


class StripeWebhookEvent(Base):
    """
    Audit log for Stripe webhook events.

    Stores all webhook events for debugging and idempotency checks.
    Prevents duplicate processing via unique constraint on stripe_event_id.
    Expected volume: ~50K rows/year (subscription updates, payments, etc.).
    """

    __tablename__ = "stripe_webhook_events"

    webhook_event_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    stripe_event_id: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    api_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    processed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false", index=True
    )
    processing_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )

    # Check constraints
    __table_args__ = (
        Index("idx_webhook_events_stripe_id", "stripe_event_id"),
        Index("idx_webhook_events_type", "event_type"),
        Index("idx_webhook_events_processed", "processed"),
        Index("idx_webhook_events_received", "received_at"),
    )

    def __repr__(self) -> str:
        return f"<StripeWebhookEvent({self.event_type}, processed={self.processed})>"
