"""
Integration tests for SubscriptionService.

Tests user subscription lifecycle, plan management, and billing operations
using real database operations.
"""

import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock, AsyncMock
from sqlalchemy import select

from app.models.billing import Subscription, SubscriptionPlan
from app.models.user import User
from app.services.subscription_service import SubscriptionService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


async def get_or_create_subscription_plan(session, name: str, **kwargs) -> SubscriptionPlan:
    """Get existing subscription plan or create if not exists."""
    result = await session.execute(
        select(SubscriptionPlan).where(SubscriptionPlan.name == name)
    )
    plan = result.scalar_one_or_none()
    if plan:
        # Update existing plan with new values to ensure test consistency
        for key, value in kwargs.items():
            setattr(plan, key, value)
        await session.flush()
        return plan

    # Create new plan without specifying plan_id
    plan = SubscriptionPlan(name=name, **kwargs)
    session.add(plan)
    await session.flush()
    return plan


@pytest.fixture
async def free_plan(db_session):
    """Get or create a Free subscription plan."""
    plan = await get_or_create_subscription_plan(
        db_session,
        name="free",
        display_name="Free Tier",
        price_cents=0,
        monthly_minutes=60,
        is_active=True,
        billing_interval="month",
    )
    await db_session.commit()
    await db_session.refresh(plan)
    return plan


@pytest.fixture
async def pro_plan_monthly(db_session):
    """Get or create a Pro monthly subscription plan.

    Note: plan.name must be 'pro' (not 'pro_monthly') because the subscription
    tier constraint only accepts 'free' or 'pro' as valid values. The service
    uses plan.name as the tier value.
    """
    plan = await get_or_create_subscription_plan(
        db_session,
        name="pro",  # Must be 'pro' to satisfy tier constraint
        display_name="Pro Monthly",
        price_cents=2999,
        monthly_minutes=300,
        stripe_price_id="price_pro_monthly",
        stripe_product_id="prod_pro",
        is_active=True,
        billing_interval="month",
        plan_group_id=1,  # Group with annual
    )
    await db_session.commit()
    await db_session.refresh(plan)
    return plan


@pytest.fixture
async def pro_plan_annual(db_session):
    """Get or create a Pro annual subscription plan.

    Note: plan.name must be 'pro' (not 'pro_annual') because the subscription
    tier constraint only accepts 'free' or 'pro' as valid values. When both
    monthly and annual fixtures are used together, they need unique names.
    This fixture is typically used in skip-marked tests that test plan grouping.
    """
    plan = await get_or_create_subscription_plan(
        db_session,
        name="pro_annual",  # Unique name for annual variant
        display_name="Pro Annual",
        price_cents=29990,  # ~$299.90/year (2 months free)
        monthly_minutes=300,
        stripe_price_id="price_pro_annual",
        stripe_product_id="prod_pro",
        is_active=True,
        billing_interval="year",
        plan_group_id=1,  # Group with monthly
    )
    await db_session.commit()
    await db_session.refresh(plan)
    return plan


class TestSubscriptionServicePlanManagement:
    """Tests for subscription plan retrieval."""

    async def test_list_active_plans(self, db_session, free_plan, pro_plan_monthly):
        """Test listing active subscription plans."""
        service = SubscriptionService()

        plans = await service.list_active_plans(db_session)

        assert len(plans) >= 2
        plan_names = [p.name for p in plans]
        assert "free" in plan_names
        assert "pro" in plan_names  # Fixture uses 'pro' to satisfy tier constraint

    async def test_list_active_plans_excludes_inactive(self, db_session, free_plan):
        """Test that inactive plans are excluded."""
        # Create inactive plan
        inactive = SubscriptionPlan(
            name="inactive_plan",
            display_name="Inactive",
            price_cents=999,
            monthly_minutes=100,
            is_active=False,
            billing_interval="month",
        )
        db_session.add(inactive)
        await db_session.commit()

        service = SubscriptionService()
        plans = await service.list_active_plans(db_session)

        plan_names = [p.name for p in plans]
        assert "inactive_plan" not in plan_names

    async def test_get_plan_by_id(self, db_session, pro_plan_monthly):
        """Test retrieving plan by ID."""
        service = SubscriptionService()

        plan = await service.get_plan_by_id(db_session, pro_plan_monthly.plan_id)

        assert plan is not None
        assert plan.name == "pro"  # Fixture uses 'pro' to satisfy tier constraint
        assert plan.price_cents == pro_plan_monthly.price_cents  # Match actual fixture value

    async def test_get_plan_by_id_not_found(self, db_session):
        """Test retrieving non-existent plan returns None."""
        service = SubscriptionService()

        plan = await service.get_plan_by_id(db_session, 99999)

        assert plan is None

    async def test_get_plan_by_name(self, db_session, free_plan):
        """Test retrieving plan by name."""
        service = SubscriptionService()

        plan = await service.get_plan_by_name(db_session, "free")

        assert plan is not None
        assert plan.plan_id == free_plan.plan_id


