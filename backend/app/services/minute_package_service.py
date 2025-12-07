"""MinutePackageService for F084 minute package operations.

Provides business logic for listing packages, creating checkout sessions,
and processing completed purchases.
"""

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import Invoice, UsageRecord
from app.models.minute_package import MinutePackage

logger = logging.getLogger(__name__)


class MinutePackageService:
    """Service for minute package operations.

    Handles:
    - Listing active packages
    - Getting package by ID
    - Processing completed purchases (creating usage records and invoices)
    """

    async def list_active_packages(self, db: AsyncSession) -> list[MinutePackage]:
        """List all active packages ordered by sort_order.

        Args:
            db: Database session

        Returns:
            List of active MinutePackage objects ordered by sort_order
        """
        stmt = (
            select(MinutePackage)
            .where(MinutePackage.is_active == True)  # noqa: E712
            .order_by(MinutePackage.sort_order)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_package_by_id(
        self, db: AsyncSession, package_id: int
    ) -> MinutePackage | None:
        """Get a package by ID.

        Args:
            db: Database session
            package_id: Package ID to retrieve

        Returns:
            MinutePackage object or None if not found
        """
        stmt = select(MinutePackage).where(MinutePackage.package_id == package_id)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def process_purchase(
        self,
        db: AsyncSession,
        user_id: int,
        package: MinutePackage,
        stripe_session_id: str,
        stripe_invoice_id: str | None = None,
    ) -> tuple[UsageRecord, Invoice]:
        """Process a completed package purchase.

        Creates usage_record and invoice for the purchase.
        Called by webhook handler after successful Stripe Checkout.

        Args:
            db: Database session
            user_id: User ID who made the purchase
            package: MinutePackage that was purchased
            stripe_session_id: Stripe Checkout session ID
            stripe_invoice_id: Stripe invoice ID (optional, falls back to session_id)

        Returns:
            Tuple of (UsageRecord, Invoice) created for the purchase
        """
        # Calculate expiration based on package configuration
        expires_at = datetime.now(UTC) + timedelta(days=package.expires_months * 30)

        # Create usage record to credit minutes to user
        usage_record = UsageRecord(
            user_id=user_id,
            record_type="purchase",
            minutes=package.minutes,
            description=f"Package purchase: {package.display_name}",
            expires_at=expires_at,
        )
        db.add(usage_record)

        # Create invoice record for audit trail
        invoice = Invoice(
            user_id=user_id,
            stripe_invoice_id=stripe_invoice_id or stripe_session_id,
            invoice_type="a_la_carte",
            amount_subtotal_cents=package.price_cents,
            amount_tax_cents=0,
            amount_total_cents=package.price_cents,
            currency=package.currency,
            status="paid",
            paid_at=datetime.now(UTC),
        )
        db.add(invoice)

        await db.flush()  # Get IDs assigned

        logger.info(
            f"Processed package purchase: user={user_id}, package={package.name}, "
            f"minutes={package.minutes}, amount=${package.price_cents / 100:.2f}"
        )

        return usage_record, invoice
