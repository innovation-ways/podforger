"""
Unit tests for Scheduled Task schemas (DD-15, DD-F060).

Tests validation, serialization, and cron expression handling for schedule schemas.
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.scheduled_task import (
    PodcastScheduleCreateRequest,
    PodcastScheduleUpdateRequest,
    PodcastScheduleResponse,
    AdminScheduleCreateRequest,
    AdminScheduleUpdateRequest,
    AdminScheduleResponse,
    UserScheduleWithPodcastResponse,
    UserScheduleListResponse,
)


class TestPodcastScheduleCreateRequest:
    """Tests for PodcastScheduleCreateRequest schema."""

    def test_valid_creation(self):
        """Test creating valid schedule request."""
        request = PodcastScheduleCreateRequest(
            cron_expression="0 9 * * *",
            description="Daily episode at 9 AM",
            is_active=True,
            user_timezone="America/New_York",
        )
        assert request.cron_expression == "0 9 * * *"
        assert request.description == "Daily episode at 9 AM"
        assert request.is_active is True
        assert request.user_timezone == "America/New_York"

    def test_minimal_creation(self):
        """Test creation with only required fields."""
        request = PodcastScheduleCreateRequest(cron_expression="0 9 * * *")
        assert request.cron_expression == "0 9 * * *"
        assert request.description is None
        assert request.is_active is True  # default
        assert request.user_timezone is None

    def test_cron_validation_valid_expressions(self):
        """Test valid cron expressions."""
        valid_crons = [
            "0 9 * * *",  # Daily at 9 AM
            "0 */6 * * *",  # Every 6 hours
            "0 0 * * 1",  # Weekly Monday midnight
            "30 8 1 * *",  # Monthly first day at 8:30 AM
            "0 12 * * 1-5",  # Weekdays at noon
        ]
        for cron in valid_crons:
            request = PodcastScheduleCreateRequest(cron_expression=cron)
            assert request.cron_expression == cron

    def test_cron_validation_invalid_too_few_fields(self):
        """Test that cron with fewer than 5 fields is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            PodcastScheduleCreateRequest(cron_expression="0 9 * *")
        assert "5 fields" in str(exc_info.value).lower()

    def test_cron_validation_invalid_too_many_fields(self):
        """Test that cron with more than 5 fields is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            PodcastScheduleCreateRequest(cron_expression="0 9 * * * *")
        assert "5 fields" in str(exc_info.value).lower()

    def test_cron_validation_empty(self):
        """Test that empty cron is rejected."""
        with pytest.raises(ValidationError):
            PodcastScheduleCreateRequest(cron_expression="")

    def test_description_max_length(self):
        """Test description max length validation."""
        with pytest.raises(ValidationError):
            PodcastScheduleCreateRequest(
                cron_expression="0 9 * * *",
                description="x" * 201,
            )

    def test_description_at_limit(self):
        """Test description at exactly 200 chars."""
        request = PodcastScheduleCreateRequest(
            cron_expression="0 9 * * *",
            description="x" * 200,
        )
        assert len(request.description) == 200


class TestPodcastScheduleUpdateRequest:
    """Tests for PodcastScheduleUpdateRequest schema."""

    def test_empty_update(self):
        """Test empty update (all fields optional)."""
        update = PodcastScheduleUpdateRequest()
        assert update.cron_expression is None
        assert update.description is None
        assert update.user_timezone is None

    def test_partial_update(self):
        """Test partial field update."""
        update = PodcastScheduleUpdateRequest(
            cron_expression="0 10 * * *",
            user_timezone="Europe/London",
        )
        assert update.cron_expression == "0 10 * * *"
        assert update.user_timezone == "Europe/London"
        assert update.description is None

    def test_cron_validation_on_update(self):
        """Test cron validation when updating."""
        with pytest.raises(ValidationError):
            PodcastScheduleUpdateRequest(cron_expression="invalid")

    def test_cron_none_is_valid(self):
        """Test that None cron is valid (not updating)."""
        update = PodcastScheduleUpdateRequest(cron_expression=None)
        assert update.cron_expression is None

    def test_description_validation(self):
        """Test description validation on update."""
        with pytest.raises(ValidationError):
            PodcastScheduleUpdateRequest(description="x" * 201)


class TestPodcastScheduleResponse:
    """Tests for PodcastScheduleResponse schema."""

    def test_valid_response(self):
        """Test creating valid schedule response."""
        response = PodcastScheduleResponse(
            schedule_id=1,
            podcast_id=123,
            task_type="episode_generation",
            cron_expression="0 9 * * *",
            description="Daily episode",
            is_active=True,
            next_run=datetime(2025, 11, 16, 9, 0, 0),
            last_run=datetime(2025, 11, 15, 9, 0, 0),
            run_count=30,
            created_date=datetime(2025, 10, 1),
            pause_reason=None,
            last_error_message=None,
            consecutive_failures=0,
            user_timezone="America/New_York",
        )
        assert response.schedule_id == 1
        assert response.podcast_id == 123
        assert response.is_active is True
        assert response.run_count == 30

    def test_status_property_active(self):
        """Test status property for active schedule."""
        response = PodcastScheduleResponse(
            schedule_id=1,
            podcast_id=1,
            task_type="episode_generation",
            cron_expression="0 9 * * *",
            description=None,
            is_active=True,
            next_run=None,
            last_run=None,
            run_count=0,
            created_date=datetime.now(),
        )
        assert response.status == "active"

    def test_status_property_inactive(self):
        """Test status property for inactive schedule without pause reason."""
        response = PodcastScheduleResponse(
            schedule_id=1,
            podcast_id=1,
            task_type="episode_generation",
            cron_expression="0 9 * * *",
            description=None,
            is_active=False,
            next_run=None,
            last_run=None,
            run_count=0,
            created_date=datetime.now(),
            pause_reason=None,
        )
        assert response.status == "inactive"

    def test_status_property_paused_manual(self):
        """Test status property for manually paused schedule."""
        response = PodcastScheduleResponse(
            schedule_id=1,
            podcast_id=1,
            task_type="episode_generation",
            cron_expression="0 9 * * *",
            description=None,
            is_active=False,
            next_run=None,
            last_run=None,
            run_count=0,
            created_date=datetime.now(),
            pause_reason="manual",
        )
        assert response.status == "paused_manual"

    def test_status_property_paused_failure(self):
        """Test status property for failure-paused schedule."""
        response = PodcastScheduleResponse(
            schedule_id=1,
            podcast_id=1,
            task_type="episode_generation",
            cron_expression="0 9 * * *",
            description=None,
            is_active=False,
            next_run=None,
            last_run=None,
            run_count=5,
            created_date=datetime.now(),
            pause_reason="failure",
            last_error_message="TTS service unavailable",
            consecutive_failures=3,
        )
        assert response.status == "paused_failure"
        assert response.last_error_message == "TTS service unavailable"
        assert response.consecutive_failures == 3

    def test_alias_for_created_at(self):
        """Test alias from created_date to created_at."""
        response = PodcastScheduleResponse(
            schedule_id=1,
            podcast_id=1,
            task_type="episode_generation",
            cron_expression="0 9 * * *",
            description=None,
            is_active=True,
            next_run=None,
            last_run=None,
            run_count=0,
            created_date=datetime(2025, 10, 1, 10, 0, 0),
        )
        assert response.created_at.year == 2025


class TestAdminScheduleCreateRequest:
    """Tests for AdminScheduleCreateRequest schema."""

    def test_valid_creation(self):
        """Test creating valid admin schedule request."""
        request = AdminScheduleCreateRequest(
            task_type="rss_fetch_all",
            payload_template={"source_id": 1},
            cron_expression="0 */6 * * *",
            description="Fetch all RSS every 6 hours",
            is_active=True,
        )
        assert request.task_type == "rss_fetch_all"
        assert request.cron_expression == "0 */6 * * *"
        assert request.payload_template == {"source_id": 1}

    def test_task_type_validation_valid(self):
        """Test valid task types."""
        valid_types = [
            "episode_generation",
            "rss_fetch_single",
            "rss_fetch_all",
            "classify_articles",
            "notification_cleanup",
        ]
        for task_type in valid_types:
            request = AdminScheduleCreateRequest(
                task_type=task_type,
                payload_template={},
                cron_expression="0 0 * * *",
            )
            assert request.task_type == task_type

    def test_task_type_validation_invalid(self):
        """Test invalid task type is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            AdminScheduleCreateRequest(
                task_type="invalid_task",
                payload_template={},
                cron_expression="0 0 * * *",
            )
        assert "invalid task type" in str(exc_info.value).lower()

    def test_cron_validation(self):
        """Test cron validation for admin schedules."""
        with pytest.raises(ValidationError):
            AdminScheduleCreateRequest(
                task_type="rss_fetch_all",
                payload_template={},
                cron_expression="invalid",
            )

    def test_payload_with_placeholders(self):
        """Test payload template with placeholders."""
        request = AdminScheduleCreateRequest(
            task_type="episode_generation",
            payload_template={"podcast_id": 123, "date": "{date}"},
            cron_expression="0 9 * * *",
        )
        assert "{date}" in str(request.payload_template)


