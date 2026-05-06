"""
Unit tests for QuotaService.

Tests podcast creation quota, episode generation quota, and a la carte minute handling.
"""

import pytest
from datetime import UTC, datetime, timedelta


from app.services.quota_service import QuotaService
from app.services.tier_service import TierService
from app.models.podcast import Podcast
from app.models.billing import Subscription, SubscriptionPlan
from app.models.episode import Episode


@pytest.mark.asyncio
async def test_can_create_podcast_within_limit(session, test_user, free_tier_config):
    """Test podcast creation allowed when within Free tier limit."""
    # Create 2 podcasts (Free tier limit is 3)
    podcast1 = Podcast(podcast_id=1, user_id=test_user.id, title="Podcast 1")
    podcast2 = Podcast(podcast_id=2, user_id=test_user.id, title="Podcast 2")
    session.add_all([podcast1, podcast2])
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.can_create_podcast(test_user.id)

    assert result["allowed"] is True
    assert result["current_count"] == 2
    assert result["max_allowed"] == 3


@pytest.mark.asyncio
async def test_can_create_podcast_at_limit(session, test_user, free_tier_config):
    """Test podcast creation blocked when at Free tier limit."""
    # Create 3 podcasts (Free tier limit)
    podcasts = [
        Podcast(podcast_id=i + 1, user_id=test_user.id, title=f"Podcast {i}") for i in range(3)
    ]
    session.add_all(podcasts)
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.can_create_podcast(test_user.id)

    assert result["allowed"] is False
    assert "maximum of 3 podcasts" in result["reason"]
    assert result["current_count"] == 3


@pytest.mark.asyncio
async def test_can_create_podcast_unlimited(session, test_user, pro_tier_config):
    """Test podcast creation always allowed for Pro users (unlimited)."""
    # Create Pro subscription plan first
    plan = SubscriptionPlan(
        name="pro_plan", display_name="Pro Plan", price_cents=1900, monthly_minutes=240
    )
    session.add(plan)
    await session.flush()  # Get auto-generated plan_id

    # Create active Pro subscription
    subscription = Subscription(
        user_id=test_user.id,
        plan_id=plan.plan_id,
        stripe_customer_id="cus_test",
        tier="pro",
        status="active",
        current_period_start=datetime.now(UTC),
        current_period_end=datetime.now(UTC) + timedelta(days=30),
    )
    session.add(subscription)

    # Create 10 podcasts (Pro has unlimited)
    podcasts = [
        Podcast(podcast_id=i + 1, user_id=test_user.id, title=f"Podcast {i}") for i in range(10)
    ]
    session.add_all(podcasts)
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.can_create_podcast(test_user.id)

    assert result["allowed"] is True
    assert result["max_allowed"] is None  # Unlimited


@pytest.mark.asyncio
async def test_can_generate_episode_with_alacarte(session, test_user, free_tier_config, mocker):
    """Test episode generation with a la carte minutes overrides duration limit."""
    # Mock a la carte balance (60 minutes)
    mocker.patch.object(QuotaService, "_get_alacarte_balance", return_value=60)

    # Mock monthly usage (0 minutes used)
    mocker.patch.object(QuotaService, "_get_monthly_usage", return_value=0)

    # Request 30-minute episode (exceeds Free tier 15-min limit)
    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.can_generate_episode(
        user_id=test_user.id, requested_duration_minutes=30
    )

    assert result["allowed"] is True
    assert result["will_use_alacarte"] is True


@pytest.mark.asyncio
async def test_can_generate_episode_exceeds_tier_limit(
    session, test_user, free_tier_config, mocker
):
    """Test episode generation blocked when exceeding Free tier duration limit."""
    # No a la carte minutes
    mocker.patch.object(QuotaService, "_get_alacarte_balance", return_value=0)
    # No monthly usage
    mocker.patch.object(QuotaService, "_get_monthly_usage", return_value=0)

    # Request 30-minute episode (exceeds Free tier 15-min limit)
    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.can_generate_episode(
        user_id=test_user.id, requested_duration_minutes=30
    )

    assert result["allowed"] is False
    assert "exceeds your tier limit" in result["reason"]


