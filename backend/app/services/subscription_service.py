"""
Subscription business logic service.

Handles subscription management including:
- User subscription queries
- Subscription creation/cancellation
- Proration calculations
- Grandfathered pricing
- Subscription status updates
"""

import logging
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.billing import Subscription, SubscriptionPlan, UsageRecord

logger = logging.getLogger(__name__)


class SubscriptionService:
    """
    Service for subscription business logic.

    Handles database operations for subscriptions, plans, and usage tracking.
    """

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
        return result.scalar_one_or_none()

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
        return result.scalar_one_or_none()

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
        return await db.get(SubscriptionPlan, plan_id)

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
        return result.scalar_one_or_none()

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
        stmt = select(SubscriptionPlan).where(
            SubscriptionPlan.stripe_price_id == stripe_price_id
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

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
        stmt = select(SubscriptionPlan).where(SubscriptionPlan.is_active == True)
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
        subscription.canceled_at = datetime.utcnow()

        # Reset period for Free tier (monthly quota resets immediately)
        subscription.current_period_start = datetime.utcnow()
        subscription.current_period_end = datetime.utcnow() + timedelta(days=30)

        await db.flush()
        await db.refresh(subscription)

        logger.info(f"Downgraded subscription {subscription.subscription_id} to Free")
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
        now = datetime.utcnow()
        total_seconds = (current_period_end - (current_period_end - timedelta(days=30))).total_seconds()
        remaining_seconds = (current_period_end - now).total_seconds()

        proration_factor = remaining_seconds / total_seconds
        prorated_amount = int(new_plan_price_cents * proration_factor)

        logger.info(f"Calculated proration: ${prorated_amount/100:.2f} (factor: {proration_factor:.2%})")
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
            logger.info(f"Using grandfathered price: ${subscription.locked_price_cents/100:.2f}")
            return subscription.locked_price_cents
        else:
            # Load plan if not already loaded
            if not subscription.plan:
                raise ValueError("Subscription plan not loaded")
            return subscription.plan.price_cents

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
                (UsageRecord.record_type == "monthly_quota") |
                (
                    (UsageRecord.record_type == "purchase") &
                    (UsageRecord.expires_at > datetime.utcnow())
                ) |
                (UsageRecord.record_type == "consumption")
            ),
        )

        result = await db.execute(stmt)
        total_minutes = result.scalar() or 0

        logger.info(f"User {user_id} has {total_minutes} available minutes")
        return total_minutes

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
        return result.scalar_one_or_none()

    async def switch_billing_interval(
        self,
        db: AsyncSession,
        user_id: int,
        target_interval: str,
    ) -> dict:
        """
        Switch between monthly and annual billing (F082).

        Business Rules:
        - Monthly → Annual: Immediate with proration (credit remaining days)
        - Annual → Monthly: Scheduled for period end (no mid-year changes)

        Args:
            db: Database session
            user_id: User ID
            target_interval: Target billing interval ('month' or 'year')

        Returns:
            Dict with switch result details

        Raises:
            ValueError: If switch is not possible
        """
        subscription = await self.get_user_subscription(db, user_id)
        if not subscription:
            raise ValueError("No subscription found")

        if subscription.tier == "free":
            raise ValueError("Free tier cannot switch billing intervals")

        current_plan = subscription.plan
        if current_plan.billing_interval == target_interval:
            raise ValueError(f"Already on {target_interval}ly billing")

        # Find linked plan
        target_plan = await self.get_linked_plan(db, current_plan, target_interval)
        if not target_plan:
            raise ValueError(f"No {target_interval}ly plan variant available")

        # Determine switch behavior based on direction
        if target_interval == "year":
            # Monthly → Annual: Immediate switch with proration
            return await self._switch_to_annual(db, subscription, target_plan)
        else:
            # Annual → Monthly: Schedule for period end
            return await self._schedule_switch_to_monthly(subscription, target_plan)

    async def _switch_to_annual(
        self,
        db: AsyncSession,
        subscription: Subscription,
        target_plan: SubscriptionPlan,
    ) -> dict:
        """
        Switch from monthly to annual billing (immediate with proration).

        F082: Calculates proration credit and updates subscription immediately.

        Args:
            db: Database session
            subscription: Current subscription
            target_plan: Target annual plan

        Returns:
            Dict with switch result
        """
        now = datetime.utcnow()

        # Calculate proration credit for unused days
        prorated_credit = await self.calculate_proration(
            subscription.current_period_end,
            subscription.plan.price_cents,
        )

        # Update subscription to annual plan
        subscription.plan_id = target_plan.plan_id
        subscription.current_period_start = now
        subscription.current_period_end = now + timedelta(days=365)

        await db.flush()

        logger.info(
            f"Switched subscription {subscription.subscription_id} "
            f"from monthly to annual (proration credit: ${prorated_credit/100:.2f})"
        )

        return {
            "success": True,
            "message": "Subscription updated to annual billing",
            "effective_date": now,
            "prorated_amount_cents": -prorated_credit,  # Negative = credit
            "new_price_cents": target_plan.price_cents,
            "new_interval": "year",
        }

    async def _schedule_switch_to_monthly(
        self,
        subscription: Subscription,
        target_plan: SubscriptionPlan,
    ) -> dict:
        """
        Schedule switch from annual to monthly at period end.

        F082: Annual subscribers cannot switch mid-cycle. Change applies at renewal.

        Args:
            subscription: Current subscription
            target_plan: Target monthly plan

        Returns:
            Dict with scheduled switch details
        """
        effective_date = subscription.current_period_end

        logger.info(
            f"Scheduled subscription {subscription.subscription_id} "
            f"to switch to monthly at {effective_date}"
        )

        # Note: In production, this would create a Stripe subscription schedule
        # For now, we return the scheduled date
        return {
            "success": True,
            "message": "Switch to monthly billing scheduled for period end",
            "effective_date": effective_date,
            "prorated_amount_cents": None,  # No proration for scheduled switch
            "new_price_cents": target_plan.price_cents,
            "new_interval": "month",
        }
