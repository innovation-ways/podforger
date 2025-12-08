"""
Unit tests for EpisodePublishingRateLimiter.

Tests rate limiting for episode publish/unpublish operations.
Target: 80%+ coverage.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta, timezone

from app.services.episode_publishing_rate_limiter import EpisodePublishingRateLimiter
from app.models.audit import SecurityIncident


class TestEpisodePublishingRateLimiterInit:
    """Tests for EpisodePublishingRateLimiter initialization."""

    def test_init_sets_db(self):
        """Test service initialization sets database session."""
        mock_session = AsyncMock()

        service = EpisodePublishingRateLimiter(mock_session)

        assert service.db == mock_session

    def test_default_rate_limit_is_10(self):
        """Test default rate limit is 10 requests."""
        mock_session = AsyncMock()

        service = EpisodePublishingRateLimiter(mock_session)

        assert service.rate_limit == 10

    def test_default_time_window_is_1_minute(self):
        """Test default time window is 1 minute."""
        mock_session = AsyncMock()

        service = EpisodePublishingRateLimiter(mock_session)

        assert service.time_window_minutes == 1


class TestCheckPublishingRateLimit:
    """Tests for check_publishing_rate_limit method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        return EpisodePublishingRateLimiter(mock_session)

    @pytest.mark.asyncio
    async def test_under_rate_limit_returns_true(self, service, mock_session):
        """Test under rate limit returns True."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 5  # Under limit of 10
        mock_session.execute.return_value = mock_result

        result = await service.check_publishing_rate_limit(user_id=5)

        assert result is True

    @pytest.mark.asyncio
    async def test_zero_count_returns_true(self, service, mock_session):
        """Test zero count returns True."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 0
        mock_session.execute.return_value = mock_result

        result = await service.check_publishing_rate_limit(user_id=5)

        assert result is True

    @pytest.mark.asyncio
    async def test_null_count_returns_true(self, service, mock_session):
        """Test null count returns True (treated as 0)."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = None
        mock_session.execute.return_value = mock_result

        result = await service.check_publishing_rate_limit(user_id=5)

        assert result is True

    @pytest.mark.asyncio
    async def test_at_rate_limit_returns_false(self, service, mock_session):
        """Test at rate limit returns False."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10  # At limit of 10
        mock_session.execute.return_value = mock_result

        with patch(
            "app.services.episode_publishing_rate_limiter.SecurityIncident"
        ) as MockIncident:
            result = await service.check_publishing_rate_limit(user_id=5)

        assert result is False

    @pytest.mark.asyncio
    async def test_over_rate_limit_returns_false(self, service, mock_session):
        """Test over rate limit returns False."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 15  # Over limit of 10
        mock_session.execute.return_value = mock_result

        with patch(
            "app.services.episode_publishing_rate_limiter.SecurityIncident"
        ) as MockIncident:
            result = await service.check_publishing_rate_limit(user_id=5)

        assert result is False

    @pytest.mark.asyncio
    async def test_rate_limit_exceeded_logs_security_incident(
        self, service, mock_session
    ):
        """Test rate limit exceeded creates security incident."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10  # At limit
        mock_session.execute.return_value = mock_result

        with patch(
            "app.services.episode_publishing_rate_limiter.SecurityIncident"
        ) as MockIncident:
            mock_incident = MagicMock()
            MockIncident.return_value = mock_incident

            await service.check_publishing_rate_limit(user_id=5)

            MockIncident.assert_called_once()
            mock_session.add.assert_called_once_with(mock_incident)
            mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_security_incident_includes_user_id(self, service, mock_session):
        """Test security incident includes user_id."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10
        mock_session.execute.return_value = mock_result

        with patch(
            "app.services.episode_publishing_rate_limiter.SecurityIncident"
        ) as MockIncident:
            await service.check_publishing_rate_limit(user_id=42)

            call_kwargs = MockIncident.call_args.kwargs
            assert call_kwargs["user_id"] == 42

    @pytest.mark.asyncio
    async def test_security_incident_includes_ip_address(self, service, mock_session):
        """Test security incident includes IP address when provided."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10
        mock_session.execute.return_value = mock_result

        with patch(
            "app.services.episode_publishing_rate_limiter.SecurityIncident"
        ) as MockIncident:
            await service.check_publishing_rate_limit(
                user_id=5, ip_address="192.168.1.1"
            )

            call_kwargs = MockIncident.call_args.kwargs
            assert call_kwargs["source_ip"] == "192.168.1.1"

    @pytest.mark.asyncio
    async def test_security_incident_includes_user_agent(self, service, mock_session):
        """Test security incident includes user agent in description when provided."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10
        mock_session.execute.return_value = mock_result

        with patch(
            "app.services.episode_publishing_rate_limiter.SecurityIncident"
        ) as MockIncident:
            await service.check_publishing_rate_limit(
                user_id=5, user_agent="Mozilla/5.0"
            )

            call_kwargs = MockIncident.call_args.kwargs
            # User agent is embedded in description field
            assert "Mozilla/5.0" in call_kwargs["description"]

    @pytest.mark.asyncio
    async def test_security_incident_type_is_correct(self, service, mock_session):
        """Test security incident has correct type."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10
        mock_session.execute.return_value = mock_result

        with patch(
            "app.services.episode_publishing_rate_limiter.SecurityIncident"
        ) as MockIncident:
            await service.check_publishing_rate_limit(user_id=5)

            call_kwargs = MockIncident.call_args.kwargs
            assert call_kwargs["incident_type"] == "episode_publishing_rate_limit_exceeded"
            assert call_kwargs["severity"] == "medium"

    @pytest.mark.asyncio
    async def test_security_incident_details_include_counts(
        self, service, mock_session
    ):
        """Test security incident description includes attempt count and limit."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 12
        mock_session.execute.return_value = mock_result

        with patch(
            "app.services.episode_publishing_rate_limiter.SecurityIncident"
        ) as MockIncident:
            await service.check_publishing_rate_limit(user_id=5)

            call_kwargs = MockIncident.call_args.kwargs
            # Counts are embedded in description field
            assert "12" in call_kwargs["description"]
            assert "10" in call_kwargs["description"]

    @pytest.mark.asyncio
    async def test_under_limit_does_not_create_security_incident(
        self, service, mock_session
    ):
        """Test under limit does not create security incident."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 5  # Under limit
        mock_session.execute.return_value = mock_result

        await service.check_publishing_rate_limit(user_id=5)

        mock_session.add.assert_not_called()
        mock_session.commit.assert_not_called()