@pytest.mark.asyncio
async def test_can_generate_episode_insufficient_monthly_quota(
    session, test_user, free_tier_config, mocker
):
    """Test episode generation blocked when monthly quota exhausted."""
    # No a la carte
    mocker.patch.object(QuotaService, "_get_alacarte_balance", return_value=0)
    # 28 minutes used (Free tier has 30 min/month)
    mocker.patch.object(QuotaService, "_get_monthly_usage", return_value=28)

    # Request 10-minute episode (within duration limit, but exceeds remaining quota)
    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.can_generate_episode(
        user_id=test_user.id, requested_duration_minutes=10
    )

    assert result["allowed"] is False
    assert "Insufficient monthly minutes" in result["reason"]


@pytest.mark.asyncio
async def test_get_quota_summary(session, test_user, free_tier_config, mocker):
    """Test quota summary retrieval."""
    # Create 2 podcasts
    podcast1 = Podcast(podcast_id=1, user_id=test_user.id, title="Podcast 1")
    podcast2 = Podcast(podcast_id=2, user_id=test_user.id, title="Podcast 2")
    session.add_all([podcast1, podcast2])
    await session.commit()

    # Mock usage
    mocker.patch.object(QuotaService, "_get_alacarte_balance", return_value=0)
    mocker.patch.object(QuotaService, "_get_monthly_usage", return_value=10)

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    summary = await quota_service.get_quota_summary(test_user.id)

    assert summary["tier"] == "free"
    assert summary["podcasts"]["current"] == 2
    assert summary["podcasts"]["max"] == 3
    assert summary["monthly_minutes"]["used"] == 10
    assert summary["monthly_minutes"]["quota"] == 30
    assert summary["monthly_minutes"]["remaining"] == 20
    assert summary["alacarte_minutes"] == 0


@pytest.mark.asyncio
async def test_check_single_episode_limit_no_processing(session, test_user, free_tier_config):
    """Test single episode limit check when no episodes are processing."""
    # Create a podcast
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    session.add(podcast)
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.check_single_episode_limit(test_user.id)

    assert result["allowed"] is True
    assert result["processing_count"] == 0


@pytest.mark.asyncio
async def test_check_single_episode_limit_one_processing(session, test_user, free_tier_config):
    """Test single episode limit check when one episode is already processing."""
    # Create a podcast
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    session.add(podcast)
    await session.flush()

    # Create a processing episode
    episode = Episode(
        episode_id=1,
        episode_number=1,
        podcast_id=podcast.podcast_id,
        title="Processing Episode",
        status="generating_audio",  # Valid status from EpisodeStatus enum
    )
    session.add(episode)
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.check_single_episode_limit(test_user.id)

    assert result["allowed"] is False
    assert "only generate one episode at a time" in result["reason"]
    assert result["processing_count"] == 1


@pytest.mark.asyncio
async def test_check_single_episode_limit_completed_episodes(session, test_user, free_tier_config):
    """Test single episode limit check ignores completed episodes."""
    # Create a podcast
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    session.add(podcast)
    await session.flush()

    # Create completed episodes
    episode1 = Episode(
        episode_id=1,
        episode_number=1,
        podcast_id=podcast.podcast_id,
        title="Completed Episode 1",
        status="completed",
    )
    episode2 = Episode(
        episode_id=2,
        episode_number=2,
        podcast_id=podcast.podcast_id,
        title="Completed Episode 2",
        status="completed",
    )
    session.add_all([episode1, episode2])
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.check_single_episode_limit(test_user.id)

    assert result["allowed"] is True
    assert result["processing_count"] == 0


