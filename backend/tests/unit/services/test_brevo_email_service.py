"""
Unit tests for BrevoEmailService.

Tests transactional email sending via Brevo API.
Target: 80%+ coverage.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import httpx

from app.services.brevo_email_service import BrevoEmailService


class TestBrevoEmailServiceInit:
    """Tests for service initialization."""

    def test_init_with_default_api_key(self):
        """Test initialization with default API key from settings."""
        with patch("app.services.brevo_email_service.settings") as mock_settings:
            mock_settings.BREVO_API_KEY = "default-key"
            mock_settings.BREVO_FROM_EMAIL = "from@example.com"
            mock_settings.BREVO_FROM_NAME = "PodForger"

            service = BrevoEmailService()

            assert service.api_key == "default-key"
            assert service.from_email == "from@example.com"
            assert service.from_name == "PodForger"

    def test_init_with_custom_api_key(self):
        """Test initialization with custom API key."""
        with patch("app.services.brevo_email_service.settings") as mock_settings:
            mock_settings.BREVO_FROM_EMAIL = "from@example.com"
            mock_settings.BREVO_FROM_NAME = "PodForger"

            service = BrevoEmailService(api_key="custom-key")

            assert service.api_key == "custom-key"


class TestBrevoEmailServiceSendVerification:
    """Tests for send_verification_email method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self):
        """Create service instance."""
        with patch("app.services.brevo_email_service.settings") as mock_settings:
            mock_settings.BREVO_API_KEY = "test-key"
            mock_settings.BREVO_FROM_EMAIL = "from@example.com"
            mock_settings.BREVO_FROM_NAME = "PodForger"
            return BrevoEmailService()

    @pytest.mark.asyncio
    async def test_send_verification_email_success(self, service, mock_session):
        """Test successful verification email sending."""
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.json.return_value = {"messageId": "msg-123"}
            mock_client.post.return_value = mock_response
            mock_client_cls.return_value.__aenter__.return_value = mock_client

            result = await service.send_verification_email(
                user_id=1,
                email="user@example.com",
                verification_url="https://example.com/verify?token=abc",
                db=mock_session,
            )

            assert result is True
            mock_session.add.assert_called_once()
            mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_verification_email_api_error(self, service, mock_session):
        """Test verification email failure due to API error."""
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.status_code = 400
            mock_response.text = "Bad Request"
            mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
                "Error", request=MagicMock(), response=mock_response
            )
            mock_client.post.return_value = mock_response
            mock_client_cls.return_value.__aenter__.return_value = mock_client

            result = await service.send_verification_email(
                user_id=1,
                email="user@example.com",
                verification_url="https://example.com/verify?token=abc",
                db=mock_session,
            )

            assert result is False
            mock_session.add.assert_called_once()
            mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_verification_email_network_error(self, service, mock_session):
        """Test verification email failure due to network error."""
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post.side_effect = Exception("Network error")
            mock_client_cls.return_value.__aenter__.return_value = mock_client

            result = await service.send_verification_email(
                user_id=1,
                email="user@example.com",
                verification_url="https://example.com/verify?token=abc",
                db=mock_session,
            )

            assert result is False


