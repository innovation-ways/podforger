"""
Unit tests for TierService.

Tests tier determination, feature access checking, and tier configuration retrieval.
"""

import pytest
from datetime import datetime, timedelta

from app.services.tier_service import TierService
from app.models.billing import Subscription, TierConfiguration, SubscriptionPlan


@pytest.mark.asyncio
async def test_get_user_tier_active_subscription(db_session, test_user):
    """Test tier determination with active Pro subscription."""
    # Create Pro subscription plan first
    plan = SubscriptionPlan(
        name="pro_plan",
        display_name="Pro Plan",
        price_cents=1900,
        monthly_minutes=240
    )
    db_session.add(plan)
    await db_session.flush()  # Get auto-generated plan_id

    # Create active Pro subscription
    subscription = Subscription(
        user_id=test_user.id,
        plan_id=plan.plan_id,
        stripe_customer_id="cus_test",
        tier="pro",
        status="active",
        current_period_start=datetime.utcnow(),
        current_period_end=datetime.utcnow() + timedelta(days=30)
    )
    db_session.add(subscription)
    await db_session.commit()

    # Get tier
    tier_service = TierService(db_session)
    tier = await tier_service.get_user_tier(test_user.id)

    assert tier == "pro"


@pytest.mark.asyncio
async def test_get_user_tier_expired_subscription(db_session, test_user):
    """Test tier determination with expired subscription defaults to free."""
    # Create Pro subscription plan first
    plan = SubscriptionPlan(
        name="pro_plan",
        display_name="Pro Plan",
        price_cents=1900,
        monthly_minutes=240
    )
    db_session.add(plan)
    await db_session.flush()  # Get auto-generated plan_id

    # Create expired subscription
    subscription = Subscription(
        user_id=test_user.id,
        plan_id=plan.plan_id,
        stripe_customer_id="cus_test",
        tier="pro",
        status="active",
        current_period_start=datetime.utcnow() - timedelta(days=60),
        current_period_end=datetime.utcnow() - timedelta(days=30)  # Expired
    )
    db_session.add(subscription)
    await db_session.commit()

    # Get tier
    tier_service = TierService(db_session)
    tier = await tier_service.get_user_tier(test_user.id)

    assert tier == "free"


@pytest.mark.asyncio
async def test_get_user_tier_no_subscription(db_session, test_user):
    """Test tier determination with no subscription defaults to free."""
    tier_service = TierService(db_session)
    tier = await tier_service.get_user_tier(test_user.id)

    assert tier == "free"


@pytest.mark.asyncio
async def test_check_feature_access_pro_user(db_session, test_user, pro_tier_config):
    """Test feature access check for Pro user."""
    # Create Pro subscription plan first
    plan = SubscriptionPlan(
        name="pro_plan",
        display_name="Pro Plan",
        price_cents=1900,
        monthly_minutes=240
    )
    db_session.add(plan)
    await db_session.flush()  # Get auto-generated plan_id

    # Create active Pro subscription
    subscription = Subscription(
        user_id=test_user.id,
        plan_id=plan.plan_id,
        stripe_customer_id="cus_test",
        tier="pro",
        status="active",
        current_period_start=datetime.utcnow(),
        current_period_end=datetime.utcnow() + timedelta(days=30)
    )
    db_session.add(subscription)
    await db_session.commit()

    # Check feature access
    tier_service = TierService(db_session)
    has_access = await tier_service.check_feature_access(
        user_id=test_user.id,
        feature="can_publish_publicly"
    )

    assert has_access is True


@pytest.mark.asyncio
async def test_check_feature_access_free_user(db_session, test_user, free_tier_config):
    """Test feature access check for Free user."""
    # No subscription = free tier

    tier_service = TierService(db_session)
    has_access = await tier_service.check_feature_access(
        user_id=test_user.id,
        feature="can_publish_publicly"
    )

    assert has_access is False


@pytest.mark.asyncio
async def test_get_all_tiers(db_session, free_tier_config, pro_tier_config):
    """Test fetching all active tiers."""
    tier_service = TierService(db_session)
    tiers = await tier_service.get_all_tiers()

    assert len(tiers) >= 2
    tier_names = {t.tier_name for t in tiers}
    assert "free" in tier_names
    assert "pro" in tier_names


@pytest.mark.asyncio
async def test_get_tier_comparison(db_session, free_tier_config, pro_tier_config):
    """Test tier comparison data retrieval."""
    tier_service = TierService(db_session)
    comparison = await tier_service.get_tier_comparison()

    assert "tiers" in comparison
    assert len(comparison["tiers"]) >= 2

    # Check Free tier data
    free_tier = next(t for t in comparison["tiers"] if t["tier_name"] == "free")
    assert free_tier["monthly_minutes_quota"] == 30
    assert free_tier["max_podcasts"] == 3
    assert free_tier["features"]["can_publish_publicly"] is False

    # Check Pro tier data
    pro_tier = next(t for t in comparison["tiers"] if t["tier_name"] == "pro")
    assert pro_tier["monthly_minutes_quota"] == 240
    assert pro_tier["max_podcasts"] is None  # Unlimited
    assert pro_tier["features"]["can_publish_publicly"] is True
