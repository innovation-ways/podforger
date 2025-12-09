"""
Integration tests for Brevo Email Service.

Tests email sending, webhook handling, and event tracking with mocked Brevo API.
"""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.brevo_email_service import BrevoEmailService
from app.models.email_verification_event import EmailVerificationEvent

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestBrevoEmailSending:
    """Tests for sending emails via Brevo."""

    @pytest_asyncio.fixture
    async def email_service(self):
        """Create Brevo email service with test API key."""
        return BrevoEmailService(api_key="test_api_key")

    @pytest.fixture
    def mock_httpx_client(self):
        """Mock httpx client for Brevo API calls."""
        with patch("app.services.brevo_email_service.httpx.AsyncClient") as mock:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"messageId": "msg_123"}
            mock_response.raise_for_status = MagicMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock.return_value.__aexit__ = AsyncMock(return_value=None)
            yield mock

    async def test_send_verification_email(
        self, session: AsyncSession, email_service, mock_httpx_client, factory
    ):
        """Test sending a verification email."""
        user = await factory.create_user(session)

        success = await email_service.send_verification_email(
            user_id=user.id,
            email=user.email,
            verification_url="https://podforger.com/verify?token=abc123",
            db=session,
            source_ip="192.168.1.1",
        )

        assert success is True

        # Verify event was logged
        result = await session.execute(
            select(EmailVerificationEvent).where(
                EmailVerificationEvent.user_id == user.id,
                EmailVerificationEvent.event_type == "verification_email_sent"
            )
        )
        event = result.scalar_one_or_none()

        assert event is not None
        assert event.event_status == "success"

    async def test_send_password_reset_email(
        self, session: AsyncSession, email_service, mock_httpx_client, factory
    ):
        """Test sending a password reset email."""
        user = await factory.create_user(session)

        success = await email_service.send_password_reset_email(
            user_id=user.id,
            email=user.email,
            reset_url="https://podforger.com/reset?token=xyz789",
            db=session,
        )

        assert success is True

        # Verify event was logged
        result = await session.execute(
            select(EmailVerificationEvent).where(
                EmailVerificationEvent.user_id == user.id,
                EmailVerificationEvent.event_type == "password_reset_email_sent"
            )
        )
        event = result.scalar_one_or_none()

        assert event is not None

    async def test_send_email_change_verification(
        self, session: AsyncSession, email_service, mock_httpx_client, factory
    ):
        """Test sending email change verification."""
        user = await factory.create_user(session)
        new_email = "newemail@example.com"

        success = await email_service.send_email_change_verification(
            user_id=user.id,
            new_email=new_email,
            verification_url="https://podforger.com/change-email?token=def456",
            db=session,
        )

        assert success is True


class TestBrevoEmailFailures:
    """Tests for handling email sending failures."""

    @pytest_asyncio.fixture
    async def email_service(self):
        """Create Brevo email service."""
        return BrevoEmailService(api_key="test_api_key")

    @pytest.fixture
    def mock_httpx_error(self):
        """Mock httpx client that raises an error."""
        import httpx

        with patch("app.services.brevo_email_service.httpx.AsyncClient") as mock:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.status_code = 400
            mock_response.text = "Bad request"
            mock_client.post = AsyncMock(
                side_effect=httpx.HTTPStatusError(
                    "Error",
                    request=MagicMock(),
                    response=mock_response
                )
            )
            mock.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock.return_value.__aexit__ = AsyncMock(return_value=None)
            yield mock

    async def test_email_send_failure_logged(
        self, session: AsyncSession, email_service, mock_httpx_error, factory
    ):
        """Test that email send failures are logged."""
        user = await factory.create_user(session)

        success = await email_service.send_verification_email(
            user_id=user.id,
            email=user.email,
            verification_url="https://podforger.com/verify?token=abc",
            db=session,
        )

        assert success is False

        # Verify failure was logged
        result = await session.execute(
            select(EmailVerificationEvent).where(
                EmailVerificationEvent.user_id == user.id,
                EmailVerificationEvent.event_status == "failure"
            )
        )
        event = result.scalar_one_or_none()

        assert event is not None
        assert event.error_message is not None