@pytest.mark.asyncio
async def test_alacarte_balance_includes_manual_grants(session, test_user, free_tier_config):
    """Test that a la carte balance includes both purchases and manual grants."""
    from app.models.billing import UsageRecord

    # Create purchase record (60 minutes)
    purchase = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=60,
        description="Purchased 60 minutes",
        expires_at=datetime.now(UTC) + timedelta(days=365),
        created_at=datetime.now(UTC),
    )

    # Create manual grant record (30 minutes)
    manual_grant = UsageRecord(
        user_id=test_user.id,
        record_type="manual_grant",
        minutes=30,
        description="Admin granted 30 minutes",
        expires_at=datetime.now(UTC) + timedelta(days=365),
        created_at=datetime.now(UTC),
    )

    session.add_all([purchase, manual_grant])
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    # Get balance - should include both purchase (60) + manual_grant (30) = 90
    balance = await quota_service._get_alacarte_balance(test_user.id)

    assert balance == 90


@pytest.mark.asyncio
async def test_alacarte_balance_excludes_expired(session, test_user, free_tier_config):
    """Test that a la carte balance excludes expired records."""
    from app.models.billing import UsageRecord

    # Create non-expired purchase (60 minutes)
    valid_purchase = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=60,
        description="Valid purchase",
        expires_at=datetime.now(UTC) + timedelta(days=365),
        created_at=datetime.now(UTC),
    )

    # Create expired purchase (30 minutes) - should be excluded
    expired_purchase = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=30,
        description="Expired purchase",
        expires_at=datetime.now(UTC) - timedelta(days=1),  # Expired yesterday
        created_at=datetime.now(UTC) - timedelta(days=100),
    )

    session.add_all([valid_purchase, expired_purchase])
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    # Get balance - should only include valid purchase (60)
    balance = await quota_service._get_alacarte_balance(test_user.id)

    assert balance == 60


# =============================================================================
# F091 CRITICAL REGRESSION TESTS: Historical Over-Consumption Fix
# =============================================================================


@pytest.mark.asyncio
async def test_f091_alacarte_balance_with_historical_overconsumption(
    session, test_user, free_tier_config
):
    """
    F091 CRITICAL: Per-package calculation handles historical over-consumption.

    Scenario from production bug:
    - Package 10: 5 min purchased, 82 min consumed (data corruption, excluded)
    - Package 32: 30 min purchased, 0 consumed (30 remaining)

    Old aggregate method: 35 - 82 = -47 → 0 (WRONG - lost user's minutes)
    New per-package method: 0 + 30 = 30 (CORRECT)
    """
    from app.models.billing import UsageRecord
    from app.models.consumption_record import ConsumptionRecord

    # Package 10: Over-consumed (5 min purchased, 82 min consumed)
    old_package = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=5,
        description="Package 10 - historical over-consumption",
        expires_at=datetime.now(UTC) + timedelta(days=365),
        created_at=datetime.now(UTC) - timedelta(days=30),  # Older
    )
    session.add(old_package)
    await session.flush()  # Get usage_record_id

    # Create consumption that over-consumes this package (82 min from 5 min package)
    consumption = UsageRecord(
        user_id=test_user.id,
        record_type="consumption",
        minutes=-82,
        description="Historical over-consumption bug",
        created_at=datetime.now(UTC) - timedelta(days=20),
    )
    session.add(consumption)
    await session.flush()

    consumption_record = ConsumptionRecord(
        usage_record_id=consumption.usage_record_id,
        source_type="alacarte",
        source_usage_record_id=old_package.usage_record_id,
        minutes=82,
    )
    session.add(consumption_record)

    # Package 32: New purchase (30 min, no consumption)
    new_package = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=30,
        description="Package 32 - new purchase",
        expires_at=datetime.now(UTC) + timedelta(days=365),
        created_at=datetime.now(UTC),  # Newer
    )
    session.add(new_package)
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    # Get balance - should be 30, not 0
    balance = await quota_service._get_alacarte_balance(test_user.id)

    # F091 FIX: Per-package calculation should return 30 (new package only)
    # NOT 0 (which old aggregate method would return: 35 - 82 = -47 → 0)
    assert balance == 30, f"Expected 30 but got {balance}. F091 fix may have regressed."


