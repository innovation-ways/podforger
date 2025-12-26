"""
Integration tests for Episode Publishing Rate Limiter.

Tests rate limiting for episode publishing based on user tier.
"""

from datetime import datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.episode_publishing_rate_limiter import EpisodePublishingRateLimiter
from app.models.episode import Episode

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestEpisodePublishingRateLimiting:
    """Tests for episode publishing rate limiting."""

    @pytest_asyncio.fixture
    async def rate_limiter(self, session: AsyncSession):
        """Create rate limiter instance."""
        return EpisodePublishingRateLimiter(session)

    @pytest_asyncio.fixture
    async def user_with_podcast(self, session: AsyncSession, factory):
        """Create a user with a podcast for testing."""
        user = await factory.create_user(session)
        podcast = await factory.create_podcast(session, user=user)
        return user, podcast

    async def test_first_publish_allowed(
        self, session: AsyncSession, rate_limiter, user_with_podcast
    ):
        """Test that first episode publish is allowed."""
        user, podcast = user_with_podcast

        is_allowed = await rate_limiter.check_rate_limit(
            user_id=user.id,
            podcast_id=podcast.podcast_id,
        )

        assert is_allowed is True

    async def test_rate_limit_enforced_for_tier(
        self, session: AsyncSession, rate_limiter, user_with_podcast, factory
    ):
        """Test that rate limit is enforced based on user tier."""
        user, podcast = user_with_podcast

        # Create episodes to simulate publishing up to limit
        daily_limit = rate_limiter.get_daily_limit_for_tier("free")

        for i in range(daily_limit):
            await factory.create_episode(
                session,
                podcast=podcast,
                title=f"Episode {i + 1}",
                status="completed",
            )

        await session.commit()

        # Record publishes
        for _ in range(daily_limit):
            await rate_limiter.record_publish(
                user_id=user.id,
                podcast_id=podcast.podcast_id,
            )
            await session.commit()

        # Next publish should be rate limited
        is_allowed = await rate_limiter.check_rate_limit(
            user_id=user.id,
            podcast_id=podcast.podcast_id,
            tier="free",
        )

        assert is_allowed is False

    async def test_higher_tier_has_higher_limit(
        self, session: AsyncSession, rate_limiter
    ):
        """Test that higher tiers have higher rate limits."""
        free_limit = rate_limiter.get_daily_limit_for_tier("free")
        pro_limit = rate_limiter.get_daily_limit_for_tier("pro")

        assert pro_limit > free_limit


class TestEpisodePublishTracking:
    """Tests for tracking episode publishing."""

    @pytest_asyncio.fixture
    async def rate_limiter(self, session: AsyncSession):
        """Create rate limiter instance."""
        return EpisodePublishingRateLimiter(session)

    async def test_record_publish_tracks_event(
        self, session: AsyncSession, rate_limiter, factory
    ):
        """Test that recording a publish tracks the event."""
        user = await factory.create_user(session)
        podcast = await factory.create_podcast(session, user=user)

        initial_count = await rate_limiter.get_daily_publish_count(
            user_id=user.id,
            podcast_id=podcast.podcast_id,
        )

        await rate_limiter.record_publish(
            user_id=user.id,
            podcast_id=podcast.podcast_id,
        )
        await session.commit()

        final_count = await rate_limiter.get_daily_publish_count(
            user_id=user.id,
            podcast_id=podcast.podcast_id,
        )

        assert final_count == initial_count + 1

    async def test_get_remaining_publishes(
        self, session: AsyncSession, rate_limiter, factory
    ):
        """Test getting remaining publishes for a user."""
        user = await factory.create_user(session)
        podcast = await factory.create_podcast(session, user=user)

        remaining = await rate_limiter.get_remaining_publishes(
            user_id=user.id,
            podcast_id=podcast.podcast_id,
            tier="free",
        )

        daily_limit = rate_limiter.get_daily_limit_for_tier("free")
        assert remaining == daily_limit


