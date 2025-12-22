"""
Unit Tests: TaskScheduler Pure Business Logic

Tests for TaskScheduler methods that can be tested in isolation without database.
These are TRUE unit tests that use mocks and test business logic only.

Covers:
- _expand_payload_template: Placeholder expansion logic ({schedule_id}, {date}, {timestamp})
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch
from freezegun import freeze_time

from app.services.task_scheduler import TaskScheduler


@pytest.fixture
def mock_db_session():
    """Mock database session for unit tests."""
    session = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.add = AsyncMock()
    return session


@pytest.fixture
def scheduler(mock_db_session):
    """Create TaskScheduler instance with mocked database."""
    return TaskScheduler(mock_db_session)


class TestExpandPayloadTemplate:
    """Unit tests for _expand_payload_template business logic."""

    @freeze_time("2025-01-15 10:30:45")
    def test_expand_date_placeholder(self, scheduler):
        """Test {date} placeholder is replaced with YYYY-MM-DD format."""
        template = {"fetch_date": "{date}", "task_type": "fetch"}

        result = scheduler._expand_payload_template(template)

        assert result["fetch_date"] == "2025-01-15"
        assert result["task_type"] == "fetch"

    @freeze_time("2025-01-15T10:30:45+00:00")
    def test_expand_timestamp_placeholder(self, scheduler):
        """Test {timestamp} placeholder is replaced with ISO timestamp."""
        template = {"created_at": "{timestamp}", "task_id": 123}

        result = scheduler._expand_payload_template(template)

        assert result["created_at"].startswith("2025-01-15")
        assert "T" in result["created_at"]
        assert result["task_id"] == 123

    @freeze_time("2025-11-18 14:25:30")
    def test_expand_both_placeholders(self, scheduler):
        """Test both {date} and {timestamp} in same template."""
        template = {
            "report_date": "{date}",
            "generated_at": "{timestamp}",
            "report_type": "daily"
        }

        result = scheduler._expand_payload_template(template)

        assert result["report_date"] == "2025-11-18"
        assert result["generated_at"].startswith("2025-11-18")
        assert result["report_type"] == "daily"

    def test_expand_nested_dict(self, scheduler):
        """Test placeholders in nested dictionaries."""
        with freeze_time("2025-03-20"):
            template = {
                "metadata": {
                    "date": "{date}",
                    "timestamp": "{timestamp}",
                    "nested": {
                        "report_date": "{date}"
                    }
                },
                "task_id": 456
            }

            result = scheduler._expand_payload_template(template)

            assert result["metadata"]["date"] == "2025-03-20"
            assert "2025-03-20" in result["metadata"]["timestamp"]
            assert result["metadata"]["nested"]["report_date"] == "2025-03-20"
            assert result["task_id"] == 456

    def test_expand_list_values(self, scheduler):
        """Test placeholders in list values."""
        with freeze_time("2025-04-10"):
            template = {
                "dates": ["{date}", "{date}", "static"],
                "task_id": 789
            }

            result = scheduler._expand_payload_template(template)

            assert result["dates"][0] == "2025-04-10"
            assert result["dates"][1] == "2025-04-10"
            assert result["dates"][2] == "static"

    def test_expand_mixed_nested_structures(self, scheduler):
        """Test placeholders in complex nested dict/list structures."""
        with freeze_time("2025-05-25"):
            template = {
                "tasks": [
                    {"name": "task1", "date": "{date}"},
                    {"name": "task2", "timestamp": "{timestamp}"}
                ],
                "metadata": {
                    "generated": "{date}",
                    "items": ["{date}", "static"]
                }
            }

            result = scheduler._expand_payload_template(template)

            assert result["tasks"][0]["date"] == "2025-05-25"
            assert "2025-05-25" in result["tasks"][1]["timestamp"]
            assert result["metadata"]["generated"] == "2025-05-25"
            assert result["metadata"]["items"][0] == "2025-05-25"

    def test_no_placeholders(self, scheduler):
        """Test template without placeholders returns unchanged."""
        template = {
            "task_type": "fetch_rss",
            "source_id": 123,
            "options": {"retry": True}
        }

        result = scheduler._expand_payload_template(template)

        assert result == template

    def test_empty_template(self, scheduler):
        """Test empty template returns empty dict."""
        template = {}

        result = scheduler._expand_payload_template(template)

        assert result == {}

    def test_partial_placeholder_not_replaced(self, scheduler):
        """Test partial placeholders like '{dat' are not replaced."""
        with freeze_time("2025-06-15"):
            template = {
                "text": "Today is {dat",  # Incomplete placeholder
                "valid": "{date}"
            }

            result = scheduler._expand_payload_template(template)

            assert result["text"] == "Today is {dat"  # Not replaced
            assert result["valid"] == "2025-06-15"  # Replaced

    def test_placeholder_in_middle_of_string(self, scheduler):
        """Test placeholders within longer strings."""
        with freeze_time("2025-07-20"):
            template = {
                "message": "Report generated on {date} at {timestamp}",
                "task_id": 999
            }

            result = scheduler._expand_payload_template(template)

            assert "2025-07-20" in result["message"]
            assert "Report generated on 2025-07-20" in result["message"]
            assert result["task_id"] == 999

    def test_multiple_same_placeholders(self, scheduler):
        """Test multiple occurrences of same placeholder."""
        with freeze_time("2025-08-30"):
            template = {
                "start_date": "{date}",
                "end_date": "{date}",
                "message": "From {date} to {date}"
            }

            result = scheduler._expand_payload_template(template)

            assert result["start_date"] == "2025-08-30"
            assert result["end_date"] == "2025-08-30"
            assert result["message"] == "From 2025-08-30 to 2025-08-30"

    def test_non_string_values_preserved(self, scheduler):
        """Test non-string values (int, bool, None) are preserved."""
        template = {
            "count": 42,
            "enabled": True,
            "optional": None,
            "ratio": 3.14,
            "date": "{date}"
        }

        with freeze_time("2025-09-10"):
            result = scheduler._expand_payload_template(template)

        assert result["count"] == 42
        assert result["enabled"] is True
        assert result["optional"] is None
        assert result["ratio"] == 3.14
        assert result["date"] == "2025-09-10"

    @freeze_time("2025-12-31T23:59:59+00:00")
    def test_timestamp_includes_time(self, scheduler):
        """Test {timestamp} includes full datetime with timezone."""
        template = {"created": "{timestamp}"}

        result = scheduler._expand_payload_template(template)

        # ISO format should include date and time
        assert "2025-12-31" in result["created"]
        assert "23:59:59" in result["created"]
        assert "+" in result["created"] or "Z" in result["created"]  # Timezone

    def test_date_format_is_yyyy_mm_dd(self, scheduler):
        """Test {date} format is exactly YYYY-MM-DD."""
        with freeze_time("2025-01-05"):
            template = {"date": "{date}"}

            result = scheduler._expand_payload_template(template)

            # Check format
            assert len(result["date"]) == 10
            assert result["date"][4] == "-"
            assert result["date"][7] == "-"
            assert result["date"] == "2025-01-05"

    # ==================== {schedule_id} placeholder tests ====================

    def test_expand_schedule_id_placeholder(self, scheduler):
        """Test {schedule_id} placeholder is replaced with schedule ID."""
        template = {"podcast_id": 9, "schedule_id": "{schedule_id}"}

        result = scheduler._expand_payload_template(template, schedule_id=42)

        assert result["schedule_id"] == "42"
        assert result["podcast_id"] == 9

    def test_expand_schedule_id_with_none(self, scheduler):
        """Test {schedule_id} with None results in empty string."""
        template = {"schedule_id": "{schedule_id}"}

        result = scheduler._expand_payload_template(template, schedule_id=None)

        assert result["schedule_id"] == ""

    def test_expand_schedule_id_without_argument(self, scheduler):
        """Test {schedule_id} without schedule_id argument results in empty string."""
        template = {"schedule_id": "{schedule_id}"}

        result = scheduler._expand_payload_template(template)

        assert result["schedule_id"] == ""

    @freeze_time("2025-01-15 10:30:45")
    def test_expand_schedule_id_with_other_placeholders(self, scheduler):
        """Test {schedule_id} works with {date} and {timestamp}."""
        template = {
            "podcast_id": 9,
            "schedule_id": "{schedule_id}",
            "run_date": "{date}",
            "created_at": "{timestamp}"
        }

        result = scheduler._expand_payload_template(template, schedule_id=123)

        assert result["schedule_id"] == "123"
        assert result["podcast_id"] == 9
        assert result["run_date"] == "2025-01-15"
        assert "2025-01-15" in result["created_at"]

    def test_expand_schedule_id_in_nested_dict(self, scheduler):
        """Test {schedule_id} in nested dictionaries."""
        template = {
            "metadata": {
                "schedule_id": "{schedule_id}",
                "nested": {
                    "tracking_id": "{schedule_id}"
                }
            },
            "podcast_id": 9
        }

        result = scheduler._expand_payload_template(template, schedule_id=456)

        assert result["metadata"]["schedule_id"] == "456"
        assert result["metadata"]["nested"]["tracking_id"] == "456"
        assert result["podcast_id"] == 9

    def test_expand_schedule_id_in_list(self, scheduler):
        """Test {schedule_id} in list values."""
        template = {
            "schedule_ids": ["{schedule_id}", "{schedule_id}"],
            "podcast_id": 9
        }

        result = scheduler._expand_payload_template(template, schedule_id=789)

        assert result["schedule_ids"][0] == "789"
        assert result["schedule_ids"][1] == "789"

    def test_expand_schedule_id_multiple_occurrences(self, scheduler):
        """Test multiple {schedule_id} placeholders in same template."""
        template = {
            "schedule_id": "{schedule_id}",
            "tracking_id": "{schedule_id}",
            "message": "Schedule {schedule_id} executed"
        }

        result = scheduler._expand_payload_template(template, schedule_id=101)

        assert result["schedule_id"] == "101"
        assert result["tracking_id"] == "101"
        assert result["message"] == "Schedule 101 executed"

    def test_expand_schedule_id_in_middle_of_string(self, scheduler):
        """Test {schedule_id} within longer strings."""
        template = {
            "description": "Running schedule {schedule_id} for podcast",
            "schedule_id": "{schedule_id}"
        }

        result = scheduler._expand_payload_template(template, schedule_id=55)

        assert result["description"] == "Running schedule 55 for podcast"
        assert result["schedule_id"] == "55"

    def test_expand_schedule_id_large_number(self, scheduler):
        """Test {schedule_id} with large schedule ID."""
        template = {"schedule_id": "{schedule_id}"}

        result = scheduler._expand_payload_template(template, schedule_id=999999999)

        assert result["schedule_id"] == "999999999"

    def test_expand_schedule_id_zero(self, scheduler):
        """Test {schedule_id} with schedule_id=0."""
        template = {"schedule_id": "{schedule_id}"}

        result = scheduler._expand_payload_template(template, schedule_id=0)

        assert result["schedule_id"] == "0"

    @freeze_time("2025-12-22 10:00:00")
    def test_expand_realistic_episode_schedule_payload(self, scheduler):
        """Test realistic scheduled_episode_creation payload expansion."""
        # This is the actual payload template used in production
        template = {
            "podcast_id": 9,
            "schedule_id": "{schedule_id}",
            "trigger": "scheduled",
            "scheduled_date": "{date}",
        }

        result = scheduler._expand_payload_template(template, schedule_id=9)

        assert result["podcast_id"] == 9
        assert result["schedule_id"] == "9"
        assert result["trigger"] == "scheduled"
        assert result["scheduled_date"] == "2025-12-22"
