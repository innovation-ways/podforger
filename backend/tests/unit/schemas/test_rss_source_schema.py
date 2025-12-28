"""
Unit tests for RSS Source Pydantic schemas.

Tests camelCase alias support, field validation, and serialization.
Following TDD best practices with comprehensive coverage.
"""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.rss_source import (
    RssSourceCreateRequest,
    RssSourceUpdateRequest,
    RssSourceResponse,
    RssSourceList,
    ManualFetchResponse,
    FetchAllResponse,
    FetchResultItem,
)


class TestRssSourceCreateRequest:
    """Tests for RssSourceCreateRequest schema validation and aliases."""

    def test_create_with_camelcase_input(self):
        """Test creating RSS source with camelCase field names (API format)."""
        data = {
            "name": "TechCrunch",
            "feedUrl": "https://techcrunch.com/feed/",
            "description": "Technology news",
            "category": "Technology",
            "fetchIntervalMinutes": 120,
            "isActive": True,
        }
        source = RssSourceCreateRequest(**data)

        assert source.name == "TechCrunch"
        assert str(source.feed_url) == "https://techcrunch.com/feed/"
        assert source.description == "Technology news"
        assert source.category == "Technology"
        assert source.fetch_interval_minutes == 120
        assert source.is_active is True

    def test_create_with_snake_case_input(self):
        """Test creating RSS source with snake_case field names (internal format)."""
        data = {
            "name": "TechCrunch",
            "feed_url": "https://techcrunch.com/feed/",
            "description": "Technology news",
            "category": "Technology",
            "fetch_interval_minutes": 120,
            "is_active": True,
        }
        source = RssSourceCreateRequest(**data)

        assert source.name == "TechCrunch"
        assert str(source.feed_url) == "https://techcrunch.com/feed/"
        assert source.fetch_interval_minutes == 120
        assert source.is_active is True

    def test_create_with_minimal_required_fields(self):
        """Test creating RSS source with only required fields."""
        data = {
            "name": "Minimal Source",
            "feedUrl": "https://example.com/feed.xml",
        }
        source = RssSourceCreateRequest(**data)

        assert source.name == "Minimal Source"
        assert str(source.feed_url) == "https://example.com/feed.xml"
        assert source.description is None
        assert source.category is None
        assert source.fetch_interval_minutes == 60  # default value
        assert source.is_active is True  # default value

    def test_create_missing_required_name(self):
        """Test that missing required 'name' field raises validation error."""
        data = {
            "feedUrl": "https://example.com/feed.xml",
        }
        with pytest.raises(ValidationError) as exc_info:
            RssSourceCreateRequest(**data)

        errors = exc_info.value.errors()
        assert any(err["loc"] == ("name",) for err in errors)

    def test_create_missing_required_feed_url(self):
        """Test that missing required 'feedUrl' field raises validation error."""
        data = {
            "name": "Test Source",
        }
        with pytest.raises(ValidationError) as exc_info:
            RssSourceCreateRequest(**data)

        errors = exc_info.value.errors()
        # Check for both 'feedUrl' and 'feed_url' as they're aliases
        assert any(err["loc"] in [("feedUrl",), ("feed_url",)] for err in errors)

    def test_create_name_too_short(self):
        """Test that name with less than 1 character raises validation error."""
        data = {
            "name": "",
            "feedUrl": "https://example.com/feed.xml",
        }
        with pytest.raises(ValidationError) as exc_info:
            RssSourceCreateRequest(**data)

        errors = exc_info.value.errors()
        assert any("name" in str(err["loc"]) for err in errors)

    def test_create_name_too_long(self):
        """Test that name longer than 200 characters raises validation error."""
        data = {
            "name": "A" * 201,
            "feedUrl": "https://example.com/feed.xml",
        }
        with pytest.raises(ValidationError) as exc_info:
            RssSourceCreateRequest(**data)

        errors = exc_info.value.errors()
        assert any("name" in str(err["loc"]) for err in errors)

    def test_create_fetch_interval_too_low(self):
        """Test that fetch_interval_minutes below 15 raises validation error."""
        data = {
            "name": "Test",
            "feedUrl": "https://example.com/feed.xml",
            "fetchIntervalMinutes": 10,
        }
        with pytest.raises(ValidationError) as exc_info:
            RssSourceCreateRequest(**data)

        errors = exc_info.value.errors()
        assert any(
            "fetchIntervalMinutes" in str(err["loc"]) or "fetch_interval_minutes" in str(err["loc"])
            for err in errors
        )

    def test_create_fetch_interval_too_high(self):
        """Test that fetch_interval_minutes above 1440 raises validation error."""
        data = {
            "name": "Test",
            "feedUrl": "https://example.com/feed.xml",
            "fetchIntervalMinutes": 1500,
        }
        with pytest.raises(ValidationError) as exc_info:
            RssSourceCreateRequest(**data)

        errors = exc_info.value.errors()
        assert any(
            "fetchIntervalMinutes" in str(err["loc"]) or "fetch_interval_minutes" in str(err["loc"])
            for err in errors
        )

    def test_create_invalid_feed_url_format(self):
        """Test that invalid URL format raises validation error."""
        data = {
            "name": "Test",
            "feedUrl": "not-a-valid-url",
        }
        with pytest.raises(ValidationError) as exc_info:
            RssSourceCreateRequest(**data)

        errors = exc_info.value.errors()
        assert any("feedUrl" in str(err["loc"]) or "feed_url" in str(err["loc"]) for err in errors)


