"""
Integration tests for Feedback Rate Limiter.

Tests rate limiting for feedback submissions.
"""

from datetime import UTC, datetime, timedelta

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
    async def rate_limiter(self):
        """Create rate limiter instance."""
        return FeedbackRateLimiter()

    async def test_first_feedback_allowed(
        self, session: AsyncSession, rate_limiter, factory
    ):
        """Test that first feedback submission is allowed."""
        user = await factory.create_user(session)
        test_ip = "192.168.1.1"

        is_limited = await rate_limiter.is_rate_limited(
            session=session,
            user_id=user.id,
            ip_address=test_ip
        )

        assert is_limited is False

    async def test_rate_limit_after_max_submissions(
        self, session: AsyncSession, rate_limiter, factory
    ):
        """Test rate limiting after max submissions."""
        user = await factory.create_user(session)
        test_ip = "192.168.1.2"
        max_per_hour = FeedbackRateLimiter.MAX_SUBMISSIONS_PER_HOUR

        # Create max submissions in database
        for _ in range(max_per_hour):
            submission = FeedbackSubmission(
                feedback_type="bug",
                email="test@example.com",
                subject="Test feedback",
                message="Test message",
                ip_address=test_ip,
                user_id=user.id,
                created_date=datetime.now(UTC)
            )
            session.add(submission)
        await session.commit()

        # Next submission should be rate limited
        is_limited = await rate_limiter.is_rate_limited(
            session=session,
            user_id=user.id,
            ip_address=test_ip
        )

        assert is_limited is True

    async def test_rate_limit_resets_after_window(
        self, session: AsyncSession, factory
    ):
        """Test that rate limit resets after time window."""
        user = await factory.create_user(session)
        test_ip = "192.168.1.3"

        # Create old feedback submissions (2 hours ago)
        for _ in range(5):
            submission = FeedbackSubmission(
                feedback_type="bug",
                email="test@example.com",
                subject="Old feedback",
                message="This is old feedback",
                ip_address=test_ip,
                user_id=user.id,
                created_date=datetime.now(UTC) - timedelta(hours=2)
            )
            session.add(submission)
        await session.commit()

        # Check rate limit with fresh limiter
        rate_limiter = FeedbackRateLimiter()
        is_limited = await rate_limiter.is_rate_limited(
            session=session,
            user_id=user.id,
            ip_address=test_ip
        )

        # Should be allowed since old submissions are outside window
        assert is_limited is False


class TestFeedbackSubmissionTracking:
    """Tests for tracking feedback submissions."""

    @pytest_asyncio.fixture
    async def rate_limiter(self):
        """Create rate limiter instance."""
        return FeedbackRateLimiter()

    async def test_record_submission(
        self, session: AsyncSession, rate_limiter, factory
    ):
        """Test recording a feedback submission."""
        user = await factory.create_user(session)
        test_ip = "192.168.1.4"

        # Get initial remaining
        initial_remaining = await rate_limiter.get_remaining_submissions(
            session=session,
            user_id=user.id,
            ip_address=test_ip
        )

        # Create a submission in database
        submission = FeedbackSubmission(
            feedback_type="bug",
            email="test@example.com",
            subject="Test feedback",
            message="Test message",
            ip_address=test_ip,
            user_id=user.id,
            created_date=datetime.now(UTC)
        )
        session.add(submission)
        await session.commit()

        final_remaining = await rate_limiter.get_remaining_submissions(
            session=session,
            user_id=user.id,
            ip_address=test_ip
        )

        assert final_remaining == initial_remaining - 1

    async def test_get_remaining_submissions(
        self, session: AsyncSession, rate_limiter, factory
    ):
        """Test getting remaining submission count."""
        user = await factory.create_user(session)
        test_ip = "192.168.1.5"

        # Record some submissions in database
        for _ in range(2):
            submission = FeedbackSubmission(
                feedback_type="bug",
                email="test@example.com",
                subject="Test feedback",
                message="Test message",
                ip_address=test_ip,
                user_id=user.id,
                created_date=datetime.now(UTC)
            )
            session.add(submission)
        await session.commit()

        remaining = await rate_limiter.get_remaining_submissions(
            session=session,
            user_id=user.id,
            ip_address=test_ip
        )
        max_allowed = FeedbackRateLimiter.MAX_SUBMISSIONS_PER_HOUR

        assert remaining == max_allowed - 2


