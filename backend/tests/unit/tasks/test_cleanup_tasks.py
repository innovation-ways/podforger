"""
Unit tests for cleanup_tasks.py - Cleanup Task Executors.

Tests the task implementations for data retention and cleanup operations.

Target: 80%+ coverage
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.tasks.cleanup_tasks import (
    notification_cleanup_task,
    schedule_history_cleanup_task,
)


class TestNotificationCleanupTask:
    """Tests for notification_cleanup_task."""

    @pytest.mark.asyncio
    async def test_default_retention_is_30_days(self):
        """Test default retention is 30 days."""
        payload = {}  # No retention_days specified
        mock_session = AsyncMock()

        mock_service = AsyncMock()
        mock_service.delete_old_notifications.return_value = 0

        with patch("app.tasks.cleanup_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.cleanup_tasks.UserNotificationService", return_value=mock_service
            ):
                await notification_cleanup_task(payload)

        # Verify default retention
        mock_service.delete_old_notifications.assert_called_once_with(days=30)

    @pytest.mark.asyncio
    async def test_custom_retention_days(self):
        """Test custom retention days."""
        payload = {"retention_days": 7}
        mock_session = AsyncMock()

        mock_service = AsyncMock()
        mock_service.delete_old_notifications.return_value = 0

        with patch("app.tasks.cleanup_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.cleanup_tasks.UserNotificationService", return_value=mock_service
            ):
                await notification_cleanup_task(payload)

        # Verify custom retention
        mock_service.delete_old_notifications.assert_called_once_with(days=7)

    @pytest.mark.asyncio
    async def test_successful_cleanup(self):
        """Test successful notification cleanup."""
        payload = {"retention_days": 30}
        mock_session = AsyncMock()

        mock_service = AsyncMock()
        mock_service.delete_old_notifications.return_value = 150

        with patch("app.tasks.cleanup_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.cleanup_tasks.UserNotificationService", return_value=mock_service
            ):
                await notification_cleanup_task(payload)

        # Verify service was called
        mock_service.delete_old_notifications.assert_called_once()

    @pytest.mark.asyncio
    async def test_cleanup_with_zero_deleted(self):
        """Test cleanup when no old notifications exist."""
        payload = {}
        mock_session = AsyncMock()

        mock_service = AsyncMock()
        mock_service.delete_old_notifications.return_value = 0

        with patch("app.tasks.cleanup_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.cleanup_tasks.UserNotificationService", return_value=mock_service
            ):
                await notification_cleanup_task(payload)

        # Task should complete without error
        mock_service.delete_old_notifications.assert_called_once()


class TestScheduleHistoryCleanupTask:
    """Tests for schedule_history_cleanup_task."""

    @pytest.mark.asyncio
    async def test_default_retention_is_30_days(self):
        """Test default retention is 30 days."""
        payload = {}  # No retention_days specified
        mock_session = AsyncMock()

        mock_service = AsyncMock()
        mock_service.cleanup_old_records.return_value = 0

        with patch("app.tasks.cleanup_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.cleanup_tasks.ScheduleRunHistoryService", return_value=mock_service
            ):
                await schedule_history_cleanup_task(payload)

        # Verify default retention
        mock_service.cleanup_old_records.assert_called_once_with(retention_days=30)

    @pytest.mark.asyncio
    async def test_custom_retention_days(self):
        """Test custom retention days."""
        payload = {"retention_days": 14}
        mock_session = AsyncMock()

        mock_service = AsyncMock()
        mock_service.cleanup_old_records.return_value = 0

        with patch("app.tasks.cleanup_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.cleanup_tasks.ScheduleRunHistoryService", return_value=mock_service
            ):
                await schedule_history_cleanup_task(payload)

        # Verify custom retention
        mock_service.cleanup_old_records.assert_called_once_with(retention_days=14)

    @pytest.mark.asyncio
    async def test_successful_cleanup(self):
        """Test successful schedule history cleanup."""
        payload = {"retention_days": 30}
        mock_session = AsyncMock()

        mock_service = AsyncMock()
        mock_service.cleanup_old_records.return_value = 500

        with patch("app.tasks.cleanup_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.cleanup_tasks.ScheduleRunHistoryService", return_value=mock_service
            ):
                await schedule_history_cleanup_task(payload)

        # Verify service was called
        mock_service.cleanup_old_records.assert_called_once()

    @pytest.mark.asyncio
    async def test_cleanup_with_zero_deleted(self):
        """Test cleanup when no old history records exist."""
        payload = {}
        mock_session = AsyncMock()

        mock_service = AsyncMock()
        mock_service.cleanup_old_records.return_value = 0

        with patch("app.tasks.cleanup_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.cleanup_tasks.ScheduleRunHistoryService", return_value=mock_service
            ):
                await schedule_history_cleanup_task(payload)

        # Task should complete without error
        mock_service.cleanup_old_records.assert_called_once()

    @pytest.mark.asyncio
    async def test_retention_with_large_value(self):
        """Test cleanup with large retention value."""
        payload = {"retention_days": 365}
        mock_session = AsyncMock()

        mock_service = AsyncMock()
        mock_service.cleanup_old_records.return_value = 10

        with patch("app.tasks.cleanup_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.cleanup_tasks.ScheduleRunHistoryService", return_value=mock_service
            ):
                await schedule_history_cleanup_task(payload)

        # Verify large retention value is passed correctly
        mock_service.cleanup_old_records.assert_called_once_with(retention_days=365)
