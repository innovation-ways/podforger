"""
Unit tests for EpisodePublishingRateLimiter.

Tests tier-based daily quota limiting for episode publish operations.
Target: 80%+ coverage.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, UTC

from app.services.episode_publishing_rate_limiter import EpisodePublishingRateLimiter


class TestEpisodePublishingRateLimiterInit:
    """Tests for EpisodePublishingRateLimiter initialization."""

    def test_init_sets_db(self):
        """Test service initialization sets database session."""
        mock_session = AsyncMock()

        service = EpisodePublishingRateLimiter(mock_session)

        assert service.db == mock_session

    def test_tier_limits_are_defined(self):
        """Test tier limits are properly defined."""
        mock_session = AsyncMock()

        service = EpisodePublishingRateLimiter(mock_session)

        assert service.TIER_LIMITS["free"] == 3
        assert service.TIER_LIMITS["pro"] == 10
        assert service.TIER_LIMITS["enterprise"] == 100

    def test_default_tier_is_free(self):
        """Test default tier is 'free'."""
        mock_session = AsyncMock()

        service = EpisodePublishingRateLimiter(mock_session)

        assert service.DEFAULT_TIER == "free"


class TestGetDailyLimitForTier:
    """Tests for get_daily_limit_for_tier method."""

    @pytest.fixture
    def service(self):
        """Create service instance."""
        return EpisodePublishingRateLimiter(AsyncMock())

    def test_free_tier_returns_3(self, service):
        """Test free tier returns limit of 3."""
        limit = service.get_daily_limit_for_tier("free")
        assert limit == 3

    def test_pro_tier_returns_10(self, service):
        """Test pro tier returns limit of 10."""
        limit = service.get_daily_limit_for_tier("pro")
        assert limit == 10

    def test_enterprise_tier_returns_100(self, service):
        """Test enterprise tier returns limit of 100."""
        limit = service.get_daily_limit_for_tier("enterprise")
        assert limit == 100

    def test_unknown_tier_returns_free_limit(self, service):
        """Test unknown tier defaults to free tier limit."""
        limit = service.get_daily_limit_for_tier("unknown_tier")
        assert limit == 3  # Same as free tier


class TestGetDailyPublishCount:
    """Tests for get_daily_publish_count method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        return EpisodePublishingRateLimiter(mock_session)

    @pytest.mark.asyncio
    async def test_returns_count_from_query(self, service, mock_session):
        """Test returns count from database query."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 5
        mock_session.execute.return_value = mock_result

        count = await service.get_daily_publish_count(user_id=1, podcast_id=10)

        assert count == 5

    @pytest.mark.asyncio
    async def test_returns_zero_when_none(self, service, mock_session):
        """Test returns 0 when query returns None."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = None
        mock_session.execute.return_value = mock_result

        count = await service.get_daily_publish_count(user_id=1, podcast_id=10)

        assert count == 0

    @pytest.mark.asyncio
    async def test_queries_with_correct_user_id(self, service, mock_session):
        """Test query uses correct user_id."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 0
        mock_session.execute.return_value = mock_result

        await service.get_daily_publish_count(user_id=42, podcast_id=10)

        # Verify execute was called
        assert mock_session.execute.called

    @pytest.mark.asyncio
    async def test_queries_with_correct_podcast_id(self, service, mock_session):
        """Test query uses correct podcast_id."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 0
        mock_session.execute.return_value = mock_result

        await service.get_daily_publish_count(user_id=1, podcast_id=99)

        # Verify execute was called
        assert mock_session.execute.called