class TestBrevoEmailServiceSendResend:
    """Tests for send_verification_resend_email method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self):
        """Create service instance."""
        with patch("app.services.brevo_email_service.settings") as mock_settings:
            mock_settings.BREVO_API_KEY = "test-key"
            mock_settings.BREVO_FROM_EMAIL = "from@example.com"
            mock_settings.BREVO_FROM_NAME = "PodForger"
            return BrevoEmailService()

    @pytest.mark.asyncio
    async def test_send_verification_resend_success(self, service, mock_session):
        """Test successful verification resend email."""
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.json.return_value = {"messageId": "msg-456"}
            mock_client.post.return_value = mock_response
            mock_client_cls.return_value.__aenter__.return_value = mock_client

            result = await service.send_verification_resend_email(
                user_id=1,
                email="user@example.com",
                verification_url="https://example.com/verify?token=abc",
                db=mock_session,
            )

            assert result is True


class TestBrevoEmailServiceEmailChange:
    """Tests for email change related methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self):
        """Create service instance."""
        with patch("app.services.brevo_email_service.settings") as mock_settings:
            mock_settings.BREVO_API_KEY = "test-key"
            mock_settings.BREVO_FROM_EMAIL = "from@example.com"
            mock_settings.BREVO_FROM_NAME = "PodForger"
            return BrevoEmailService()

    @pytest.mark.asyncio
    async def test_send_email_change_verification_success(self, service, mock_session):
        """Test successful email change verification email."""
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.json.return_value = {"messageId": "msg-789"}
            mock_client.post.return_value = mock_response
            mock_client_cls.return_value.__aenter__.return_value = mock_client

            result = await service.send_email_change_verification(
                user_id=1,
                new_email="new@example.com",
                verification_url="https://example.com/verify?token=abc",
                db=mock_session,
            )

            assert result is True

    @pytest.mark.asyncio
    async def test_send_email_change_notification_success(self, service, mock_session):
        """Test successful email change notification email."""
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.json.return_value = {"messageId": "msg-101"}
            mock_client.post.return_value = mock_response
            mock_client_cls.return_value.__aenter__.return_value = mock_client

            result = await service.send_email_change_notification(
                user_id=1,
                old_email="old@example.com",
                new_email="new@example.com",
                cancellation_url="https://example.com/cancel?token=abc",
                db=mock_session,
            )

            assert result is True


class TestBrevoEmailServiceQuota:
    """Tests for quota-related email methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self):
        """Create service instance."""
        with patch("app.services.brevo_email_service.settings") as mock_settings:
            mock_settings.BREVO_API_KEY = "test-key"
            mock_settings.BREVO_FROM_EMAIL = "from@example.com"
            mock_settings.BREVO_FROM_NAME = "PodForger"
            return BrevoEmailService()

    @pytest.mark.asyncio
    async def test_send_quota_insufficient_email_success(self, service, mock_session):
        """Test successful quota insufficient email."""
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.json.return_value = {"messageId": "msg-quota"}
            mock_client.post.return_value = mock_response
            mock_client_cls.return_value.__aenter__.return_value = mock_client

            result = await service.send_quota_insufficient_email(
                user_id=1,
                email="user@example.com",
                first_name="John",
                monthly_quota=100,
                monthly_used=100,
                alacarte_balance=0,
                db=mock_session,
            )

            assert result is True


class TestBrevoEmailServiceSchedulePaused:
    """Tests for schedule paused email method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self):
        """Create service instance."""
        with patch("app.services.brevo_email_service.settings") as mock_settings:
            mock_settings.BREVO_API_KEY = "test-key"
            mock_settings.BREVO_FROM_EMAIL = "from@example.com"
            mock_settings.BREVO_FROM_NAME = "PodForger"
            return BrevoEmailService()

    @pytest.mark.asyncio
    async def test_send_schedule_paused_email_quota_reason(self, service, mock_session):
        """Test schedule paused email with quota reason."""
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.json.return_value = {"messageId": "msg-paused"}
            mock_client.post.return_value = mock_response
            mock_client_cls.return_value.__aenter__.return_value = mock_client

            result = await service.send_schedule_paused_email(
                user_id=1,
                email="user@example.com",
                first_name="John",
                podcast_title="My Podcast",
                schedule_description="Daily at 9am",
                pause_reason="quota_exceeded",
                consecutive_failures=0,
                db=mock_session,
            )

            assert result is True

    @pytest.mark.asyncio
    async def test_send_schedule_paused_email_max_retries_reason(self, service, mock_session):
        """Test schedule paused email with max_retries reason."""
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.json.return_value = {"messageId": "msg-retries"}
            mock_client.post.return_value = mock_response
            mock_client_cls.return_value.__aenter__.return_value = mock_client

            result = await service.send_schedule_paused_email(
                user_id=1,
                email="user@example.com",
                first_name="John",
                podcast_title="My Podcast",
                schedule_description="Weekly",
                pause_reason="max_retries",
                consecutive_failures=3,
                db=mock_session,
            )

            assert result is True

    @pytest.mark.asyncio
    async def test_send_schedule_paused_email_manual_reason(self, service, mock_session):
        """Test schedule paused email with manual reason."""
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.json.return_value = {"messageId": "msg-manual"}
            mock_client.post.return_value = mock_response
            mock_client_cls.return_value.__aenter__.return_value = mock_client

            result = await service.send_schedule_paused_email(
                user_id=1,
                email="user@example.com",
                first_name="John",
                podcast_title="My Podcast",
                schedule_description="Monthly",
                pause_reason="manual",
                consecutive_failures=0,
                db=mock_session,
            )

            assert result is True


