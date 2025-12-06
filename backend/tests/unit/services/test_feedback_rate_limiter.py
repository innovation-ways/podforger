"""
Unit tests for FeedbackRateLimiter service (F080).

TDD RED Phase: Write failing tests first.
Tests rate limiting logic: 5 submissions/hour per user_id (auth) or IP (anon).
"""
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestFeedbackRateLimiter:
    """Tests for FeedbackRateLimiter service."""

    @pytest.fixture
    def mock_session(self):
        """Create mock async session."""
        session = AsyncMock()
        session.scalar = AsyncMock()
        return session

    @pytest.fixture
    def rate_limiter(self):
        """Create FeedbackRateLimiter instance."""
        from app.services.feedback_rate_limiter import FeedbackRateLimiter
        return FeedbackRateLimiter()

    def test_max_submissions_constant(self, rate_limiter):
        """Test MAX_SUBMISSIONS_PER_HOUR constant is 5."""
        assert rate_limiter.MAX_SUBMISSIONS_PER_HOUR == 5

    @pytest.mark.asyncio
    async def test_allows_first_submission_for_user(self, rate_limiter, mock_session):
        """Test first submission is allowed for authenticated user."""
        # 0 submissions in last hour
        mock_session.scalar.return_value = 0

        result = await rate_limiter.is_rate_limited(
            session=mock_session,
            user_id=123,
            ip_address="127.0.0.1"
        )

        assert result is False  # Not rate limited

    @pytest.mark.asyncio
    async def test_allows_first_submission_for_ip(self, rate_limiter, mock_session):
        """Test first submission is allowed for anonymous user (IP)."""
        # 0 submissions in last hour
        mock_session.scalar.return_value = 0

        result = await rate_limiter.is_rate_limited(
            session=mock_session,
            user_id=None,
            ip_address="192.168.1.100"
        )

        assert result is False  # Not rate limited

    @pytest.mark.asyncio
    async def test_allows_up_to_four_submissions(self, rate_limiter, mock_session):
        """Test 4 submissions (one less than max) is allowed."""
        # 4 submissions in last hour
        mock_session.scalar.return_value = 4

        result = await rate_limiter.is_rate_limited(
            session=mock_session,
            user_id=123,
            ip_address="127.0.0.1"
        )

        assert result is False  # Not rate limited

    @pytest.mark.asyncio
    async def test_blocks_at_five_submissions(self, rate_limiter, mock_session):
        """Test 5th submission is blocked (rate limited)."""
        # 5 submissions in last hour
        mock_session.scalar.return_value = 5

        result = await rate_limiter.is_rate_limited(
            session=mock_session,
            user_id=123,
            ip_address="127.0.0.1"
        )

        assert result is True  # Rate limited

    @pytest.mark.asyncio
    async def test_blocks_at_six_submissions(self, rate_limiter, mock_session):
        """Test 6th submission is blocked."""
        # 6 submissions in last hour
        mock_session.scalar.return_value = 6

        result = await rate_limiter.is_rate_limited(
            session=mock_session,
            user_id=123,
            ip_address="127.0.0.1"
        )

        assert result is True  # Rate limited

    @pytest.mark.asyncio
    async def test_uses_user_id_for_authenticated_users(self, rate_limiter, mock_session):
        """Test authenticated users are limited by user_id, not IP."""
        mock_session.scalar.return_value = 0

        await rate_limiter.is_rate_limited(
            session=mock_session,
            user_id=123,
            ip_address="192.168.1.1"
        )

        # Check that the query was made with user_id condition
        call_args = mock_session.scalar.call_args
        assert call_args is not None
        # The query should contain user_id filter for authenticated users
        query_str = str(call_args[0][0])
        assert "user_id" in query_str.lower()

    @pytest.mark.asyncio
    async def test_uses_ip_for_anonymous_users(self, rate_limiter, mock_session):
        """Test anonymous users are limited by IP address."""
        mock_session.scalar.return_value = 0

        await rate_limiter.is_rate_limited(
            session=mock_session,
            user_id=None,
            ip_address="192.168.1.100"
        )

        # Check that the query was made with ip_address condition
        call_args = mock_session.scalar.call_args
        assert call_args is not None
        # The query should contain ip_address filter for anonymous users
        query_str = str(call_args[0][0])
        assert "ip_address" in query_str.lower()

    @pytest.mark.asyncio
    async def test_handles_none_count_as_zero(self, rate_limiter, mock_session):
        """Test None count (no records) is treated as 0."""
        # Database returns None (no matching records)
        mock_session.scalar.return_value = None

        result = await rate_limiter.is_rate_limited(
            session=mock_session,
            user_id=123,
            ip_address="127.0.0.1"
        )

        assert result is False  # Not rate limited

    @pytest.mark.asyncio
    async def test_get_remaining_submissions_full_quota(self, rate_limiter, mock_session):
        """Test get_remaining_submissions with no prior submissions."""
        mock_session.scalar.return_value = 0

        result = await rate_limiter.get_remaining_submissions(
            session=mock_session,
            user_id=123,
            ip_address="127.0.0.1"
        )

        assert result == 5

    @pytest.mark.asyncio
    async def test_get_remaining_submissions_partial_quota(self, rate_limiter, mock_session):
        """Test get_remaining_submissions with some prior submissions."""
        mock_session.scalar.return_value = 3

        result = await rate_limiter.get_remaining_submissions(
            session=mock_session,
            user_id=123,
            ip_address="127.0.0.1"
        )

        assert result == 2

    @pytest.mark.asyncio
    async def test_get_remaining_submissions_exhausted(self, rate_limiter, mock_session):
        """Test get_remaining_submissions when quota exhausted."""
        mock_session.scalar.return_value = 5

        result = await rate_limiter.get_remaining_submissions(
            session=mock_session,
            user_id=123,
            ip_address="127.0.0.1"
        )

        assert result == 0

    @pytest.mark.asyncio
    async def test_get_remaining_submissions_over_limit(self, rate_limiter, mock_session):
        """Test get_remaining_submissions when over limit."""
        mock_session.scalar.return_value = 10

        result = await rate_limiter.get_remaining_submissions(
            session=mock_session,
            user_id=123,
            ip_address="127.0.0.1"
        )

        assert result == 0  # Never negative