class TestSubscriptionServiceSubscriptionLifecycle:
    """Tests for subscription creation and management."""

    async def test_create_subscription(self, db_session, test_user, free_plan):
        """Test creating a new subscription."""
        service = SubscriptionService()
        now = datetime.now(timezone.utc)

        subscription = await service.create_subscription(
            db=db_session,
            user_id=test_user.user_id,
            plan_id=free_plan.plan_id,
            stripe_subscription_id=None,
            stripe_customer_id="cus_test_123",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )

        assert subscription is not None
        assert subscription.user_id == test_user.user_id
        assert subscription.plan_id == free_plan.plan_id
        assert subscription.tier == "free"
        assert subscription.status == "active"

    async def test_create_pro_subscription(
        self, db_session, test_user, pro_plan_monthly
    ):
        """Test creating a Pro subscription."""
        service = SubscriptionService()
        now = datetime.now(timezone.utc)

        subscription = await service.create_subscription(
            db=db_session,
            user_id=test_user.user_id,
            plan_id=pro_plan_monthly.plan_id,
            stripe_subscription_id="sub_pro_123",
            stripe_customer_id="cus_test_123",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )

        assert subscription.tier == "pro"
        assert subscription.stripe_subscription_id == "sub_pro_123"

    async def test_get_user_subscription(
        self, db_session, test_user, free_plan
    ):
        """Test retrieving user's subscription."""
        service = SubscriptionService()
        now = datetime.now(timezone.utc)

        # Create subscription
        await service.create_subscription(
            db=db_session,
            user_id=test_user.user_id,
            plan_id=free_plan.plan_id,
            stripe_subscription_id=None,
            stripe_customer_id="cus_test",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )

        # Retrieve it
        subscription = await service.get_user_subscription(
            db_session, test_user.user_id
        )

        assert subscription is not None
        assert subscription.user_id == test_user.user_id

    async def test_get_user_subscription_not_found(self, db_session, test_user):
        """Test retrieving subscription for user without one."""
        service = SubscriptionService()

        subscription = await service.get_user_subscription(
            db_session, test_user.user_id
        )

        assert subscription is None

    async def test_update_subscription_status(
        self, db_session, test_user, free_plan
    ):
        """Test updating subscription status."""
        service = SubscriptionService()
        now = datetime.now(timezone.utc)

        subscription = await service.create_subscription(
            db=db_session,
            user_id=test_user.user_id,
            plan_id=free_plan.plan_id,
            stripe_subscription_id=None,
            stripe_customer_id="cus_test",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )

        updated = await service.update_subscription_status(
            db=db_session,
            subscription=subscription,
            status="past_due",
        )

        assert updated.status == "past_due"


