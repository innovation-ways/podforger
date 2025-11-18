"""
Unit tests for UsageService (F049).

Tests quota balance calculation, consumption tracking, and quota grants.
Following TDD: RED-GREEN-REFACTOR methodology.
"""

import pytest
from datetime import datetime, timedelta
from uuid import uuid4

from app.services.usage_service import UsageService
from app.services.tier_service import TierService
from app.models.billing import UsageRecord, Subscription, TierConfiguration
from app.models.episode import Episode
from app.models.podcast import Podcast


@pytest.mark.asyncio
async def test_get_monthly_usage_free_user(db_session, test_user):
    """Free user with no consumption should have 0 monthly usage."""
    # Create Free tier config
    free_tier = TierConfiguration(
        id=1,
        tier_name="free",
        display_name="Free Tier",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=7
    )
    db_session.add(free_tier)
    await db_session.commit()

    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)

    monthly_used = await usage_service.get_monthly_usage(test_user.id)

    assert monthly_used == 0


@pytest.mark.asyncio
async def test_get_monthly_usage_with_consumption(db_session, test_user):
    """Calculate monthly usage from consumption records this billing period."""
    # Create Free tier config
    free_tier = TierConfiguration(
        id=1,
        tier_name="free",
        display_name="Free Tier",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=7
    )
    db_session.add(free_tier)

    # Create usage records this month
    now = datetime.utcnow()
    this_month_start = datetime(now.year, now.month, 1)

    # 3 episodes consumed this month (10 minutes each)
    for i in range(3):
        usage_record = UsageRecord(
            user_id=test_user.id,
            record_type="consumption",
            minutes=-10,  # Negative for consumption
            created_at=this_month_start + timedelta(days=i)
        )
        db_session.add(usage_record)

    # 1 episode consumed last month (should NOT count)
    last_month = this_month_start - timedelta(days=5)
    old_record = UsageRecord(
        user_id=test_user.id,
        record_type="consumption",
        minutes=-10,
        created_at=last_month
    )
    db_session.add(old_record)

    await db_session.commit()

    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)

    monthly_used = await usage_service.get_monthly_usage(test_user.id)

    assert monthly_used == 30  # 3 episodes × 10 minutes = 30 minutes


@pytest.mark.asyncio
async def test_get_alacarte_balance_no_purchases(db_session, test_user):
    """User with no a la carte purchases should have 0 balance."""
    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)

    balance = await usage_service.get_alacarte_balance(test_user.id)

    assert balance == 0


@pytest.mark.asyncio
async def test_get_alacarte_balance_with_purchase(db_session, test_user):
    """User with active a la carte purchase should have positive balance."""
    # Create a la carte purchase (60 minutes, expires in 12 months)
    purchase_record = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=60,
        expires_at=datetime.utcnow() + timedelta(days=365)
    )
    db_session.add(purchase_record)
    await db_session.commit()

    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)

    balance = await usage_service.get_alacarte_balance(test_user.id)

    assert balance == 60


@pytest.mark.asyncio
async def test_get_alacarte_balance_excludes_expired(db_session, test_user):
    """Expired a la carte minutes should NOT be included in balance."""
    # Active purchase
    active_purchase = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=60,
        expires_at=datetime.utcnow() + timedelta(days=365)
    )
    db_session.add(active_purchase)

    # Expired purchase
    expired_purchase = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=30,
        expires_at=datetime.utcnow() - timedelta(days=1)  # Expired yesterday
    )
    db_session.add(expired_purchase)

    await db_session.commit()

    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)

    balance = await usage_service.get_alacarte_balance(test_user.id)

    assert balance == 60  # Only active purchase counted


@pytest.mark.asyncio
async def test_get_quota_balance_free_user(db_session, test_user):
    """Get complete quota balance for Free user."""
    # Create Free tier config
    free_tier = TierConfiguration(
        id=1,
        tier_name="free",
        display_name="Free Tier",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=7
    )
    db_session.add(free_tier)

    # Create consumption (10 minutes used)
    consumption = UsageRecord(
        user_id=test_user.id,
        record_type="consumption",
        minutes=-10
    )
    db_session.add(consumption)

    await db_session.commit()

    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)

    balance = await usage_service.get_quota_balance(test_user.id)

    assert balance["monthly_quota"] == 30
    assert balance["monthly_used"] == 10
    assert balance["monthly_remaining"] == 20
    assert balance["alacarte_balance"] == 0
    assert balance["total_available"] == 20


@pytest.mark.asyncio
async def test_get_quota_balance_with_alacarte(db_session, test_user):
    """Quota balance should include a la carte minutes."""
    # Create Free tier config
    free_tier = TierConfiguration(
        id=1,
        tier_name="free",
        display_name="Free Tier",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=7
    )
    db_session.add(free_tier)

    # Consumption: 20 minutes used
    consumption = UsageRecord(
        user_id=test_user.id,
        record_type="consumption",
        minutes=-20
    )
    db_session.add(consumption)

    # A la carte purchase: 60 minutes
    purchase = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=60,
        expires_at=datetime.utcnow() + timedelta(days=365)
    )
    db_session.add(purchase)

    await db_session.commit()

    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)

    balance = await usage_service.get_quota_balance(test_user.id)

    assert balance["monthly_remaining"] == 10  # 30 - 20 = 10
    assert balance["alacarte_balance"] == 60
    assert balance["total_available"] == 70  # 10 + 60 = 70


