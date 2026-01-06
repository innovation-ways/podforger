"""MinutePackage model for F084 configurable minute bundles.

This module provides the SQLAlchemy model for configurable minute packages
that users can purchase a la carte. Replaces hardcoded pricing with
database-driven package configuration.
"""

from datetime import UTC, datetime
from typing import TYPE_CHECKING, cast

import sqlalchemy as sa
from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

if TYPE_CHECKING:
    pass


class MinutePackage(Base):
    """Configurable minute bundles for a la carte purchases.

    Stores admin-configured minute packages with pricing, UI indicators,
    and lifecycle settings.

    Attributes:
        package_id: Primary key
        name: Unique internal identifier (e.g., "starter", "standard", "bulk")
        display_name: Human-readable name shown in UI
        description: Optional marketing text
        minutes: Number of minutes included
        price_cents: Price in cents (e.g., 1500 = $15.00)
        currency: Currency code (default: "usd")
        savings_percent: Optional savings badge (e.g., 20 = "Save 20%")
        is_popular: Whether to show "Most Popular" badge
        expires_months: Months until purchased minutes expire
        is_active: Whether package is available for purchase
        sort_order: Display order on frontend
        stripe_price_id: Optional Stripe Price ID for pre-created prices
    """

    __tablename__ = "minute_packages"

    # Primary key
    package_id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # Package identity
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Pricing
    minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    price_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, insert_default="usd", server_default="usd"
    )

    # UI indicators
    savings_percent: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_popular: Mapped[bool] = mapped_column(
        Boolean, nullable=False, insert_default=False, server_default="false"
    )

    # Lifecycle
    expires_months: Mapped[int] = mapped_column(
        Integer, nullable=False, insert_default=12, server_default="12"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, insert_default=True, server_default="true"
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, insert_default=0, server_default="0"
    )

    # Stripe integration
    stripe_price_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=sa.text("now()"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=sa.text("now()"),
        onupdate=lambda: datetime.now(UTC),
    )

    __table_args__ = (
        CheckConstraint("minutes > 0", name="ck_minute_packages_minutes_positive"),
        CheckConstraint("price_cents > 0", name="ck_minute_packages_price_positive"),
        CheckConstraint("expires_months > 0", name="ck_minute_packages_expires_positive"),
        CheckConstraint(
            "savings_percent IS NULL OR (savings_percent >= 0 AND savings_percent <= 100)",
            name="ck_minute_packages_savings_range",
        ),
        Index(
            "idx_minute_packages_active",
            "is_active",
            "sort_order",
            postgresql_where=sa.text("is_active = true"),
        ),
    )

    def __repr__(self) -> str:
        """Return string representation."""
        return f"<MinutePackage {self.name}: {self.minutes} min @ ${self.price_cents / 100:.2f}>"

    @property
    def price_per_minute(self) -> float:
        """Calculate price per minute in dollars.

        Returns:
            Price per minute as a float (e.g., 0.40 for $0.40/min)
        """
        return float(self.price_cents / self.minutes / 100)

    @property
    def price_display(self) -> str:
        """Format price for display.

        Returns:
            Formatted price string (e.g., "$15.00")
        """
        return f"${self.price_cents / 100:.2f}"
