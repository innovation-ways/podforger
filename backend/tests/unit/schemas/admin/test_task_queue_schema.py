"""Unit tests for Admin Task Queue schemas."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.admin.task_queue import (
    TaskQueueBase,
    TaskQueueResponse,
    TaskQueueListResponse,
    TaskQueueCancelRequest,
    TaskQueueCancelResponse,
    TaskQueueRetryRequest,
    TaskQueueRetryResponse,
    ScheduledTaskBase,
    ScheduledTaskCreateRequest,
    ScheduledTaskUpdateRequest,
    ScheduledTaskResponse,
    ScheduledTaskListResponse,
    ScheduledTaskTestExecuteResponse,
)


class TestTaskQueueBase:
    """Tests for TaskQueueBase schema."""

    def test_valid_base(self):
        """Test valid task queue base."""
        now = datetime.now()
        base = TaskQueueBase(
            task_type="rss_fetch",
            task_payload={"source_id": 1},
            priority=5,
            scheduled_for=now,
        )
        assert base.task_type == "rss_fetch"
        assert base.priority == 5

    def test_default_values(self):
        """Test default values."""
        base = TaskQueueBase(task_type="test")
        assert base.task_payload is None
        assert base.priority == 0
        assert base.scheduled_for is None


class TestTaskQueueResponse:
    """Tests for TaskQueueResponse schema."""

    def test_valid_response(self):
        """Test valid task queue response."""
        now = datetime.now()
        response = TaskQueueResponse(
            task_id=1,
            task_type="rss_fetch",
            status="completed",
            progress_percentage=100,
            task_payload={"source_id": 1},
            result={"articles_fetched": 10},
            error_message=None,
            retry_count=0,
            max_retries=3,
            priority=0,
            scheduled_for=None,
            started_at=now,
            completed_at=now,
            created_date=now,
        )
        assert response.id == 1
        assert response.status == "completed"
        assert response.progress_percent == 100

    def test_default_values(self):
        """Test default values."""
        now = datetime.now()
        response = TaskQueueResponse(
            task_id=1,
            task_type="test",
            status="pending",
            created_date=now,
        )
        assert response.progress_percent == 0
        assert response.retry_count == 0
        assert response.max_retries == 3
        assert response.priority == 0

    def test_nullable_fields(self):
        """Test nullable fields."""
        now = datetime.now()
        response = TaskQueueResponse(
            task_id=1,
            task_type="test",
            status="pending",
            task_payload=None,
            result=None,
            error_message=None,
            created_date=now,
        )
        assert response.task_payload is None
        assert response.result is None


class TestTaskQueueListResponse:
    """Tests for TaskQueueListResponse schema."""

    def test_valid_list_response(self):
        """Test valid list response."""
        now = datetime.now()
        tasks = [
            TaskQueueResponse(
                task_id=1,
                task_type="test",
                status="pending",
                created_date=now,
            )
        ]
        response = TaskQueueListResponse(
            data=tasks,
            total=100,
            page=0,
            page_size=25,
        )
        assert len(response.data) == 1
        assert response.total == 100


class TestTaskQueueCancelRequest:
    """Tests for TaskQueueCancelRequest schema."""

    def test_with_reason(self):
        """Test cancel request with reason."""
        request = TaskQueueCancelRequest(reason="User requested cancellation")
        assert request.reason == "User requested cancellation"

    def test_without_reason(self):
        """Test cancel request without reason."""
        request = TaskQueueCancelRequest()
        assert request.reason is None


class TestTaskQueueCancelResponse:
    """Tests for TaskQueueCancelResponse schema."""

    def test_valid_response(self):
        """Test valid cancel response."""
        response = TaskQueueCancelResponse(
            success=True,
            task_id=42,
            previous_status="running",
            message="Task cancelled successfully",
        )
        assert response.success is True
        assert response.task_id == 42
        assert response.previous_status == "running"


class TestTaskQueueRetryRequest:
    """Tests for TaskQueueRetryRequest schema."""

    def test_with_reason(self):
        """Test retry request with reason."""
        request = TaskQueueRetryRequest(reason="Retrying after fix")
        assert request.reason == "Retrying after fix"

    def test_without_reason(self):
        """Test retry request without reason."""
        request = TaskQueueRetryRequest()
        assert request.reason is None


class TestTaskQueueRetryResponse:
    """Tests for TaskQueueRetryResponse schema."""

    def test_valid_response(self):
        """Test valid retry response."""
        response = TaskQueueRetryResponse(
            success=True,
            original_task_id=42,
            new_task_id=43,
            message="Task retried successfully",
        )
        assert response.success is True
        assert response.original_task_id == 42
        assert response.new_task_id == 43


class TestScheduledTaskBase:
    """Tests for ScheduledTaskBase schema."""

    def test_valid_base(self):
        """Test valid scheduled task base."""
        base = ScheduledTaskBase(
            task_type="rss_fetch_all",
            cron_expression="0 */6 * * *",
            payload={"priority": 1},
            is_active=True,
            description="Fetch RSS every 6 hours",
        )
        assert base.task_type == "rss_fetch_all"
        assert base.cron_expression == "0 */6 * * *"
        assert base.is_active is True

    def test_default_values(self):
        """Test default values."""
        base = ScheduledTaskBase(
            task_type="test",
            cron_expression="0 0 * * *",
        )
        assert base.payload == {}
        assert base.is_active is True
        assert base.description is None

    def test_invalid_cron_expression(self):
        """Test invalid cron expression is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            ScheduledTaskBase(
                task_type="test",
                cron_expression="invalid cron",
            )
        errors = exc_info.value.errors()
        assert any("cron" in str(err).lower() for err in errors)

    def test_valid_cron_expressions(self):
        """Test various valid cron expressions."""
        valid_expressions = [
            "0 0 * * *",       # Daily at midnight
            "0 */6 * * *",    # Every 6 hours
            "30 9 * * 1",     # Monday at 9:30
            "0 0 1 * *",      # Monthly on 1st
            "*/15 * * * *",   # Every 15 minutes
        ]
        for expr in valid_expressions:
            base = ScheduledTaskBase(task_type="test", cron_expression=expr)
            assert base.cron_expression == expr