class TestBrevoEmailServiceWebhook:
    """Tests for webhook handling."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self):
        """Create service instance."""
        with patch("app.services.brevo_email_service.settings") as mock_settings:
            mock_settings.BREVO_API_KEY = "test-key"
            mock_settings.BREVO_FROM_EMAIL = "from@example.com"
            mock_settings.BREVO_FROM_NAME = "PodForger"
            return BrevoEmailService()

    @pytest.mark.asyncio
    async def test_handle_webhook_delivered(self, service, mock_session):
        """Test handling delivered webhook event."""
        mock_original = MagicMock()
        mock_original.user_id = 1
        mock_original.event_type = "verification_email_sent"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_original
        mock_session.execute.return_value = mock_result

        webhook_data = {
            "event": "delivered",
            "email": "user@example.com",
            "message-id": "msg-123",
        }

        await service.handle_webhook(webhook_data, mock_session)

        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_handle_webhook_hard_bounce(self, service, mock_session):
        """Test handling hard bounce webhook event."""
        mock_original = MagicMock()
        mock_original.user_id = 1
        mock_original.event_type = "verification_email_sent"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_original
        mock_session.execute.return_value = mock_result

        webhook_data = {
            "event": "hard_bounce",
            "email": "user@example.com",
            "message-id": "msg-123",
        }

        await service.handle_webhook(webhook_data, mock_session)

        mock_session.add.assert_called_once()

    @pytest.mark.asyncio
    async def test_handle_webhook_soft_bounce(self, service, mock_session):
        """Test handling soft bounce webhook event."""
        mock_original = MagicMock()
        mock_original.user_id = 1
        mock_original.event_type = "verification_email_sent"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_original
        mock_session.execute.return_value = mock_result

        webhook_data = {
            "event": "soft_bounce",
            "email": "user@example.com",
            "message-id": "msg-123",
        }

        await service.handle_webhook(webhook_data, mock_session)

        mock_session.add.assert_called_once()

    @pytest.mark.asyncio
    async def test_handle_webhook_opened(self, service, mock_session):
        """Test handling opened webhook event."""
        mock_original = MagicMock()
        mock_original.user_id = 1
        mock_original.event_type = "verification_email_sent"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_original
        mock_session.execute.return_value = mock_result

        webhook_data = {
            "event": "opened",
            "email": "user@example.com",
            "message-id": "msg-123",
        }

        await service.handle_webhook(webhook_data, mock_session)

        mock_session.add.assert_called_once()

    @pytest.mark.asyncio
    async def test_handle_webhook_clicked(self, service, mock_session):
        """Test handling clicked webhook event."""
        mock_original = MagicMock()
        mock_original.user_id = 1
        mock_original.event_type = "verification_email_sent"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_original
        mock_session.execute.return_value = mock_result

        webhook_data = {
            "event": "clicked",
            "email": "user@example.com",
            "message-id": "msg-123",
        }

        await service.handle_webhook(webhook_data, mock_session)

        mock_session.add.assert_called_once()

    @pytest.mark.asyncio
    async def test_handle_webhook_no_original_event(self, service, mock_session):
        """Test handling webhook when original event not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        webhook_data = {
            "event": "delivered",
            "email": "user@example.com",
            "message-id": "unknown-msg",
        }

        # Should not raise - just log warning
        await service.handle_webhook(webhook_data, mock_session)

        mock_session.add.assert_not_called()

    @pytest.mark.asyncio
    async def test_handle_webhook_exception(self, service, mock_session):
        """Test handling webhook when exception occurs."""
        mock_session.execute.side_effect = Exception("DB error")

        webhook_data = {
            "event": "delivered",
            "email": "user@example.com",
            "message-id": "msg-123",
        }

        # Should not raise - just log error
        await service.handle_webhook(webhook_data, mock_session)


