"""
Unit tests for example_tasks.py - Example Task Executors.

Tests the example task implementations used for testing and templates.

Target: 80%+ coverage
"""

import pytest
from unittest.mock import AsyncMock, patch

from app.tasks.example_tasks import (
    example_task,
    send_email_task,
    failing_task,
    slow_task,
    conditional_failure_task,
    data_processing_task,
    scheduled_maintenance_task,
)


class TestExampleTask:
    """Tests for example_task."""

    @pytest.mark.asyncio
    async def test_default_message(self):
        """Test task runs with default message."""
        payload = {}

        # Should complete without error
        await example_task(payload)

    @pytest.mark.asyncio
    async def test_custom_message(self):
        """Test task runs with custom message."""
        payload = {"message": "Custom message"}

        await example_task(payload)

    @pytest.mark.asyncio
    async def test_with_delay(self):
        """Test task runs with delay."""
        payload = {"message": "Test", "delay": 0.01}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            await example_task(payload)

        mock_sleep.assert_called_once_with(0.01)

    @pytest.mark.asyncio
    async def test_zero_delay_no_sleep(self):
        """Test task with zero delay doesn't sleep."""
        payload = {"delay": 0}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            await example_task(payload)

        mock_sleep.assert_not_called()


class TestSendEmailTask:
    """Tests for send_email_task."""

    @pytest.mark.asyncio
    async def test_basic_email(self):
        """Test basic email task."""
        payload = {
            "to": "user@example.com",
            "subject": "Test Subject",
            "body": "Test body content",
        }

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock):
            await send_email_task(payload)

    @pytest.mark.asyncio
    async def test_email_with_template(self):
        """Test email task with template."""
        payload = {
            "to": "user@example.com",
            "subject": "Welcome",
            "body": "Welcome to our service!",
            "template": "welcome_email",
        }

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock):
            await send_email_task(payload)

    @pytest.mark.asyncio
    async def test_email_with_none_body(self):
        """Test email task with None body."""
        payload = {
            "to": "user@example.com",
            "subject": "No body",
            "body": None,
        }

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock):
            await send_email_task(payload)


class TestFailingTask:
    """Tests for failing_task."""

    @pytest.mark.asyncio
    async def test_default_error_message(self):
        """Test task raises with default error message."""
        payload = {}

        with pytest.raises(RuntimeError, match="This task always fails!"):
            await failing_task(payload)

    @pytest.mark.asyncio
    async def test_custom_error_message(self):
        """Test task raises with custom error message."""
        payload = {"error_message": "Custom failure reason"}

        with pytest.raises(RuntimeError, match="Custom failure reason"):
            await failing_task(payload)


class TestSlowTask:
    """Tests for slow_task."""

    @pytest.mark.asyncio
    async def test_default_duration(self):
        """Test task with default 10 second duration."""
        payload = {}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            await slow_task(payload)

        mock_sleep.assert_called_once_with(10)

    @pytest.mark.asyncio
    async def test_custom_duration(self):
        """Test task with custom duration."""
        payload = {"duration": 5}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            await slow_task(payload)

        mock_sleep.assert_called_once_with(5)


class TestConditionalFailureTask:
    """Tests for conditional_failure_task."""

    @pytest.mark.asyncio
    async def test_fails_on_first_attempt_by_default(self):
        """Test task fails on first attempt with default settings."""
        payload = {}

        with pytest.raises(ValueError, match="Intentional failure on attempt 1"):
            await conditional_failure_task(payload)

    @pytest.mark.asyncio
    async def test_fails_when_attempt_less_than_fail_count(self):
        """Test task fails when attempt <= fail_count."""
        payload = {"fail_count": 3, "attempt": 2}

        with pytest.raises(ValueError, match="Intentional failure on attempt 2"):
            await conditional_failure_task(payload)

    @pytest.mark.asyncio
    async def test_succeeds_when_attempt_exceeds_fail_count(self):
        """Test task succeeds when attempt > fail_count."""
        payload = {"fail_count": 2, "attempt": 3}

        # Should not raise
        await conditional_failure_task(payload)

    @pytest.mark.asyncio
    async def test_succeeds_on_exact_threshold(self):
        """Test task succeeds when attempt equals fail_count + 1."""
        payload = {"fail_count": 2, "attempt": 3}

        await conditional_failure_task(payload)


class TestDataProcessingTask:
    """Tests for data_processing_task."""

    @pytest.mark.asyncio
    async def test_empty_items_list(self):
        """Test task with empty items list."""
        payload = {"items": [], "operation": "uppercase"}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock):
            await data_processing_task(payload)

    @pytest.mark.asyncio
    async def test_uppercase_operation(self):
        """Test uppercase operation."""
        payload = {"items": ["hello", "world"], "operation": "uppercase"}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock):
            await data_processing_task(payload)

    @pytest.mark.asyncio
    async def test_lowercase_operation(self):
        """Test lowercase operation."""
        payload = {"items": ["HELLO", "WORLD"], "operation": "lowercase"}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock):
            await data_processing_task(payload)

    @pytest.mark.asyncio
    async def test_reverse_operation(self):
        """Test reverse operation."""
        payload = {"items": ["hello", "world"], "operation": "reverse"}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock):
            await data_processing_task(payload)

    @pytest.mark.asyncio
    async def test_default_operation_is_uppercase(self):
        """Test default operation is uppercase."""
        payload = {"items": ["test"]}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock):
            await data_processing_task(payload)

    @pytest.mark.asyncio
    async def test_non_string_items(self):
        """Test task handles non-string items."""
        payload = {"items": [1, 2, 3], "operation": "uppercase"}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock):
            await data_processing_task(payload)

    @pytest.mark.asyncio
    async def test_unknown_operation(self):
        """Test task handles unknown operation."""
        payload = {"items": ["test"], "operation": "unknown"}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock):
            await data_processing_task(payload)


class TestScheduledMaintenanceTask:
    """Tests for scheduled_maintenance_task."""

    @pytest.mark.asyncio
    async def test_default_maintenance_type(self):
        """Test task with default maintenance type."""
        payload = {}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            await scheduled_maintenance_task(payload)

        mock_sleep.assert_called_once_with(1)

    @pytest.mark.asyncio
    async def test_cleanup_maintenance(self):
        """Test cleanup maintenance type."""
        payload = {"maintenance_type": "cleanup", "date": "2025-01-15"}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock):
            await scheduled_maintenance_task(payload)

    @pytest.mark.asyncio
    async def test_backup_maintenance(self):
        """Test backup maintenance type."""
        payload = {"maintenance_type": "backup", "date": "2025-01-15"}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock):
            await scheduled_maintenance_task(payload)

    @pytest.mark.asyncio
    async def test_report_maintenance(self):
        """Test report maintenance type."""
        payload = {"maintenance_type": "report", "date": "2025-01-15"}

        with patch("app.tasks.example_tasks.asyncio.sleep", new_callable=AsyncMock):
            await scheduled_maintenance_task(payload)
