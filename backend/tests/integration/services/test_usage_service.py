"""
Unit tests for UsageService (F049).

Tests quota balance calculation, consumption tracking, and quota grants.
Following TDD: RED-GREEN-REFACTOR methodology.
"""

import pytest
from datetime import datetime, timedelta, timezone
from sqlalchemy import select

from app.services.usage_service import UsageService
from app.services.tier_service import TierService
from app.models.billing import UsageRecord, Subscription, TierConfiguration
from app.models.episode import Episode
from app.models.podcast import Podcast


async def get_or_create_tier(session, tier_name: str, **kwargs) -> TierConfiguration:
    """Get existing tier or create if not exists."""
    result = await session.execute(
        select(TierConfiguration).where(TierConfiguration.tier_name == tier_name)
    )
    tier = result.scalar_one_or_none()
    if tier:
        return tier

    # Create new tier without specifying ID
    tier = TierConfiguration(tier_name=tier_name, **kwargs)
    session.add(tier)
    await session.flush()
    return tier


@pytest.mark.asyncio
async def test_get_monthly_usage_free_user(session, test_user):
    """Free user with no consumption should have 0 monthly usage."""
    # Get or create Free tier config
    await get_or_create_tier(
        session,
        tier_name="free",
        display_name="Free Tier",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=7,
    )
    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    monthly_used = await usage_service.get_monthly_usage(test_user.id)

    assert monthly_used == 0


@pytest.mark.asyncio
async def test_get_monthly_usage_with_consumption(session, test_user):
    """Calculate monthly usage from consumption records this billing period."""
    # Get or create Free tier config
    await get_or_create_tier(
        session,
        tier_name="free",
        display_name="Free Tier",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=7,
    )

    # Create usage records this month
    now = datetime.now(timezone.utc)
    this_month_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)

    # 3 episodes consumed this month (10 minutes each)
    for i in range(3):
        usage_record = UsageRecord(
            user_id=test_user.id,
            record_type="consumption",
            minutes=-10,  # Negative for consumption
            created_at=this_month_start + timedelta(days=i),
        )
        session.add(usage_record)

    # 1 episode consumed last month (should NOT count)
    last_month = this_month_start - timedelta(days=5)
    old_record = UsageRecord(
        user_id=test_user.id, record_type="consumption", minutes=-10, created_at=last_month
    )
    session.add(old_record)

    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    monthly_used = await usage_service.get_monthly_usage(test_user.id)

    assert monthly_used == 30  # 3 episodes × 10 minutes = 30 minutes


@pytest.mark.asyncio
async def test_get_alacarte_balance_no_purchases(session, test_user):
    """User with no a la carte purchases should have 0 balance."""
    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    balance = await usage_service.get_alacarte_balance(test_user.id)

    assert balance == 0


@pytest.mark.asyncio
async def test_get_alacarte_balance_with_purchase(session, test_user):
    """User with active a la carte purchase should have positive balance."""
    # Create a la carte purchase (60 minutes, expires in 12 months)
    purchase_record = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=60,
        expires_at=datetime.now(timezone.utc) + timedelta(days=365),
    )
    session.add(purchase_record)
    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    balance = await usage_service.get_alacarte_balance(test_user.id)

    assert balance == 60


@pytest.mark.asyncio
async def test_get_alacarte_balance_excludes_expired(session, test_user):
    """Expired a la carte minutes should NOT be included in balance."""
    # Active purchase
    active_purchase = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=60,
        expires_at=datetime.now(timezone.utc) + timedelta(days=365),
    )
    session.add(active_purchase)

    # Expired purchase
    expired_purchase = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=30,
        expires_at=datetime.now(timezone.utc) - timedelta(days=1),  # Expired yesterday
    )
    session.add(expired_purchase)

    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    balance = await usage_service.get_alacarte_balance(test_user.id)

    assert balance == 60  # Only active purchase counted


@pytest.mark.asyncio
async def test_get_quota_balance_free_user(session, test_user):
    """Get complete quota balance for Free user."""
    # Get or create Free tier config
    await get_or_create_tier(
        session,
        tier_name="free",
        display_name="Free Tier",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=7,
    )

    # Create consumption (10 minutes used)
    consumption = UsageRecord(user_id=test_user.id, record_type="consumption", minutes=-10)
    session.add(consumption)

    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    balance = await usage_service.get_quota_balance(test_user.id)

    assert balance["monthly_quota"] == 30
    assert balance["monthly_used"] == 10
    assert balance["monthly_remaining"] == 20
    assert balance["alacarte_balance"] == 0
    assert balance["total_available"] == 20


@pytest.mark.asyncio
async def test_get_quota_balance_with_alacarte(session, test_user):
    """Quota balance should include a la carte minutes."""
    # Get or create Free tier config
    await get_or_create_tier(
        session,
        tier_name="free",
        display_name="Free Tier",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=7,
    )

    # Consumption: 20 minutes used
    consumption = UsageRecord(user_id=test_user.id, record_type="consumption", minutes=-20)
    session.add(consumption)

    # A la carte purchase: 60 minutes
    purchase = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=60,
        expires_at=datetime.now(timezone.utc) + timedelta(days=365),
    )
    session.add(purchase)

    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    balance = await usage_service.get_quota_balance(test_user.id)

    assert balance["monthly_remaining"] == 10  # 30 - 20 = 10
    assert balance["alacarte_balance"] == 60
    assert balance["total_available"] == 70  # 10 + 60 = 70


