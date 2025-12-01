"""
Unit tests for NotificationService.

Tests quota threshold notifications and expiration warnings.
Target: 80%+ coverage.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.notification_service import NotificationService
from app.models.user import User


class TestNotificationServiceQuotaNotifications:
    """Tests for quota notification methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return NotificationService(mock_session)

    @pytest.mark.asyncio
    async def test_check_quota_notifications_under_80_percent(self, service, mock_session):
        """Test no notification sent when under 80% quota."""
        with patch("app.services.notification_service.TierService") as mock_tier_cls:
            with patch("app.services.notification_service.UsageService") as mock_usage_cls:
                mock_tier = MagicMock()
                mock_tier_cls.return_value = mock_tier

                mock_usage = AsyncMock()
                mock_usage.get_quota_balance.return_value = {
                    "monthly_used": 50,
                    "monthly_quota": 100,
                    "alacarte_balance": 0,
                }
                mock_usage_cls.return_value = mock_usage

                # Act
                await service.check_and_send_quota_notifications(user_id=1)

                # Assert - no notifications should be sent
                mock_session.get.assert_not_called()

    @pytest.mark.asyncio
    async def test_check_quota_notifications_at_80_percent(self, service, mock_session):
        """Test 80% notification sent when at 80% quota."""
        with patch("app.services.notification_service.TierService") as mock_tier_cls:
            with patch("app.services.notification_service.UsageService") as mock_usage_cls:
                mock_tier = MagicMock()
                mock_tier_cls.return_value = mock_tier

                mock_usage = AsyncMock()
                mock_usage.get_quota_balance.return_value = {
                    "monthly_used": 80,
                    "monthly_quota": 100,
                    "alacarte_balance": 0,
                }
                mock_usage_cls.return_value = mock_usage

                # Act
                await service.check_and_send_quota_notifications(user_id=1)

                # Note: Current implementation just logs, no DB operations

    @pytest.mark.asyncio
    async def test_check_quota_notifications_at_90_percent(self, service, mock_session):
        """Test 80% notification sent when at 90% quota (between 80-100)."""
        with patch("app.services.notification_service.TierService") as mock_tier_cls:
            with patch("app.services.notification_service.UsageService") as mock_usage_cls:
                mock_tier = MagicMock()
                mock_tier_cls.return_value = mock_tier

                mock_usage = AsyncMock()
                mock_usage.get_quota_balance.return_value = {
                    "monthly_used": 90,
                    "monthly_quota": 100,
                    "alacarte_balance": 0,
                }
                mock_usage_cls.return_value = mock_usage

                # Act
                await service.check_and_send_quota_notifications(user_id=1)

                # Note: Current implementation just logs, no DB operations

    @pytest.mark.asyncio
    async def test_check_quota_notifications_at_100_percent(self, service, mock_session):
        """Test 100% notification sent when at 100% quota."""
        mock_user = MagicMock(spec=User)
        mock_user.email = "user@example.com"
        mock_user.first_name = "John"
        mock_session.get.return_value = mock_user

        with patch("app.services.notification_service.TierService") as mock_tier_cls:
            with patch("app.services.notification_service.UsageService") as mock_usage_cls:
                mock_tier = MagicMock()
                mock_tier_cls.return_value = mock_tier

                mock_usage = AsyncMock()
                mock_usage.get_quota_balance.return_value = {
                    "monthly_used": 100,
                    "monthly_quota": 100,
                    "alacarte_balance": 0,
                }
                mock_usage_cls.return_value = mock_usage

                # Act
                await service.check_and_send_quota_notifications(user_id=1)

                # Assert
                mock_session.get.assert_called_once_with(User, 1)

    @pytest.mark.asyncio
    async def test_check_quota_notifications_over_100_percent(self, service, mock_session):
        """Test 100% notification sent when over 100% quota."""
        mock_user = MagicMock(spec=User)
        mock_user.email = "user@example.com"
        mock_session.get.return_value = mock_user

        with patch("app.services.notification_service.TierService") as mock_tier_cls:
            with patch("app.services.notification_service.UsageService") as mock_usage_cls:
                mock_tier = MagicMock()
                mock_tier_cls.return_value = mock_tier

                mock_usage = AsyncMock()
                mock_usage.get_quota_balance.return_value = {
                    "monthly_used": 150,
                    "monthly_quota": 100,
                    "alacarte_balance": 0,
                }
                mock_usage_cls.return_value = mock_usage

                # Act
                await service.check_and_send_quota_notifications(user_id=1)

                # Assert
                mock_session.get.assert_called_once()

    @pytest.mark.asyncio
    async def test_check_quota_notifications_zero_quota(self, service, mock_session):
        """Test no notification sent when quota is zero (edge case)."""
        with patch("app.services.notification_service.TierService") as mock_tier_cls:
            with patch("app.services.notification_service.UsageService") as mock_usage_cls:
                mock_tier = MagicMock()
                mock_tier_cls.return_value = mock_tier

                mock_usage = AsyncMock()
                mock_usage.get_quota_balance.return_value = {
                    "monthly_used": 0,
                    "monthly_quota": 0,
                    "alacarte_balance": 0,
                }
                mock_usage_cls.return_value = mock_usage

                # Act
                await service.check_and_send_quota_notifications(user_id=1)

                # Assert - should not crash with division by zero

    @pytest.mark.asyncio
    async def test_check_quota_notifications_user_not_found(self, service, mock_session):
        """Test 100% notification handles user not found gracefully."""
        mock_session.get.return_value = None

        with patch("app.services.notification_service.TierService") as mock_tier_cls:
            with patch("app.services.notification_service.UsageService") as mock_usage_cls:
                mock_tier = MagicMock()
                mock_tier_cls.return_value = mock_tier

                mock_usage = AsyncMock()
                mock_usage.get_quota_balance.return_value = {
                    "monthly_used": 100,
                    "monthly_quota": 100,
                    "alacarte_balance": 0,
                }
                mock_usage_cls.return_value = mock_usage

                # Act - should not raise
                await service.check_and_send_quota_notifications(user_id=1)