class TestScheduledTaskCreateRequest:
    """Tests for ScheduledTaskCreateRequest schema."""

    def test_inherits_base_validation(self):
        """Test create request inherits base validation."""
        request = ScheduledTaskCreateRequest(
            task_type="rss_fetch",
            cron_expression="0 0 * * *",
        )
        assert request.task_type == "rss_fetch"


class TestScheduledTaskUpdateRequest:
    """Tests for ScheduledTaskUpdateRequest schema."""

    def test_valid_update(self):
        """Test valid update request."""
        request = ScheduledTaskUpdateRequest(
            cron_expression="0 */12 * * *",
            is_active=False,
            description="Updated description",
        )
        assert request.cron_expression == "0 */12 * * *"
        assert request.is_active is False

    def test_task_type_optional(self):
        """Test task_type is optional."""
        request = ScheduledTaskUpdateRequest(
            cron_expression="0 0 * * *",
        )
        assert request.task_type is None

    def test_invalid_cron_expression(self):
        """Test invalid cron expression on update."""
        with pytest.raises(ValidationError):
            ScheduledTaskUpdateRequest(cron_expression="bad cron")


class TestScheduledTaskResponse:
    """Tests for ScheduledTaskResponse schema."""

    def test_valid_response(self):
        """Test valid scheduled task response."""
        now = datetime.now()
        response = ScheduledTaskResponse(
            schedule_id=1,
            task_type="rss_fetch",
            cron_expression="0 0 * * *",
            payload_template={"source_id": 1},
            is_active=True,
            description="Daily RSS fetch",
            next_run=now,
            last_run=now,
            run_count=100,
            last_task_id=500,
            created_date=now,
            updated_date=now,
        )
        assert response.id == 1
        assert response.task_type == "rss_fetch"
        assert response.run_count == 100

    def test_nullable_fields(self):
        """Test nullable fields."""
        now = datetime.now()
        response = ScheduledTaskResponse(
            schedule_id=1,
            task_type="test",
            cron_expression="0 0 * * *",
            payload_template={},
            is_active=True,
            next_run=None,
            last_run=None,
            last_task_id=None,
            created_date=now,
            updated_date=now,
        )
        assert response.next_run_at is None
        assert response.last_run_at is None
        assert response.last_task_id is None

    def test_serialization_aliases(self):
        """Test serialization uses correct aliases."""
        now = datetime.now()
        response = ScheduledTaskResponse(
            schedule_id=1,
            task_type="test",
            cron_expression="0 0 * * *",
            payload_template={},
            is_active=True,
            created_date=now,
            updated_date=now,
        )
        data = response.model_dump(by_alias=True)
        assert "taskType" in data
        assert "cronExpression" in data
        assert "isActive" in data


class TestScheduledTaskListResponse:
    """Tests for ScheduledTaskListResponse schema."""

    def test_valid_list_response(self):
        """Test valid list response."""
        now = datetime.now()
        tasks = [
            ScheduledTaskResponse(
                schedule_id=1,
                task_type="test",
                cron_expression="0 0 * * *",
                payload_template={},
                is_active=True,
                created_date=now,
                updated_date=now,
            )
        ]
        response = ScheduledTaskListResponse(
            data=tasks,
            total=50,
            page=0,
            page_size=25,
        )
        assert len(response.data) == 1
        assert response.total == 50


class TestScheduledTaskTestExecuteResponse:
    """Tests for ScheduledTaskTestExecuteResponse schema."""

    def test_valid_response(self):
        """Test valid test execute response."""
        response = ScheduledTaskTestExecuteResponse(
            success=True,
            queued_task_id=42,
            message="Test execution queued successfully",
            task_type="rss_fetch",
            payload={"source_id": 1},
        )
        assert response.success is True
        assert response.queued_task_id == 42
        assert response.task_type == "rss_fetch"
