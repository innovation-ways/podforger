"""
Unit tests for UserNotificationService (DD-F060).

Tests notification creation, querying, marking as read, and deletion.
Target: 90%+ coverage.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone, timedelta

from app.services.user_notification_service import UserNotificationService
from app.models.user_notification import UserNotification


class TestUserNotificationServiceQueries:
    """Tests for notification query methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return UserNotificationService(mock_session)

    @pytest.fixture
    def sample_notification(self):
        """Create a sample notification mock."""
        notification = MagicMock(spec=UserNotification)
        notification.notification_id = 1
        notification.user_id = 10
        notification.notification_type = "schedule_paused"
        notification.title = "Schedule Paused"
        notification.message = "Your schedule has been paused"
        notification.related_entity_type = "podcast"
        notification.related_entity_id = 100
        notification.is_read = False
        notification.action_url = "/podcasts/100/settings"
        notification.created_date = datetime.now(timezone.utc)
        return notification

    @pytest.mark.asyncio
    async def test_get_notifications_returns_list(self, service, mock_session, sample_notification):
        """Test getting notifications returns list of dicts."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_notification]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.get_notifications(user_id=10)

        # Assert
        assert len(result) == 1
        assert result[0]["notification_id"] == 1
        assert result[0]["user_id"] == 10
        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_notifications_unread_only(self, service, mock_session):
        """Test filtering unread notifications only."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        # Act
        await service.get_notifications(user_id=10, unread_only=True)

        # Assert
        mock_session.execute.assert_called_once()
        # Verify the query includes unread filter

    @pytest.mark.asyncio
    async def test_get_notifications_with_pagination(self, service, mock_session):
        """Test pagination with limit and offset."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        # Act
        await service.get_notifications(user_id=10, limit=10, offset=5)

        # Assert
        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_notification_by_id_found(self, service, mock_session, sample_notification):
        """Test getting notification by ID when found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_notification
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.get_notification_by_id(notification_id=1, user_id=10)

        # Assert
        assert result is not None
        assert result["notification_id"] == 1

    @pytest.mark.asyncio
    async def test_get_notification_by_id_not_found(self, service, mock_session):
        """Test getting notification by ID when not found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.get_notification_by_id(notification_id=999, user_id=10)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_get_unread_count(self, service, mock_session):
        """Test getting unread notification count."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar.return_value = 5
        mock_session.execute.return_value = mock_result

        # Act
        count = await service.get_unread_count(user_id=10)

        # Assert
        assert count == 5

    @pytest.mark.asyncio
    async def test_get_unread_count_zero(self, service, mock_session):
        """Test getting unread count when none exist."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        count = await service.get_unread_count(user_id=10)

        # Assert
        assert count == 0


class TestUserNotificationServiceCreate:
    """Tests for notification creation methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return UserNotificationService(mock_session)

    @pytest.mark.asyncio
    async def test_create_notification(self, service, mock_session):
        """Test creating a basic notification."""
        # Arrange
        mock_notification = MagicMock(spec=UserNotification)
        mock_notification.notification_id = 1
        mock_notification.user_id = 10
        mock_notification.notification_type = "info"
        mock_notification.title = "Test"
        mock_notification.message = "Test message"
        mock_notification.related_entity_type = None
        mock_notification.related_entity_id = None
        mock_notification.is_read = False
        mock_notification.action_url = None
        mock_notification.created_date = datetime.now(timezone.utc)

        async def mock_refresh(obj):
            obj.notification_id = 1
            obj.created_date = datetime.now(timezone.utc)

        mock_session.refresh = mock_refresh

        # Act
        with patch("app.services.user_notification_service.UserNotification") as MockNotification:
            MockNotification.return_value = mock_notification
            result = await service.create_notification(
                user_id=10,
                notification_type="info",
                title="Test",
                message="Test message"
            )

        # Assert
        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_schedule_paused_notification_failure_reason(self, service, mock_session):
        """Test creating schedule paused notification with failure reason."""
        # Arrange
        mock_notification = MagicMock(spec=UserNotification)
        mock_notification.notification_id = 1
        mock_notification.created_date = datetime.now(timezone.utc)

        with patch.object(service, "create_notification", return_value={"notification_id": 1}):
            # Act
            result = await service.create_schedule_paused_notification(
                user_id=10,
                podcast_id=100,
                podcast_title="Test Podcast",
                reason="failure",
                error_message="Database connection failed"
            )

        # Assert
        assert result["notification_id"] == 1

    @pytest.mark.asyncio
    async def test_create_schedule_paused_notification_quota_reason(self, service, mock_session):
        """Test creating schedule paused notification with quota reason."""
        with patch.object(service, "create_notification", return_value={"notification_id": 1}):
            # Act
            result = await service.create_schedule_paused_notification(
                user_id=10,
                podcast_id=100,
                podcast_title="Test Podcast",
                reason="quota_exhausted"
            )

        # Assert
        assert result["notification_id"] == 1

    @pytest.mark.asyncio
    async def test_create_quota_insufficient_notification(self, service, mock_session):
        """Test creating quota insufficient notification."""
        with patch.object(service, "create_notification", return_value={"notification_id": 1}):
            # Act
            result = await service.create_quota_insufficient_notification(
                user_id=10,
                podcast_id=100,
                podcast_title="Test Podcast",
                required_minutes=15,
                available_minutes=5
            )

        # Assert
        assert result["notification_id"] == 1

    @pytest.mark.asyncio
    async def test_create_episode_failed_notification(self, service, mock_session):
        """Test creating episode failed notification."""
        with patch.object(service, "create_notification", return_value={"notification_id": 1}):
            # Act
            result = await service.create_episode_failed_notification(
                user_id=10,
                podcast_id=100,
                podcast_title="Test Podcast",
                episode_id=500,
                error_message="Script generation failed"
            )

        # Assert
        assert result["notification_id"] == 1

    @pytest.mark.asyncio
    async def test_create_episode_completed_notification(self, service, mock_session):
        """Test creating episode completed notification."""
        with patch.object(service, "create_notification", return_value={"notification_id": 1}):
            # Act
            result = await service.create_episode_completed_notification(
                user_id=10,
                podcast_id=100,
                podcast_title="Test Podcast",
                episode_id=500,
                episode_title="Episode 1"
            )

        # Assert
        assert result["notification_id"] == 1


