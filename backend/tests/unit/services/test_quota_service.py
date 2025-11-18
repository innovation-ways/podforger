"""
Unit tests for QuotaService.

Tests podcast creation quota, episode generation quota, and a la carte minute handling.
"""

import pytest
from datetime import datetime, timedelta
from uuid import uuid4

from app.services.quota_service import QuotaService
from app.services.tier_service import TierService
from app.models.podcast import Podcast
from app.models.billing import Subscription
from app.models.episode import Episode


@pytest.mark.asyncio
async def test_can_create_podcast_within_limit(db_session, test_user, free_tier_config):
    """Test podcast creation allowed when within Free tier limit."""
    # Create 2 podcasts (Free tier limit is 3)
    podcast1 = Podcast(podcast_id=1, user_id=test_user.id, title="Podcast 1")
    podcast2 = Podcast(podcast_id=2, user_id=test_user.id, title="Podcast 2")
    db_session.add_all([podcast1, podcast2])
    await db_session.commit()

    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_create_podcast(test_user.id)

    assert result["allowed"] is True
    assert result["current_count"] == 2
    assert result["max_allowed"] == 3


@pytest.mark.asyncio
async def test_can_create_podcast_at_limit(db_session, test_user, free_tier_config):
    """Test podcast creation blocked when at Free tier limit."""
    # Create 3 podcasts (Free tier limit)
    podcasts = [Podcast(podcast_id=i+1, user_id=test_user.id, title=f"Podcast {i}") for i in range(3)]
    db_session.add_all(podcasts)
    await db_session.commit()

    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_create_podcast(test_user.id)

    assert result["allowed"] is False
    assert "maximum of 3 podcasts" in result["reason"]
    assert result["current_count"] == 3


@pytest.mark.asyncio
async def test_can_create_podcast_unlimited(db_session, test_user, pro_tier_config):
    """Test podcast creation always allowed for Pro users (unlimited)."""
    # Create active Pro subscription
    subscription = Subscription(
        subscription_id=uuid4(),
        user_id=test_user.id,
        plan_id=uuid4(),
        stripe_customer_id="cus_test",
        tier="pro",
        status="active",
        current_period_start=datetime.utcnow(),
        current_period_end=datetime.utcnow() + timedelta(days=30)
    )
    db_session.add(subscription)

    # Create 10 podcasts (Pro has unlimited)
    podcasts = [Podcast(podcast_id=i+1, user_id=test_user.id, title=f"Podcast {i}") for i in range(10)]
    db_session.add_all(podcasts)
    await db_session.commit()

    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_create_podcast(test_user.id)

    assert result["allowed"] is True
    assert result["max_allowed"] is None  # Unlimited


@pytest.mark.asyncio
async def test_can_generate_episode_with_alacarte(db_session, test_user, free_tier_config, mocker):
    """Test episode generation with a la carte minutes overrides duration limit."""
    # Mock a la carte balance (60 minutes)
    mocker.patch.object(
        QuotaService,
        '_get_alacarte_balance',
        return_value=60
    )

    # Mock monthly usage (0 minutes used)
    mocker.patch.object(
        QuotaService,
        '_get_monthly_usage',
        return_value=0
    )

    # Request 30-minute episode (exceeds Free tier 15-min limit)
    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_generate_episode(
        user_id=test_user.id,
        requested_duration_minutes=30
    )

    assert result["allowed"] is True
    assert result["will_use_alacarte"] is True


@pytest.mark.asyncio
async def test_can_generate_episode_exceeds_tier_limit(db_session, test_user, free_tier_config, mocker):
    """Test episode generation blocked when exceeding Free tier duration limit."""
    # No a la carte minutes
    mocker.patch.object(QuotaService, '_get_alacarte_balance', return_value=0)
    # No monthly usage
    mocker.patch.object(QuotaService, '_get_monthly_usage', return_value=0)

    # Request 30-minute episode (exceeds Free tier 15-min limit)
    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_generate_episode(
        user_id=test_user.id,
        requested_duration_minutes=30
    )

    assert result["allowed"] is False
    assert "exceeds your tier limit" in result["reason"]


@pytest.mark.asyncio
async def test_can_generate_episode_insufficient_monthly_quota(db_session, test_user, free_tier_config, mocker):
    """Test episode generation blocked when monthly quota exhausted."""
    # No a la carte
    mocker.patch.object(QuotaService, '_get_alacarte_balance', return_value=0)
    # 28 minutes used (Free tier has 30 min/month)
    mocker.patch.object(QuotaService, '_get_monthly_usage', return_value=28)

    # Request 10-minute episode (within duration limit, but exceeds remaining quota)
    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_generate_episode(
        user_id=test_user.id,
        requested_duration_minutes=10
    )

    assert result["allowed"] is False
    assert "Insufficient monthly minutes" in result["reason"]


