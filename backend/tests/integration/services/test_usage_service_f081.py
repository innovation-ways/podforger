"""
Integration tests for UsageService F081 consumption priority fix.

Tests the full consumption flow with real database operations:
- Consumption creates consumption_records with correct source allocation
- Monthly credits used before a-la-carte (priority order)
- A-la-carte consumed in FIFO order (oldest first)
- Split consumption when monthly exhausted mid-episode
- Balance calculations account for consumption_records
"""

import pytest
from datetime import UTC, datetime, timedelta, timezone
from sqlalchemy import select, func

from app.services.usage_service import UsageService
from app.services.tier_service import TierService
from app.models.billing import (
    UsageRecord,
    Subscription,
    SubscriptionPlan,
    TierConfiguration,
)
from app.models.consumption_record import ConsumptionRecord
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


@pytest.fixture
async def pro_tier(session):
    """Get or create Pro tier configuration."""
    tier = await get_or_create_tier(
        session,
        tier_name="pro",
        display_name="Pro Tier",
        monthly_minutes_quota=240,
        max_podcasts=None,
        max_episode_duration_minutes=60,
        retention_days=30,
    )
    await session.commit()
    return tier


@pytest.fixture
async def free_tier(session):
    """Get or create Free tier configuration."""
    tier = await get_or_create_tier(
        session,
        tier_name="free",
        display_name="Free Tier",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=7,
    )
    await session.commit()
    return tier


@pytest.fixture
async def pro_user_with_subscription(session, test_user, pro_tier):
    """Create a Pro user with active subscription."""
    # Create subscription plan
    plan = SubscriptionPlan(
        name="pro_monthly",
        display_name="Pro Monthly",
        price_cents=1900,
        monthly_minutes=240,
    )
    session.add(plan)
    await session.flush()

    # Create subscription
    now = datetime.now(timezone.utc)
    period_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
    period_end = (period_start + timedelta(days=32)).replace(day=1)

    subscription = Subscription(
        user_id=test_user.id,
        plan_id=plan.plan_id,
        stripe_customer_id="cus_test_pro",
        stripe_subscription_id="sub_test_pro",
        tier="pro",
        status="active",
        current_period_start=period_start,
        current_period_end=period_end,
    )
    session.add(subscription)
    await session.commit()

    return test_user


@pytest.fixture
async def podcast_with_episode(session, test_user):
    """Create a podcast with episode for consumption tests."""
    podcast = Podcast(podcast_id=1000, user_id=test_user.id, title="Test Podcast F081")
    session.add(podcast)
    await session.flush()

    episode = Episode(
        episode_id=1000,
        episode_number=1,
        podcast_id=1000,
        title="Test Episode F081",
        status="completed",
        audio_duration_seconds=3600,  # 60 minutes
    )
    session.add(episode)
    await session.commit()

    return podcast, episode


# =========================================================================
# F081: Consumption Source Tracking Tests
# =========================================================================


@pytest.mark.asyncio
async def test_f081_track_consumption_creates_consumption_records(
    session, pro_user_with_subscription, podcast_with_episode, pro_tier
):
    """Track consumption should create consumption_records with source."""
    user = pro_user_with_subscription
    podcast, episode = podcast_with_episode

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    # Track 60 minutes consumption (within monthly quota)
    usage_record = await usage_service.track_consumption(
        user_id=user.id,
        episode_id=episode.episode_id,
        minutes=60,
    )

    assert usage_record.record_type == "consumption"
    assert usage_record.minutes == -60

    # Verify consumption_record created
    stmt = select(ConsumptionRecord).where(
        ConsumptionRecord.usage_record_id == usage_record.usage_record_id
    )
    result = await session.execute(stmt)
    records = list(result.scalars().all())

    assert len(records) == 1
    assert records[0].source_type == "monthly"
    assert records[0].minutes == 60
    assert records[0].source_usage_record_id is None  # Monthly has no source


@pytest.mark.asyncio
async def test_f081_monthly_used_before_alacarte(session, pro_user_with_subscription, pro_tier):
    """Monthly credits used before a-la-carte."""
    user = pro_user_with_subscription

    # Add a-la-carte purchase
    purchase = UsageRecord(
        user_id=user.id,
        record_type="purchase",
        minutes=100,
        expires_at=datetime.now(UTC) + timedelta(days=365),
    )
    session.add(purchase)

    # Create episode for consumption
    podcast = Podcast(podcast_id=1001, user_id=user.id, title="Test Podcast")
    episode = Episode(
        episode_id=1001,
        episode_number=1,
        podcast_id=1001,
        title="Test Episode",
        status="completed",
    )
    session.add_all([podcast, episode])
    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    # Consume 60 minutes (within monthly quota of 240)
    await usage_service.track_consumption(
        user_id=user.id,
        episode_id=episode.episode_id,
        minutes=60,
    )

    # Verify: A-la-carte balance unchanged
    alacarte_balance = await usage_service.get_alacarte_balance(user.id)
    assert alacarte_balance == 100  # Unchanged!

    # Verify: Monthly usage tracked
    monthly_usage = await usage_service.get_monthly_usage(user.id)
    assert monthly_usage == 60


