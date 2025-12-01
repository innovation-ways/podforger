"""
Unit tests for ExpirationService (F049).

Tests a la carte minute expiration processing and warnings.
Target: 80%+ coverage.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta

from app.services.expiration_service import ExpirationService
from app.models.billing import UsageRecord


class TestExpirationServiceInit:
    """Tests for ExpirationService initialization."""

    def test_init_creates_notification_service(self):
        """Test service initialization creates NotificationService."""
        mock_session = AsyncMock()

        with patch(
            "app.services.expiration_service.NotificationService"
        ) as MockNotification:
            service = ExpirationService(mock_session)

            assert service.db == mock_session
            MockNotification.assert_called_once_with(mock_session)
            assert service.notification_service == MockNotification.return_value


class TestProcessExpirations:
    """Tests for process_expirations method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mocked dependencies."""
        with patch("app.services.expiration_service.NotificationService"):
            return ExpirationService(mock_session)

    @pytest.mark.asyncio
    async def test_no_expired_records_returns_zero_counts(self, service):
        """Test processing with no expired records returns zero counts."""
        service._get_expired_records = AsyncMock(return_value=[])

        result = await service.process_expirations()

        assert result["expired_count"] == 0
        assert result["total_minutes_expired"] == 0
        assert result["affected_users"] == 0

    @pytest.mark.asyncio
    async def test_process_single_expired_record(self, service, mock_session):
        """Test processing a single expired record."""
        mock_record = MagicMock(spec=UsageRecord)
        mock_record.usage_record_id = 1
        mock_record.user_id = 5
        mock_record.record_type = "purchase"
        mock_record.minutes = 30
        mock_record.expires_at = datetime.utcnow() - timedelta(days=1)
        mock_record.created_at = datetime.utcnow() - timedelta(days=30)

        service._get_expired_records = AsyncMock(return_value=[mock_record])

        result = await service.process_expirations()

        assert result["expired_count"] == 1
        assert result["total_minutes_expired"] == 30
        assert result["affected_users"] == 1
        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()
        # Original record should be zeroed out
        assert mock_record.minutes == 0

    @pytest.mark.asyncio
    async def test_process_multiple_expired_records(self, service, mock_session):
        """Test processing multiple expired records from multiple users."""
        mock_record1 = MagicMock(spec=UsageRecord)
        mock_record1.usage_record_id = 1
        mock_record1.user_id = 5
        mock_record1.record_type = "purchase"
        mock_record1.minutes = 30
        mock_record1.expires_at = datetime.utcnow() - timedelta(days=1)
        mock_record1.created_at = datetime.utcnow() - timedelta(days=30)

        mock_record2 = MagicMock(spec=UsageRecord)
        mock_record2.usage_record_id = 2
        mock_record2.user_id = 5  # Same user
        mock_record2.record_type = "manual_grant"
        mock_record2.minutes = 20
        mock_record2.expires_at = datetime.utcnow() - timedelta(days=2)
        mock_record2.created_at = datetime.utcnow() - timedelta(days=31)

        mock_record3 = MagicMock(spec=UsageRecord)
        mock_record3.usage_record_id = 3
        mock_record3.user_id = 10  # Different user
        mock_record3.record_type = "purchase"
        mock_record3.minutes = 50
        mock_record3.expires_at = datetime.utcnow() - timedelta(days=1)
        mock_record3.created_at = datetime.utcnow() - timedelta(days=30)

        service._get_expired_records = AsyncMock(
            return_value=[mock_record1, mock_record2, mock_record3]
        )

        result = await service.process_expirations()

        assert result["expired_count"] == 3
        assert result["total_minutes_expired"] == 100  # 30 + 20 + 50
        assert result["affected_users"] == 2  # 2 unique users
        assert mock_session.add.call_count == 3
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_expiration_record_has_negative_minutes(self, service, mock_session):
        """Test expiration record is created with negative minutes."""
        mock_record = MagicMock(spec=UsageRecord)
        mock_record.usage_record_id = 1
        mock_record.user_id = 5
        mock_record.record_type = "purchase"
        mock_record.minutes = 30
        mock_record.expires_at = datetime.utcnow() - timedelta(days=1)
        mock_record.created_at = datetime.utcnow() - timedelta(days=30)

        service._get_expired_records = AsyncMock(return_value=[mock_record])

        with patch(
            "app.services.expiration_service.UsageRecord"
        ) as MockUsageRecord:
            await service.process_expirations()

            # Verify expiration record created with negative minutes
            call_kwargs = MockUsageRecord.call_args.kwargs
            assert call_kwargs["record_type"] == "expired"
            assert call_kwargs["minutes"] == -30  # Negative to consume


class TestSendExpirationWarnings:
    """Tests for send_expiration_warnings method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with patch("app.services.expiration_service.NotificationService"):
            return ExpirationService(mock_session)

    @pytest.mark.asyncio
    async def test_no_expiring_records_returns_zero_counts(self, service):
        """Test no warnings sent when no records expiring."""
        service._get_expiring_records = AsyncMock(return_value=[])

        result = await service.send_expiration_warnings()

        assert result["warnings_sent"] == 0
        assert result["total_users_notified"] == 0

    @pytest.mark.asyncio
    async def test_send_warning_to_single_user(self, service):
        """Test sending warning to a single user."""
        now = datetime.utcnow()
        expiring = datetime.utcnow() + timedelta(days=5)

        service._get_expiring_records = AsyncMock(
            return_value=[(5, 30, expiring)]  # (user_id, minutes, expires_at)
        )
        service.notification_service.send_expiration_warning = AsyncMock()

        result = await service.send_expiration_warnings()

        assert result["warnings_sent"] == 1
        assert result["total_users_notified"] == 1
        service.notification_service.send_expiration_warning.assert_called_once_with(
            user_id=5, expiring_minutes=30, expiration_date=expiring
        )

    @pytest.mark.asyncio
    async def test_group_warnings_by_user(self, service):
        """Test warnings are grouped by user with total minutes."""
        now = datetime.utcnow()
        expires1 = now + timedelta(days=5)
        expires2 = now + timedelta(days=6)

        service._get_expiring_records = AsyncMock(
            return_value=[
                (5, 30, expires1),  # User 5, 30 minutes
                (5, 20, expires2),  # User 5, 20 minutes (later expiration)
            ]
        )
        service.notification_service.send_expiration_warning = AsyncMock()

        result = await service.send_expiration_warnings()

        assert result["warnings_sent"] == 1
        assert result["total_users_notified"] == 1
        # Should be called with total minutes and earliest expiration
        service.notification_service.send_expiration_warning.assert_called_once_with(
            user_id=5, expiring_minutes=50, expiration_date=expires1
        )

    @pytest.mark.asyncio
    async def test_send_warnings_to_multiple_users(self, service):
        """Test warnings sent to multiple users."""
        now = datetime.utcnow()
        expires = now + timedelta(days=5)

        service._get_expiring_records = AsyncMock(
            return_value=[
                (5, 30, expires),
                (10, 40, expires),
                (15, 50, expires),
            ]
        )
        service.notification_service.send_expiration_warning = AsyncMock()

        result = await service.send_expiration_warnings()

        assert result["warnings_sent"] == 3
        assert result["total_users_notified"] == 3
        assert service.notification_service.send_expiration_warning.call_count == 3

    @pytest.mark.asyncio
    async def test_handle_notification_error_gracefully(self, service):
        """Test notification errors are handled and don't stop processing."""
        now = datetime.utcnow()
        expires = now + timedelta(days=5)

        service._get_expiring_records = AsyncMock(
            return_value=[
                (5, 30, expires),
                (10, 40, expires),  # This one will fail
                (15, 50, expires),
            ]
        )

        # Second call raises exception
        call_count = 0

        async def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 2:
                raise Exception("Notification failed")

        service.notification_service.send_expiration_warning = AsyncMock(
            side_effect=side_effect
        )

        result = await service.send_expiration_warnings()

        # Should still count all users but only 2 successful warnings
        assert result["warnings_sent"] == 2
        assert result["total_users_notified"] == 3

    @pytest.mark.asyncio
    async def test_uses_earliest_expiration_date(self, service):
        """Test uses earliest expiration date when user has multiple records."""
        now = datetime.utcnow()
        earlier = now + timedelta(days=3)
        later = now + timedelta(days=6)

        service._get_expiring_records = AsyncMock(
            return_value=[
                (5, 30, later),    # Later expiration first in list
                (5, 20, earlier),  # Earlier expiration second
            ]
        )
        service.notification_service.send_expiration_warning = AsyncMock()

        await service.send_expiration_warnings()

        # Should use the earlier date
        call_kwargs = service.notification_service.send_expiration_warning.call_args.kwargs
        assert call_kwargs["expiration_date"] == earlier