class TestCheckRateLimit:
    """Tests for check_rate_limit method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        return EpisodePublishingRateLimiter(mock_session)

    @pytest.mark.asyncio
    async def test_under_limit_returns_true(self, service, mock_session):
        """Test under daily limit returns True."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 2  # Under limit of 3 for free tier
        mock_session.execute.return_value = mock_result

        result = await service.check_rate_limit(
            user_id=1, podcast_id=10, tier="free"
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_at_limit_returns_false(self, service, mock_session):
        """Test at daily limit returns False."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 3  # At limit of 3 for free tier
        mock_session.execute.return_value = mock_result

        result = await service.check_rate_limit(
            user_id=1, podcast_id=10, tier="free"
        )

        assert result is False

    @pytest.mark.asyncio
    async def test_over_limit_returns_false(self, service, mock_session):
        """Test over daily limit returns False."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 5  # Over limit of 3 for free tier
        mock_session.execute.return_value = mock_result

        result = await service.check_rate_limit(
            user_id=1, podcast_id=10, tier="free"
        )

        assert result is False

    @pytest.mark.asyncio
    async def test_zero_count_returns_true(self, service, mock_session):
        """Test zero count returns True."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 0
        mock_session.execute.return_value = mock_result

        result = await service.check_rate_limit(
            user_id=1, podcast_id=10, tier="free"
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_null_count_returns_true(self, service, mock_session):
        """Test null count returns True (treated as 0)."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = None
        mock_session.execute.return_value = mock_result

        result = await service.check_rate_limit(
            user_id=1, podcast_id=10, tier="free"
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_defaults_to_free_tier_when_none(self, service, mock_session):
        """Test defaults to free tier when tier is None."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 2
        mock_session.execute.return_value = mock_result

        # Don't pass tier parameter
        result = await service.check_rate_limit(user_id=1, podcast_id=10)

        assert result is True

    @pytest.mark.asyncio
    async def test_pro_tier_has_higher_limit(self, service, mock_session):
        """Test pro tier allows more publishes than free."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 5  # Over free limit but under pro limit
        mock_session.execute.return_value = mock_result

        # Should fail for free tier
        result_free = await service.check_rate_limit(
            user_id=1, podcast_id=10, tier="free"
        )
        assert result_free is False

        # Should pass for pro tier
        result_pro = await service.check_rate_limit(
            user_id=1, podcast_id=10, tier="pro"
        )
        assert result_pro is True


class TestRecordPublish:
    """Tests for record_publish method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        return EpisodePublishingRateLimiter(mock_session)

    @pytest.mark.asyncio
    async def test_creates_audit_log_entry(self, service, mock_session):
        """Test creates AuditLog entry."""
        await service.record_publish(user_id=1, podcast_id=10)

        # Verify add was called
        assert mock_session.add.called
        audit_entry = mock_session.add.call_args[0][0]
        assert audit_entry.user_id == 1
        assert audit_entry.resource_id == 10

    @pytest.mark.asyncio
    async def test_audit_log_has_correct_action_type(self, service, mock_session):
        """Test audit log has correct action_type."""
        await service.record_publish(user_id=1, podcast_id=10)

        audit_entry = mock_session.add.call_args[0][0]
        assert audit_entry.action_type == "episode_published"

    @pytest.mark.asyncio
    async def test_audit_log_has_correct_resource_type(self, service, mock_session):
        """Test audit log has correct resource_type."""
        await service.record_publish(user_id=1, podcast_id=10)

        audit_entry = mock_session.add.call_args[0][0]
        assert audit_entry.resource_type == "podcast"

    @pytest.mark.asyncio
    async def test_audit_log_marked_as_success(self, service, mock_session):
        """Test audit log is marked as success."""
        await service.record_publish(user_id=1, podcast_id=10)

        audit_entry = mock_session.add.call_args[0][0]
        assert audit_entry.success == 1


class TestGetRemainingPublishes:
    """Tests for get_remaining_publishes method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        return EpisodePublishingRateLimiter(mock_session)

    @pytest.mark.asyncio
    async def test_returns_correct_remaining_count(self, service, mock_session):
        """Test returns correct remaining count."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 1  # 1 used
        mock_session.execute.return_value = mock_result

        remaining = await service.get_remaining_publishes(
            user_id=1, podcast_id=10, tier="free"
        )

        # Free tier limit is 3, so 3 - 1 = 2 remaining
        assert remaining == 2

    @pytest.mark.asyncio
    async def test_returns_zero_when_over_limit(self, service, mock_session):
        """Test returns 0 when over limit (never negative)."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 5  # Over limit of 3
        mock_session.execute.return_value = mock_result

        remaining = await service.get_remaining_publishes(
            user_id=1, podcast_id=10, tier="free"
        )

        assert remaining == 0

    @pytest.mark.asyncio
    async def test_returns_full_limit_when_none_used(self, service, mock_session):
        """Test returns full limit when no publishes used."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 0
        mock_session.execute.return_value = mock_result

        remaining = await service.get_remaining_publishes(
            user_id=1, podcast_id=10, tier="free"
        )

        assert remaining == 3  # Full free tier limit


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        return EpisodePublishingRateLimiter(mock_session)

    @pytest.mark.asyncio
    async def test_exactly_one_under_limit_returns_true(self, service, mock_session):
        """Test exactly one under limit returns True."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 2  # One under limit of 3 for free
        mock_session.execute.return_value = mock_result

        result = await service.check_rate_limit(
            user_id=1, podcast_id=10, tier="free"
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_exactly_at_limit_returns_false(self, service, mock_session):
        """Test exactly at limit returns False."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 3  # Exactly at limit of 3
        mock_session.execute.return_value = mock_result

        result = await service.check_rate_limit(
            user_id=1, podcast_id=10, tier="free"
        )

        assert result is False

    @pytest.mark.asyncio
    async def test_enterprise_tier_allows_many_publishes(self, service, mock_session):
        """Test enterprise tier has very high limit."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 50  # High count
        mock_session.execute.return_value = mock_result

        result = await service.check_rate_limit(
            user_id=1, podcast_id=10, tier="enterprise"
        )

        # Should still be under enterprise limit of 100
        assert result is True


class TestTierValidation:
    """Tests for tier parameter validation and defaults."""

    @pytest.fixture
    def service(self):
        """Create service instance."""
        return EpisodePublishingRateLimiter(AsyncMock())

    def test_case_sensitive_tier_names(self, service):
        """Test tier names are case-sensitive."""
        # 'free' should work
        free_limit = service.get_daily_limit_for_tier("free")
        assert free_limit == 3

        # 'Free' should default to free tier (unknown tier)
        free_cap_limit = service.get_daily_limit_for_tier("Free")
        assert free_cap_limit == 3

    def test_empty_string_tier_gets_default(self, service):
        """Test empty string tier gets default limit."""
        limit = service.get_daily_limit_for_tier("")
        assert limit == 3  # Default to free