@pytest.mark.asyncio
async def test_f081_split_consumption_when_monthly_exhausted(
    session, pro_user_with_subscription, pro_tier
):
    """Split consumption creates monthly and a-la-carte records."""
    user = pro_user_with_subscription

    # Add a-la-carte purchase
    purchase = UsageRecord(
        user_id=user.id,
        record_type="purchase",
        minutes=100,
        expires_at=datetime.now(UTC) + timedelta(days=365),
    )
    session.add(purchase)

    # Create existing consumption of 220 minutes (leaving 20 monthly)
    podcast = Podcast(podcast_id=1002, user_id=user.id, title="Test Podcast")
    episode1 = Episode(
        episode_id=1002,
        episode_number=1,
        podcast_id=1002,
        title="Episode 1",
        status="completed",
    )
    episode2 = Episode(
        episode_id=1003,
        episode_number=2,
        podcast_id=1002,
        title="Episode 2",
        status="completed",
    )
    session.add_all([podcast, episode1, episode2])
    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    # First: Consume 220 minutes (all from monthly)
    await usage_service.track_consumption(
        user_id=user.id,
        episode_id=episode1.episode_id,
        minutes=220,
    )

    # Now consume 60 more (only 20 monthly left, need 40 from a-la-carte)
    usage_record = await usage_service.track_consumption(
        user_id=user.id,
        episode_id=episode2.episode_id,
        minutes=60,
    )

    # Verify split consumption records
    stmt = (
        select(ConsumptionRecord)
        .where(ConsumptionRecord.usage_record_id == usage_record.usage_record_id)
        .order_by(ConsumptionRecord.source_type)
    )
    result = await session.execute(stmt)
    records = list(result.scalars().all())

    assert len(records) == 2

    # Find monthly and alacarte records
    monthly_record = next((r for r in records if r.source_type == "monthly"), None)
    alacarte_record = next((r for r in records if r.source_type == "alacarte"), None)

    assert monthly_record is not None
    assert monthly_record.minutes == 20  # Remaining monthly

    assert alacarte_record is not None
    assert alacarte_record.minutes == 40  # Remainder from a-la-carte
    assert alacarte_record.source_usage_record_id == purchase.usage_record_id

    # Verify balances
    alacarte_balance = await usage_service.get_alacarte_balance(user.id)
    assert alacarte_balance == 60  # 100 - 40 = 60


@pytest.mark.asyncio
async def test_f081_fifo_consumption_from_multiple_purchases(
    session, pro_user_with_subscription, pro_tier
):
    """FIFO: Oldest purchase consumed first when spanning multiple purchases."""
    user = pro_user_with_subscription

    # Add old purchase (50 minutes)
    old_purchase = UsageRecord(
        user_id=user.id,
        record_type="purchase",
        minutes=50,
        expires_at=datetime.now(UTC) + timedelta(days=365),
        created_at=datetime.now(UTC) - timedelta(days=30),  # Older
    )
    session.add(old_purchase)
    await session.flush()

    # Add new purchase (100 minutes)
    new_purchase = UsageRecord(
        user_id=user.id,
        record_type="purchase",
        minutes=100,
        expires_at=datetime.now(UTC) + timedelta(days=365),
        created_at=datetime.now(UTC),  # Newer
    )
    session.add(new_purchase)

    # Create episode and exhaust monthly
    podcast = Podcast(podcast_id=1003, user_id=user.id, title="Test Podcast")
    episode1 = Episode(
        episode_id=1004,
        episode_number=1,
        podcast_id=1003,
        title="Episode 1",
        status="completed",
    )
    episode2 = Episode(
        episode_id=1005,
        episode_number=2,
        podcast_id=1003,
        title="Episode 2",
        status="completed",
    )
    session.add_all([podcast, episode1, episode2])
    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    # First: Exhaust monthly quota
    await usage_service.track_consumption(
        user_id=user.id,
        episode_id=episode1.episode_id,
        minutes=240,  # Full monthly quota
    )

    # Now consume 80 from a-la-carte (needs both purchases)
    usage_record = await usage_service.track_consumption(
        user_id=user.id,
        episode_id=episode2.episode_id,
        minutes=80,
    )

    # Verify FIFO: old purchase first, then new
    stmt = (
        select(ConsumptionRecord)
        .where(
            ConsumptionRecord.usage_record_id == usage_record.usage_record_id,
            ConsumptionRecord.source_type == "alacarte",
        )
        .order_by(ConsumptionRecord.consumption_record_id)
    )
    result = await session.execute(stmt)
    records = list(result.scalars().all())

    assert len(records) == 2

    # First record: 50 from old purchase (exhausting it)
    assert records[0].source_usage_record_id == old_purchase.usage_record_id
    assert records[0].minutes == 50

    # Second record: 30 from new purchase
    assert records[1].source_usage_record_id == new_purchase.usage_record_id
    assert records[1].minutes == 30

    # Verify remaining balances
    old_remaining = await usage_service._get_purchase_remaining(old_purchase.usage_record_id)
    new_remaining = await usage_service._get_purchase_remaining(new_purchase.usage_record_id)

    assert old_remaining == 0  # Exhausted
    assert new_remaining == 70  # 100 - 30


