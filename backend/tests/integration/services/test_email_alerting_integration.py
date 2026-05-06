"""
Integration tests for Email Alerting Service.

Tests admin email alerts for critical system events with mocked SMTP.
"""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.email_alerting import EmailAlertingService, AlertLevel, AlertContext

pytestmark = pytest.mark.integration


class TestEmailAlertingService:
    """Tests for email alerting service."""

    @pytest.fixture
    def alert_service_enabled(self):
        """Create enabled alert service."""
        return EmailAlertingService(
            enabled=True,
            smtp_host="localhost",
            smtp_port=587,
            smtp_username="test",
            smtp_password="test",
            from_email="alerts@podforger.test",
            to_email="admin@podforger.test",
        )

    @pytest.fixture
    def alert_service_disabled(self):
        """Create disabled alert service."""
        return EmailAlertingService(enabled=False)

    @pytest.fixture
    def mock_smtp(self):
        """Mock aiosmtplib SMTP client."""
        with patch("app.services.email_alerting.aiosmtplib.SMTP") as mock:
            mock_client = AsyncMock()
            mock_client.login = AsyncMock()
            mock_client.send_message = AsyncMock()
            mock.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock.return_value.__aexit__ = AsyncMock(return_value=None)
            yield mock


class TestAlertSending:
    """Tests for sending alerts."""

    @pytest.fixture
    def alert_service(self):
        """Create enabled alert service."""
        return EmailAlertingService(
            enabled=True,
            smtp_host="localhost",
            smtp_port=587,
            from_email="alerts@podforger.test",
            to_email="admin@podforger.test",
        )

    @pytest.fixture
    def mock_smtp(self):
        """Mock aiosmtplib SMTP client."""
        with patch("app.services.email_alerting.aiosmtplib.SMTP") as mock:
            mock_client = AsyncMock()
            mock_client.login = AsyncMock()
            mock_client.send_message = AsyncMock()
            mock.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock.return_value.__aexit__ = AsyncMock(return_value=None)
            yield mock

    @pytest.mark.asyncio
    async def test_send_critical_alert(self, alert_service, mock_smtp):
        """Test sending a critical alert."""
        context = AlertContext(
            episode_id=123,
            podcast_id=1,
            podcast_title="Tech News Daily",
            error_message="LLM API connection timeout",
            failed_stage="script_generation",
        )

        success = await alert_service.send_alert(
            level=AlertLevel.CRITICAL,
            subject="Episode Generation Failed",
            context=context,
        )

        assert success is True

    @pytest.mark.asyncio
    async def test_send_error_alert(self, alert_service, mock_smtp):
        """Test sending an error alert."""
        context = AlertContext(
            episode_id=456,
            error_message="TTS service unavailable",
            failed_stage="audio_generation",
        )

        success = await alert_service.send_alert(
            level=AlertLevel.ERROR,
            subject="Audio Generation Error",
            context=context,
        )

        assert success is True

    @pytest.mark.asyncio
    async def test_send_warning_alert(self, alert_service, mock_smtp):
        """Test sending a warning alert."""
        context = AlertContext(
            podcast_id=1,
            podcast_title="Tech News",
            additional_context={"retry_count": 2, "max_retries": 3},
        )

        success = await alert_service.send_alert(
            level=AlertLevel.WARNING,
            subject="Episode Generation Retry",
            context=context,
        )

        assert success is True

    @pytest.mark.asyncio
    async def test_send_info_alert(self, alert_service, mock_smtp):
        """Test sending an info alert."""
        context = AlertContext(
            additional_context={"daily_episodes": 50, "successful": 48},
        )

        success = await alert_service.send_alert(
            level=AlertLevel.INFO,
            subject="Daily Summary",
            context=context,
        )

        assert success is True


class TestAlertWhenDisabled:
    """Tests for alert behavior when disabled."""

    @pytest.fixture
    def disabled_service(self):
        """Create disabled alert service."""
        return EmailAlertingService(enabled=False)

    @pytest.mark.asyncio
    async def test_alert_skipped_when_disabled(self, disabled_service):
        """Test that alerts are skipped when service is disabled."""
        context = AlertContext(episode_id=123)

        # Should return True (success) but not actually send
        success = await disabled_service.send_alert(
            level=AlertLevel.CRITICAL,
            subject="Test Alert",
            context=context,
        )

        assert success is True