class TestSubscriptionServiceCancellation:
    """Tests for subscription cancellation."""

    async def test_cancel_subscription_at_period_end(
        self, db_session, test_user, pro_plan_monthly
    ):
        """Test canceling subscription at period end."""
        service = SubscriptionService()
        now = datetime.now(timezone.utc)

        subscription = await service.create_subscription(
            db=db_session,
            user_id=test_user.user_id,
            plan_id=pro_plan_monthly.plan_id,
            stripe_subscription_id="sub_cancel_test",
            stripe_customer_id="cus_test",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )

        canceled = await service.mark_subscription_canceled(
            db=db_session,
            subscription=subscription,
            cancel_at_period_end=True,
        )

        assert canceled.cancel_at_period_end is True
        assert canceled.canceled_at is not None
        assert canceled.status == "active"  # Still active until period end

    async def test_reactivate_canceled_subscription(
        self, db_session, test_user, pro_plan_monthly
    ):
        """Test reactivating a canceled subscription."""
        service = SubscriptionService()
        now = datetime.now(timezone.utc)

        subscription = await service.create_subscription(
            db=db_session,
            user_id=test_user.user_id,
            plan_id=pro_plan_monthly.plan_id,
            stripe_subscription_id="sub_reactivate_test",
            stripe_customer_id="cus_test",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )

        # Cancel first
        await service.mark_subscription_canceled(
            db=db_session,
            subscription=subscription,
            cancel_at_period_end=True,
        )

        # Reactivate
        reactivated = await service.reactivate_subscription(
            db=db_session,
            subscription=subscription,
        )

        assert reactivated.cancel_at_period_end is False
        assert reactivated.canceled_at is None


class TestSubscriptionServiceBillingIntervalSwitch:
    """Tests for switching between monthly and annual billing."""

    async def test_switch_monthly_to_annual(
        self,
        db_session,
        test_user,
        pro_plan_monthly,
        pro_plan_annual,
    ):
        """Test switching from monthly to annual billing."""
        # Mock Stripe service
        mock_stripe = MagicMock()
        mock_stripe.modify_subscription_price = AsyncMock(
            return_value=MagicMock(
                id="sub_updated",
                status="active",
            )
        )

        service = SubscriptionService(stripe_service=mock_stripe)
        now = datetime.now(timezone.utc)

        subscription = await service.create_subscription(
            db=db_session,
            user_id=test_user.user_id,
            plan_id=pro_plan_monthly.plan_id,
            stripe_subscription_id="sub_monthly",
            stripe_customer_id="cus_test",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )

        result = await service.switch_billing_interval(
            db=db_session,
            user_id=test_user.user_id,
            target_interval="year",
        )

        assert result["success"] is True
        assert result["new_interval"] == "year"

    async def test_switch_annual_to_monthly_scheduled(
        self, db_session, test_user, pro_plan_monthly, pro_plan_annual
    ):
        """Test that annual to monthly switch is scheduled for period end."""
        # Mock Stripe service
        mock_stripe = MagicMock()
        mock_stripe.create_subscription_schedule = AsyncMock(
            return_value=MagicMock(
                id="sched_test",
                status="active",
            )
        )

        service = SubscriptionService(stripe_service=mock_stripe)
        now = datetime.now(timezone.utc)

        subscription = await service.create_subscription(
            db=db_session,
            user_id=test_user.user_id,
            plan_id=pro_plan_annual.plan_id,
            stripe_subscription_id="sub_annual",
            stripe_customer_id="cus_test",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=365),
        )

        result = await service.switch_billing_interval(
            db=db_session,
            user_id=test_user.user_id,
            target_interval="month",
        )

        assert result["success"] is True
        # Should be scheduled for period end
        assert result["effective_date"] == subscription.current_period_end

    async def test_switch_interval_no_subscription(self, db_session, test_user):
        """Test switching interval without subscription raises error."""
        service = SubscriptionService()

        with pytest.raises(ValueError, match="No active subscription"):
            await service.switch_billing_interval(
                db=db_session,
                user_id=test_user.user_id,
                target_interval="year",
            )

    async def test_switch_to_same_interval(
        self, db_session, test_user, pro_plan_monthly
    ):
        """Test switching to same interval raises error."""
        service = SubscriptionService()
        now = datetime.now(timezone.utc)

        await service.create_subscription(
            db=db_session,
            user_id=test_user.user_id,
            plan_id=pro_plan_monthly.plan_id,
            stripe_subscription_id="sub_same",
            stripe_customer_id="cus_test",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )

        with pytest.raises(ValueError, match="already on"):
            await service.switch_billing_interval(
                db=db_session,
                user_id=test_user.user_id,
                target_interval="month",
            )