class TestUserNotificationServiceUpdate:
    """Tests for notification update methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return UserNotificationService(mock_session)

    @pytest.fixture
    def sample_notification(self):
        """Create a sample notification mock."""
        notification = MagicMock(spec=UserNotification)
        notification.notification_id = 1
        notification.user_id = 10
        notification.is_read = False
        return notification

    @pytest.mark.asyncio
    async def test_mark_as_read_success(self, service, mock_session, sample_notification):
        """Test marking notification as read successfully."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_notification
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.mark_as_read(notification_id=1, user_id=10)

        # Assert
        assert result is True
        assert sample_notification.is_read is True
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_mark_as_read_not_found(self, service, mock_session):
        """Test marking notification as read when not found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.mark_as_read(notification_id=999, user_id=10)

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_mark_all_as_read(self, service, mock_session):
        """Test marking all notifications as read."""
        # Arrange
        mock_result = MagicMock()
        mock_result.rowcount = 5
        mock_session.execute.return_value = mock_result

        # Act
        count = await service.mark_all_as_read(user_id=10)

        # Assert
        assert count == 5
        mock_session.commit.assert_called_once()


class TestUserNotificationServiceDelete:
    """Tests for notification deletion methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return UserNotificationService(mock_session)

    @pytest.fixture
    def sample_notification(self):
        """Create a sample notification mock."""
        notification = MagicMock(spec=UserNotification)
        notification.notification_id = 1
        notification.user_id = 10
        return notification

    @pytest.mark.asyncio
    async def test_delete_notification_success(self, service, mock_session, sample_notification):
        """Test deleting notification successfully."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_notification
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.delete_notification(notification_id=1, user_id=10)

        # Assert
        assert result is True
        mock_session.delete.assert_called_once_with(sample_notification)
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_notification_not_found(self, service, mock_session):
        """Test deleting notification when not found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.delete_notification(notification_id=999, user_id=10)

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_delete_old_notifications(self, service, mock_session):
        """Test deleting old notifications (bulk DELETE)."""
        # Arrange - bulk DELETE returns rowcount directly
        mock_result = MagicMock()
        mock_result.rowcount = 5
        mock_session.execute.return_value = mock_result

        # Act
        count = await service.delete_old_notifications(days=30)

        # Assert
        assert count == 5
        mock_session.execute.assert_called_once()
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_old_notifications_none_found(self, service, mock_session):
        """Test deleting old notifications when none exist (bulk DELETE)."""
        # Arrange - bulk DELETE returns rowcount=0 when nothing deleted
        mock_result = MagicMock()
        mock_result.rowcount = 0
        mock_session.execute.return_value = mock_result

        # Act
        count = await service.delete_old_notifications(days=30)

        # Assert
        assert count == 0
        mock_session.execute.assert_called_once()
        mock_session.commit.assert_called_once()