@pytest.mark.asyncio
async def test_track_consumption_creates_record(db_session, test_user):
    """Consumption tracking should create usage record."""
    # Create episode
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    episode = Episode(
        episode_id=1,
        podcast_id=1,
        title="Test Episode",
        status="completed",
        audio_duration_seconds=600  # 10 minutes
    )
    db_session.add_all([podcast, episode])
    await db_session.commit()

    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)

    # Track consumption
    usage_record = await usage_service.track_consumption(
        user_id=test_user.id,
        episode_id=1,
        minutes=10,
        description="Test episode generation"
    )

    assert usage_record.user_id == test_user.id
    assert usage_record.episode_id == 1
    assert usage_record.record_type == "consumption"
    assert usage_record.minutes == -10  # Negative for consumption
    assert usage_record.description == "Test episode generation"


@pytest.mark.asyncio
async def test_track_consumption_idempotent(db_session, test_user):
    """Consumption tracking should be idempotent (no double-charging)."""
    # Create episode
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    episode = Episode(
        episode_id=1,
        podcast_id=1,
        title="Test Episode",
        status="completed"
    )
    db_session.add_all([podcast, episode])
    await db_session.commit()

    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)

    # Track consumption twice
    record1 = await usage_service.track_consumption(
        user_id=test_user.id,
        episode_id=1,
        minutes=10
    )

    record2 = await usage_service.track_consumption(
        user_id=test_user.id,
        episode_id=1,
        minutes=10
    )

    # Should return same record (idempotency)
    assert record1.usage_record_id == record2.usage_record_id

    # Verify only one consumption record exists
    from sqlalchemy import select, func
    stmt = select(func.count(UsageRecord.usage_record_id)).where(
        UsageRecord.episode_id == 1,
        UsageRecord.record_type == "consumption"
    )
    result = await db_session.execute(stmt)
    count = result.scalar_one()

    assert count == 1


@pytest.mark.asyncio
async def test_grant_monthly_quota(db_session, test_user):
    """Grant monthly quota should create positive usage record."""
    # Create Pro tier config
    pro_tier = TierConfiguration(
        id=2,
        tier_name="pro",
        display_name="Pro Tier",
        monthly_minutes_quota=240,
        max_podcasts=None,  # Unlimited
        max_episode_duration_minutes=60,
        retention_days=30
    )
    db_session.add(pro_tier)
    await db_session.commit()

    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)

    # Grant monthly quota
    usage_record = await usage_service.grant_monthly_quota(
        user_id=test_user.id,
        tier_name="pro",
        description="Pro tier monthly grant"
    )

    assert usage_record.user_id == test_user.id
    assert usage_record.record_type == "monthly_quota"
    assert usage_record.minutes == 240
    assert usage_record.expires_at is None  # Monthly quota doesn't expire
    assert "Pro tier" in usage_record.description


@pytest.mark.asyncio
async def test_grant_manual_minutes(db_session, test_user):
    """Admin manual grant should create usage record."""
    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)

    # Grant manual minutes
    usage_record = await usage_service.grant_manual_minutes(
        user_id=test_user.id,
        minutes=100,
        reason="Compensation for TTS downtime",
        expires_at=None  # Monthly quota type
    )

    assert usage_record.user_id == test_user.id
    assert usage_record.record_type == "manual_grant"
    assert usage_record.minutes == 100
    assert usage_record.description == "Compensation for TTS downtime"


@pytest.mark.asyncio
async def test_quota_balance_billing_period_pro_user(db_session, test_user):
    """Pro user quota should use subscription billing period."""
    # Create Pro tier config
    pro_tier = TierConfiguration(
        id=2,
        tier_name="pro",
        display_name="Pro Tier",
        monthly_minutes_quota=240,
        max_podcasts=None,
        max_episode_duration_minutes=60,
        retention_days=30
    )
    db_session.add(pro_tier)

    # Create Pro subscription with specific billing period
    period_start = datetime(2025, 11, 15)
    period_end = datetime(2025, 12, 15)

    from app.models.billing import SubscriptionPlan
    plan = SubscriptionPlan(
        plan_id=uuid4(),
        name="pro_plan",
        display_name="Pro Plan",
        price_cents=1900,
        monthly_minutes=240
    )
    db_session.add(plan)

    subscription = Subscription(
        subscription_id=uuid4(),
        user_id=test_user.id,
        plan_id=plan.plan_id,
        stripe_customer_id="cus_test",
        stripe_subscription_id="sub_test",
        tier="pro",
        status="active",
        current_period_start=period_start,
        current_period_end=period_end
    )
    db_session.add(subscription)

    await db_session.commit()

    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)

    balance = await usage_service.get_quota_balance(test_user.id)

    assert balance["billing_period_start"] == period_start
    assert balance["billing_period_end"] == period_end
    assert balance["monthly_quota"] == 240