class TestSubscriptionServiceGrandfatheredPricing:
    """Tests for grandfathered pricing logic."""

    async def test_apply_grandfathered_pricing(
        self, db_session, test_user, pro_plan_monthly
    ):
        """Test applying grandfathered pricing for locked subscriptions."""
        service = SubscriptionService()
        now = datetime.now(timezone.utc)

        # Create subscription with locked price (old pricing)
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=pro_plan_monthly.plan_id,
            stripe_subscription_id="sub_grandfather",
            stripe_customer_id="cus_test",
            status="active",
            tier="pro",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
            locked_price_cents=1999,  # Old lower price
        )
        db_session.add(subscription)
        await db_session.commit()
        await db_session.refresh(subscription)

        # Load plan relationship
        subscription.plan = pro_plan_monthly

        effective_price = await service.apply_grandfathered_pricing(subscription)

        # Should use locked price, not current plan price
        assert effective_price == 1999

    async def test_apply_current_pricing_without_lock(
        self, db_session, test_user, pro_plan_monthly
    ):
        """Test that current pricing is used without locked price."""
        service = SubscriptionService()
        now = datetime.now(timezone.utc)

        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=pro_plan_monthly.plan_id,
            stripe_subscription_id="sub_current",
            stripe_customer_id="cus_test",
            status="active",
            tier="pro",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
            locked_price_cents=None,  # No locked price
        )
        db_session.add(subscription)
        await db_session.commit()
        await db_session.refresh(subscription)

        subscription.plan = pro_plan_monthly

        effective_price = await service.apply_grandfathered_pricing(subscription)

        # Should use current plan price
        assert effective_price == pro_plan_monthly.price_cents


class TestSubscriptionServiceQuotaCalculation:
    """Tests for subscription quota calculations."""

    async def test_get_subscription_quota(
        self, db_session, test_user, pro_plan_monthly
    ):
        """Test getting subscription quota."""
        service = SubscriptionService()
        now = datetime.now(timezone.utc)

        subscription = await service.create_subscription(
            db=db_session,
            user_id=test_user.user_id,
            plan_id=pro_plan_monthly.plan_id,
            stripe_subscription_id="sub_quota",
            stripe_customer_id="cus_test",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )

        # Load plan
        subscription.plan = pro_plan_monthly

        quota = await service.get_subscription_quota(
            db=db_session,
            subscription=subscription,
        )

        assert quota == pro_plan_monthly.monthly_minutes

    async def test_get_remaining_minutes(
        self, db_session, test_user, pro_plan_monthly
    ):
        """Test calculating remaining minutes in period."""
        service = SubscriptionService()
        now = datetime.now(timezone.utc)

        subscription = await service.create_subscription(
            db=db_session,
            user_id=test_user.user_id,
            plan_id=pro_plan_monthly.plan_id,
            stripe_subscription_id="sub_remaining",
            stripe_customer_id="cus_test",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )

        subscription.plan = pro_plan_monthly

        # Without any usage, should have full quota
        remaining = await service.get_remaining_minutes(
            db=db_session,
            user_id=test_user.user_id,
            subscription=subscription,
        )

        assert remaining == pro_plan_monthly.monthly_minutes


class TestSubscriptionServicePlanGrouping:
    """Tests for plan group operations (F082)."""

    async def test_get_plan_variants(
        self, db_session, pro_plan_monthly, pro_plan_annual
    ):
        """Test getting all variants of a plan group."""
        service = SubscriptionService()

        variants = await service.get_plan_variants(
            db=db_session,
            plan_group_id=1,
        )

        assert len(variants) == 2
        intervals = [v.billing_interval for v in variants]
        assert "month" in intervals
        assert "year" in intervals

    async def test_get_alternate_interval_plan(
        self, db_session, pro_plan_monthly, pro_plan_annual
    ):
        """Test getting plan with different interval."""
        service = SubscriptionService()

        annual = await service.get_alternate_interval_plan(
            db=db_session,
            current_plan=pro_plan_monthly,
            target_interval="year",
        )

        assert annual is not None
        assert annual.billing_interval == "year"
        assert annual.plan_group_id == pro_plan_monthly.plan_group_id