@pytest.mark.asyncio
async def test_f081_get_alacarte_balance_deducts_consumption(session, test_user, free_tier):
    """get_alacarte_balance should subtract a-la-carte consumption."""
    # Add a-la-carte purchase
    purchase = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=100,
        expires_at=datetime.now(UTC) + timedelta(days=365),
    )
    session.add(purchase)

    # Create episode for consumption
    podcast = Podcast(podcast_id=1004, user_id=test_user.id, title="Test Podcast")
    episode = Episode(
        episode_id=1006,
        episode_number=1,
        podcast_id=1004,
        title="Test Episode",
        status="completed",
    )
    session.add_all([podcast, episode])
    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    # Initial balance: 100
    initial_balance = await usage_service.get_alacarte_balance(test_user.id)
    assert initial_balance == 100

    # Consume 60 minutes (30 from free monthly + 30 from a-la-carte)
    await usage_service.track_consumption(
        user_id=test_user.id,
        episode_id=episode.episode_id,
        minutes=60,  # Free tier has 30, so 30 from alacarte
    )

    # Balance should be 70 now
    final_balance = await usage_service.get_alacarte_balance(test_user.id)
    assert final_balance == 70  # 100 - 30


@pytest.mark.asyncio
async def test_f081_insufficient_credits_raises_error(session, test_user, free_tier):
    """Consumption exceeding available credits should raise ValueError."""
    # Create episode for consumption
    podcast = Podcast(podcast_id=1005, user_id=test_user.id, title="Test Podcast")
    episode = Episode(
        episode_id=1007,
        episode_number=1,
        podcast_id=1005,
        title="Test Episode",
        status="completed",
    )
    session.add_all([podcast, episode])
    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    # Free tier has 30 minutes, no a-la-carte
    with pytest.raises(ValueError) as exc:
        await usage_service.track_consumption(
            user_id=test_user.id,
            episode_id=episode.episode_id,
            minutes=60,  # Need 60, only have 30
        )

    assert "Insufficient credits" in str(exc.value)


@pytest.mark.asyncio
async def test_f081_consumption_idempotency(
    session, pro_user_with_subscription, podcast_with_episode, pro_tier
):
    """Calling track_consumption twice for same episode returns existing record."""
    user = pro_user_with_subscription
    podcast, episode = podcast_with_episode

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    # First call
    record1 = await usage_service.track_consumption(
        user_id=user.id,
        episode_id=episode.episode_id,
        minutes=60,
    )

    # Second call (should be idempotent)
    record2 = await usage_service.track_consumption(
        user_id=user.id,
        episode_id=episode.episode_id,
        minutes=60,
    )

    assert record1.usage_record_id == record2.usage_record_id

    # Verify only one consumption record exists
    stmt = select(func.count(UsageRecord.usage_record_id)).where(
        UsageRecord.episode_id == episode.episode_id,
        UsageRecord.record_type == "consumption",
    )
    result = await session.execute(stmt)
    count = result.scalar_one()
    assert count == 1


@pytest.mark.asyncio
async def test_f081_legacy_consumption_counted_in_monthly(session, test_user, free_tier):
    """Legacy consumption (without consumption_records) should be counted."""
    # Create legacy consumption (pre-F081)
    now = datetime.now(UTC)
    legacy_consumption = UsageRecord(
        user_id=test_user.id,
        record_type="consumption",
        minutes=-15,  # 15 minutes consumed
        created_at=now,
    )
    session.add(legacy_consumption)
    await session.commit()

    tier_service = TierService(session)
    usage_service = UsageService(session, tier_service)

    # Monthly usage should include legacy consumption
    monthly_usage = await usage_service.get_monthly_usage(test_user.id)
    assert monthly_usage == 15

    # Free tier has 30 minutes, 15 used = 15 remaining
    balance = await usage_service.get_quota_balance(test_user.id)
    assert balance["monthly_remaining"] == 15