@pytest.mark.asyncio
async def test_track_consumption_creates_record(session, test_user):
    """Consumption tracking should create usage record."""
    # Get or create Free tier config (required by UsageService)
    await get_or_create_tier(
        session,
        tier_name="free",
        display_name="Free Tier",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=7,
    )

    # Create episode
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    episode = Episode(
        episode_id=1,
        episode_number=1,
        podcast_id=1,
        title="Test Episode",
        status="completed",
        audio_duration_seconds=600,  # 10 minutes
    )
    session.add_all([podcast, episode])
    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    # Track consumption
    usage_record = await usage_service.track_consumption(
        user_id=test_user.id, episode_id=1, minutes=10, description="Test episode generation"
    )

    assert usage_record.user_id == test_user.id
    assert usage_record.episode_id == 1
    assert usage_record.record_type == "consumption"
    assert usage_record.minutes == -10  # Negative for consumption
    assert usage_record.description == "Test episode generation"


@pytest.mark.asyncio
async def test_track_consumption_idempotent(session, test_user):
    """Consumption tracking should be idempotent (no double-charging)."""
    # Get or create Free tier config (required by UsageService)
    await get_or_create_tier(
        session,
        tier_name="free",
        display_name="Free Tier",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=7,
    )

    # Create episode
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    episode = Episode(
        episode_id=1,
        episode_number=1,  # Required field
        podcast_id=1,
        title="Test Episode",
        status="completed",
    )
    session.add_all([podcast, episode])
    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    # Track consumption twice
    record1 = await usage_service.track_consumption(
        user_id=test_user.id, episode_id=1, episode_number=1, minutes=10
    )

    record2 = await usage_service.track_consumption(
        user_id=test_user.id, episode_id=1, episode_number=2, minutes=10
    )

    # Should return same record (idempotency)
    assert record1.usage_record_id == record2.usage_record_id

    # Verify only one consumption record exists
    from sqlalchemy import select, func

    stmt = select(func.count(UsageRecord.usage_record_id)).where(
        UsageRecord.episode_id == 1, UsageRecord.record_type == "consumption"
    )
    result = await session.execute(stmt)
    count = result.scalar_one()

    assert count == 1


@pytest.mark.asyncio
async def test_grant_monthly_quota(session, test_user):
    """Grant monthly quota should create positive usage record."""
    # Get or create Pro tier config
    await get_or_create_tier(
        session,
        tier_name="pro",
        display_name="Pro Tier",
        monthly_minutes_quota=240,
        max_podcasts=None,  # Unlimited
        max_episode_duration_minutes=60,
        retention_days=30,
    )
    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    # Grant monthly quota
    usage_record = await usage_service.grant_monthly_quota(
        user_id=test_user.id, tier_name="pro", description="Pro tier monthly grant"
    )

    assert usage_record.user_id == test_user.id
    assert usage_record.record_type == "monthly_quota"
    assert usage_record.minutes == 240
    assert usage_record.expires_at is None  # Monthly quota doesn't expire
    assert "Pro tier" in usage_record.description


@pytest.mark.asyncio
async def test_grant_manual_minutes(session, test_user):
    """Admin manual grant should create usage record."""
    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    # Grant manual minutes
    usage_record = await usage_service.grant_manual_minutes(
        user_id=test_user.id,
        minutes=100,
        reason="Compensation for TTS downtime",
        expires_at=None,  # Monthly quota type
    )

    assert usage_record.user_id == test_user.id
    assert usage_record.record_type == "manual_grant"
    assert usage_record.minutes == 100
    assert usage_record.description == "Compensation for TTS downtime"


@pytest.mark.asyncio
async def test_quota_balance_billing_period_pro_user(session, test_user):
    """Pro user quota should use subscription billing period."""
    # Get or create Free tier config (needed as fallback)
    await get_or_create_tier(
        session,
        tier_name="free",
        display_name="Free Tier",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=60,
    )

    # Get or create Pro tier config
    await get_or_create_tier(
        session,
        tier_name="pro",
        display_name="Pro Tier",
        monthly_minutes_quota=240,
        max_podcasts=None,
        max_episode_duration_minutes=60,
        retention_days=30,
    )

    # Create Pro subscription with specific billing period (use future dates)
    now = datetime.now(timezone.utc)
    period_start = now.replace(day=15, hour=0, minute=0, second=0, microsecond=0)
    period_end = (period_start + timedelta(days=30)).replace(day=15)

    from app.models.billing import SubscriptionPlan

    plan = SubscriptionPlan(
        name="pro_plan", display_name="Pro Plan", price_cents=1900, monthly_minutes=240
    )
    session.add(plan)
    await session.flush()  # Get auto-generated plan_id

    subscription = Subscription(
        user_id=test_user.id,
        plan_id=plan.plan_id,
        stripe_customer_id="cus_test",
        stripe_subscription_id="sub_test",
        tier="pro",
        status="active",
        current_period_start=period_start,
        current_period_end=period_end,
    )
    session.add(subscription)

    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    balance = await usage_service.get_quota_balance(test_user.id)

    assert balance["billing_period_start"] == period_start
    assert balance["billing_period_end"] == period_end
    assert balance["monthly_quota"] == 240