class TestAlertContextFormatting:
    """Tests for alert context formatting."""

    @pytest.fixture
    def alert_service(self):
        """Create alert service."""
        return EmailAlertingService(
            enabled=True,
            from_email="alerts@test.com",
            to_email="admin@test.com",
        )

    def test_format_full_context(self, alert_service):
        """Test formatting alert with full context."""
        context = AlertContext(
            episode_id=123,
            podcast_id=1,
            podcast_title="Tech News Daily",
            episode_title="Episode 42",
            error_message="Connection timeout",
            failed_stage="script_generation",
            additional_context={"retry_count": 2},
        )

        html = alert_service._format_email_body(
            level=AlertLevel.ERROR,
            subject="Test Alert",
            context=context,
        )

        assert "Episode ID" in html
        assert "123" in html
        assert "Podcast ID" in html
        assert "Tech News Daily" in html
        assert "Episode 42" in html
        assert "script_generation" in html
        assert "Connection timeout" in html

    def test_format_minimal_context(self, alert_service):
        """Test formatting alert with minimal context."""
        context = AlertContext()

        html = alert_service._format_email_body(
            level=AlertLevel.INFO,
            subject="Minimal Alert",
            context=context,
        )

        # Should still generate valid HTML
        assert "<html>" in html
        assert "Minimal Alert" in html

    def test_format_with_additional_context(self, alert_service):
        """Test formatting with additional context dict."""
        context = AlertContext(
            additional_context={
                "total_episodes": 100,
                "failed_episodes": 5,
                "success_rate": "95%",
            }
        )

        html = alert_service._format_email_body(
            level=AlertLevel.INFO,
            subject="Summary",
            context=context,
        )

        assert "total_episodes" in html
        assert "100" in html
        assert "95%" in html


class TestAlertLevelColors:
    """Tests for alert level color coding."""

    @pytest.fixture
    def alert_service(self):
        """Create alert service."""
        return EmailAlertingService(enabled=True)

    def test_critical_level_color(self, alert_service):
        """Test critical level has distinct color."""
        context = AlertContext()

        html = alert_service._format_email_body(
            level=AlertLevel.CRITICAL,
            subject="Critical",
            context=context,
        )

        # Critical should use purple (#9C27B0)
        assert "#9C27B0" in html

    def test_error_level_color(self, alert_service):
        """Test error level has distinct color."""
        context = AlertContext()

        html = alert_service._format_email_body(
            level=AlertLevel.ERROR,
            subject="Error",
            context=context,
        )

        # Error should use red (#F44336)
        assert "#F44336" in html

    def test_warning_level_color(self, alert_service):
        """Test warning level has distinct color."""
        context = AlertContext()

        html = alert_service._format_email_body(
            level=AlertLevel.WARNING,
            subject="Warning",
            context=context,
        )

        # Warning should use orange (#FF9800)
        assert "#FF9800" in html

    def test_info_level_color(self, alert_service):
        """Test info level has distinct color."""
        context = AlertContext()

        html = alert_service._format_email_body(
            level=AlertLevel.INFO,
            subject="Info",
            context=context,
        )

        # Info should use blue (#2196F3)
        assert "#2196F3" in html


class TestAlertErrorHandling:
    """Tests for alert error handling."""

    @pytest.fixture
    def alert_service(self):
        """Create enabled alert service."""
        return EmailAlertingService(
            enabled=True,
            smtp_host="localhost",
            smtp_port=587,
        )

    @pytest.fixture
    def mock_smtp_error(self):
        """Mock SMTP client that raises error."""
        with patch("app.services.email_alerting.aiosmtplib.SMTP") as mock:
            mock.return_value.__aenter__ = AsyncMock(side_effect=Exception("Connection refused"))
            yield mock

    @pytest.mark.asyncio
    async def test_alert_failure_returns_false(self, alert_service, mock_smtp_error):
        """Test that SMTP failures return False."""
        context = AlertContext(episode_id=123)

        success = await alert_service.send_alert(
            level=AlertLevel.CRITICAL,
            subject="Test",
            context=context,
        )

        assert success is False


class TestDashboardLinkGeneration:
    """Tests for dashboard link generation in alerts."""

    @pytest.fixture
    def alert_service(self):
        """Create alert service."""
        with patch.dict("os.environ", {"DASHBOARD_BASE_URL": "https://podforger.com"}):
            return EmailAlertingService(enabled=True)

    def test_dashboard_link_included(self, alert_service):
        """Test that dashboard link is included for episodes."""
        context = AlertContext(episode_id=123)

        html = alert_service._format_email_body(
            level=AlertLevel.ERROR,
            subject="Episode Error",
            context=context,
        )

        assert "View in Dashboard" in html
        assert "/episodes/123" in html

    def test_no_dashboard_link_without_episode(self, alert_service):
        """Test that no dashboard link without episode ID."""
        context = AlertContext(podcast_title="Test Podcast")

        html = alert_service._format_email_body(
            level=AlertLevel.INFO,
            subject="Info",
            context=context,
        )

        # Link should not be present without episode_id
        assert "View in Dashboard" not in html or context.episode_id is not None
