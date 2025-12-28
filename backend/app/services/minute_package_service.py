"""MinutePackageService for F084 minute package operations.

Provides business logic for listing packages, creating checkout sessions,
and processing completed purchases.
"""

import logging
from datetime import UTC, datetime, timedelta
from dateutil.relativedelta import relativedelta

from sqlalchemy import func, select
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

    async def get_package_by_name(
        self, db: AsyncSession, name: str
    ) -> MinutePackage | None:
        """Get a package by name.

        Args:
            db: Database session
            name: Package name to retrieve

        Returns:
            MinutePackage object or None if not found
        """
        stmt = select(MinutePackage).where(MinutePackage.name == name)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def purchase_package(
        self,
        db: AsyncSession,
        user_id: int,
        package: MinutePackage,
        stripe_invoice_id: str,
    ) -> UsageRecord:
        """Purchase a package and create usage record.

        Args:
            db: Database session
            user_id: User ID purchasing the package
            package: MinutePackage to purchase
            stripe_invoice_id: Stripe invoice ID

        Returns:
            UsageRecord created for the purchase
        """
        # Calculate expiration based on package configuration
        expires_at = datetime.now(UTC) + relativedelta(months=package.expires_months)

        # Create usage record to credit minutes to user
        usage_record = UsageRecord(
            user_id=user_id,
            record_type="purchase",
            minutes=package.minutes,
            description=f"Package purchase: {package.display_name}",
            expires_at=expires_at,
        )
        db.add(usage_record)
        await db.flush()

        logger.info(
            f"Package purchased: user={user_id}, package={package.name}, "
            f"minutes={package.minutes}"
        )

        return usage_record

    async def get_balance(self, db: AsyncSession, user_id: int) -> int:
        """Get user's total minute balance.

        Sums all usage records (positive for purchases/grants, negative for consumption).

        Args:
            db: Database session
            user_id: User ID

        Returns:
            Total minute balance
        """
        stmt = select(func.coalesce(func.sum(UsageRecord.minutes), 0)).where(
            UsageRecord.user_id == user_id
        )
        result = await db.execute(stmt)
        balance = result.scalar_one()
        return int(balance)

    async def get_package_balance(self, db: AsyncSession, user_id: int) -> int:
        """Get user's package-only minute balance (excluding subscription quota).

        Args:
            db: Database session
            user_id: User ID

        Returns:
            Package minute balance
        """
        stmt = select(func.coalesce(func.sum(UsageRecord.minutes), 0)).where(
            UsageRecord.user_id == user_id,
            UsageRecord.record_type == "purchase",
        )
        result = await db.execute(stmt)
        balance = result.scalar_one()
        return int(balance)

    async def get_expiring_minutes(
        self, db: AsyncSession, user_id: int, days: int
    ) -> int:
        """Get minutes expiring within specified days.

        Args:
            db: Database session
            user_id: User ID
            days: Number of days to look ahead

        Returns:
            Total minutes expiring within days
        """
        expiry_threshold = datetime.now(UTC) + timedelta(days=days)

        stmt = select(func.coalesce(func.sum(UsageRecord.minutes), 0)).where(
            UsageRecord.user_id == user_id,
            UsageRecord.record_type == "purchase",
            UsageRecord.expires_at.isnot(None),
            UsageRecord.expires_at <= expiry_threshold,
            UsageRecord.expires_at > datetime.now(UTC),
        )
        result = await db.execute(stmt)
        expiring = result.scalar_one()
        return int(expiring)

    async def expire_old_minutes(self, db: AsyncSession) -> int:
        """Expire old purchased minutes.

        Creates expiration records for all expired purchases.

        Args:
            db: Database session

        Returns:
            Count of expired records processed
        """
        # Find all expired purchases that haven't been marked as expired yet
        stmt = select(UsageRecord).where(
            UsageRecord.record_type == "purchase",
            UsageRecord.expires_at.isnot(None),
            UsageRecord.expires_at < datetime.now(UTC),
        )
        result = await db.execute(stmt)
        expired_purchases = result.scalars().all()

        count = 0
        for purchase in expired_purchases:
            # Create expiration record (negative minutes to offset the purchase)
            expiration = UsageRecord(
                user_id=purchase.user_id,
                record_type="expired",
                minutes=-purchase.minutes,
                description=f"Expired: {purchase.description}",
            )
            db.add(expiration)
            count += 1

        if count > 0:
            await db.flush()
            logger.info(f"Expired {count} minute packages")

        return count

    async def consume_minutes(
        self,
        db: AsyncSession,
        user_id: int,
        minutes: int,
        description: str,
        episode_id: int | None = None,
    ) -> bool:
        """Consume minutes from user's balance.

        Args:
            db: Database session
            user_id: User ID
            minutes: Minutes to consume
            description: Description of consumption
            episode_id: Optional episode ID

        Returns:
            True if consumption successful, False if insufficient balance
        """
        # Check current balance
        balance = await self.get_balance(db, user_id)

        if balance < minutes:
            logger.warning(
                f"Insufficient balance: user={user_id}, balance={balance}, "
                f"requested={minutes}"
            )
            return False

        # Create consumption record
        consumption = UsageRecord(
            user_id=user_id,
            record_type="consumption",
            minutes=-minutes,  # Negative for consumption
            description=description,
            episode_id=episode_id,
        )
        db.add(consumption)
        await db.flush()

        logger.info(
            f"Minutes consumed: user={user_id}, minutes={minutes}, "
            f"episode={episode_id}"
        )

        return True

    async def calculate_savings(
        self,
        reference_package: MinutePackage,
        discount_package: MinutePackage,
    ) -> int:
        """Calculate percentage savings between two packages.

        Args:
            reference_package: Reference package (higher price per minute)
            discount_package: Discount package (lower price per minute)

        Returns:
            Savings percentage (0-100)
        """
        ref_price = reference_package.price_per_minute
        discount_price = discount_package.price_per_minute

        if ref_price == 0:
            return 0

        savings_decimal = (ref_price - discount_price) / ref_price
        savings_percent = int(savings_decimal * 100)

        return savings_percent

    async def validate_package_for_purchase(
        self, db: AsyncSession, package: MinutePackage
    ) -> bool:
        """Validate that a package can be purchased.

        Args:
            db: Database session
            package: Package to validate

        Returns:
            True if package is active and can be purchased
        """
        return package.is_active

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
        expires_at = datetime.now(UTC) + relativedelta(months=package.expires_months)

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