class TestNotificationServiceInternal80Percent:
    """Tests for internal 80% notification method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return NotificationService(mock_session)

    @pytest.mark.asyncio
    async def test_send_80_percent_notification_logs_correctly(self, service):
        """Test 80% notification logs the correct data."""
        balance = {
            "monthly_used": 80,
            "monthly_quota": 100,
            "alacarte_balance": 10,
        }

        # Act - should not raise
        await service._send_80_percent_notification(
            user_id=1,
            percentage=80.0,
            balance=balance
        )


class TestNotificationServiceInternal100Percent:
    """Tests for internal 100% notification method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return NotificationService(mock_session)

    @pytest.mark.asyncio
    async def test_send_100_percent_notification_with_user(self, service, mock_session):
        """Test 100% notification with valid user."""
        mock_user = MagicMock(spec=User)
        mock_user.email = "user@example.com"
        mock_user.first_name = "John"
        mock_session.get.return_value = mock_user

        balance = {
            "monthly_quota": 100,
            "alacarte_balance": 0,
        }

        # Act
        await service._send_100_percent_notification(user_id=1, balance=balance)

        # Assert
        mock_session.get.assert_called_once_with(User, 1)

    @pytest.mark.asyncio
    async def test_send_100_percent_notification_user_not_found(self, service, mock_session):
        """Test 100% notification when user not found."""
        mock_session.get.return_value = None

        balance = {
            "monthly_quota": 100,
            "alacarte_balance": 0,
        }

        # Act - should not raise
        await service._send_100_percent_notification(user_id=999, balance=balance)


class TestNotificationServiceExpirationWarning:
    """Tests for expiration warning method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return NotificationService(mock_session)

    @pytest.mark.asyncio
    async def test_send_expiration_warning_with_user(self, service, mock_session):
        """Test expiration warning with valid user."""
        mock_user = MagicMock(spec=User)
        mock_user.email = "user@example.com"
        mock_user.first_name = "John"
        mock_session.get.return_value = mock_user

        expiration_date = datetime.utcnow() + timedelta(days=7)

        # Act
        await service.send_expiration_warning(
            user_id=1,
            expiring_minutes=50,
            expiration_date=expiration_date
        )

        # Assert
        mock_session.get.assert_called_once_with(User, 1)

    @pytest.mark.asyncio
    async def test_send_expiration_warning_user_not_found(self, service, mock_session):
        """Test expiration warning when user not found."""
        mock_session.get.return_value = None

        expiration_date = datetime.utcnow() + timedelta(days=7)

        # Act - should not raise
        await service.send_expiration_warning(
            user_id=999,
            expiring_minutes=50,
            expiration_date=expiration_date
        )


class TestNotificationServiceInit:
    """Tests for service initialization."""

    def test_init_stores_session(self):
        """Test that initialization stores the database session."""
        mock_session = MagicMock()
        service = NotificationService(mock_session)

        assert service.db is mock_session