class TestAdminScheduleUpdateRequest:
    """Tests for AdminScheduleUpdateRequest schema."""

    def test_empty_update(self):
        """Test empty update."""
        update = AdminScheduleUpdateRequest()
        assert update.cron_expression is None
        assert update.description is None
        assert update.payload_template is None

    def test_partial_update(self):
        """Test partial field update."""
        update = AdminScheduleUpdateRequest(
            cron_expression="0 12 * * *",
            payload_template={"new_key": "value"},
        )
        assert update.cron_expression == "0 12 * * *"
        assert update.payload_template == {"new_key": "value"}

    def test_cron_validation_on_update(self):
        """Test cron validation on update."""
        with pytest.raises(ValidationError):
            AdminScheduleUpdateRequest(cron_expression="0 0")


class TestAdminScheduleResponse:
    """Tests for AdminScheduleResponse schema."""

    def test_valid_response(self):
        """Test creating valid admin schedule response."""
        response = AdminScheduleResponse(
            schedule_id=1,
            task_type="rss_fetch_all",
            payload_template={"source_id": 1},
            cron_expression="0 */6 * * *",
            description="Fetch RSS every 6 hours",
            is_active=True,
            next_run=datetime(2025, 11, 16, 12, 0, 0),
            last_run=datetime(2025, 11, 16, 6, 0, 0),
            run_count=100,
            last_task_id=5000,
            created_date=datetime(2025, 1, 1),
        )
        assert response.schedule_id == 1
        assert response.task_type == "rss_fetch_all"
        assert response.last_task_id == 5000

    def test_optional_fields(self):
        """Test optional fields default correctly."""
        response = AdminScheduleResponse(
            schedule_id=1,
            task_type="rss_fetch_all",
            payload_template={},
            cron_expression="0 0 * * *",
            description=None,
            is_active=True,
            next_run=None,
            last_run=None,
            run_count=0,
            last_task_id=None,
            created_date=datetime.now(),
        )
        assert response.pause_reason is None
        assert response.last_error_message is None
        assert response.consecutive_failures == 0
        assert response.user_timezone is None