@pytest.mark.asyncio
async def test_f091_episode_generation_uses_alacarte_when_monthly_exhausted(
    session, test_user, free_tier_config
):
    """
    F091 CRITICAL: Episode generation allowed when monthly exhausted but à la carte available.

    This is the exact user-reported bug: user had 6 monthly + 30 à la carte,
    but got "Insufficient monthly minutes" when requesting 20-minute episode.

    Expected: ALLOWED (use 6 from monthly + 14 from à la carte)
    """
    from app.models.billing import UsageRecord
    from app.models.consumption_record import ConsumptionRecord

    # Create a podcast for the episode
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    session.add(podcast)

    # Simulate 24 minutes used from monthly quota (Free tier has 30)
    # NOTE: created_at must be within current billing period (this month for free tier)
    consumption_record = UsageRecord(
        user_id=test_user.id,
        record_type="consumption",
        minutes=-24,
        description="Previous episode consumption",
        created_at=datetime.now(UTC) - timedelta(hours=1),  # 1 hour ago, not 1 day ago
    )
    session.add(consumption_record)
    await session.flush()

    monthly_consumption = ConsumptionRecord(
        usage_record_id=consumption_record.usage_record_id,
        source_type="monthly",
        source_usage_record_id=None,
        minutes=24,
    )
    session.add(monthly_consumption)

    # Create à la carte package (30 minutes)
    alacarte_package = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=30,
        description="30-minute package",
        expires_at=datetime.now(UTC) + timedelta(days=365),
        created_at=datetime.now(UTC),
    )
    session.add(alacarte_package)
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    # Request 20-minute episode (exceeds 6 monthly remaining, but within 36 total)
    result = await quota_service.can_generate_episode(
        user_id=test_user.id, requested_duration_minutes=20
    )

    # F091 FIX: Should be ALLOWED because total available is 36 (6 monthly + 30 alacarte)
    assert result["allowed"] is True, (
        f"Expected allowed=True but got {result}. "
        "F091 fix may have regressed - à la carte should be considered."
    )
    assert result["will_use_alacarte"] is True
    assert result["remaining_monthly_minutes"] == 6  # 30 - 24
    assert result["remaining_alacarte_minutes"] == 30


@pytest.mark.asyncio
async def test_f091_episode_generation_alacarte_only_no_monthly(
    session, test_user, free_tier_config
):
    """
    F091: Episode generation allowed when monthly fully exhausted.

    Scenario:
    - 0 monthly minutes remaining
    - 35 à la carte minutes available
    - Request 20-minute episode

    Expected: ALLOWED (all from à la carte)
    """
    from app.models.billing import UsageRecord
    from app.models.consumption_record import ConsumptionRecord

    # Create a podcast
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    session.add(podcast)

    # Fully exhaust monthly quota (30 minutes used = Free tier limit)
    # NOTE: created_at must be within current billing period (this month for free tier)
    consumption_record = UsageRecord(
        user_id=test_user.id,
        record_type="consumption",
        minutes=-30,
        description="Monthly fully consumed",
        created_at=datetime.now(UTC) - timedelta(hours=1),  # 1 hour ago, not 1 day ago
    )
    session.add(consumption_record)
    await session.flush()

    monthly_consumption = ConsumptionRecord(
        usage_record_id=consumption_record.usage_record_id,
        source_type="monthly",
        source_usage_record_id=None,
        minutes=30,
    )
    session.add(monthly_consumption)

    # Create à la carte package (35 minutes)
    alacarte_package = UsageRecord(
        user_id=test_user.id,
        record_type="purchase",
        minutes=35,
        description="35-minute package",
        expires_at=datetime.now(UTC) + timedelta(days=365),
        created_at=datetime.now(UTC),
    )
    session.add(alacarte_package)
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    # Request 20-minute episode
    result = await quota_service.can_generate_episode(
        user_id=test_user.id, requested_duration_minutes=20
    )

    # Should be ALLOWED - 0 monthly + 35 alacarte = 35 total > 20 requested
    assert result["allowed"] is True
    assert result["will_use_alacarte"] is True
    assert result["remaining_monthly_minutes"] == 0
    assert result["remaining_alacarte_minutes"] == 35


