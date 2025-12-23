"""
Integration tests for UserNotificationService (DD-F060).

Tests notification CRUD, read/unread status, and cleanup operations.
"""

import pytest
from datetime import datetime, timezone, timedelta

from app.models.user_notification import UserNotification
from app.services.user_notification_service import UserNotificationService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestCreateNotification:
    """Tests for creating notifications."""

    async def test_create_notification_basic(self, session, test_user):
        """Test creating a basic notification."""
        service = UserNotificationService(session)

        result = await service.create_notification(
            user_id=test_user.user_id,
            notification_type="info",
            title="Test Notification",
            message="This is a test message"
        )

        assert result["notification_id"] is not None
        assert result["user_id"] == test_user.user_id
        assert result["notification_type"] == "info"
        assert result["title"] == "Test Notification"
        assert result["message"] == "This is a test message"
        assert result["is_read"] is False

    async def test_create_notification_with_related_entity(
        self, session, test_user, test_podcast
    ):
        """Test creating notification with related entity."""
        service = UserNotificationService(session)

        result = await service.create_notification(
            user_id=test_user.user_id,
            notification_type="info",
            title="Podcast Updated",
            message="Your podcast has been updated",
            related_entity_type="podcast",
            related_entity_id=test_podcast.podcast_id
        )

        assert result["related_entity_type"] == "podcast"
        assert result["related_entity_id"] == test_podcast.podcast_id

    async def test_create_notification_with_action_url(self, session, test_user):
        """Test creating notification with action URL."""
        service = UserNotificationService(session)

        result = await service.create_notification(
            user_id=test_user.user_id,
            notification_type="info",
            title="Action Required",
            message="Please complete your profile",
            action_url="/dashboard/settings"
        )

        assert result["action_url"] == "/dashboard/settings"


class TestScheduleNotifications:
    """Tests for schedule-related notification helpers."""

    async def test_create_schedule_paused_notification_failure(
        self, session, test_user, test_podcast
    ):
        """Test creating schedule paused notification due to failure."""
        service = UserNotificationService(session)

        result = await service.create_schedule_paused_notification(
            user_id=test_user.user_id,
            podcast_id=test_podcast.podcast_id,
            podcast_title=test_podcast.title,
            reason="failure",
            error_message="Connection timeout"
        )

        assert result["notification_type"] == UserNotification.TYPE_SCHEDULE_PAUSED
        assert "paused after 3 consecutive failures" in result["message"]
        assert "Connection timeout" in result["message"]
        assert result["related_entity_type"] == "podcast"

    async def test_create_schedule_paused_notification_quota(
        self, session, test_user, test_podcast
    ):
        """Test creating schedule paused notification due to quota."""
        service = UserNotificationService(session)

        result = await service.create_schedule_paused_notification(
            user_id=test_user.user_id,
            podcast_id=test_podcast.podcast_id,
            podcast_title=test_podcast.title,
            reason="quota_exhausted"
        )

        assert "insufficient quota" in result["message"]

    async def test_create_quota_insufficient_notification(
        self, session, test_user, test_podcast
    ):
        """Test creating quota insufficient notification."""
        service = UserNotificationService(session)

        result = await service.create_quota_insufficient_notification(
            user_id=test_user.user_id,
            podcast_id=test_podcast.podcast_id,
            podcast_title=test_podcast.title,
            required_minutes=30,
            available_minutes=10
        )

        assert result["notification_type"] == UserNotification.TYPE_QUOTA_INSUFFICIENT
        assert "30 minutes" in result["message"]
        assert "10 minutes" in result["message"]
        assert result["action_url"] == "/dashboard/usage"

    async def test_create_episode_failed_notification(
        self, session, test_user, test_podcast, test_episode
    ):
        """Test creating episode failed notification."""
        service = UserNotificationService(session)

        result = await service.create_episode_failed_notification(
            user_id=test_user.user_id,
            podcast_id=test_podcast.podcast_id,
            podcast_title=test_podcast.title,
            episode_id=test_episode.episode_id,
            error_message="Audio generation failed"
        )

        assert result["notification_type"] == UserNotification.TYPE_EPISODE_FAILED
        assert "Audio generation failed" in result["message"]
        assert result["related_entity_type"] == "episode"
        assert result["related_entity_id"] == test_episode.episode_id

    async def test_create_episode_completed_notification(
        self, session, test_user, test_podcast, test_episode
    ):
        """Test creating episode completed notification."""
        service = UserNotificationService(session)

        result = await service.create_episode_completed_notification(
            user_id=test_user.user_id,
            podcast_id=test_podcast.podcast_id,
            podcast_title=test_podcast.title,
            episode_id=test_episode.episode_id,
            episode_title=test_episode.title
        )

        assert result["notification_type"] == UserNotification.TYPE_EPISODE_COMPLETED
        assert "ready" in result["message"].lower()


