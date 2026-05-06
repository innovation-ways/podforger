"""
Unit tests for Notification Pydantic schemas.

Tests validation and serialization for DD-F060 notification API.
"""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.notification import (
    NotificationRead,
    NotificationListResponse,
    NotificationCountResponse,
    NotificationMarkReadResponse,
    NotificationMarkAllReadResponse,
    NotificationDeleteResponse,
    NotificationQueryParams,
    BulkMarkReadRequest,
    BulkMarkReadResponse,
    ScheduleRunHistoryRead,
    ScheduleRunHistoryListResponse,
    ScheduleStatsResponse,
    PodcastStatsResponse,
)


class TestNotificationRead:
    """Tests for NotificationRead schema."""

    def test_valid_notification_read(self):
        """Test creating notification with valid data."""
        now = datetime.now(timezone.utc)
        notification = NotificationRead(
            notification_id=1,
            user_id=100,
            notification_type="episode_completed",
            title="Episode Completed",
            message="Your episode has been generated successfully",
            related_entity_type="episode",
            related_entity_id=1,
            is_read=False,
            action_url="/podcasts/1/episodes/1",
            created_date=now,
        )

        assert notification.notification_id == 1
        assert notification.user_id == 100
        assert notification.notification_type == "episode_completed"
        assert notification.is_read is False

    def test_notification_nullable_fields(self):
        """Test notification with nullable fields."""
        notification = NotificationRead(
            notification_id=1,
            user_id=100,
            notification_type="system",
            title="System Notice",
            message="Maintenance scheduled",
            related_entity_type=None,
            related_entity_id=None,
            is_read=False,
            action_url=None,
            created_date=None,
        )

        assert notification.related_entity_type is None
        assert notification.related_entity_id is None
        assert notification.action_url is None

    def test_notification_from_attributes(self):
        """Test creating notification from ORM model attributes."""
        now = datetime.now(timezone.utc)

        class MockNotification:
            notification_id = 1
            user_id = 100
            notification_type = "episode_failed"
            title = "Episode Failed"
            message = "Episode generation failed"
            related_entity_type = "episode"
            related_entity_id = 1
            is_read = False
            action_url = "/episodes/1"
            created_date = now

        notification = NotificationRead.model_validate(MockNotification())

        assert notification.notification_id == 1
        assert notification.notification_type == "episode_failed"


class TestNotificationListResponse:
    """Tests for NotificationListResponse schema."""

    def test_notification_list_response(self):
        """Test creating notification list response."""
        notification = NotificationRead(
            notification_id=1,
            user_id=100,
            notification_type="test",
            title="Test",
            message="Test message",
            is_read=False,
        )

        response = NotificationListResponse(
            notifications=[notification],
            total=1,
            unread_count=1,
            offset=0,
            limit=50,
        )

        assert len(response.notifications) == 1
        assert response.total == 1
        assert response.unread_count == 1

    def test_notification_list_empty(self):
        """Test empty notification list."""
        response = NotificationListResponse(
            notifications=[],
            total=0,
            unread_count=0,
            offset=0,
            limit=50,
        )

        assert len(response.notifications) == 0
        assert response.total == 0


class TestNotificationCountResponse:
    """Tests for NotificationCountResponse schema."""

    def test_notification_count_response(self):
        """Test creating notification count response."""
        response = NotificationCountResponse(unread_count=5)

        assert response.unread_count == 5

    def test_notification_count_zero(self):
        """Test notification count with zero unread."""
        response = NotificationCountResponse(unread_count=0)

        assert response.unread_count == 0


class TestNotificationMarkReadResponse:
    """Tests for NotificationMarkReadResponse schema."""

    def test_mark_read_success(self):
        """Test mark read success response."""
        response = NotificationMarkReadResponse(
            success=True,
            message="Notification marked as read",
        )

        assert response.success is True
        assert "marked as read" in response.message

    def test_mark_read_failure(self):
        """Test mark read failure response."""
        response = NotificationMarkReadResponse(
            success=False,
            message="Notification not found",
        )

        assert response.success is False