class TestRateLimitQuery:
    """Tests for rate limit SQL query behavior."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        return EpisodePublishingRateLimiter(mock_session)

    @pytest.mark.asyncio
    async def test_query_uses_correct_user_id(self, service, mock_session):
        """Test query uses correct user_id parameter."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 0
        mock_session.execute.return_value = mock_result

        await service.check_publishing_rate_limit(user_id=42)

        # Check that execute was called with user_id parameter
        call_args = mock_session.execute.call_args
        params = call_args[0][1]  # Second positional argument is params
        assert params["user_id"] == 42

    @pytest.mark.asyncio
    async def test_query_time_window_is_recent(self, service, mock_session):
        """Test query time window is within the last minute."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 0
        mock_session.execute.return_value = mock_result

        await service.check_publishing_rate_limit(user_id=5)

        # Check that execute was called with time_window parameter
        call_args = mock_session.execute.call_args
        params = call_args[0][1]
        time_window = params["time_window"]

        # Should be approximately 1 minute ago
        now = datetime.now(timezone.utc)
        expected = now - timedelta(minutes=1)
        # Allow 5 second tolerance
        assert abs((time_window - expected).total_seconds()) < 5


class TestCustomRateLimits:
    """Tests for custom rate limit configurations."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    def test_custom_rate_limit(self, mock_session):
        """Test custom rate limit can be set."""
        service = EpisodePublishingRateLimiter(mock_session)
        service.rate_limit = 5

        assert service.rate_limit == 5

    def test_custom_time_window(self, mock_session):
        """Test custom time window can be set."""
        service = EpisodePublishingRateLimiter(mock_session)
        service.time_window_minutes = 5

        assert service.time_window_minutes == 5

    @pytest.mark.asyncio
    async def test_custom_rate_limit_enforced(self, mock_session):
        """Test custom rate limit is enforced."""
        service = EpisodePublishingRateLimiter(mock_session)
        service.rate_limit = 3

        mock_result = MagicMock()
        mock_result.scalar.return_value = 3  # At custom limit
        mock_session.execute.return_value = mock_result

        with patch(
            "app.services.episode_publishing_rate_limiter.SecurityIncident"
        ) as MockIncident:
            result = await service.check_publishing_rate_limit(user_id=5)

        assert result is False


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
        mock_result.scalar.return_value = 9  # One under limit of 10
        mock_session.execute.return_value = mock_result

        result = await service.check_publishing_rate_limit(user_id=5)

        assert result is True

    @pytest.mark.asyncio
    async def test_empty_optional_params(self, service, mock_session):
        """Test with None for optional parameters."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10
        mock_session.execute.return_value = mock_result

        with patch(
            "app.services.episode_publishing_rate_limiter.SecurityIncident"
        ) as MockIncident:
            await service.check_publishing_rate_limit(
                user_id=5, ip_address=None, user_agent=None
            )

            call_kwargs = MockIncident.call_args.kwargs
            # Service uses source_ip (not ip_address)
            assert call_kwargs["source_ip"] is None
            # User agent is embedded in description as "None"
            assert "None" in call_kwargs["description"]

    @pytest.mark.asyncio
    async def test_security_incident_action_taken_message(self, service, mock_session):
        """Test security incident description contains action taken message."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10
        mock_session.execute.return_value = mock_result

        with patch(
            "app.services.episode_publishing_rate_limiter.SecurityIncident"
        ) as MockIncident:
            await service.check_publishing_rate_limit(user_id=5)

            call_kwargs = MockIncident.call_args.kwargs
            # Action is embedded in description field
            assert "blocked" in call_kwargs["description"].lower()
            assert "rate limit" in call_kwargs["description"].lower()