class TestFeedbackRateLimitPerUser:
    """Tests for per-user rate limiting."""

    async def test_different_users_have_separate_limits(
        self, session: AsyncSession, factory
    ):
        """Test that different users have separate rate limits."""
        user1 = await factory.create_user(session, email="feedback1@test.com")
        user2 = await factory.create_user(session, email="feedback2@test.com")
        test_ip = "192.168.1.6"

        rate_limiter = FeedbackRateLimiter()

        # User1 submits feedback
        for _ in range(3):
            submission = FeedbackSubmission(
                feedback_type="bug",
                email="feedback1@test.com",
                subject="Test feedback",
                message="Test message",
                ip_address=test_ip,
                user_id=user1.id,
                created_date=datetime.now(UTC)
            )
            session.add(submission)
        await session.commit()

        # User2 should still have full quota
        remaining_user2 = await rate_limiter.get_remaining_submissions(
            session=session,
            user_id=user2.id,
            ip_address=test_ip
        )
        max_allowed = FeedbackRateLimiter.MAX_SUBMISSIONS_PER_HOUR

        assert remaining_user2 == max_allowed


class TestAnonymousFeedbackRateLimiting:
    """Tests for anonymous feedback rate limiting by IP."""

    async def test_anonymous_feedback_by_ip(
        self, session: AsyncSession
    ):
        """Test rate limiting anonymous feedback by IP address."""
        rate_limiter = FeedbackRateLimiter()
        test_ip = "192.168.1.100"
        max_per_hour = FeedbackRateLimiter.MAX_SUBMISSIONS_PER_HOUR

        # Record anonymous submissions from same IP (user_id=None)
        for _ in range(max_per_hour):
            submission = FeedbackSubmission(
                feedback_type="bug",
                email="anon@example.com",
                subject="Anonymous feedback",
                message="Test message",
                ip_address=test_ip,
                user_id=None,
                created_date=datetime.now(UTC)
            )
            session.add(submission)
        await session.commit()

        # Next submission from same IP should be rate limited
        is_limited = await rate_limiter.is_rate_limited(
            session=session,
            user_id=None,
            ip_address=test_ip
        )

        assert is_limited is True

    async def test_different_ips_have_separate_limits(
        self, session: AsyncSession
    ):
        """Test that different IPs have separate anonymous limits."""
        rate_limiter = FeedbackRateLimiter()
        ip1 = "10.0.0.1"
        ip2 = "10.0.0.2"

        # IP1 submits feedback
        for _ in range(3):
            submission = FeedbackSubmission(
                feedback_type="bug",
                email="anon@example.com",
                subject="Anonymous feedback",
                message="Test message",
                ip_address=ip1,
                user_id=None,
                created_date=datetime.now(UTC)
            )
            session.add(submission)
        await session.commit()

        # IP2 should still be allowed
        is_limited = await rate_limiter.is_rate_limited(
            session=session,
            user_id=None,
            ip_address=ip2
        )

        assert is_limited is False


# NOTE: The following test classes are disabled because these features
# are not yet implemented in FeedbackRateLimiter. These may be added in future.

# class TestFeedbackTypeSpecificLimits:
#     """Tests for feedback type specific rate limiting."""
#     # Skipped: get_limit_for_type() not implemented

# class TestFeedbackRateLimitReset:
#     """Tests for rate limit reset functionality."""
#     # Skipped: reset_user_limit() and get_next_reset_time() not implemented