class TestBrevoEmailServiceTemplates:
    """Tests for email template methods."""

    @pytest.fixture
    def service(self):
        """Create service instance."""
        with patch("app.services.brevo_email_service.settings") as mock_settings:
            mock_settings.BREVO_API_KEY = "test-key"
            mock_settings.BREVO_FROM_EMAIL = "from@example.com"
            mock_settings.BREVO_FROM_NAME = "PodForger"
            return BrevoEmailService()

    def test_verification_email_template_contains_url(self, service):
        """Test verification email template contains the URL."""
        url = "https://example.com/verify?token=abc123"
        html = service._get_verification_email_template(url)

        assert url.replace("&", "&amp;") in html or url in html
        assert "Verify" in html
        assert "PodForger" in html

    def test_verification_email_template_escapes_xss(self, service):
        """Test verification email template escapes XSS attempts."""
        malicious_url = "https://example.com/<script>alert('xss')</script>"
        html = service._get_verification_email_template(malicious_url)

        assert "<script>" not in html
        assert "&lt;script&gt;" in html

    def test_email_change_verification_template(self, service):
        """Test email change verification template."""
        url = "https://example.com/verify-change?token=abc123"
        html = service._get_email_change_verification_template(url)

        assert "new" in html.lower() or "change" in html.lower()
        assert "PodForger" in html

    def test_email_change_notification_template(self, service):
        """Test email change notification template."""
        html = service._get_email_change_notification_template(
            old_email="old@example.com",
            new_email="new@example.com",
            cancellation_url="https://example.com/cancel?token=abc",
        )

        assert "old@example.com" in html
        assert "new@example.com" in html
        assert "Cancel" in html

    def test_quota_insufficient_template(self, service):
        """Test quota insufficient email template."""
        html = service._get_quota_insufficient_template(
            first_name="John",
            monthly_quota=100,
            monthly_used=100,
            alacarte_balance=0,
        )

        assert "John" in html
        assert "100" in html

    def test_quota_insufficient_template_no_name(self, service):
        """Test quota insufficient email template with no name."""
        html = service._get_quota_insufficient_template(
            first_name=None,
            monthly_quota=100,
            monthly_used=100,
            alacarte_balance=5,
        )

        assert "there" in html
        assert "100" in html

    def test_schedule_paused_template_quota_reason(self, service):
        """Test schedule paused template with quota reason."""
        html = service._get_schedule_paused_template(
            first_name="John",
            podcast_title="Test Podcast",
            schedule_description="Daily at 9am",
            pause_reason="quota_exceeded",
            consecutive_failures=0,
        )

        assert "John" in html
        assert "Test Podcast" in html
        assert "monthly" in html.lower() or "limit" in html.lower()

    def test_schedule_paused_template_max_retries(self, service):
        """Test schedule paused template with max retries reason."""
        html = service._get_schedule_paused_template(
            first_name="John",
            podcast_title="Test Podcast",
            schedule_description="Weekly",
            pause_reason="max_retries",
            consecutive_failures=3,
        )

        assert "3" in html
        assert "fail" in html.lower()

    def test_schedule_paused_template_other_reason(self, service):
        """Test schedule paused template with other reason."""
        html = service._get_schedule_paused_template(
            first_name="John",
            podcast_title="Test Podcast",
            schedule_description="Monthly",
            pause_reason="system_error",
            consecutive_failures=0,
        )

        assert "John" in html
        assert "Test Podcast" in html


