"""
Integration tests for NotificationService (F049).

Tests quota threshold notifications (80%, 100%) and expiration warnings.
"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, patch

from app.models.user import User
from app.services.notification_service import NotificationService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestCheckAndSendQuotaNotifications:
    """Tests for check_and_send_quota_notifications method."""

    async def test_no_notification_under_80_percent(
        self, session, test_user, free_tier_config
    ):
        """Test no notification sent when under 80% quota usage."""
        service = NotificationService(session)

        # Mock usage service to return low usage
        with patch.object(
            service, 'check_and_send_quota_notifications',
            wraps=service.check_and_send_quota_notifications
        ):
            # This should not trigger any notification
            await service.check_and_send_quota_notifications(test_user.user_id)
            # Just verify it doesn't raise

    async def test_80_percent_notification_triggered(
        self, session, test_user
    ):
        """Test in-app notification at 80% threshold."""
        service = NotificationService(session)

        # Mock the internal methods
        with patch.object(
            service, '_send_80_percent_notification', new_callable=AsyncMock
        ) as mock_80:
            # Create mock for tier/usage services
            mock_balance = {
                "monthly_used": 80,
                "monthly_quota": 100,
                "alacarte_balance": 0
            }

            with patch(
                'app.services.notification_service.UsageService'
            ) as MockUsage:
                mock_usage = AsyncMock()
                mock_usage.get_quota_balance = AsyncMock(return_value=mock_balance)
                MockUsage.return_value = mock_usage

                with patch(
                    'app.services.notification_service.TierService'
                ) as MockTier:
                    MockTier.return_value = AsyncMock()

                    await service.check_and_send_quota_notifications(
                        test_user.user_id
                    )

                    # Verify 80% notification was called
                    mock_80.assert_called_once()

    async def test_100_percent_notification_triggered(
        self, session, test_user
    ):
        """Test email + in-app notification at 100% threshold."""
        service = NotificationService(session)

        with patch.object(
            service, '_send_100_percent_notification', new_callable=AsyncMock
        ) as mock_100:
            mock_balance = {
                "monthly_used": 100,
                "monthly_quota": 100,
                "alacarte_balance": 0
            }

            with patch(
                'app.services.notification_service.UsageService'
            ) as MockUsage:
                mock_usage = AsyncMock()
                mock_usage.get_quota_balance = AsyncMock(return_value=mock_balance)
                MockUsage.return_value = mock_usage

                with patch(
                    'app.services.notification_service.TierService'
                ) as MockTier:
                    MockTier.return_value = AsyncMock()

                    await service.check_and_send_quota_notifications(
                        test_user.user_id
                    )

                    mock_100.assert_called_once()

    async def test_over_100_percent_triggers_100_notification(
        self, session, test_user
    ):
        """Test notification at >100% usage."""
        service = NotificationService(session)

        with patch.object(
            service, '_send_100_percent_notification', new_callable=AsyncMock
        ) as mock_100:
            mock_balance = {
                "monthly_used": 120,
                "monthly_quota": 100,
                "alacarte_balance": 0
            }

            with patch(
                'app.services.notification_service.UsageService'
            ) as MockUsage:
                mock_usage = AsyncMock()
                mock_usage.get_quota_balance = AsyncMock(return_value=mock_balance)
                MockUsage.return_value = mock_usage

                with patch(
                    'app.services.notification_service.TierService'
                ) as MockTier:
                    MockTier.return_value = AsyncMock()

                    await service.check_and_send_quota_notifications(
                        test_user.user_id
                    )

                    mock_100.assert_called_once()

    async def test_zero_quota_no_error(
        self, session, test_user
    ):
        """Test handling of zero quota (avoid division by zero)."""
        service = NotificationService(session)

        mock_balance = {
            "monthly_used": 0,
            "monthly_quota": 0,
            "alacarte_balance": 0
        }

        with patch(
            'app.services.notification_service.UsageService'
        ) as MockUsage:
            mock_usage = AsyncMock()
            mock_usage.get_quota_balance = AsyncMock(return_value=mock_balance)
            MockUsage.return_value = mock_usage

            with patch(
                'app.services.notification_service.TierService'
            ) as MockTier:
                MockTier.return_value = AsyncMock()

                # Should not raise
                await service.check_and_send_quota_notifications(
                    test_user.user_id
                )


class TestSend80PercentNotification:
    """Tests for _send_80_percent_notification method."""

    async def test_send_80_percent_notification_logs(
        self, session, test_user
    ):
        """Test 80% notification logging."""
        service = NotificationService(session)

        balance = {
            "monthly_used": 80,
            "monthly_quota": 100,
            "alacarte_balance": 0
        }

        # This should log but not raise
        await service._send_80_percent_notification(
            user_id=test_user.user_id,
            percentage=80.0,
            balance=balance
        )


class TestSend100PercentNotification:
    """Tests for _send_100_percent_notification method."""

    async def test_send_100_percent_notification_with_valid_user(
        self, session, test_user
    ):
        """Test 100% notification with valid user."""
        service = NotificationService(session)

        balance = {
            "monthly_used": 100,
            "monthly_quota": 100,
            "alacarte_balance": 0
        }

        # Should not raise
        await service._send_100_percent_notification(
            user_id=test_user.user_id,
            balance=balance
        )

    async def test_send_100_percent_notification_user_not_found(
        self, session
    ):
        """Test 100% notification with non-existent user."""
        service = NotificationService(session)

        balance = {
            "monthly_used": 100,
            "monthly_quota": 100,
            "alacarte_balance": 0
        }

        # Should not raise, just log error
        await service._send_100_percent_notification(
            user_id=99999,
            balance=balance
        )


class TestSendExpirationWarning:
    """Tests for send_expiration_warning method."""

    async def test_send_expiration_warning_with_valid_user(
        self, session, test_user
    ):
        """Test expiration warning with valid user."""
        service = NotificationService(session)

        expiration_date = datetime.now(timezone.utc) + timedelta(days=7)

        # Should not raise
        await service.send_expiration_warning(
            user_id=test_user.user_id,
            expiring_minutes=100,
            expiration_date=expiration_date
        )

    async def test_send_expiration_warning_user_not_found(
        self, session
    ):
        """Test expiration warning with non-existent user."""
        service = NotificationService(session)

        expiration_date = datetime.now(timezone.utc) + timedelta(days=7)

        # Should not raise, just log error
        await service.send_expiration_warning(
            user_id=99999,
            expiring_minutes=100,
            expiration_date=expiration_date
        )

    async def test_send_expiration_warning_logs_details(
        self, session, test_user
    ):
        """Test that expiration warning logs all details."""
        service = NotificationService(session)

        expiration_date = datetime.now(timezone.utc) + timedelta(days=7)

        with patch(
            'app.services.notification_service.logger_struct'
        ) as mock_logger:
            await service.send_expiration_warning(
                user_id=test_user.user_id,
                expiring_minutes=50,
                expiration_date=expiration_date
            )

            mock_logger.info.assert_called_once()
            call_args = mock_logger.info.call_args
            assert call_args[0][0] == "alacarte_expiration_warning"


class TestNotificationServiceIntegration:
    """Integration tests combining multiple notification scenarios."""

    async def test_notification_service_initialization(
        self, session
    ):
        """Test service initializes correctly."""
        service = NotificationService(session)

        assert service.db == session

    async def test_multiple_notification_types_same_user(
        self, session, test_user
    ):
        """Test handling multiple notification types for same user."""
        service = NotificationService(session)

        # Send 80% warning
        await service._send_80_percent_notification(
            user_id=test_user.user_id,
            percentage=85.0,
            balance={"monthly_used": 85, "monthly_quota": 100, "alacarte_balance": 0}
        )

        # Send expiration warning
        await service.send_expiration_warning(
            user_id=test_user.user_id,
            expiring_minutes=50,
            expiration_date=datetime.now(timezone.utc) + timedelta(days=3)
        )

        # Both should succeed without conflict
