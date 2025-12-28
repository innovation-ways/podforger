"""
Integration tests for consumption tracking in the audio pipeline.

These tests verify the end-to-end flow of consumption tracking with a real database:
1. Episode completion triggers consumption record creation
2. UsageService correctly stores consumption records
3. Quota balance reflects consumption accurately
4. Idempotency prevents double-charging

Target: 90%+ coverage for consumption tracking integration paths.
"""

import pytest
from datetime import datetime, timezone
from sqlalchemy import select, func

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.billing import UsageRecord, TierConfiguration
from app.models.associations import UserPodcast
from app.services.usage_service import UsageService
from app.services.tier_service import TierService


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
@pytest.mark.integration
class TestConsumptionTrackingIntegration:
    """Integration tests for consumption tracking with real database."""

    async def test_track_consumption_creates_usage_record(self, session, regular_user):
        """Test that track_consumption creates a proper usage record in the database."""
        # Arrange - Get or create tier configuration
        await get_or_create_tier(
            session,
            tier_name="free",
            display_name="Free Tier",
            monthly_minutes_quota=30,
            max_podcasts=3,
            max_episode_duration_minutes=15,
            retention_days=7,
        )

        # Create podcast
        podcast = Podcast(
            user_id=regular_user.id,
            title="Integration Test Podcast",
            description="Testing consumption tracking",
            language_code="en",
            target_duration_minutes=15,
        )
        session.add(podcast)
        await session.flush()

        # Create UserPodcast relationship
        user_podcast = UserPodcast(
            user_id=regular_user.id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)

        # Create episode
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Test Episode",
            status="completed",
            audio_duration_seconds=600,  # 10 minutes
        )
        session.add(episode)
        await session.commit()

        # Act - Track consumption
        tier_service = TierService(session)
        usage_service = UsageService(session, tier_service)

        usage_record = await usage_service.track_consumption(
            user_id=regular_user.id,
            episode_id=episode.episode_id,
            minutes=10.0,
            description="Episode 1: Test Episode",
            episode_number=1
        )

        # Assert - Record created correctly
        assert usage_record is not None
        assert usage_record.user_id == regular_user.id
        assert usage_record.episode_id == episode.episode_id
        assert usage_record.record_type == "consumption"
        assert usage_record.minutes == -10  # Negative for consumption
        assert "Test Episode" in usage_record.description

        # Verify in database
        stmt = select(UsageRecord).where(
            UsageRecord.episode_id == episode.episode_id,
            UsageRecord.record_type == "consumption"
        )
        result = await session.execute(stmt)
        db_record = result.scalar_one()
        assert db_record.usage_record_id == usage_record.usage_record_id

    async def test_track_consumption_idempotent(self, session, regular_user):
        """Test that tracking consumption for same episode is idempotent."""
        # Arrange - Get or create tier configuration
        await get_or_create_tier(
            session,
            tier_name="free",
            display_name="Free Tier",
            monthly_minutes_quota=30,
            max_podcasts=3,
            max_episode_duration_minutes=15,
            retention_days=7,
        )

        podcast = Podcast(
            user_id=regular_user.id,
            title="Idempotency Test Podcast",
            description="Testing idempotency",
            language_code="en",
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=regular_user.id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Idempotent Episode",
            status="completed",
            audio_duration_seconds=600,
        )
        session.add(episode)
        await session.commit()

        tier_service = TierService(session)
        usage_service = UsageService(session, tier_service)

        # Act - Track same episode twice
        record1 = await usage_service.track_consumption(
            user_id=regular_user.id,
            episode_id=episode.episode_id,
            minutes=10.0,
            description="First call",
            episode_number=1
        )

        record2 = await usage_service.track_consumption(
            user_id=regular_user.id,
            episode_id=episode.episode_id,
            minutes=10.0,  # Same minutes
            description="Second call",  # Different description
            episode_number=1
        )

        # Assert - Same record returned (idempotent)
        assert record1.usage_record_id == record2.usage_record_id

        # Verify only one record exists
        stmt = select(func.count(UsageRecord.usage_record_id)).where(
            UsageRecord.episode_id == episode.episode_id,
            UsageRecord.record_type == "consumption"
        )
        result = await session.execute(stmt)
        count = result.scalar_one()
        assert count == 1

    async def test_consumption_updates_quota_balance(self, session, regular_user):
        """Test that consumption tracking updates quota balance correctly."""
        # Arrange - Get or create tier with 30 minute quota
        await get_or_create_tier(
            session,
            tier_name="free",
            display_name="Free Tier",
            monthly_minutes_quota=30,
            max_podcasts=3,
            max_episode_duration_minutes=15,
            retention_days=7,
        )

        podcast = Podcast(
            user_id=regular_user.id,
            title="Quota Test Podcast",
            description="Testing quota updates",
            language_code="en",
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=regular_user.id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        tier_service = TierService(session)
        usage_service = UsageService(session, tier_service)

        # Act - Check initial balance
        initial_balance = await usage_service.get_quota_balance(regular_user.id)
        assert initial_balance["monthly_quota"] == 30
        assert initial_balance["monthly_used"] == 0
        assert initial_balance["monthly_remaining"] == 30

        # Create and track consumption for episode
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Quota Episode",
            status="completed",
            audio_duration_seconds=600,  # 10 minutes
        )
        session.add(episode)
        await session.commit()

        await usage_service.track_consumption(
            user_id=regular_user.id,
            episode_id=episode.episode_id,
            minutes=10.0,
            description="Episode 1",
            episode_number=1
        )

        # Assert - Balance updated
        updated_balance = await usage_service.get_quota_balance(regular_user.id)
        assert updated_balance["monthly_used"] == 10
        assert updated_balance["monthly_remaining"] == 20  # 30 - 10 = 20

    async def test_multiple_episodes_consumption_accumulates(self, session, regular_user):
        """Test that consumption from multiple episodes accumulates correctly."""
        # Arrange - Get or create tier configuration
        tier = await get_or_create_tier(
            session,
            tier_name="free",
            display_name="Free Tier",
            monthly_minutes_quota=60,
            max_podcasts=5,
            max_episode_duration_minutes=30,
            retention_days=30,
        )
        # Use the actual quota from the tier (may differ if tier already exists)
        tier_quota = tier.monthly_minutes_quota

        podcast = Podcast(
            user_id=regular_user.id,
            title="Multi Episode Podcast",
            description="Testing multiple episodes",
            language_code="en",
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=regular_user.id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        tier_service = TierService(session)
        usage_service = UsageService(session, tier_service)

        # Act - Create and track 3 episodes (5, 6, 7 minutes = 18 total, fits in any tier)
        total_minutes = 0
        for i in range(3):
            episode = Episode(
                podcast_id=podcast.podcast_id,
                episode_number=i + 1,
                title=f"Episode {i + 1}",
                status="completed",
                audio_duration_seconds=300 + (i * 60),  # 5, 6, 7 minutes
            )
            session.add(episode)
            await session.commit()

            minutes = (300 + (i * 60)) / 60.0
            total_minutes += minutes

            await usage_service.track_consumption(
                user_id=regular_user.id,
                episode_id=episode.episode_id,
                minutes=minutes,
                description=f"Episode {i + 1}",
                episode_number=i + 1
            )

        # Assert - All consumption accumulated
        balance = await usage_service.get_quota_balance(regular_user.id)
        assert balance["monthly_used"] == total_minutes  # 5 + 6 + 7 = 18
        assert balance["monthly_remaining"] == tier_quota - total_minutes

    async def test_consumption_record_has_correct_timestamp(self, session, regular_user):
        """Test that consumption record has correct created_at timestamp."""
        from datetime import timedelta

        # Arrange - Get or create tier configuration
        await get_or_create_tier(
            session,
            tier_name="free",
            display_name="Free Tier",
            monthly_minutes_quota=30,
            max_podcasts=3,
            max_episode_duration_minutes=15,
            retention_days=7,
        )

        podcast = Podcast(
            user_id=regular_user.id,
            title="Timestamp Test Podcast",
            description="Testing timestamps",
            language_code="en",
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=regular_user.id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Timestamp Episode",
            status="completed",
            audio_duration_seconds=600,
        )
        session.add(episode)
        await session.commit()

        tier_service = TierService(session)
        usage_service = UsageService(session, tier_service)

        # Act
        before = datetime.now(timezone.utc)
        usage_record = await usage_service.track_consumption(
            user_id=regular_user.id,
            episode_id=episode.episode_id,
            minutes=10.0,
            description="Episode 1",
            episode_number=1
        )
        after = datetime.now(timezone.utc)

        # Assert - Timestamp is reasonable
        assert usage_record.created_at is not None
        # Handle both timezone-aware and naive timestamps by comparing just the components
        # The database timestamp might be naive or aware depending on setup
        if usage_record.created_at.tzinfo is None:
            before = before.replace(tzinfo=None)
            after = after.replace(tzinfo=None)

        # Allow small tolerance for clock skew between Python and PostgreSQL server
        # The DB timestamp is set via func.now() which uses PostgreSQL's clock
        # This may differ slightly from Python's datetime.now() due to:
        # 1. Clock skew between systems
        # 2. The timestamp being set during flush(), not at the exact capture moment
        tolerance = timedelta(seconds=2)
        assert before - tolerance <= usage_record.created_at <= after + tolerance

    async def test_consumption_does_not_expire(self, session, regular_user):
        """Test that consumption records have no expiration (expires_at is None)."""
        # Arrange - Get or create tier configuration
        await get_or_create_tier(
            session,
            tier_name="free",
            display_name="Free Tier",
            monthly_minutes_quota=30,
            max_podcasts=3,
            max_episode_duration_minutes=15,
            retention_days=7,
        )

        podcast = Podcast(
            user_id=regular_user.id,
            title="Expiry Test Podcast",
            description="Testing no expiration",
            language_code="en",
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=regular_user.id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="No Expiry Episode",
            status="completed",
            audio_duration_seconds=600,
        )
        session.add(episode)
        await session.commit()

        tier_service = TierService(session)
        usage_service = UsageService(session, tier_service)

        # Act
        usage_record = await usage_service.track_consumption(
            user_id=regular_user.id,
            episode_id=episode.episode_id,
            minutes=10.0,
            description="Episode 1",
            episode_number=1
        )

        # Assert - No expiration
        assert usage_record.expires_at is None


@pytest.mark.asyncio
@pytest.mark.integration
class TestQuotaExceededScenarios:
    """Integration tests for quota exceeded scenarios."""

    async def test_consumption_rejected_when_exceeding_quota(self, session, regular_user):
        """Test that consumption tracking rejects when exceeding quota.

        The UsageService enforces quota limits in track_consumption. Episodes
        that exceed available credits will raise ValueError.
        """
        # Arrange - Get the tier and use actual quota to ensure we exceed it
        tier = await get_or_create_tier(
            session,
            tier_name="free",
            display_name="Free Tier",
            monthly_minutes_quota=10,
            max_podcasts=3,
            max_episode_duration_minutes=15,
            retention_days=7,
        )
        tier_quota = tier.monthly_minutes_quota

        podcast = Podcast(
            user_id=regular_user.id,
            title="Exceed Quota Podcast",
            description="Testing quota exceeding",
            language_code="en",
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=regular_user.id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)

        # Create episode that definitely exceeds quota (quota + 10 minutes)
        episode_duration_minutes = tier_quota + 10
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Large Episode",
            status="completed",
            audio_duration_seconds=int(episode_duration_minutes * 60),
        )
        session.add(episode)
        await session.commit()

        tier_service = TierService(session)
        usage_service = UsageService(session, tier_service)

        # Act & Assert - Track consumption should raise ValueError for insufficient credits
        with pytest.raises(ValueError, match="Insufficient credits"):
            await usage_service.track_consumption(
                user_id=regular_user.id,
                episode_id=episode.episode_id,
                minutes=float(episode_duration_minutes),
                description="Episode 1",
                episode_number=1
            )