class TestBrevoEpisodeCompletedEmail:
    """Tests for episode completed email functionality (F097)."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self):
        """Create service instance."""
        with patch("app.services.brevo_email_service.settings") as mock_settings:
            mock_settings.BREVO_API_KEY = "test-key"
            mock_settings.BREVO_FROM_EMAIL = "from@example.com"
            mock_settings.BREVO_FROM_NAME = "PodForger"
            mock_settings.FRONTEND_URL = "https://podforger.com"
            return BrevoEmailService()

    @pytest.mark.asyncio
    async def test_send_episode_completed_email_success(self, service, mock_session):
        """Test successful episode completed email sending."""
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.json.return_value = {"messageId": "msg-episode-complete"}
            mock_client.post.return_value = mock_response
            mock_client_cls.return_value.__aenter__.return_value = mock_client

            result = await service.send_episode_completed_email(
                user_id=1,
                to_email="user@example.com",
                first_name="John",
                podcast_title="My Tech Podcast",
                episode_title="Episode 42: AI News",
                podcast_id=5,
                episode_id=100,
                db=mock_session,
            )

            assert result is True
            mock_session.add.assert_called_once()
            mock_session.commit.assert_called_once()

            # Verify correct event type
            call_args = mock_session.add.call_args[0][0]
            assert call_args.event_type == "episode_completed_email_sent"

    @pytest.mark.asyncio
    async def test_send_episode_completed_email_api_error(self, service, mock_session):
        """Test episode completed email failure due to API error."""
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_response = MagicMock()
            mock_response.status_code = 500
            mock_response.text = "Server Error"
            mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
                "Error", request=MagicMock(), response=mock_response
            )
            mock_client.post.return_value = mock_response
            mock_client_cls.return_value.__aenter__.return_value = mock_client

            result = await service.send_episode_completed_email(
                user_id=1,
                to_email="user@example.com",
                first_name="John",
                podcast_title="My Podcast",
                episode_title="Episode 1",
                podcast_id=5,
                episode_id=100,
                db=mock_session,
            )

            assert result is False
            mock_session.add.assert_called_once()
            mock_session.commit.assert_called_once()

            # Verify failure event
            call_args = mock_session.add.call_args[0][0]
            assert call_args.event_status == "failure"

    def test_episode_completed_email_template_content(self, service):
        """Test episode completed email template contains correct content."""
        html = service._get_episode_completed_template(
            first_name="John",
            podcast_title="My Tech Podcast",
            episode_title="Episode 42: AI News",
            podcast_id=5,
            episode_id=100,
        )

        # Verify all required content is present
        assert "John" in html
        assert "My Tech Podcast" in html
        assert "Episode 42: AI News" in html
        assert "Listen Now" in html
        assert "/podcasts/5/episodes/100" in html
        assert "settings" in html.lower()  # Link to manage notifications

    def test_episode_completed_email_sanitizes_html(self, service):
        """Test that podcast/episode titles are HTML-escaped."""
        malicious_title = "<script>alert('xss')</script>Podcast"
        malicious_episode = "Episode <img src=x onerror=alert(1)>"

        html = service._get_episode_completed_template(
            first_name="John",
            podcast_title=malicious_title,
            episode_title=malicious_episode,
            podcast_id=5,
            episode_id=100,
        )

        # Verify XSS attempts are escaped
        assert "<script>" not in html
        assert "&lt;script&gt;" in html
        assert "<img" not in html
        assert "&lt;img" in html

    def test_episode_completed_email_sanitizes_first_name(self, service):
        """Test that first name is HTML-escaped."""
        malicious_name = "John<script>alert('xss')</script>"

        html = service._get_episode_completed_template(
            first_name=malicious_name,
            podcast_title="My Podcast",
            episode_title="Episode 1",
            podcast_id=5,
            episode_id=100,
        )

        # Verify first name XSS is escaped
        assert "<script>" not in html
        assert "&lt;script&gt;" in html

    def test_episode_completed_email_episode_url(self, service):
        """Test that episode URL is correctly formed."""
        html = service._get_episode_completed_template(
            first_name="John",
            podcast_title="My Podcast",
            episode_title="Episode 1",
            podcast_id=42,
            episode_id=999,
        )

        # Verify URL contains both podcast and episode ID
        assert "/podcasts/42/episodes/999" in html