# =============================================================================
# CRITICAL: Segment Mix Duration Calculation Tests
# =============================================================================


@pytest.mark.asyncio
async def test_podcast_calculated_duration_uses_segment_mix_not_target_duration(
    session, test_user, free_tier_config
):
    """
    CRITICAL: Quota check should use calculated duration from segment_mix,
    NOT the stale target_duration_minutes field.

    This was a production bug where podcast_id=13 had:
    - target_duration_minutes: 20 (stale value)
    - segment_mix with only topics enabled: 4 minutes

    The quota check was incorrectly using 20 minutes instead of 4.
    """
    # Create podcast with mismatched target_duration_minutes and segment_mix
    podcast = Podcast(
        podcast_id=13,
        user_id=test_user.id,
        title="Test short podcast",
        target_duration_minutes=20,  # Stale value - should be ignored
        segment_mix={
            "segments": {
                "intro": {"included": False, "targetMinutes": 0.5},
                "news": {"included": False, "targetMinutes": 0},
                "topics": {"included": True, "targetMinutes": 4},
                "outro": {"included": False, "targetMinutes": 0},
            },
            "totalDurationMinutes": 20,  # Also stale
        },
    )
    session.add(podcast)
    await session.commit()

    # Verify calculated duration is 4, not 20
    calculated_duration = podcast.get_calculated_duration_minutes()
    assert calculated_duration == 4, (
        f"Expected 4 minutes from segment_mix but got {calculated_duration}. "
        "Quota check would incorrectly block users with insufficient minutes."
    )


@pytest.mark.asyncio
async def test_quota_check_with_segment_mix_duration_allows_short_episode(
    session, test_user, free_tier_config, mocker
):
    """
    CRITICAL: User with 18 minutes should be able to generate 4-minute episode.

    Production bug scenario:
    - User has 18 a la carte minutes
    - Podcast configured for 4-minute topics only via segment_mix
    - target_duration_minutes incorrectly set to 20
    - Quota check was blocking with "Insufficient minutes... Requested: 20"

    Expected: ALLOWED (18 available > 4 requested)
    """
    # Mock 18 a la carte minutes (user's actual balance)
    mocker.patch.object(QuotaService, "_get_alacarte_balance", return_value=18)
    mocker.patch.object(QuotaService, "_get_monthly_usage", return_value=0)

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    # Use the CORRECT calculated duration (4 minutes from segment_mix)
    # This simulates what episodes.py now does after the fix
    calculated_duration = 4  # From segment_mix, not target_duration_minutes=20

    result = await quota_service.can_generate_episode(
        user_id=test_user.id, requested_duration_minutes=calculated_duration
    )

    assert result["allowed"] is True, (
        f"Expected allowed=True for 4-minute episode with 18 minutes available. Got: {result}"
    )
    assert result["will_use_alacarte"] is True