class TestNotificationMarkAllReadResponse:
    """Tests for NotificationMarkAllReadResponse schema."""

    def test_mark_all_read_response(self):
        """Test mark all read response."""
        response = NotificationMarkAllReadResponse(
            success=True,
            marked_count=10,
        )

        assert response.success is True
        assert response.marked_count == 10


class TestNotificationDeleteResponse:
    """Tests for NotificationDeleteResponse schema."""

    def test_delete_response_success(self):
        """Test delete response success."""
        response = NotificationDeleteResponse(
            success=True,
            message="Notification deleted",
        )

        assert response.success is True


class TestNotificationQueryParams:
    """Tests for NotificationQueryParams schema."""

    def test_query_params_defaults(self):
        """Test query params default values."""
        params = NotificationQueryParams()

        assert params.unread_only is False
        assert params.notification_type is None
        assert params.limit == 50
        assert params.offset == 0

    def test_query_params_custom(self):
        """Test query params with custom values."""
        params = NotificationQueryParams(
            unread_only=True,
            notification_type="episode_completed",
            limit=25,
            offset=50,
        )

        assert params.unread_only is True
        assert params.notification_type == "episode_completed"
        assert params.limit == 25
        assert params.offset == 50

    def test_query_params_limit_min(self):
        """Test limit minimum value (1)."""
        with pytest.raises(ValidationError) as exc_info:
            NotificationQueryParams(limit=0)

        errors = exc_info.value.errors()
        assert any("limit" in str(err["loc"]) for err in errors)

    def test_query_params_limit_max(self):
        """Test limit maximum value (100)."""
        with pytest.raises(ValidationError) as exc_info:
            NotificationQueryParams(limit=101)

        errors = exc_info.value.errors()
        assert any("limit" in str(err["loc"]) for err in errors)

    def test_query_params_offset_min(self):
        """Test offset minimum value (0)."""
        with pytest.raises(ValidationError) as exc_info:
            NotificationQueryParams(offset=-1)

        errors = exc_info.value.errors()
        assert any("offset" in str(err["loc"]) for err in errors)


class TestBulkMarkReadRequest:
    """Tests for BulkMarkReadRequest schema."""

    def test_bulk_mark_read_with_ids(self):
        """Test bulk mark read with specific IDs."""
        request = BulkMarkReadRequest(
            notification_ids=[1, 2, 3, 4, 5],
        )

        assert len(request.notification_ids) == 5
        assert 1 in request.notification_ids

    def test_bulk_mark_read_all(self):
        """Test bulk mark read for all (null IDs)."""
        request = BulkMarkReadRequest(notification_ids=None)

        assert request.notification_ids is None

    def test_bulk_mark_read_empty_list(self):
        """Test bulk mark read with empty list."""
        request = BulkMarkReadRequest(notification_ids=[])

        assert request.notification_ids == []


class TestBulkMarkReadResponse:
    """Tests for BulkMarkReadResponse schema."""

    def test_bulk_mark_read_response(self):
        """Test bulk mark read response."""
        response = BulkMarkReadResponse(
            success=True,
            marked_count=5,
        )

        assert response.success is True
        assert response.marked_count == 5