class TestEpisodePublishRateLimitReset:
    """Tests for rate limit reset behavior."""

    async def test_rate_limit_resets_daily(
        self, session: AsyncSession, factory
    ):
        """Test that rate limit resets at start of new day."""
        user = await factory.create_user(session)
        podcast = await factory.create_podcast(session, user=user)

        rate_limiter = EpisodePublishingRateLimiter(session)

        # Simulate yesterday's publishes
        yesterday = datetime.utcnow() - timedelta(days=1)

        # Create episodes with yesterday's date (simulated)
        for i in range(3):
            episode = await factory.create_episode(
                session,
                podcast=podcast,
                title=f"Yesterday Episode {i}",
            )
            # Note: published_at requires is_public=true due to DB constraint
            episode.is_public = True
            episode.published_at = yesterday

        await session.commit()

        # Today should have full quota
        remaining = await rate_limiter.get_remaining_publishes(
            user_id=user.id,
            podcast_id=podcast.podcast_id,
            tier="free",
        )

        # Should have today's full limit since yesterday's don't count
        daily_limit = rate_limiter.get_daily_limit_for_tier("free")
        assert remaining == daily_limit


class TestTierBasedLimits:
    """Tests for tier-based rate limiting."""

    async def test_free_tier_limits(self, session: AsyncSession):
        """Test free tier rate limits."""
        rate_limiter = EpisodePublishingRateLimiter(session)

        free_limit = rate_limiter.get_daily_limit_for_tier("free")

        # Free tier should have reasonable limit
        assert free_limit > 0
        assert free_limit <= 5  # Typical free tier limit

    async def test_pro_tier_limits(self, session: AsyncSession):
        """Test pro tier rate limits."""
        rate_limiter = EpisodePublishingRateLimiter(session)

        pro_limit = rate_limiter.get_daily_limit_for_tier("pro")
        free_limit = rate_limiter.get_daily_limit_for_tier("free")

        # Pro should have higher limit than free
        assert pro_limit > free_limit

    async def test_enterprise_tier_limits(self, session: AsyncSession):
        """Test enterprise tier rate limits."""
        rate_limiter = EpisodePublishingRateLimiter(session)

        enterprise_limit = rate_limiter.get_daily_limit_for_tier("enterprise")
        pro_limit = rate_limiter.get_daily_limit_for_tier("pro")

        # Enterprise should have highest limit or unlimited
        assert enterprise_limit >= pro_limit

    async def test_unknown_tier_gets_default(self, session: AsyncSession):
        """Test that unknown tier gets default (free) limit."""
        rate_limiter = EpisodePublishingRateLimiter(session)

        unknown_limit = rate_limiter.get_daily_limit_for_tier("unknown_tier")
        free_limit = rate_limiter.get_daily_limit_for_tier("free")

        # Unknown should default to free tier
        assert unknown_limit == free_limit


class TestCrossUserIsolation:
    """Tests for ensuring rate limits are isolated per user."""

    async def test_user_limits_are_independent(
        self, session: AsyncSession, factory
    ):
        """Test that rate limits are independent per user."""
        user1 = await factory.create_user(session, email="user1@test.com")
        user2 = await factory.create_user(session, email="user2@test.com")
        podcast1 = await factory.create_podcast(session, user=user1)
        podcast2 = await factory.create_podcast(session, user=user2)

        rate_limiter = EpisodePublishingRateLimiter(session)

        # User1 publishes
        for _ in range(3):
            await rate_limiter.record_publish(
                user_id=user1.id,
                podcast_id=podcast1.podcast_id,
            )
        await session.commit()

        # User2 should still have full quota
        remaining_user2 = await rate_limiter.get_remaining_publishes(
            user_id=user2.id,
            podcast_id=podcast2.podcast_id,
            tier="free",
        )

        daily_limit = rate_limiter.get_daily_limit_for_tier("free")
        assert remaining_user2 == daily_limit
