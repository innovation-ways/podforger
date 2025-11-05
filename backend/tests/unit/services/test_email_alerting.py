"""Tests for Email Alerting Service

Following TDD methodology - these tests are written FIRST before implementation.
Target coverage: 80%+
"""

import pytest
from unittest.mock import AsyncMock, patch
from app.services.email_alerting import EmailAlertingService, AlertLevel, AlertContext


class TestEmailAlertingService:
    """Test email alerting service functionality"""

    @pytest.mark.asyncio
    async def test_send_episode_failure_alert(self):
        """Should send email alert for episode generation failure"""
        # Arrange
        service = EmailAlertingService(enabled=True)  # Enable for testing
        context = AlertContext(
            episode_id=123,
            podcast_id=1,
            podcast_title="Tech News Daily",
            episode_title="Episode 5",
            error_message="LLM API connection timeout",
            failed_stage="script_generation",
        )

        # Mock SMTP
        with patch("app.services.email_alerting.aiosmtplib.SMTP") as mock_smtp:
            mock_client = AsyncMock()
            mock_smtp.return_value.__aenter__.return_value = mock_client

            # Act
            result = await service.send_alert(
                level=AlertLevel.CRITICAL,
                subject="Episode Generation Failed",
                context=context,
            )

            # Assert
            assert result is True
            mock_client.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_alert_with_disabled_emails(self):
        """Should skip sending when email alerts are disabled"""
        # Arrange
        service = EmailAlertingService(enabled=False)
        context = AlertContext(episode_id=123, error_message="Test error")

        # Act
        result = await service.send_alert(
            level=AlertLevel.WARNING,
            subject="Test Alert",
            context=context,
        )

        # Assert
        assert result is True  # Returns True without sending

    @pytest.mark.asyncio
    async def test_send_alert_handles_smtp_error(self):
        """Should handle SMTP connection errors gracefully"""
        # Arrange
        service = EmailAlertingService(enabled=True)  # Enable for testing
        context = AlertContext(episode_id=123, error_message="Test error")

        # Mock SMTP to raise exception
        with patch("app.services.email_alerting.aiosmtplib.SMTP") as mock_smtp:
            mock_smtp.return_value.__aenter__.side_effect = Exception("SMTP connection failed")

            # Act
            result = await service.send_alert(
                level=AlertLevel.ERROR,
                subject="Test Alert",
                context=context,
            )

            # Assert
            assert result is False  # Returns False on failure

    @pytest.mark.asyncio
    async def test_format_episode_failure_email(self):
        """Should format episode failure email with all context"""
        # Arrange
        service = EmailAlertingService()
        context = AlertContext(
            episode_id=123,
            podcast_id=1,
            podcast_title="Tech News Daily",
            episode_title="Episode 5",
            error_message="LLM API connection timeout",
            failed_stage="script_generation",
            additional_context={"retry_count": 3, "llm_model": "llama3.1"},
        )

        # Act
        html_body = service._format_email_body(
            level=AlertLevel.CRITICAL,
            subject="Episode Generation Failed",
            context=context,
        )

        # Assert
        assert "Episode Generation Failed" in html_body
        assert "Tech News Daily" in html_body
        assert "Episode 5" in html_body
        assert "Episode ID:</strong> 123" in html_body  # Fixed: Check for actual HTML format
        assert "LLM API connection timeout" in html_body
        assert "script_generation" in html_body
        assert "CRITICAL" in html_body