@pytest.mark.asyncio
async def test_quota_check_fails_when_stale_target_duration_used(
    session, test_user, free_tier_config, mocker
):
    """
    Demonstrates the bug: using stale target_duration_minutes blocks valid requests.

    This test documents the incorrect behavior before the fix.
    """
    # Mock 18 a la carte minutes
    mocker.patch.object(QuotaService, "_get_alacarte_balance", return_value=18)
    # Mock monthly quota exhausted so only à la carte minutes are available
    mocker.patch.object(QuotaService, "_get_monthly_usage", return_value=30)

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    # Use the STALE target_duration_minutes (20 minutes) - this was the bug
    stale_duration = 20

    result = await quota_service.can_generate_episode(
        user_id=test_user.id, requested_duration_minutes=stale_duration
    )

    # This SHOULD fail because 20 > 18 available (18 à la carte + 0 monthly)
    assert result["allowed"] is False, (
        "Using stale 20-minute duration should fail with only 18 minutes available"
    )
    assert "Insufficient minutes" in result["reason"]


@pytest.mark.asyncio
async def test_podcast_calculated_duration_format_b_frontend(session, test_user, free_tier_config):
    """
    Test calculated duration with Format B (frontend) segment_mix.
    """
    podcast = Podcast(
        podcast_id=14,
        user_id=test_user.id,
        title="Frontend format podcast",
        target_duration_minutes=30,  # Should be ignored
        segment_mix={
            "segments": {
                "introSegment": {"enabled": True, "targetDuration": 2},
                "newsSegment": {"enabled": False, "targetDuration": 10},
                "topicSegments": [
                    {"enabled": True, "targetDuration": 5},
                    {"enabled": True, "targetDuration": 5},
                ],
                "outroSegment": {"enabled": True, "targetDuration": 1},
            }
        },
    )
    session.add(podcast)
    await session.commit()

    # 2 + 5 + 5 + 1 = 13 (news disabled)
    calculated_duration = podcast.get_calculated_duration_minutes()
    assert calculated_duration == 13, (
        f"Expected 13 minutes from Format B segment_mix but got {calculated_duration}"
    )


# =============================================================================
# Stale Episode Timeout Tests (Fix for stuck processing episodes)
# =============================================================================


@pytest.mark.asyncio
async def test_check_single_episode_limit_stale_episode_excluded(
    session, test_user, free_tier_config
):
    """
    REGRESSION TEST: Stale processing episodes should NOT block new episode generation.

    Scenario: User has an episode stuck in 'generating_audio' for over 2 hours.
    Expected: User should be allowed to generate a new episode.

    This was a production bug where episodes stuck in processing states would
    permanently block users from generating new episodes.
    """
    # Create a podcast
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    session.add(podcast)
    await session.flush()

    # Create a STALE processing episode (updated 3 hours ago, timeout is 2 hours)
    stale_episode = Episode(
        episode_id=1,
        episode_number=1,
        podcast_id=podcast.podcast_id,
        title="Stale Episode",
        status="generating_audio",  # Processing status
        updated_at=datetime.now(UTC) - timedelta(hours=3),  # 3 hours ago (> 2 hour timeout)
    )
    session.add(stale_episode)
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.check_single_episode_limit(test_user.id)

    # Should be ALLOWED because the stale episode is excluded
    assert result["allowed"] is True, (
        f"Expected allowed=True for stale episode but got {result}. "
        "Stale episode timeout fix may have regressed."
    )
    assert result["processing_count"] == 0


@pytest.mark.asyncio
async def test_check_single_episode_limit_recent_episode_blocks(
    session, test_user, free_tier_config
):
    """
    Test that recent processing episodes (within timeout) still block new generation.

    Scenario: User has an episode in 'script_generation' started 30 minutes ago.
    Expected: User should NOT be allowed to generate a new episode.
    """
    # Create a podcast
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    session.add(podcast)
    await session.flush()

    # Create a RECENT processing episode (updated 30 minutes ago, within 2 hour timeout)
    recent_episode = Episode(
        episode_id=1,
        episode_number=1,
        podcast_id=podcast.podcast_id,
        title="Recent Episode",
        status="script_generation",  # Processing status
        updated_at=datetime.now(UTC) - timedelta(minutes=30),  # 30 minutes ago (< 2 hour timeout)
    )
    session.add(recent_episode)
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.check_single_episode_limit(test_user.id)

    # Should be BLOCKED because the episode is recent (within timeout)
    assert result["allowed"] is False
    assert "only generate one episode at a time" in result["reason"]
    assert result["processing_count"] == 1


