"""
Integration tests for Email Verification Rate Limiter.

Tests rate limiting for email verification requests using real database.
"""

from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.email_verification_rate_limiter import EmailVerificationRateLimiter
from app.models.email_verification_event import EmailVerificationEvent

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestEmailVerificationRateLimiting:
    """Tests for email verification rate limiting."""

    @pytest_asyncio.fixture
    async def rate_limiter(self, session: AsyncSession):
        """Create rate limiter instance."""
        return EmailVerificationRateLimiter(session)

    @pytest_asyncio.fixture
    async def test_user_for_rate_limit(self, session: AsyncSession, factory):
        """Create a test user for rate limit testing."""
        return await factory.create_user(session)

    async def test_first_request_allowed(
        self, session: AsyncSession, rate_limiter, test_user_for_rate_limit
    ):
        """Test that first verification request is allowed."""
        user = test_user_for_rate_limit

        is_allowed = await rate_limiter.check_rate_limit(
            user_id=user.id,
            email=user.email,
        )

        assert is_allowed is True

    async def test_rate_limit_after_multiple_requests(
        self, session: AsyncSession, rate_limiter, test_user_for_rate_limit
    ):
        """Test rate limiting after multiple requests."""
        user = test_user_for_rate_limit
        max_requests = rate_limiter.max_requests_per_hour

        # Record multiple attempts
        for i in range(max_requests):
            await rate_limiter.record_attempt(
                user_id=user.id,
                email=user.email,
            )
            await session.commit()

        # Next request should be rate limited
        is_allowed = await rate_limiter.check_rate_limit(
            user_id=user.id,
            email=user.email,
        )

        assert is_allowed is False

    async def test_rate_limit_resets_after_window(
        self, session: AsyncSession, test_user_for_rate_limit
    ):
        """Test that rate limit resets after time window."""
        user = test_user_for_rate_limit

        # Create old verification events (outside rate limit window)
        for _ in range(5):
            event = EmailVerificationEvent(
                user_id=user.id,
                email_address=user.email,
                event_type="verification_email_sent",
                event_status="success",
                created_at=datetime.now(UTC) - timedelta(hours=2),
            )
            session.add(event)
        await session.commit()

        # Create fresh rate limiter and check
        rate_limiter = EmailVerificationRateLimiter(session)
        is_allowed = await rate_limiter.check_rate_limit(
            user_id=user.id,
            email=user.email,
        )

        # Should be allowed since old events are outside window
        assert is_allowed is True


class TestEmailVerificationAttemptTracking:
    """Tests for tracking verification attempts."""

    @pytest_asyncio.fixture
    async def rate_limiter(self, session: AsyncSession):
        """Create rate limiter instance."""
        return EmailVerificationRateLimiter(session)

    async def test_record_attempt_creates_event(
        self, session: AsyncSession, rate_limiter, factory
    ):
        """Test that recording an attempt creates an event."""
        user = await factory.create_user(session)

        await rate_limiter.record_attempt(
            user_id=user.id,
            email=user.email,
            source_ip="192.168.1.1",
        )
        await session.commit()

        # Verify event was created
        result = await session.execute(
            select(EmailVerificationEvent).where(
                EmailVerificationEvent.user_id == user.id
            )
        )
        events = list(result.scalars().all())

        assert len(events) >= 1

    async def test_get_remaining_attempts(
        self, session: AsyncSession, rate_limiter, factory
    ):
        """Test getting remaining attempts count."""
        user = await factory.create_user(session)

        # Record some attempts
        initial_remaining = await rate_limiter.get_remaining_attempts(
            user_id=user.id,
            email=user.email,
        )

        await rate_limiter.record_attempt(user_id=user.id, email=user.email)
        await session.commit()

        final_remaining = await rate_limiter.get_remaining_attempts(
            user_id=user.id,
            email=user.email,
        )

        assert final_remaining == initial_remaining - 1


class TestEmailVerificationRateLimitPerEmail:
    """Tests for per-email rate limiting."""

    async def test_different_emails_have_separate_limits(
        self, session: AsyncSession, factory
    ):
        """Test that different email addresses have separate rate limits."""
        user1 = await factory.create_user(session, email="user1@example.com")
        user2 = await factory.create_user(session, email="user2@example.com")

        rate_limiter = EmailVerificationRateLimiter(session)

        # Record attempts for user1
        for _ in range(3):
            await rate_limiter.record_attempt(user_id=user1.id, email=user1.email)
        await session.commit()

        # User2 should still have full quota
        remaining_user2 = await rate_limiter.get_remaining_attempts(
            user_id=user2.id,
            email=user2.email,
        )

        assert remaining_user2 == rate_limiter.max_requests_per_hour

    async def test_rate_limit_by_ip_address(
        self, session: AsyncSession, factory
    ):
        """Test rate limiting also considers IP address."""
        user = await factory.create_user(session)
        rate_limiter = EmailVerificationRateLimiter(session)

        # Record attempts from same IP
        for _ in range(rate_limiter.max_requests_per_ip):
            await rate_limiter.record_attempt(
                user_id=user.id,
                email=user.email,
                source_ip="10.0.0.1",
            )
        await session.commit()

        # Check if rate limited by IP
        is_allowed = await rate_limiter.check_rate_limit(
            user_id=user.id,
            email=user.email,
            source_ip="10.0.0.1",
        )

        # Should be rate limited if max_requests_per_ip is configured
        if rate_limiter.max_requests_per_ip:
            assert is_allowed is False