class TestRssSourceUpdateRequest:
    """Tests for RssSourceUpdateRequest schema validation and aliases."""

    def test_update_with_camelcase_input(self):
        """Test updating RSS source with camelCase field names."""
        data = {
            "name": "Updated Name",
            "fetchIntervalMinutes": 180,
            "isActive": False,
        }
        source = RssSourceUpdateRequest(**data)

        assert source.name == "Updated Name"
        assert source.fetch_interval_minutes == 180
        assert source.is_active is False

    def test_update_with_snake_case_input(self):
        """Test updating RSS source with snake_case field names."""
        data = {
            "name": "Updated Name",
            "fetch_interval_minutes": 180,
            "is_active": False,
        }
        source = RssSourceUpdateRequest(**data)

        assert source.name == "Updated Name"
        assert source.fetch_interval_minutes == 180
        assert source.is_active is False

    def test_update_with_no_fields(self):
        """Test that update with no fields is valid (all fields optional)."""
        source = RssSourceUpdateRequest()

        assert source.name is None
        assert source.feed_url is None
        assert source.description is None
        assert source.category is None
        assert source.fetch_interval_minutes is None
        assert source.is_active is None

    def test_update_with_single_field(self):
        """Test partial update with only one field."""
        data = {"name": "New Name"}
        source = RssSourceUpdateRequest(**data)

        assert source.name == "New Name"
        assert source.feed_url is None
        assert source.fetch_interval_minutes is None

    def test_update_fetch_interval_validation(self):
        """Test that fetch_interval_minutes validation works on update."""
        data = {"fetchIntervalMinutes": 10}  # Too low
        with pytest.raises(ValidationError):
            RssSourceUpdateRequest(**data)


class TestRssSourceResponse:
    """Tests for RssSourceResponse serialization with camelCase aliases."""

    def test_response_serialization_to_camelcase(self):
        """Test that response serializes to camelCase for API output."""
        now = datetime.now(timezone.utc)
        source = RssSourceResponse(
            rss_id=123,
            rss_name="TechCrunch",
            feed_url="https://techcrunch.com/feed/",
            description="Tech news",
            category="Technology",
            fetch_interval_minutes=60,
            is_active=True,
            last_fetched_date=now,
            created_date=now,
            updated_at=now,
        )

        # Serialize to dict (API output)
        serialized = source.model_dump(by_alias=True)

        # Check camelCase keys
        assert "id" in serialized
        assert "name" in serialized
        assert "feedUrl" in serialized
        assert "fetchIntervalMinutes" in serialized
        assert "isActive" in serialized
        assert "lastFetchedAt" in serialized
        assert "createdAt" in serialized
        assert "updatedAt" in serialized

        # Check snake_case keys are NOT in output
        assert "rss_id" not in serialized
        assert "rss_name" not in serialized
        assert "feed_url" not in serialized
        assert "fetch_interval_minutes" not in serialized
        assert "is_active" not in serialized
        assert "last_fetched_date" not in serialized
        assert "created_date" not in serialized
        assert "updated_at" not in serialized

    def test_response_serialization_values(self):
        """Test that serialized values are correct."""
        now = datetime.now(timezone.utc)
        source = RssSourceResponse(
            rss_id=123,
            rss_name="TechCrunch",
            feed_url="https://techcrunch.com/feed/",
            description="Tech news",
            category="Technology",
            fetch_interval_minutes=60,
            is_active=True,
            last_fetched_date=now,
            created_date=now,
            updated_at=now,
        )

        serialized = source.model_dump(by_alias=True)

        assert serialized["id"] == 123
        assert serialized["name"] == "TechCrunch"
        assert serialized["feedUrl"] == "https://techcrunch.com/feed/"
        assert serialized["description"] == "Tech news"
        assert serialized["category"] == "Technology"
        assert serialized["fetchIntervalMinutes"] == 60
        assert serialized["isActive"] is True

    def test_response_from_attributes(self):
        """Test that response can be created from database model attributes."""

        # Simulate database model attributes
        class MockRSSSource:
            rss_id = 456
            rss_name = "Hacker News"
            feed_url = "https://news.ycombinator.com/rss"
            description = "Tech news and discussions"
            category = "Technology"
            fetch_interval_minutes = 120
            is_active = True
            last_fetched_date = None
            created_date = datetime.now(timezone.utc)
            updated_at = datetime.now(timezone.utc)

        source = RssSourceResponse.model_validate(MockRSSSource())

        assert source.rss_id == 456
        assert source.rss_name == "Hacker News"
        assert source.fetch_interval_minutes == 120