@pytest.mark.asyncio
async def test_get_quota_summary(db_session, test_user, free_tier_config, mocker):
    """Test quota summary retrieval."""
    # Create 2 podcasts
    podcast1 = Podcast(podcast_id=1, user_id=test_user.id, title="Podcast 1")
    podcast2 = Podcast(podcast_id=2, user_id=test_user.id, title="Podcast 2")
    db_session.add_all([podcast1, podcast2])
    await db_session.commit()

    # Mock usage
    mocker.patch.object(QuotaService, '_get_alacarte_balance', return_value=0)
    mocker.patch.object(QuotaService, '_get_monthly_usage', return_value=10)

    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    summary = await quota_service.get_quota_summary(test_user.id)

    assert summary["tier"] == "free"
    assert summary["podcasts"]["current"] == 2
    assert summary["podcasts"]["max"] == 3
    assert summary["monthly_minutes"]["used"] == 10
    assert summary["monthly_minutes"]["quota"] == 30
    assert summary["monthly_minutes"]["remaining"] == 20
    assert summary["alacarte_minutes"] == 0


@pytest.mark.asyncio
async def test_check_single_episode_limit_no_processing(db_session, test_user, free_tier_config):
    """Test single episode limit check when no episodes are processing."""
    # Create a podcast
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    db_session.add(podcast)
    await db_session.commit()

    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.check_single_episode_limit(test_user.id)

    assert result["allowed"] is True
    assert result["processing_count"] == 0


@pytest.mark.asyncio
async def test_check_single_episode_limit_one_processing(db_session, test_user, free_tier_config):
    """Test single episode limit check when one episode is already processing."""
    # Create a podcast
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    db_session.add(podcast)
    await db_session.flush()

    # Create a processing episode
    episode = Episode(
        episode_id=1,
        podcast_id=podcast.podcast_id,
        title="Processing Episode",
        status="processing"
    )
    db_session.add(episode)
    await db_session.commit()

    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.check_single_episode_limit(test_user.id)

    assert result["allowed"] is False
    assert "only generate one episode at a time" in result["reason"]
    assert result["processing_count"] == 1


@pytest.mark.asyncio
async def test_check_single_episode_limit_completed_episodes(db_session, test_user, free_tier_config):
    """Test single episode limit check ignores completed episodes."""
    # Create a podcast
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    db_session.add(podcast)
    await db_session.flush()

    # Create completed episodes
    episode1 = Episode(
        episode_id=1,
        podcast_id=podcast.podcast_id,
        title="Completed Episode 1",
        status="completed"
    )
    episode2 = Episode(
        episode_id=2,
        podcast_id=podcast.podcast_id,
        title="Completed Episode 2",
        status="completed"
    )
    db_session.add_all([episode1, episode2])
    await db_session.commit()

    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.check_single_episode_limit(test_user.id)

    assert result["allowed"] is True
    assert result["processing_count"] == 0


@pytest.mark.asyncio
async def test_alacarte_balance_includes_manual_grants(db_session, test_user, free_tier_config):
    """Test that a la carte balance includes both purchases and manual grants."""
    from app.models.billing import UsageRecord

    # Create purchase record (60 minutes)
    purchase = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=60,
        description="Purchased 60 minutes",
        expires_at=datetime.utcnow() + timedelta(days=365),
        created_at=datetime.utcnow()
    )

    # Create manual grant record (30 minutes)
    manual_grant = UsageRecord(
        user_id=test_user.id,
        record_type="manual_grant",
        minutes=30,
        description="Admin granted 30 minutes",
        expires_at=datetime.utcnow() + timedelta(days=365),
        created_at=datetime.utcnow()
    )

    db_session.add_all([purchase, manual_grant])
    await db_session.commit()

    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    # Get balance - should include both purchase (60) + manual_grant (30) = 90
    balance = await quota_service._get_alacarte_balance(test_user.id)

    assert balance == 90


@pytest.mark.asyncio
async def test_alacarte_balance_excludes_expired(db_session, test_user, free_tier_config):
    """Test that a la carte balance excludes expired records."""
    from app.models.billing import UsageRecord

    # Create non-expired purchase (60 minutes)
    valid_purchase = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=60,
        description="Valid purchase",
        expires_at=datetime.utcnow() + timedelta(days=365),
        created_at=datetime.utcnow()
    )

    # Create expired purchase (30 minutes) - should be excluded
    expired_purchase = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=30,
        description="Expired purchase",
        expires_at=datetime.utcnow() - timedelta(days=1),  # Expired yesterday
        created_at=datetime.utcnow() - timedelta(days=100)
    )

    db_session.add_all([valid_purchase, expired_purchase])
    await db_session.commit()

    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    # Get balance - should only include valid purchase (60)
    balance = await quota_service._get_alacarte_balance(test_user.id)

    assert balance == 60
