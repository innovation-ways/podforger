"""
Billing service for invoices, payments, and refunds.

Handles invoice management, a la carte minute purchases, and refund calculations.
"""

import logging
from datetime import datetime, timedelta
from typing import cast

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import Invoice, PaymentMethod, Subscription, UsageRecord
from app.services.subscription_service import SubscriptionService

logger = logging.getLogger(__name__)


class BillingService:
    """
    Service for billing operations (invoices, refunds, usage).
    """

    def __init__(self) -> None:
        self.subscription_service = SubscriptionService()

    async def create_invoice_record(
        self,
        db: AsyncSession,
        user_id: int,
        subscription_id: int | None,
        stripe_invoice_id: str,
        invoice_type: str,
        amount_total_cents: int,
        amount_subtotal_cents: int,
        amount_tax_cents: int = 0,
        currency: str = "USD",
        status: str = "open",
        period_start: datetime | None = None,
        period_end: datetime | None = None,
        paid_at: datetime | None = None,
    ) -> Invoice:
        """
        Create invoice record in database.

        Args:
            db: Database session
            user_id: User ID
            subscription_id: Subscription ID (None for a la carte)
            stripe_invoice_id: Stripe invoice ID
            invoice_type: 'subscription', 'a_la_carte', or 'refund'
            amount_total_cents: Total amount in cents
            amount_subtotal_cents: Subtotal in cents
            amount_tax_cents: Tax amount in cents
            currency: Currency code (default USD)
            status: Invoice status
            period_start: Billing period start (for subscriptions)
            period_end: Billing period end (for subscriptions)
            paid_at: Payment timestamp

        Returns:
            Created Invoice object
        """
        invoice = Invoice(
            user_id=user_id,
            subscription_id=subscription_id,
            stripe_invoice_id=stripe_invoice_id,
            invoice_type=invoice_type,
            amount_total_cents=amount_total_cents,
            amount_subtotal_cents=amount_subtotal_cents,
            amount_tax_cents=amount_tax_cents,
            currency=currency,
            status=status,
            period_start=period_start,
            period_end=period_end,
            paid_at=paid_at,
        )

        db.add(invoice)
        await db.flush()
        await db.refresh(invoice)

        logger.info(
            f"Created invoice {invoice.invoice_id}: {invoice_type} ${amount_total_cents / 100:.2f}"
        )
        return invoice

    async def get_invoice_by_id(
        self,
        db: AsyncSession,
        invoice_id: int,
    ) -> Invoice | None:
        """
        Get invoice by ID.

        Args:
            db: Database session
            invoice_id: Invoice ID

        Returns:
            Invoice object or None
        """
        result = await db.get(Invoice, invoice_id)
        return cast(Invoice | None, result)

    async def get_invoice_by_stripe_id(
        self,
        db: AsyncSession,
        stripe_invoice_id: str,
    ) -> Invoice | None:
        """
        Get invoice by Stripe invoice ID.

        Args:
            db: Database session
            stripe_invoice_id: Stripe invoice ID

        Returns:
            Invoice object or None
        """
        stmt = select(Invoice).where(Invoice.stripe_invoice_id == stripe_invoice_id)
        result = await db.execute(stmt)
        return cast(Invoice | None, result.scalar_one_or_none())

    async def list_user_invoices(
        self,
        db: AsyncSession,
        user_id: int,
        status: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Invoice], int]:
        """
        List user's invoices with pagination.

        Args:
            db: Database session
            user_id: User ID
            status: Filter by status (optional)
            limit: Results per page
            offset: Offset for pagination

        Returns:
            Tuple of (invoices list, total count)
        """
        # Build query
        stmt = select(Invoice).where(Invoice.user_id == user_id)

        if status:
            stmt = stmt.where(Invoice.status == status)

        # Count total
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = await db.scalar(count_stmt) or 0

        # Get paginated results
        stmt = stmt.order_by(Invoice.created_at.desc()).offset(offset).limit(limit)
        result = await db.execute(stmt)
        invoices = list(result.scalars().all())

        logger.info(f"Retrieved {len(invoices)} invoices for user {user_id} (total: {total})")
        return invoices, total

    async def purchase_minutes(
        self,
        db: AsyncSession,
        user_id: int,
        minutes: int,
        amount_cents: int,
        stripe_invoice_id: str,
    ) -> tuple[UsageRecord, Invoice]:
        """
        Record a la carte minute purchase.

        Args:
            db: Database session
            user_id: User ID
            minutes: Minutes purchased
            amount_cents: Amount paid in cents
            stripe_invoice_id: Stripe invoice ID

        Returns:
            Tuple of (UsageRecord, Invoice)
        """
        # Create usage record with 12-month expiration
        expires_at = datetime.utcnow() + timedelta(days=365)
        usage_record = UsageRecord(
            user_id=user_id,
            record_type="purchase",
            minutes=minutes,
            description=f"Purchased {minutes} minutes",
            expires_at=expires_at,
        )
        db.add(usage_record)
        await db.flush()

        # Create invoice record
        invoice = await self.create_invoice_record(
            db=db,
            user_id=user_id,
            subscription_id=None,
            stripe_invoice_id=stripe_invoice_id,
            invoice_type="a_la_carte",
            amount_total_cents=amount_cents,
            amount_subtotal_cents=amount_cents,
            amount_tax_cents=0,
            status="paid",
            paid_at=datetime.utcnow(),
        )

        logger.info(f"User {user_id} purchased {minutes} minutes for ${amount_cents / 100:.2f}")
        return usage_record, invoice

    async def calculate_refund_amount(
        self,
        db: AsyncSession,
        user_id: int,
        subscription: Subscription,
    ) -> int:
        """
        Calculate refund based on unused minutes (not days).

        Formula: (unused_minutes / total_minutes) * plan_price

        Args:
            db: Database session
            user_id: User ID
            subscription: Subscription object

        Returns:
            Refund amount in cents
        """
        # Get plan quota
        plan = subscription.plan
        if not plan:
            raise ValueError("Subscription plan not loaded")

        total_minutes = plan.monthly_minutes

        # Calculate minutes used this period
        stmt = select(func.sum(UsageRecord.minutes)).where(
            UsageRecord.user_id == user_id,
            UsageRecord.record_type == "consumption",
            UsageRecord.created_at >= subscription.current_period_start,
            UsageRecord.created_at <= subscription.current_period_end,
        )
        minutes_used = await db.scalar(stmt) or 0
        minutes_used = abs(minutes_used)  # Consumption is negative

        # Calculate remaining minutes
        minutes_remaining = max(0, total_minutes - minutes_used)

        # Calculate refund
        price_per_minute = plan.price_cents / total_minutes if total_minutes > 0 else 0
        refund_amount = int(price_per_minute * minutes_remaining)

        logger.info(
            f"Refund calculation: {minutes_remaining}/{total_minutes} minutes unused = ${refund_amount / 100:.2f}"
        )
        return refund_amount

    async def create_payment_method_record(
        self,
        db: AsyncSession,
        user_id: int,
        subscription_id: int | None,
        stripe_payment_method_id: str,
        payment_type: str,
        card_brand: str | None = None,
        card_last4: str | None = None,
        card_exp_month: int | None = None,
        card_exp_year: int | None = None,
        is_default: bool = False,
    ) -> PaymentMethod:
        """
        Create payment method record in database.

        Args:
            db: Database session
            user_id: User ID
            subscription_id: Subscription ID (optional)
            stripe_payment_method_id: Stripe payment method ID
            payment_type: Payment type (card, bank_account, etc.)
            card_brand: Card brand (Visa, MC, etc.)
            card_last4: Last 4 digits of card
            card_exp_month: Expiration month
            card_exp_year: Expiration year
            is_default: Whether this is default payment method

        Returns:
            Created PaymentMethod object
        """
        payment_method = PaymentMethod(
            user_id=user_id,
            subscription_id=subscription_id,
            stripe_payment_method_id=stripe_payment_method_id,
            payment_type=payment_type,
            card_brand=card_brand,
            card_last4=card_last4,
            card_exp_month=card_exp_month,
            card_exp_year=card_exp_year,
            is_default=is_default,
        )

        db.add(payment_method)
        await db.flush()
        await db.refresh(payment_method)

        logger.info(f"Created payment method {payment_method.payment_method_id} for user {user_id}")
        return payment_method

    async def get_payment_method_by_id(
        self,
        db: AsyncSession,
        payment_method_id: int,
    ) -> PaymentMethod | None:
        """
        Get payment method by ID.

        Args:
            db: Database session
            payment_method_id: Payment method ID

        Returns:
            PaymentMethod object or None
        """
        result = await db.get(PaymentMethod, payment_method_id)
        return cast(PaymentMethod | None, result)

    async def get_payment_method_by_stripe_id(
        self,
        db: AsyncSession,
        stripe_payment_method_id: str,
    ) -> PaymentMethod | None:
        """
        Get payment method by Stripe payment method ID.

        Args:
            db: Database session
            stripe_payment_method_id: Stripe payment method ID

        Returns:
            PaymentMethod object or None
        """
        stmt = select(PaymentMethod).where(
            PaymentMethod.stripe_payment_method_id == stripe_payment_method_id
        )
        result = await db.execute(stmt)
        return cast(PaymentMethod | None, result.scalar_one_or_none())

    async def list_user_payment_methods(
        self,
        db: AsyncSession,
        user_id: int,
    ) -> list[PaymentMethod]:
        """
        List user's payment methods.

        Args:
            db: Database session
            user_id: User ID

        Returns:
            List of PaymentMethod objects
        """
        stmt = (
            select(PaymentMethod)
            .where(PaymentMethod.user_id == user_id)
            .order_by(PaymentMethod.is_default.desc(), PaymentMethod.created_at.desc())
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def set_default_payment_method(
        self,
        db: AsyncSession,
        user_id: int,
        payment_method_id: int,
    ) -> PaymentMethod:
        """
        Set payment method as default (and unset others).

        Args:
            db: Database session
            user_id: User ID
            payment_method_id: Payment method ID to set as default

        Returns:
            Updated PaymentMethod object
        """
        # Unset all other payment methods
        stmt = select(PaymentMethod).where(
            PaymentMethod.user_id == user_id,
            PaymentMethod.is_default,
        )
        result = await db.execute(stmt)
        for pm in result.scalars():
            pm.is_default = False

        # Set target as default
        payment_method = await self.get_payment_method_by_id(db, payment_method_id)
        if not payment_method:
            raise ValueError(f"Payment method not found: {payment_method_id}")

        if payment_method.user_id != user_id:
            raise ValueError("Payment method does not belong to user")

        payment_method.is_default = True
        await db.flush()
        await db.refresh(payment_method)

        logger.info(f"Set payment method {payment_method_id} as default for user {user_id}")
        return payment_method

    async def delete_payment_method(
        self,
        db: AsyncSession,
        payment_method_id: int,
        user_id: int,
    ) -> None:
        """
        Delete payment method record.

        Args:
            db: Database session
            payment_method_id: Payment method ID
            user_id: User ID (for authorization check)
        """
        payment_method = await self.get_payment_method_by_id(db, payment_method_id)
        if not payment_method:
            raise ValueError(f"Payment method not found: {payment_method_id}")

        if payment_method.user_id != user_id:
            raise ValueError("Payment method does not belong to user")

        await db.delete(payment_method)
        await db.flush()

        logger.info(f"Deleted payment method {payment_method_id}")
