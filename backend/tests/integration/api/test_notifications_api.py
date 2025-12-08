"""
Integration tests for User Notifications API (DD-F060).

Tests complete HTTP workflows for notification operations.
All endpoints require authentication.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.user_notification import UserNotification


class TestNotificationsList:
    """Test notification listing via HTTP API."""

    @pytest.mark.asyncio
    async def test_list_notifications_empty(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test listing notifications when none exist."""
        response = await client.get(
            "/api/v1/notifications",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "notifications" in data
        assert "total" in data
        assert "unread_count" in data
        assert data["notifications"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_list_notifications_with_data(
        self, client: AsyncClient, regular_user: User, user_token: str, session: AsyncSession
    ):
        """Test listing notifications with existing data."""
        # Create test notification
        notification = UserNotification(
            user_id=regular_user.user_id,
            notification_type="episode_completed",
            title="Episode Ready",
            message="Your episode is ready",
            is_read=False
        )
        session.add(notification)
        await session.commit()

        response = await client.get(
            "/api/v1/notifications",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert data["unread_count"] >= 1

    @pytest.mark.asyncio
    async def test_list_notifications_unread_only(
        self, client: AsyncClient, regular_user: User, user_token: str, session: AsyncSession
    ):
        """Test filtering unread notifications only."""
        # Create read notification
        notification = UserNotification(
            user_id=regular_user.user_id,
            notification_type="episode_completed",
            title="Read notification",
            message="Already read",
            is_read=True
        )
        session.add(notification)
        await session.commit()

        response = await client.get(
            "/api/v1/notifications?unread_only=true",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        # Should not include the read notification
        for notif in data["notifications"]:
            assert notif["is_read"] is False

    @pytest.mark.asyncio
    async def test_list_notifications_pagination(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test pagination parameters."""
        response = await client.get(
            "/api/v1/notifications?limit=10&offset=0",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 10
        assert data["offset"] == 0

    @pytest.mark.asyncio
    async def test_list_notifications_requires_auth(self, client: AsyncClient):
        """Test notifications endpoint requires authentication."""
        response = await client.get("/api/v1/notifications")
        assert response.status_code in [401, 403]


class TestNotificationCount:
    """Test notification count endpoint."""

    @pytest.mark.asyncio
    async def test_get_unread_count(
        self, client: AsyncClient, regular_user: User, user_token: str, session: AsyncSession
    ):
        """Test getting unread notification count."""
        # Create unread notification
        notification = UserNotification(
            user_id=regular_user.user_id,
            notification_type="episode_completed",
            title="Test",
            message="Test message",
            is_read=False
        )
        session.add(notification)
        await session.commit()

        response = await client.get(
            "/api/v1/notifications/count",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "unread_count" in data
        assert data["unread_count"] >= 1

    @pytest.mark.asyncio
    async def test_get_unread_count_zero(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test getting unread count when all read."""
        response = await client.get(
            "/api/v1/notifications/count",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "unread_count" in data


class TestNotificationById:
    """Test getting single notification by ID."""

    @pytest.mark.asyncio
    async def test_get_notification_found(
        self, client: AsyncClient, regular_user: User, user_token: str, session: AsyncSession
    ):
        """Test getting notification by ID when found."""
        # Create notification
        notification = UserNotification(
            user_id=regular_user.user_id,
            notification_type="episode_completed",
            title="Episode Ready",
            message="Your episode is ready",
            is_read=False
        )
        session.add(notification)
        await session.commit()
        await session.refresh(notification)

        response = await client.get(
            f"/api/v1/notifications/{notification.notification_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["notification_id"] == notification.notification_id
        assert data["title"] == "Episode Ready"

    @pytest.mark.asyncio
    async def test_get_notification_not_found(
        self, client: AsyncClient, user_token: str
    ):
        """Test getting notification by ID when not found."""
        response = await client.get(
            "/api/v1/notifications/99999",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 404


class TestMarkAsRead:
    """Test marking notifications as read."""

    @pytest.mark.asyncio
    async def test_mark_notification_read(
        self, client: AsyncClient, regular_user: User, user_token: str, session: AsyncSession
    ):
        """Test marking single notification as read."""
        # Create unread notification
        notification = UserNotification(
            user_id=regular_user.user_id,
            notification_type="episode_completed",
            title="Test",
            message="Test message",
            is_read=False
        )
        session.add(notification)
        await session.commit()
        await session.refresh(notification)

        response = await client.patch(
            f"/api/v1/notifications/{notification.notification_id}/read",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    @pytest.mark.asyncio
    async def test_mark_notification_read_not_found(
        self, client: AsyncClient, user_token: str
    ):
        """Test marking non-existent notification as read."""
        response = await client.patch(
            "/api/v1/notifications/99999/read",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_mark_all_notifications_read(
        self, client: AsyncClient, regular_user: User, user_token: str, session: AsyncSession
    ):
        """Test marking all notifications as read."""
        # Create multiple unread notifications
        for i in range(3):
            notification = UserNotification(
                user_id=regular_user.user_id,
                notification_type="episode_completed",
                title=f"Test {i}",
                message="Test message",
                is_read=False
            )
            session.add(notification)
        await session.commit()

        response = await client.post(
            "/api/v1/notifications/read-all",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "marked_count" in data


class TestDeleteNotification:
    """Test deleting notifications."""

    @pytest.mark.asyncio
    async def test_delete_notification(
        self, client: AsyncClient, regular_user: User, user_token: str, session: AsyncSession
    ):
        """Test deleting a notification."""
        # Create notification
        notification = UserNotification(
            user_id=regular_user.user_id,
            notification_type="episode_completed",
            title="Test",
            message="Test message",
            is_read=False
        )
        session.add(notification)
        await session.commit()
        await session.refresh(notification)

        response = await client.delete(
            f"/api/v1/notifications/{notification.notification_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    @pytest.mark.asyncio
    async def test_delete_notification_not_found(
        self, client: AsyncClient, user_token: str
    ):
        """Test deleting non-existent notification."""
        response = await client.delete(
            "/api/v1/notifications/99999",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_cannot_delete_other_users_notification(
        self, client: AsyncClient, regular_user: User, user_token: str,
        admin_user: User, session: AsyncSession
    ):
        """Test cannot delete another user's notification."""
        # Create notification for admin user
        notification = UserNotification(
            user_id=admin_user.user_id,
            notification_type="episode_completed",
            title="Admin notification",
            message="Admin only",
            is_read=False
        )
        session.add(notification)
        await session.commit()
        await session.refresh(notification)

        # Try to delete with regular user token
        response = await client.delete(
            f"/api/v1/notifications/{notification.notification_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        # Should return 404 since ownership check fails
        assert response.status_code == 404
