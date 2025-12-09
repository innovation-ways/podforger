"""
Integration tests for Feedback Rate Limiter.

Tests rate limiting for feedback submissions.
"""

from datetime import datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.feedback_rate_limiter import FeedbackRateLimiter
from app.models.feedback_submission import FeedbackSubmission

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestFeedbackRateLimiting:
    """Tests for feedback submission rate limiting."""

    @pytest_asyncio.fixture
    async def rate_limiter(self, session: AsyncSession):
        """Create rate limiter instance."""
        return FeedbackRateLimiter(session)

    async def test_first_feedback_allowed(
        self, session: AsyncSession, rate_limiter, factory
    ):
        """Test that first feedback submission is allowed."""
        user = await factory.create_user(session)

        is_allowed = await rate_limiter.check_rate_limit(user_id=user.id)

        assert is_allowed is True

    async def test_rate_limit_after_max_submissions(
        self, session: AsyncSession, rate_limiter, factory
    ):
        """Test rate limiting after max submissions."""
        user = await factory.create_user(session)
        max_per_hour = rate_limiter.max_submissions_per_hour

        # Record max submissions
        for _ in range(max_per_hour):
            await rate_limiter.record_submission(user_id=user.id)
            await session.commit()

        # Next submission should be rate limited
        is_allowed = await rate_limiter.check_rate_limit(user_id=user.id)

        assert is_allowed is False

    async def test_rate_limit_resets_after_window(
        self, session: AsyncSession, factory
    ):
        """Test that rate limit resets after time window."""
        user = await factory.create_user(session)

        # Create old feedback submissions
        for _ in range(5):
            submission = FeedbackSubmission(
                user_id=user.id,
                feedback_type="bug",
                subject="Old feedback",
                message="This is old feedback",
                status="pending",
                created_at=datetime.utcnow() - timedelta(hours=2),
            )
            session.add(submission)
        await session.commit()

        # Check rate limit with fresh limiter
        rate_limiter = FeedbackRateLimiter(session)
        is_allowed = await rate_limiter.check_rate_limit(user_id=user.id)

        # Should be allowed since old submissions are outside window
        assert is_allowed is True


class TestFeedbackSubmissionTracking:
    """Tests for tracking feedback submissions."""

    @pytest_asyncio.fixture
    async def rate_limiter(self, session: AsyncSession):
        """Create rate limiter instance."""
        return FeedbackRateLimiter(session)

    async def test_record_submission(
        self, session: AsyncSession, rate_limiter, factory
    ):
        """Test recording a feedback submission."""
        user = await factory.create_user(session)

        initial_count = await rate_limiter.get_submission_count(user_id=user.id)

        await rate_limiter.record_submission(user_id=user.id)
        await session.commit()

        final_count = await rate_limiter.get_submission_count(user_id=user.id)

        assert final_count == initial_count + 1

    async def test_get_remaining_submissions(
        self, session: AsyncSession, rate_limiter, factory
    ):
        """Test getting remaining submission count."""
        user = await factory.create_user(session)

        # Record some submissions
        await rate_limiter.record_submission(user_id=user.id)
        await rate_limiter.record_submission(user_id=user.id)
        await session.commit()

        remaining = await rate_limiter.get_remaining_submissions(user_id=user.id)
        max_allowed = rate_limiter.max_submissions_per_hour

        assert remaining == max_allowed - 2


class TestFeedbackRateLimitPerUser:
    """Tests for per-user rate limiting."""

    async def test_different_users_have_separate_limits(
        self, session: AsyncSession, factory
    ):
        """Test that different users have separate rate limits."""
        user1 = await factory.create_user(session, email="feedback1@test.com")
        user2 = await factory.create_user(session, email="feedback2@test.com")

        rate_limiter = FeedbackRateLimiter(session)

        # User1 submits feedback
        for _ in range(3):
            await rate_limiter.record_submission(user_id=user1.id)
        await session.commit()

        # User2 should still have full quota
        remaining_user2 = await rate_limiter.get_remaining_submissions(user_id=user2.id)
        max_allowed = rate_limiter.max_submissions_per_hour

        assert remaining_user2 == max_allowed