class TestGetNotifications:
    """Tests for retrieving notifications."""

    async def test_get_notifications_empty(self, session, test_user):
        """Test getting notifications when none exist."""
        service = UserNotificationService(session)

        result = await service.get_notifications(
            user_id=test_user.user_id
        )

        assert result == []

    async def test_get_notifications_with_data(self, session, test_user):
        """Test getting notifications with data."""
        service = UserNotificationService(session)

        # Create multiple notifications
        for i in range(5):
            await service.create_notification(
                user_id=test_user.user_id,
                notification_type="info",
                title=f"Notification {i}",
                message=f"Message {i}"
            )

        result = await service.get_notifications(
            user_id=test_user.user_id
        )

        assert len(result) == 5

    async def test_get_notifications_unread_only(self, session, test_user):
        """Test getting only unread notifications."""
        service = UserNotificationService(session)

        # Create 3 notifications
        for i in range(3):
            await service.create_notification(
                user_id=test_user.user_id,
                notification_type="info",
                title=f"Notification {i}",
                message=f"Message {i}"
            )

        # Get all and mark first as read
        all_notifs = await service.get_notifications(user_id=test_user.user_id)
        await service.mark_as_read(
            notification_id=all_notifs[0]["notification_id"],
            user_id=test_user.user_id
        )

        # Get unread only
        unread = await service.get_notifications(
            user_id=test_user.user_id,
            unread_only=True
        )

        assert len(unread) == 2

    async def test_get_notifications_by_type(self, session, test_user):
        """Test filtering notifications by type."""
        service = UserNotificationService(session)

        # Create notifications of different types
        await service.create_notification(
            user_id=test_user.user_id,
            notification_type="info",
            title="Info",
            message="Info message"
        )
        await service.create_notification(
            user_id=test_user.user_id,
            notification_type="episode_failed",
            title="Episode Failed",
            message="Episode failed message"
        )
        await service.create_notification(
            user_id=test_user.user_id,
            notification_type="info",
            title="Info 2",
            message="Info message 2"
        )

        result = await service.get_notifications(
            user_id=test_user.user_id,
            notification_type="info"
        )

        assert len(result) == 2
        for notif in result:
            assert notif["notification_type"] == "info"

    async def test_get_notifications_pagination(self, session, test_user):
        """Test notification pagination."""
        service = UserNotificationService(session)

        # Create 10 notifications
        for i in range(10):
            await service.create_notification(
                user_id=test_user.user_id,
                notification_type="info",
                title=f"Notification {i}",
                message=f"Message {i}"
            )

        # Get first page
        page1 = await service.get_notifications(
            user_id=test_user.user_id,
            limit=3,
            offset=0
        )

        assert len(page1) == 3

        # Get second page
        page2 = await service.get_notifications(
            user_id=test_user.user_id,
            limit=3,
            offset=3
        )

        assert len(page2) == 3

    async def test_get_notification_by_id(self, session, test_user):
        """Test getting a specific notification by ID."""
        service = UserNotificationService(session)

        created = await service.create_notification(
            user_id=test_user.user_id,
            notification_type="info",
            title="Specific Notification",
            message="Specific message"
        )

        result = await service.get_notification_by_id(
            notification_id=created["notification_id"],
            user_id=test_user.user_id
        )

        assert result is not None
        assert result["notification_id"] == created["notification_id"]
        assert result["title"] == "Specific Notification"

    async def test_get_notification_by_id_not_found(self, session, test_user):
        """Test getting non-existent notification returns None."""
        service = UserNotificationService(session)

        result = await service.get_notification_by_id(
            notification_id=99999,
            user_id=test_user.user_id
        )

        assert result is None

    async def test_get_notification_by_id_wrong_user(self, session, test_user, other_user):
        """Test getting notification owned by different user returns None."""
        service = UserNotificationService(session)

        created = await service.create_notification(
            user_id=test_user.user_id,
            notification_type="info",
            title="Test",
            message="Test"
        )

        result = await service.get_notification_by_id(
            notification_id=created["notification_id"],
            user_id=other_user.user_id
        )

        assert result is None


class TestUnreadCount:
    """Tests for unread count."""

    async def test_get_unread_count_zero(self, session, test_user):
        """Test unread count is zero when no notifications."""
        service = UserNotificationService(session)

        count = await service.get_unread_count(user_id=test_user.user_id)

        assert count == 0

    async def test_get_unread_count_with_data(self, session, test_user):
        """Test unread count with notifications."""
        service = UserNotificationService(session)

        for i in range(5):
            await service.create_notification(
                user_id=test_user.user_id,
                notification_type="info",
                title=f"Notification {i}",
                message=f"Message {i}"
            )

        count = await service.get_unread_count(user_id=test_user.user_id)

        assert count == 5

    async def test_get_total_count(self, session, test_user):
        """Test getting total notification count."""
        service = UserNotificationService(session)

        for i in range(5):
            await service.create_notification(
                user_id=test_user.user_id,
                notification_type="info",
                title=f"Notification {i}",
                message=f"Message {i}"
            )

        # Mark some as read
        all_notifs = await service.get_notifications(user_id=test_user.user_id)
        await service.mark_as_read(
            notification_id=all_notifs[0]["notification_id"],
            user_id=test_user.user_id
        )
        await service.mark_as_read(
            notification_id=all_notifs[1]["notification_id"],
            user_id=test_user.user_id
        )

        total = await service.get_total_count(user_id=test_user.user_id)
        unread = await service.get_total_count(
            user_id=test_user.user_id,
            unread_only=True
        )

        assert total == 5
        assert unread == 3