@pytest.mark.asyncio
async def test_check_single_episode_limit_mixed_stale_and_recent(
    session, test_user, free_tier_config
):
    """
    Test that recent episodes block even when stale episodes exist.

    Scenario: User has both a stale episode (3 hours old) and a recent one (10 min old).
    Expected: User should NOT be allowed because of the recent episode.
    """
    # Create a podcast
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    session.add(podcast)
    await session.flush()

    # Create a STALE processing episode
    stale_episode = Episode(
        episode_id=1,
        episode_number=1,
        podcast_id=podcast.podcast_id,
        title="Stale Episode",
        status="generating_audio",
        updated_at=datetime.now(UTC) - timedelta(hours=3),  # Stale
    )

    # Create a RECENT processing episode
    recent_episode = Episode(
        episode_id=2,
        episode_number=2,
        podcast_id=podcast.podcast_id,
        title="Recent Episode",
        status="generating_topics",
        updated_at=datetime.now(UTC) - timedelta(minutes=10),  # Recent
    )

    session.add_all([stale_episode, recent_episode])
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.check_single_episode_limit(test_user.id)

    # Should be BLOCKED because of the recent episode (stale one is excluded)
    assert result["allowed"] is False
    assert result["processing_count"] == 1  # Only the recent episode counts


@pytest.mark.asyncio
async def test_check_single_episode_limit_all_processing_statuses(
    session, test_user, free_tier_config
):
    """
    Test that all processing statuses are correctly checked with timeout.

    This ensures the fix works for all the processing status types.
    """
    # Create a podcast
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    session.add(podcast)
    await session.flush()

    # Test each processing status with a stale timestamp
    processing_statuses = [
        "script_generation",
        "audio_generation",
        "generating_content",
        "generating_topics",
        "writing_script",
        "generating_audio",
        "processing_audio",
        "concatenating_audio",
    ]

    for i, status in enumerate(processing_statuses):
        # Create a stale episode with this status
        episode = Episode(
            episode_id=i + 1,
            episode_number=i + 1,
            podcast_id=podcast.podcast_id,
            title=f"Episode {status}",
            status=status,
            updated_at=datetime.now(UTC) - timedelta(hours=3),  # Stale
        )
        session.add(episode)

    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.check_single_episode_limit(test_user.id)

    # All episodes are stale, so should be ALLOWED
    assert result["allowed"] is True
    assert result["processing_count"] == 0


@pytest.mark.asyncio
async def test_check_single_episode_limit_timeout_boundary(session, test_user, free_tier_config):
    """
    Test the edge case at exactly the timeout boundary.

    Episodes updated at exactly the timeout should be considered stale.
    """
    from app.core.config import settings

    # Create a podcast
    podcast = Podcast(podcast_id=1, user_id=test_user.id, title="Test Podcast")
    session.add(podcast)
    await session.flush()

    # Create an episode at exactly the timeout boundary
    timeout_hours = settings.EPISODE_PROCESSING_TIMEOUT_HOURS
    boundary_episode = Episode(
        episode_id=1,
        episode_number=1,
        podcast_id=podcast.podcast_id,
        title="Boundary Episode",
        status="generating_audio",
        # Exactly at the boundary (should be excluded as stale)
        updated_at=datetime.now(UTC) - timedelta(hours=timeout_hours, seconds=1),
    )
    session.add(boundary_episode)
    await session.commit()

    tier_service = TierService(session)
    quota_service = QuotaService(session, tier_service)

    result = await quota_service.check_single_episode_limit(test_user.id)

    # Should be ALLOWED because episode is at/past the timeout boundary
    assert result["allowed"] is True
    assert result["processing_count"] == 0