class TestScheduleRunHistoryRead:
    """Tests for ScheduleRunHistoryRead schema."""

    def test_schedule_run_history_success(self):
        """Test schedule run history with success status."""
        now = datetime.now(timezone.utc)
        history = ScheduleRunHistoryRead(
            run_id=1,
            schedule_id=1,
            podcast_id=1,
            episode_id=10,
            run_status="success",
            started_at=now,
            completed_at=now,
            duration_ms=5000,
            error_message=None,
            quota_info={"minutes_used": 30, "minutes_remaining": 210},
            created_date=now,
            podcast_title="Test Podcast",
        )

        assert history.run_id == 1
        assert history.run_status == "success"
        assert history.duration_ms == 5000
        assert history.podcast_title == "Test Podcast"

    def test_schedule_run_history_failed(self):
        """Test schedule run history with failed status."""
        now = datetime.now(timezone.utc)
        history = ScheduleRunHistoryRead(
            run_id=1,
            schedule_id=1,
            run_status="failed",
            started_at=now,
            completed_at=now,
            duration_ms=1000,
            error_message="Audio generation failed",
            created_date=now,
        )

        assert history.run_status == "failed"
        assert history.error_message == "Audio generation failed"

    def test_schedule_run_history_skipped_quota(self):
        """Test schedule run history with skipped_quota status."""
        now = datetime.now(timezone.utc)
        history = ScheduleRunHistoryRead(
            run_id=1,
            schedule_id=1,
            run_status="skipped_quota",
            started_at=now,
            completed_at=now,
            quota_info={"minutes_remaining": 0},
            created_date=now,
        )

        assert history.run_status == "skipped_quota"

    def test_schedule_run_history_skipped_paused(self):
        """Test schedule run history with skipped_paused status."""
        now = datetime.now(timezone.utc)
        history = ScheduleRunHistoryRead(
            run_id=1,
            schedule_id=1,
            run_status="skipped_paused",
            created_date=now,
        )

        assert history.run_status == "skipped_paused"

    def test_schedule_run_history_invalid_status(self):
        """Test that invalid run_status is rejected."""
        now = datetime.now(timezone.utc)
        with pytest.raises(ValidationError):
            ScheduleRunHistoryRead(
                run_id=1,
                schedule_id=1,
                run_status="invalid_status",
                created_date=now,
            )


class TestScheduleRunHistoryListResponse:
    """Tests for ScheduleRunHistoryListResponse schema."""

    def test_schedule_run_history_list(self):
        """Test schedule run history list response."""
        now = datetime.now(timezone.utc)
        run = ScheduleRunHistoryRead(
            run_id=1,
            schedule_id=1,
            run_status="success",
            created_date=now,
        )

        response = ScheduleRunHistoryListResponse(
            runs=[run],
            total=1,
            offset=0,
            limit=20,
        )

        assert len(response.runs) == 1
        assert response.total == 1


class TestScheduleStatsResponse:
    """Tests for ScheduleStatsResponse schema."""

    def test_schedule_stats_response(self):
        """Test schedule stats response."""
        stats = ScheduleStatsResponse(
            schedule_id=1,
            period_days=30,
            total_runs=100,
            successful_runs=90,
            failed_runs=5,
            skipped_quota=3,
            skipped_paused=2,
            success_rate=90.0,
            avg_duration_ms=5000,
            status_breakdown={
                "success": 90,
                "failed": 5,
                "skipped_quota": 3,
                "skipped_paused": 2,
            },
        )

        assert stats.schedule_id == 1
        assert stats.total_runs == 100
        assert stats.success_rate == 90.0
        assert stats.status_breakdown["success"] == 90


class TestPodcastStatsResponse:
    """Tests for PodcastStatsResponse schema."""

    def test_podcast_stats_response(self):
        """Test podcast stats response."""
        now = datetime.now(timezone.utc)
        stats = PodcastStatsResponse(
            podcast_id=1,
            period_days=30,
            total_runs=50,
            successful_runs=48,
            success_rate=96.0,
            last_successful_run=now,
            status_breakdown={
                "success": 48,
                "failed": 2,
            },
        )

        assert stats.podcast_id == 1
        assert stats.success_rate == 96.0
        assert stats.last_successful_run is not None

    def test_podcast_stats_no_successful_runs(self):
        """Test podcast stats with no successful runs."""
        stats = PodcastStatsResponse(
            podcast_id=1,
            period_days=7,
            total_runs=5,
            successful_runs=0,
            success_rate=0.0,
            last_successful_run=None,
            status_breakdown={"failed": 5},
        )

        assert stats.successful_runs == 0
        assert stats.last_successful_run is None