class TestRssSourceList:
    """Tests for RssSourceList serialization."""

    def test_list_serialization_to_camelcase(self):
        """Test that list response serializes to camelCase."""
        now = datetime.now(timezone.utc)
        item = RssSourceResponse(
            rss_id=1,
            rss_name="Test",
            feed_url="https://example.com/feed",
            description=None,
            category=None,
            fetch_interval_minutes=60,
            is_active=True,
            last_fetched_date=None,
            created_date=now,
            updated_at=now,
        )

        response_list = RssSourceList(
            items=[item],
            total_count=1,
            page=1,
            page_size=20,
        )

        serialized = response_list.model_dump(by_alias=True)

        assert "totalCount" in serialized
        assert "pageSize" in serialized
        assert serialized["totalCount"] == 1
        assert serialized["pageSize"] == 20


class TestManualFetchResponse:
    """Tests for ManualFetchResponse serialization."""

    def test_manual_fetch_serialization_to_camelcase(self):
        """Test that manual fetch response serializes to camelCase."""
        response = ManualFetchResponse(
            task_id=789,
            message="Manual fetch triggered for RSS source 123",
        )

        serialized = response.model_dump(by_alias=True)

        assert "taskId" in serialized
        assert "task_id" not in serialized
        assert serialized["taskId"] == 789
        assert serialized["message"] == "Manual fetch triggered for RSS source 123"


class TestFetchAllResponse:
    """Tests for FetchAllResponse serialization."""

    def test_fetch_all_serialization_to_camelcase(self):
        """Test that fetch all response serializes to camelCase."""
        response = FetchAllResponse(
            message="Fetch triggered for 12 sources",
            results=[],
            total_sources=12,
        )

        serialized = response.model_dump(by_alias=True)

        assert "totalSources" in serialized
        assert "total_sources" not in serialized
        assert serialized["totalSources"] == 12


class TestFetchResultItem:
    """Tests for FetchResultItem serialization."""

    def test_fetch_result_item_serialization_to_camelcase(self):
        """Test that fetch result item serializes to camelCase."""
        item = FetchResultItem(
            rss_id=123,
            rss_name="TechCrunch",
            status="queued",
            task_id=789,
            error=None,
        )

        serialized = item.model_dump(by_alias=True)

        assert "rssId" in serialized
        assert "rssName" in serialized
        assert "taskId" in serialized
        assert "rss_id" not in serialized
        assert "rss_name" not in serialized
        assert "task_id" not in serialized
        assert serialized["rssId"] == 123
        assert serialized["rssName"] == "TechCrunch"
        assert serialized["taskId"] == 789

    def test_fetch_result_item_with_error(self):
        """Test fetch result item with error."""
        item = FetchResultItem(
            rss_id=123,
            rss_name="TechCrunch",
            status="failed",
            task_id=None,
            error="Connection timeout",
        )

        serialized = item.model_dump(by_alias=True)

        assert serialized["status"] == "failed"
        assert serialized["taskId"] is None
        assert serialized["error"] == "Connection timeout"