class TestAnonymousFeedbackRateLimiting:
    """Tests for anonymous feedback rate limiting by IP."""

    async def test_anonymous_feedback_by_ip(
        self, session: AsyncSession
    ):
        """Test rate limiting anonymous feedback by IP address."""
        rate_limiter = FeedbackRateLimiter(session)
        test_ip = "192.168.1.100"

        # Record anonymous submissions from same IP
        for _ in range(rate_limiter.max_anonymous_per_ip):
            await rate_limiter.record_anonymous_submission(source_ip=test_ip)
            await session.commit()

        # Next submission from same IP should be rate limited
        is_allowed = await rate_limiter.check_anonymous_rate_limit(source_ip=test_ip)

        assert is_allowed is False

    async def test_different_ips_have_separate_limits(
        self, session: AsyncSession
    ):
        """Test that different IPs have separate anonymous limits."""
        rate_limiter = FeedbackRateLimiter(session)
        ip1 = "10.0.0.1"
        ip2 = "10.0.0.2"

        # IP1 submits feedback
        for _ in range(3):
            await rate_limiter.record_anonymous_submission(source_ip=ip1)
        await session.commit()

        # IP2 should still be allowed
        is_allowed = await rate_limiter.check_anonymous_rate_limit(source_ip=ip2)

        assert is_allowed is True


class TestFeedbackTypeSpecificLimits:
    """Tests for feedback type specific rate limiting."""

    async def test_bug_reports_may_have_different_limits(
        self, session: AsyncSession, factory
    ):
        """Test that bug reports may have different limits than general feedback."""
        user = await factory.create_user(session)
        rate_limiter = FeedbackRateLimiter(session)

        # Get limits for different types
        general_limit = rate_limiter.get_limit_for_type("general")
        bug_limit = rate_limiter.get_limit_for_type("bug")

        # Bug reports might have higher limits to encourage reporting
        assert bug_limit >= general_limit

    async def test_feature_request_limits(
        self, session: AsyncSession, factory
    ):
        """Test feature request rate limits."""
        user = await factory.create_user(session)
        rate_limiter = FeedbackRateLimiter(session)

        # Feature requests should have reasonable limits
        feature_limit = rate_limiter.get_limit_for_type("feature")

        assert feature_limit > 0


class TestFeedbackRateLimitReset:
    """Tests for rate limit reset functionality."""

    async def test_admin_can_reset_user_limit(
        self, session: AsyncSession, factory
    ):
        """Test that admin can reset a user's rate limit."""
        user = await factory.create_user(session)
        rate_limiter = FeedbackRateLimiter(session)

        # User exhausts rate limit
        for _ in range(rate_limiter.max_submissions_per_hour):
            await rate_limiter.record_submission(user_id=user.id)
        await session.commit()

        # Verify rate limited
        is_limited = not await rate_limiter.check_rate_limit(user_id=user.id)
        assert is_limited is True

        # Admin resets limit
        await rate_limiter.reset_user_limit(user_id=user.id)
        await session.commit()

        # User should be able to submit again
        is_allowed = await rate_limiter.check_rate_limit(user_id=user.id)
        assert is_allowed is True

    async def test_get_next_reset_time(
        self, session: AsyncSession, factory
    ):
        """Test getting next rate limit reset time."""
        user = await factory.create_user(session)
        rate_limiter = FeedbackRateLimiter(session)

        # Record a submission
        await rate_limiter.record_submission(user_id=user.id)
        await session.commit()

        # Get next reset time
        reset_time = await rate_limiter.get_next_reset_time(user_id=user.id)

        # Reset time should be in the future (within an hour)
        assert reset_time is not None
        assert reset_time > datetime.utcnow()
        assert reset_time <= datetime.utcnow() + timedelta(hours=1)