class TestBrevoWebhookHandling:
    """Tests for handling Brevo webhooks."""

    @pytest_asyncio.fixture
    async def email_service(self):
        """Create Brevo email service."""
        return BrevoEmailService(api_key="test_api_key")

    @pytest_asyncio.fixture
    async def sent_email_event(self, session: AsyncSession, factory):
        """Create a sent email event for webhook testing."""
        user = await factory.create_user(session)

        event = EmailVerificationEvent(
            user_id=user.id,
            email_address=user.email,
            event_type="verification_email_sent",
            event_status="success",
            brevo_message_id="msg_webhook_test",
        )
        session.add(event)
        await session.commit()
        await session.refresh(event)

        return event, user

    async def test_handle_delivered_webhook(
        self, session: AsyncSession, email_service, sent_email_event
    ):
        """Test handling a delivery webhook."""
        original_event, user = sent_email_event

        webhook_data = {
            "event": "delivered",
            "email": user.email,
            "message-id": original_event.brevo_message_id,
        }

        await email_service.handle_webhook(webhook_data, session)

        # Verify new event created for delivery status
        result = await session.execute(
            select(EmailVerificationEvent).where(
                EmailVerificationEvent.brevo_message_id == original_event.brevo_message_id
            ).order_by(EmailVerificationEvent.created_at.desc())
        )
        events = list(result.scalars().all())

        # Should have original + delivery status
        assert len(events) >= 2

    async def test_handle_bounce_webhook(
        self, session: AsyncSession, email_service, sent_email_event
    ):
        """Test handling a bounce webhook."""
        original_event, user = sent_email_event

        webhook_data = {
            "event": "hard_bounce",
            "email": user.email,
            "message-id": original_event.brevo_message_id,
        }

        await email_service.handle_webhook(webhook_data, session)

        # Verify bounce was recorded
        result = await session.execute(
            select(EmailVerificationEvent).where(
                EmailVerificationEvent.brevo_message_id == original_event.brevo_message_id,
                EmailVerificationEvent.event_status == "bounced"
            )
        )
        bounce_event = result.scalar_one_or_none()

        assert bounce_event is not None

    async def test_handle_opened_webhook(
        self, session: AsyncSession, email_service, sent_email_event
    ):
        """Test handling an opened webhook."""
        original_event, user = sent_email_event

        webhook_data = {
            "event": "opened",
            "email": user.email,
            "message-id": original_event.brevo_message_id,
        }

        await email_service.handle_webhook(webhook_data, session)

        # Verify opened was recorded
        result = await session.execute(
            select(EmailVerificationEvent).where(
                EmailVerificationEvent.brevo_message_id == original_event.brevo_message_id,
                EmailVerificationEvent.event_status == "opened"
            )
        )
        opened_event = result.scalar_one_or_none()

        assert opened_event is not None


class TestEmailEventTracking:
    """Tests for email event tracking."""

    async def test_track_email_with_source_ip(
        self, session: AsyncSession, factory
    ):
        """Test tracking email with source IP."""
        user = await factory.create_user(session)

        event = EmailVerificationEvent(
            user_id=user.id,
            email_address=user.email,
            event_type="verification_email_sent",
            event_status="success",
            source_ip="10.0.0.1",
        )
        session.add(event)
        await session.commit()

        assert event.source_ip == "10.0.0.1"

    async def test_track_email_with_user_agent(
        self, session: AsyncSession, factory
    ):
        """Test tracking email with user agent."""
        user = await factory.create_user(session)

        event = EmailVerificationEvent(
            user_id=user.id,
            email_address=user.email,
            event_type="verification_email_sent",
            event_status="success",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        )
        session.add(event)
        await session.commit()

        assert "Mozilla" in event.user_agent

    async def test_query_events_by_user(
        self, session: AsyncSession, factory
    ):
        """Test querying email events by user."""
        user = await factory.create_user(session)

        # Create multiple events
        for i in range(5):
            event = EmailVerificationEvent(
                user_id=user.id,
                email_address=user.email,
                event_type="verification_email_sent",
                event_status="success",
            )
            session.add(event)
        await session.commit()

        result = await session.execute(
            select(EmailVerificationEvent).where(
                EmailVerificationEvent.user_id == user.id
            )
        )
        events = list(result.scalars().all())

        assert len(events) == 5


class TestSpecialEmailTypes:
    """Tests for special email types."""

    @pytest_asyncio.fixture
    async def email_service(self):
        """Create Brevo email service."""
        return BrevoEmailService(api_key="test_api_key")

    @pytest.fixture
    def mock_httpx_client(self):
        """Mock httpx client for Brevo API calls."""
        with patch("app.services.brevo_email_service.httpx.AsyncClient") as mock:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"messageId": "msg_special"}
            mock_response.raise_for_status = MagicMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock.return_value.__aexit__ = AsyncMock(return_value=None)
            yield mock

    async def test_send_quota_insufficient_email(
        self, session: AsyncSession, email_service, mock_httpx_client, factory
    ):
        """Test sending quota insufficient email."""
        user = await factory.create_user(session)

        success = await email_service.send_quota_insufficient_email(
            user_id=user.id,
            email=user.email,
            first_name="Test",
            monthly_quota=100,
            monthly_used=100,
            alacarte_balance=0,
            db=session,
        )

        assert success is True

    async def test_send_schedule_paused_email(
        self, session: AsyncSession, email_service, mock_httpx_client, factory
    ):
        """Test sending schedule paused email."""
        user = await factory.create_user(session)

        success = await email_service.send_schedule_paused_email(
            user_id=user.id,
            email=user.email,
            first_name="Test",
            podcast_title="Test Podcast",
            schedule_description="Daily at 9am",
            pause_reason="quota_exceeded",
            consecutive_failures=3,
            db=session,
        )

        assert success is True