class TestGetExpiredRecords:
    """Tests for _get_expired_records method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with patch("app.services.expiration_service.NotificationService"):
            return ExpirationService(mock_session)

    @pytest.mark.asyncio
    async def test_get_expired_records_returns_list(self, service, mock_session):
        """Test _get_expired_records returns list of UsageRecord."""
        mock_record = MagicMock(spec=UsageRecord)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_record]
        mock_session.execute.return_value = mock_result

        result = await service._get_expired_records()

        assert len(result) == 1
        assert result[0] == mock_record

    @pytest.mark.asyncio
    async def test_get_expired_records_empty(self, service, mock_session):
        """Test _get_expired_records returns empty list when none found."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        result = await service._get_expired_records()

        assert result == []


class TestGetExpiringRecords:
    """Tests for _get_expiring_records method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with patch("app.services.expiration_service.NotificationService"):
            return ExpirationService(mock_session)

    @pytest.mark.asyncio
    async def test_get_expiring_records_returns_tuples(self, service, mock_session):
        """Test _get_expiring_records returns list of tuples."""
        expires = datetime.utcnow() + timedelta(days=5)
        mock_result = MagicMock()
        mock_result.all.return_value = [(5, 30, expires)]
        mock_session.execute.return_value = mock_result

        result = await service._get_expiring_records()

        assert len(result) == 1
        assert result[0] == (5, 30, expires)

    @pytest.mark.asyncio
    async def test_get_expiring_records_empty(self, service, mock_session):
        """Test _get_expiring_records returns empty list when none found."""
        mock_result = MagicMock()
        mock_result.all.return_value = []
        mock_session.execute.return_value = mock_result

        result = await service._get_expiring_records()

        assert result == []


class TestExpirationRecordDescription:
    """Tests for expiration record description generation."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with patch("app.services.expiration_service.NotificationService"):
            return ExpirationService(mock_session)

    @pytest.mark.asyncio
    async def test_expiration_description_contains_record_type(
        self, service, mock_session
    ):
        """Test expiration record description contains original record type."""
        mock_record = MagicMock(spec=UsageRecord)
        mock_record.usage_record_id = 1
        mock_record.user_id = 5
        mock_record.record_type = "manual_grant"
        mock_record.minutes = 30
        mock_record.expires_at = datetime.utcnow() - timedelta(days=1)
        mock_record.created_at = datetime(2024, 1, 15)

        service._get_expired_records = AsyncMock(return_value=[mock_record])

        with patch("app.services.expiration_service.UsageRecord") as MockUsageRecord:
            await service.process_expirations()

            call_kwargs = MockUsageRecord.call_args.kwargs
            assert "manual_grant" in call_kwargs["description"]
            assert "2024-01-15" in call_kwargs["description"]