class TestMarkAsRead:
    """Tests for marking notifications as read."""

    async def test_mark_as_read(self, session, test_user):
        """Test marking a notification as read."""
        service = UserNotificationService(session)

        created = await service.create_notification(
            user_id=test_user.user_id,
            notification_type="info",
            title="Test",
            message="Test"
        )

        result = await service.mark_as_read(
            notification_id=created["notification_id"],
            user_id=test_user.user_id
        )

        assert result is True

        # Verify it's marked as read
        notif = await service.get_notification_by_id(
            notification_id=created["notification_id"],
            user_id=test_user.user_id
        )
        assert notif["is_read"] is True

    async def test_mark_as_read_not_found(self, session, test_user):
        """Test marking non-existent notification returns False."""
        service = UserNotificationService(session)

        result = await service.mark_as_read(
            notification_id=99999,
            user_id=test_user.user_id
        )

        assert result is False

    async def test_mark_all_as_read(self, session, test_user):
        """Test marking all notifications as read."""
        service = UserNotificationService(session)

        for i in range(5):
            await service.create_notification(
                user_id=test_user.user_id,
                notification_type="info",
                title=f"Notification {i}",
                message=f"Message {i}"
            )

        count = await service.mark_all_as_read(user_id=test_user.user_id)

        assert count == 5

        unread = await service.get_unread_count(user_id=test_user.user_id)
        assert unread == 0

    async def test_mark_as_read_bulk(self, session, test_user):
        """Test marking multiple notifications as read."""
        service = UserNotificationService(session)

        # Create 5 notifications
        ids = []
        for i in range(5):
            created = await service.create_notification(
                user_id=test_user.user_id,
                notification_type="info",
                title=f"Notification {i}",
                message=f"Message {i}"
            )
            ids.append(created["notification_id"])

        # Mark first 3 as read
        count = await service.mark_as_read_bulk(
            user_id=test_user.user_id,
            notification_ids=ids[:3]
        )

        assert count == 3

        unread = await service.get_unread_count(user_id=test_user.user_id)
        assert unread == 2

    async def test_mark_as_read_bulk_empty_list(self, session, test_user):
        """Test marking empty list returns 0."""
        service = UserNotificationService(session)

        count = await service.mark_as_read_bulk(
            user_id=test_user.user_id,
            notification_ids=[]
        )

        assert count == 0


class TestDeleteNotification:
    """Tests for deleting notifications."""

    async def test_delete_notification(self, session, test_user):
        """Test deleting a notification."""
        service = UserNotificationService(session)

        created = await service.create_notification(
            user_id=test_user.user_id,
            notification_type="info",
            title="Test",
            message="Test"
        )

        result = await service.delete_notification(
            notification_id=created["notification_id"],
            user_id=test_user.user_id
        )

        assert result is True

        # Verify it's deleted
        notif = await service.get_notification_by_id(
            notification_id=created["notification_id"],
            user_id=test_user.user_id
        )
        assert notif is None

    async def test_delete_notification_not_found(self, session, test_user):
        """Test deleting non-existent notification returns False."""
        service = UserNotificationService(session)

        result = await service.delete_notification(
            notification_id=99999,
            user_id=test_user.user_id
        )

        assert result is False

    async def test_delete_notification_wrong_user(self, session, test_user, other_user):
        """Test deleting notification owned by different user returns False."""
        service = UserNotificationService(session)

        created = await service.create_notification(
            user_id=test_user.user_id,
            notification_type="info",
            title="Test",
            message="Test"
        )

        result = await service.delete_notification(
            notification_id=created["notification_id"],
            user_id=other_user.user_id
        )

        assert result is False

        # Verify it still exists
        notif = await service.get_notification_by_id(
            notification_id=created["notification_id"],
            user_id=test_user.user_id
        )
        assert notif is not None


class TestDeleteOldNotifications:
    """Tests for cleanup of old notifications."""

    async def test_delete_old_notifications(self, session, test_user):
        """Test deleting old notifications."""
        service = UserNotificationService(session)

        # Create a notification (will be recent)
        await service.create_notification(
            user_id=test_user.user_id,
            notification_type="info",
            title="Recent",
            message="Recent notification"
        )

        # Cleanup with 30 days retention (recent should not be deleted)
        count = await service.delete_old_notifications(days=30)

        # Recent notification should still exist
        remaining = await service.get_notifications(user_id=test_user.user_id)
        assert len(remaining) == 1

    async def test_delete_old_notifications_returns_count(self, session, test_user):
        """Test cleanup returns count of deleted notifications."""
        service = UserNotificationService(session)

        # Just verify the method returns a count
        count = await service.delete_old_notifications(days=30)

        assert isinstance(count, int)
        assert count >= 0