class TestUserScheduleWithPodcastResponse:
    """Tests for UserScheduleWithPodcastResponse schema."""

    def test_valid_response(self):
        """Test creating valid user schedule with podcast info."""
        response = UserScheduleWithPodcastResponse(
            schedule_id=1,
            task_type="episode_generation",
            cron_expression="0 9 * * *",
            description="Daily episode",
            is_active=True,
            next_run=datetime(2025, 11, 16, 9, 0, 0),
            last_run=datetime(2025, 11, 15, 9, 0, 0),
            run_count=30,
            created_date=datetime(2025, 10, 1),
            podcast_id=123,
            podcast_title="Tech News Daily",
            podcast_cover_url="https://example.com/cover.jpg",
        )
        assert response.schedule_id == 1
        assert response.podcast_id == 123
        assert response.podcast_title == "Tech News Daily"

    def test_optional_podcast_cover(self):
        """Test that podcast cover URL is optional."""
        response = UserScheduleWithPodcastResponse(
            schedule_id=1,
            task_type="episode_generation",
            cron_expression="0 9 * * *",
            description=None,
            is_active=True,
            next_run=None,
            last_run=None,
            run_count=0,
            created_date=datetime.now(),
            podcast_id=1,
            podcast_title="No Cover Podcast",
            podcast_cover_url=None,
        )
        assert response.podcast_cover_url is None

    def test_failure_tracking_fields(self):
        """Test DD-F060 failure tracking fields."""
        response = UserScheduleWithPodcastResponse(
            schedule_id=1,
            task_type="episode_generation",
            cron_expression="0 9 * * *",
            description=None,
            is_active=False,
            next_run=None,
            last_run=datetime.now(),
            run_count=10,
            created_date=datetime.now(),
            podcast_id=1,
            podcast_title="Failing Podcast",
            pause_reason="failure",
            last_error_message="TTS timeout",
            consecutive_failures=3,
            user_timezone="UTC",
        )
        assert response.pause_reason == "failure"
        assert response.last_error_message == "TTS timeout"
        assert response.consecutive_failures == 3


class TestUserScheduleListResponse:
    """Tests for UserScheduleListResponse schema."""

    def test_valid_response(self):
        """Test creating valid schedule list response."""
        schedule = UserScheduleWithPodcastResponse(
            schedule_id=1,
            task_type="episode_generation",
            cron_expression="0 9 * * *",
            description="Daily",
            is_active=True,
            next_run=None,
            last_run=None,
            run_count=0,
            created_date=datetime.now(),
            podcast_id=1,
            podcast_title="Test Podcast",
        )
        response = UserScheduleListResponse(
            schedules=[schedule],
            total=1,
        )
        assert len(response.schedules) == 1
        assert response.total == 1

    def test_empty_list(self):
        """Test empty schedule list."""
        response = UserScheduleListResponse(
            schedules=[],
            total=0,
        )
        assert len(response.schedules) == 0
        assert response.total == 0

    def test_multiple_schedules(self):
        """Test with multiple schedules."""
        schedules = [
            UserScheduleWithPodcastResponse(
                schedule_id=i,
                task_type="episode_generation",
                cron_expression="0 9 * * *",
                description=f"Schedule {i}",
                is_active=True,
                next_run=None,
                last_run=None,
                run_count=0,
                created_date=datetime.now(),
                podcast_id=i,
                podcast_title=f"Podcast {i}",
            )
            for i in range(1, 4)
        ]
        response = UserScheduleListResponse(
            schedules=schedules,
            total=3,
        )
        assert len(response.schedules) == 3
        assert response.total == 3
