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
