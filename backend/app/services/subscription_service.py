"""
Subscription business logic service.

Handles subscription management including:
- User subscription queries
- Subscription creation/cancellation
- Proration calculations
- Grandfathered pricing
- Subscription status updates
- Billing interval switching (via Stripe API)
"""

import logging
from datetime import UTC, datetime, timedelta
from typing import cast

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.billing import Subscription, SubscriptionPlan, UsageRecord
from app.services.stripe_service import StripeService

logger = logging.getLogger(__name__)


class SubscriptionService:
    """
    Service for subscription business logic.

    Handles database operations for subscriptions, plans, and usage tracking.

    IMPORTANT: Billing interval switches are processed through Stripe API.
    Database updates only happen via webhook after payment confirmation.
    """

    def __init__(self, stripe_service: StripeService | None = None):
        """
        Initialize subscription service.

        Args:
            stripe_service: Optional StripeService instance (default: creates new one)
        """
        self.stripe_service = stripe_service or StripeService()

    async def get_user_subscription(
        self,
        db: AsyncSession,
        user_id: int,
    ) -> Subscription | None:
        """
        Get user's current subscription with plan details.

        Args:
            db: Database session
            user_id: User ID

        Returns:
            Subscription object or None if not found
        """
        stmt = (
            select(Subscription)
            .where(Subscription.user_id == user_id)
            .options(selectinload(Subscription.plan))
        )
        result = await db.execute(stmt)
        return cast(Subscription | None, result.scalar_one_or_none())

    async def get_subscription_by_stripe_id(
        self,
        db: AsyncSession,
        stripe_subscription_id: str,
    ) -> Subscription | None:
        """
        Get subscription by Stripe subscription ID.

        Args:
            db: Database session
            stripe_subscription_id: Stripe subscription ID

        Returns:
            Subscription object or None if not found
        """
        stmt = (
            select(Subscription)
            .where(Subscription.stripe_subscription_id == stripe_subscription_id)
            .options(selectinload(Subscription.plan))
        )
        result = await db.execute(stmt)
        return cast(Subscription | None, result.scalar_one_or_none())

    async def get_subscription_by_customer_id(
        self,
        db: AsyncSession,
        stripe_customer_id: str,
    ) -> Subscription | None:
        """
        Get subscription by Stripe customer ID.

        Used as fallback when invoice doesn't include subscription ID
        (newer Stripe API behavior).

        Args:
            db: Database session
            stripe_customer_id: Stripe customer ID

        Returns:
            Subscription object or None if not found
        """
        stmt = (
            select(Subscription)
            .where(Subscription.stripe_customer_id == stripe_customer_id)
            .options(selectinload(Subscription.plan))
        )
        result = await db.execute(stmt)
        return cast(Subscription | None, result.scalar_one_or_none())

    async def get_plan_by_id(
        self,
        db: AsyncSession,
        plan_id: int,
    ) -> SubscriptionPlan | None:
        """
        Get subscription plan by ID.

        Args:
            db: Database session
            plan_id: Plan ID

        Returns:
            SubscriptionPlan object or None if not found
        """
        return cast(SubscriptionPlan | None, await db.get(SubscriptionPlan, plan_id))

    async def get_plan_by_name(
        self,
        db: AsyncSession,
        name: str,
    ) -> SubscriptionPlan | None:
        """
        Get subscription plan by name (e.g., 'free', 'pro').

        Args:
            db: Database session
            name: Plan name

        Returns:
            SubscriptionPlan object or None if not found
        """
        stmt = select(SubscriptionPlan).where(SubscriptionPlan.name == name)
        result = await db.execute(stmt)
        return cast(SubscriptionPlan | None, result.scalar_one_or_none())

    async def get_plan_by_stripe_price_id(
        self,
        db: AsyncSession,
        stripe_price_id: str,
    ) -> SubscriptionPlan | None:
        """
        Get subscription plan by Stripe price ID.

        Args:
            db: Database session
            stripe_price_id: Stripe price ID

        Returns:
            SubscriptionPlan object or None if not found
        """
        stmt = select(SubscriptionPlan).where(SubscriptionPlan.stripe_price_id == stripe_price_id)
        result = await db.execute(stmt)
        return cast(SubscriptionPlan | None, result.scalar_one_or_none())

    async def list_active_plans(
        self,
        db: AsyncSession,
    ) -> list[SubscriptionPlan]:
        """
        List all active subscription plans.

        Args:
            db: Database session

        Returns:
            List of SubscriptionPlan objects
        """
        stmt = select(SubscriptionPlan).where(SubscriptionPlan.is_active)
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def create_subscription(
        self,
        db: AsyncSession,
        user_id: int,
        plan_id: int,
        stripe_subscription_id: str,
        stripe_customer_id: str,
        status: str,
        current_period_start: datetime,
        current_period_end: datetime,
    ) -> Subscription:
        """
        Create new subscription record.

        Args:
            db: Database session
            user_id: User ID
            plan_id: Plan ID
            stripe_subscription_id: Stripe subscription ID
            stripe_customer_id: Stripe customer ID
            status: Subscription status
            current_period_start: Period start timestamp
            current_period_end: Period end timestamp

        Returns:
            Created Subscription object
        """
        # Get plan to determine tier
        plan = await self.get_plan_by_id(db, plan_id)
        if not plan:
            raise ValueError(f"Plan not found: {plan_id}")

        # Extract tier from plan name (e.g., "pro_monthly" -> "pro")
        tier = plan.name.replace("_monthly", "").replace("_annual", "").lower()

        subscription = Subscription(
            user_id=user_id,
            plan_id=plan_id,
            stripe_subscription_id=stripe_subscription_id,
            stripe_customer_id=stripe_customer_id,
            status=status,
            tier=tier,
            current_period_start=current_period_start,
            current_period_end=current_period_end,
        )

        db.add(subscription)
        await db.flush()
        await db.refresh(subscription)

        logger.info(f"Created subscription {subscription.subscription_id} for user {user_id}")
        return subscription

    async def update_subscription_from_stripe(
        self,
        db: AsyncSession,
        subscription: Subscription,
        status: str,
        current_period_start: datetime,
        current_period_end: datetime,
        cancel_at_period_end: bool = False,
    ) -> Subscription:
        """
        Update subscription from Stripe webhook data.

        Args:
            db: Database session
            subscription: Subscription object to update
            status: New status
            current_period_start: New period start
            current_period_end: New period end
            cancel_at_period_end: Cancel at period end flag

        Returns:
            Updated Subscription object
        """
        subscription.status = status
        subscription.current_period_start = current_period_start
        subscription.current_period_end = current_period_end
        subscription.cancel_at_period_end = cancel_at_period_end

        await db.flush()
        await db.refresh(subscription)

        logger.info(f"Updated subscription {subscription.subscription_id} from Stripe")
        return subscription

    async def downgrade_to_free(
        self,
        db: AsyncSession,
        subscription: Subscription,
    ) -> Subscription:
        """
        Downgrade subscription to Free tier.

        Args:
            db: Database session
            subscription: Subscription object to downgrade

        Returns:
            Updated Subscription object
        """
        # Get Free plan
        free_plan = await self.get_plan_by_name(db, "free")
        if not free_plan:
            raise ValueError("Free plan not found")

        subscription.plan_id = free_plan.plan_id
        subscription.tier = "free"
        subscription.status = "active"
        subscription.canceled_at = datetime.now(UTC)

        # Reset period for Free tier (monthly quota resets immediately)
        subscription.current_period_start = datetime.now(UTC)
        subscription.current_period_end = datetime.now(UTC) + timedelta(days=30)

        await db.flush()
        await db.refresh(subscription)

        logger.info(f"Downgraded subscription {subscription.subscription_id} to Free")
        return subscription

    async def update_subscription_status(
        self,
        db: AsyncSession,
        subscription: Subscription,
        status: str,
    ) -> Subscription:
        """
        Update subscription status.

        Args:
            db: Database session
            subscription: Subscription object to update
            status: New status value

        Returns:
            Updated Subscription object
        """
        # Validate status is a valid value
        valid_statuses = [
            "active",
            "past_due",
            "canceled",
            "unpaid",
            "incomplete",
            "incomplete_expired",
            "trialing",
        ]
        if status not in valid_statuses:
            raise ValueError(f"Invalid status: {status}. Must be one of {valid_statuses}")

        subscription.status = status

        await db.flush()
        await db.refresh(subscription)

        logger.info(f"Updated subscription {subscription.subscription_id} status to {status}")
        return subscription

    async def mark_subscription_canceled(
        self,
        db: AsyncSession,
        subscription: Subscription,
        cancel_at_period_end: bool = True,
    ) -> Subscription:
        """
        Mark subscription as canceled.

        Args:
            db: Database session
            subscription: Subscription object to cancel
            cancel_at_period_end: If True, keep active until period ends

        Returns:
            Updated Subscription object
        """
        subscription.canceled_at = datetime.now(UTC)
        subscription.cancel_at_period_end = cancel_at_period_end

        # If cancel_at_period_end is True, keep status as active until period ends
        # Otherwise, set status to canceled immediately
        if not cancel_at_period_end:
            subscription.status = "canceled"

        await db.flush()
        await db.refresh(subscription)

        logger.info(
            f"Marked subscription {subscription.subscription_id} as canceled "
            f"(cancel_at_period_end={cancel_at_period_end})"
        )
        return subscription

    async def reactivate_subscription(
        self,
        db: AsyncSession,
        subscription: Subscription,
    ) -> Subscription:
        """
        Reactivate a canceled subscription.

        Only works if still within billing period.

        Args:
            db: Database session
            subscription: Subscription object to reactivate

        Returns:
            Updated Subscription object

        Raises:
            ValueError: If subscription cannot be reactivated
        """
        # Check if subscription is still within billing period
        now = datetime.now(UTC)
        # Ensure current_period_end is timezone-aware
        period_end = subscription.current_period_end
        if period_end.tzinfo is None:
            period_end = period_end.replace(tzinfo=UTC)

        if now > period_end:
            raise ValueError("Cannot reactivate subscription after billing period has ended")

        # Clear cancellation flags
        subscription.canceled_at = None
        subscription.cancel_at_period_end = False

        # Set status back to active
        subscription.status = "active"

        await db.flush()
        await db.refresh(subscription)

        logger.info(f"Reactivated subscription {subscription.subscription_id}")
        return subscription

    async def calculate_proration(
        self,
        current_period_end: datetime,
        new_plan_price_cents: int,
    ) -> int:
        """
        Calculate prorated amount for mid-cycle upgrade.

        Note: Stripe handles proration automatically. This is for manual calculations.

        Args:
            current_period_end: Current billing period end
            new_plan_price_cents: New plan price in cents

        Returns:
            Prorated amount in cents
        """
        now = datetime.now(UTC)
        # Ensure current_period_end is timezone-aware (assume UTC if naive)
        if current_period_end.tzinfo is None:
            current_period_end = current_period_end.replace(tzinfo=UTC)
        total_seconds = (
            current_period_end - (current_period_end - timedelta(days=30))
        ).total_seconds()
        remaining_seconds = (current_period_end - now).total_seconds()

        proration_factor = remaining_seconds / total_seconds
        prorated_amount = int(new_plan_price_cents * proration_factor)

        logger.info(
            f"Calculated proration: ${prorated_amount / 100:.2f} (factor: {proration_factor:.2%})"
        )
        return prorated_amount

    async def apply_grandfathered_pricing(
        self,
        subscription: Subscription,
    ) -> int:
        """
        Calculate effective price considering grandfathered pricing.

        If subscription has locked_price_cents, use that; otherwise use current plan price.

        Args:
            subscription: Subscription object

        Returns:
            Effective price in cents
        """
        if subscription.locked_price_cents:
            logger.info(f"Using grandfathered price: ${subscription.locked_price_cents / 100:.2f}")
            return cast(int, subscription.locked_price_cents)
        else:
            # Load plan if not already loaded
            if not subscription.plan:
                raise ValueError("Subscription plan not loaded")
            return cast(int, subscription.plan.price_cents)

    async def get_user_available_minutes(
        self,
        db: AsyncSession,
        user_id: int,
    ) -> int:
        """
        Calculate user's available minutes (quota + purchased - consumed).

        Args:
            db: Database session
            user_id: User ID

        Returns:
            Total available minutes
        """
        # Get subscription to check period
        subscription = await self.get_user_subscription(db, user_id)
        if not subscription:
            return 0

        # Sum up usage records
        # Monthly quota: granted at period start (positive)
        # Purchases: a la carte minutes (positive)
        # Consumption: used minutes (negative)
        stmt = select(func.sum(UsageRecord.minutes)).where(
            UsageRecord.user_id == user_id,
            # Include current period quota and all active purchases
            (
                (UsageRecord.record_type == "monthly_quota")
                | (
                    (UsageRecord.record_type == "purchase")
                    & (UsageRecord.expires_at > datetime.now(UTC))
                )
                | (UsageRecord.record_type == "consumption")
            ),
        )

        result = await db.execute(stmt)
        total_minutes = result.scalar() or 0

        logger.info(f"User {user_id} has {total_minutes} available minutes")
        return total_minutes

    async def get_subscription_quota(
        self,
        db: AsyncSession,
        subscription: Subscription,
    ) -> int:
        """
        Get subscription's monthly quota in minutes.

        Args:
            db: Database session
            subscription: Subscription object with plan loaded

        Returns:
            Monthly minutes quota from subscription plan
        """
        if not subscription.plan:
            raise ValueError("Subscription plan not loaded")

        return cast(int, subscription.plan.monthly_minutes)

    async def get_remaining_minutes(
        self,
        db: AsyncSession,
        user_id: int,
        subscription: Subscription,
    ) -> int:
        """
        Calculate remaining minutes in current subscription period.

        Args:
            db: Database session
            user_id: User ID
            subscription: Subscription object with plan loaded

        Returns:
            Remaining minutes (quota - consumed for current period)
        """
        if not subscription.plan:
            raise ValueError("Subscription plan not loaded")

        quota = subscription.plan.monthly_minutes

        # Sum consumption records for current period
        stmt = select(func.sum(UsageRecord.minutes)).where(
            UsageRecord.user_id == user_id,
            UsageRecord.record_type == "consumption",
            UsageRecord.created_at >= subscription.current_period_start,
            UsageRecord.created_at <= subscription.current_period_end,
        )

        result = await db.execute(stmt)
        consumed = abs(result.scalar() or 0)  # Consumption is negative, make positive

        remaining = quota - consumed
        logger.info(
            f"User {user_id} has {remaining} minutes remaining (quota: {quota}, consumed: {consumed})"
        )
        return cast(int, remaining)

    async def grant_monthly_quota(
        self,
        db: AsyncSession,
        user_id: int,
        minutes: int,
        description: str,
    ) -> UsageRecord:
        """
        Grant monthly quota to user.

        Called when subscription payment succeeds or period renews.

        Args:
            db: Database session
            user_id: User ID
            minutes: Minutes to grant
            description: Usage record description

        Returns:
            Created UsageRecord object
        """
        usage_record = UsageRecord(
            user_id=user_id,
            record_type="monthly_quota",
            minutes=minutes,
            description=description,
        )

        db.add(usage_record)
        await db.flush()
        await db.refresh(usage_record)

        logger.info(f"Granted {minutes} minutes to user {user_id}")
        return usage_record

    async def record_consumption(
        self,
        db: AsyncSession,
        user_id: int,
        minutes: int,
        description: str,
    ) -> UsageRecord:
        """
        Record minute consumption (episode generation).

        Args:
            db: Database session
            user_id: User ID
            minutes: Minutes consumed (will be stored as negative)
            description: Usage record description

        Returns:
            Created UsageRecord object
        """
        usage_record = UsageRecord(
            user_id=user_id,
            record_type="consumption",
            minutes=-abs(minutes),  # Ensure negative
            description=description,
        )

        db.add(usage_record)
        await db.flush()
        await db.refresh(usage_record)

        logger.info(f"Recorded {minutes} minute consumption for user {user_id}")
        return usage_record

    async def get_linked_plan(
        self,
        db: AsyncSession,
        current_plan: SubscriptionPlan,
        target_interval: str,
    ) -> SubscriptionPlan | None:
        """
        Get linked plan with different billing interval (F082).

        Finds monthly/annual variant of current plan using plan_group_id.

        Args:
            db: Database session
            current_plan: Current subscription plan
            target_interval: Target billing interval ('month' or 'year')

        Returns:
            Linked SubscriptionPlan or None if not found
        """
        if current_plan.plan_group_id is None:
            return None

        stmt = select(SubscriptionPlan).where(
            SubscriptionPlan.plan_group_id == current_plan.plan_group_id,
            SubscriptionPlan.billing_interval == target_interval,
            SubscriptionPlan.is_active == True,  # noqa: E712
        )
        result = await db.execute(stmt)
        return cast(SubscriptionPlan | None, result.scalar_one_or_none())

    async def get_plan_variants(
        self,
        db: AsyncSession,
        plan_group_id: int,
    ) -> list[SubscriptionPlan]:
        """
        Get all plan variants in the same plan group (F082).

        Returns both monthly and annual variants of a plan.

        Args:
            db: Database session
            plan_group_id: Plan group ID

        Returns:
            List of SubscriptionPlan objects in the same group
        """
        stmt = select(SubscriptionPlan).where(
            SubscriptionPlan.plan_group_id == plan_group_id,
            SubscriptionPlan.is_active == True,  # noqa: E712
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_alternate_interval_plan(
        self,
        db: AsyncSession,
        current_plan: SubscriptionPlan,
        target_interval: str,
    ) -> SubscriptionPlan | None:
        """
        Get plan variant with different billing interval (F082).

        Given a monthly plan, returns the annual variant and vice versa.

        Args:
            db: Database session
            current_plan: Current subscription plan
            target_interval: Target billing interval ('month' or 'year')

        Returns:
            Alternate SubscriptionPlan or None if not found
        """
        return await self.get_linked_plan(db, current_plan, target_interval)

    async def switch_billing_interval(
        self,
        db: AsyncSession,
        user_id: int,
        target_interval: str,
    ) -> dict:
        """
        Switch between monthly and annual billing (F082).

        CRITICAL: This method calls Stripe API to modify the subscription.
        - Database updates ONLY happen via webhook after payment confirmation
        - DO NOT update the database directly in this method

        Business Rules:
        - Monthly → Annual: Immediate Stripe modification with proration
        - Annual → Monthly: Scheduled via Stripe for period end

        Args:
            db: Database session
            user_id: User ID
            target_interval: Target billing interval ('month' or 'year')

        Returns:
            Dict with switch result details including payment status

        Raises:
            ValueError: If switch is not possible
            stripe.error.CardError: If payment fails
            stripe.error.StripeError: On other Stripe errors
        """
        subscription = await self.get_user_subscription(db, user_id)
        if not subscription:
            raise ValueError("No active subscription")

        if subscription.tier == "free":
            raise ValueError("Free tier cannot switch billing intervals")

        if not subscription.stripe_subscription_id:
            raise ValueError("Subscription has no Stripe subscription ID")

        current_plan = subscription.plan
        if current_plan.billing_interval == target_interval:
            raise ValueError(f"already on {target_interval}ly billing")

        # Find linked plan
        target_plan = await self.get_linked_plan(db, current_plan, target_interval)
        if not target_plan:
            raise ValueError(f"No {target_interval}ly plan variant available")

        if not target_plan.stripe_price_id:
            raise ValueError("Target plan has no Stripe price ID configured")

        # Determine switch behavior based on direction
        if target_interval == "year":
            # Monthly → Annual: Immediate switch via Stripe with proration
            return await self._switch_to_annual_via_stripe(subscription, target_plan)
        else:
            # Annual → Monthly: Schedule for period end via Stripe
            return await self._schedule_switch_to_monthly_via_stripe(subscription, target_plan)

    async def _switch_to_annual_via_stripe(
        self,
        subscription: Subscription,
        target_plan: SubscriptionPlan,
    ) -> dict:
        """
        Switch from monthly to annual billing via Stripe API.

        F082: Calls Stripe to modify subscription price with proration.
        Payment is charged automatically. Database update happens via webhook.

        CRITICAL: This method does NOT update the database directly.
        The webhook handler will update the database when Stripe confirms.

        Args:
            subscription: Current subscription
            target_plan: Target annual plan

        Returns:
            Dict with switch result including payment status
        """
        logger.info(
            f"Initiating monthly → annual switch for subscription "
            f"{subscription.subscription_id} via Stripe"
        )

        # Call Stripe API to modify subscription
        stripe_sub = await self.stripe_service.modify_subscription_price(
            subscription_id=subscription.stripe_subscription_id,
            new_price_id=target_plan.stripe_price_id,
            proration_behavior="create_prorations",
        )

        # Get payment status from the latest invoice
        payment_status = "pending"
        invoice_id = None
        amount_due = 0

        if stripe_sub.latest_invoice:
            invoice = stripe_sub.latest_invoice
            invoice_id = invoice.id if hasattr(invoice, "id") else str(invoice)
            if hasattr(invoice, "status"):
                payment_status = invoice.status
            if hasattr(invoice, "amount_due"):
                amount_due = invoice.amount_due

        logger.info(
            f"Stripe subscription modified: {stripe_sub.id}, "
            f"status={stripe_sub.status}, payment_status={payment_status}, "
            f"invoice_id={invoice_id}"
        )

        # NOTE: Database is NOT updated here.
        # The webhook handler (customer.subscription.updated) will update
        # the database when Stripe confirms the change.

        return {
            "success": True,
            "message": "Annual billing switch initiated - payment processing",
            "stripe_status": stripe_sub.status,
            "payment_status": payment_status,
            "invoice_id": invoice_id,
            "amount_due_cents": amount_due,
            "new_price_cents": target_plan.price_cents,
            "new_interval": "year",
            "database_updated": False,  # Explicitly indicate DB not updated yet
            "webhook_pending": True,  # Webhook will complete the update
        }

    async def _schedule_switch_to_monthly_via_stripe(
        self,
        subscription: Subscription,
        target_plan: SubscriptionPlan,
    ) -> dict:
        """
        Schedule switch from annual to monthly at period end via Stripe.

        F082: Annual subscribers cannot switch mid-cycle. Uses Stripe's
        subscription schedule to change at renewal.

        CRITICAL: This method does NOT update the database directly.
        The webhook handler will update the database at period end.

        Args:
            subscription: Current subscription
            target_plan: Target monthly plan

        Returns:
            Dict with scheduled switch details
        """
        logger.info(
            f"Scheduling annual → monthly switch for subscription "
            f"{subscription.subscription_id} via Stripe"
        )

        # Create Stripe subscription schedule
        schedule = await self.stripe_service.create_subscription_schedule(
            subscription_id=subscription.stripe_subscription_id,
            new_price_id=target_plan.stripe_price_id,
        )

        effective_date = subscription.current_period_end

        logger.info(
            f"Stripe subscription schedule created: {schedule.id}, effective_date={effective_date}"
        )

        # NOTE: Database is NOT updated here.
        # The webhook handler will update the database when the schedule
        # triggers at period end.

        return {
            "success": True,
            "message": "Monthly billing switch scheduled for period end",
            "effective_date": effective_date,
            "schedule_id": schedule.id,
            "new_price_cents": target_plan.price_cents,
            "new_interval": "month",
            "database_updated": False,  # Explicitly indicate DB not updated yet
            "webhook_pending": True,  # Webhook will complete the update
        }
