"""
Unit tests for Content Area Pydantic schemas.

Tests validation, serialization, and field constraints for content areas.
"""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.content_area import (
    ContentAreaBase,
    ContentAreaResponse,
)


class TestContentAreaBase:
    """Tests for ContentAreaBase schema."""

    def test_valid_content_area_base(self):
        """Test creating content area with valid data."""
        area = ContentAreaBase(
            name="Technology",
            slug="technology",
            description="Technology news and updates",
            icon_name="cpu",
            display_order=1,
            is_active=True,
        )

        assert area.name == "Technology"
        assert area.slug == "technology"
        assert area.description == "Technology news and updates"
        assert area.icon_name == "cpu"
        assert area.display_order == 1
        assert area.is_active is True

    def test_content_area_minimal(self):
        """Test content area with only required fields."""
        area = ContentAreaBase(
            name="Sports",
            slug="sports",
        )

        assert area.name == "Sports"
        assert area.slug == "sports"
        assert area.description is None
        assert area.icon_name is None
        assert area.display_order == 0  # default
        assert area.is_active is True  # default

    def test_content_area_nullable_fields(self):
        """Test content area with null optional fields."""
        area = ContentAreaBase(
            name="Business",
            slug="business",
            description=None,
            icon_name=None,
        )

        assert area.description is None
        assert area.icon_name is None

    def test_name_max_length(self):
        """Test name maximum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            ContentAreaBase(
                name="A" * 101,
                slug="test",
            )

        errors = exc_info.value.errors()
        assert any("name" in str(err["loc"]) for err in errors)

    def test_slug_max_length(self):
        """Test slug maximum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            ContentAreaBase(
                name="Test",
                slug="a" * 101,
            )

        errors = exc_info.value.errors()
        assert any("slug" in str(err["loc"]) for err in errors)

    def test_icon_name_max_length(self):
        """Test icon_name maximum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            ContentAreaBase(
                name="Test",
                slug="test",
                icon_name="a" * 51,
            )

        errors = exc_info.value.errors()
        assert any(
            "icon_name" in str(err["loc"]) or "iconName" in str(err["loc"]) for err in errors
        )

    def test_camelcase_alias_input(self):
        """Test that camelCase aliases are accepted for input."""
        data = {
            "name": "Technology",
            "slug": "technology",
            "iconName": "cpu",
            "displayOrder": 2,
            "isActive": False,
        }

        area = ContentAreaBase(**data)

        assert area.icon_name == "cpu"
        assert area.display_order == 2
        assert area.is_active is False

    def test_snake_case_input(self):
        """Test that snake_case is also accepted for input."""
        data = {
            "name": "Technology",
            "slug": "technology",
            "icon_name": "cpu",
            "display_order": 2,
            "is_active": False,
        }

        area = ContentAreaBase(**data)

        assert area.icon_name == "cpu"
        assert area.display_order == 2
        assert area.is_active is False

    def test_default_values(self):
        """Test default values for optional fields."""
        area = ContentAreaBase(
            name="Test",
            slug="test",
        )

        assert area.display_order == 0
        assert area.is_active is True

    def test_missing_required_name(self):
        """Test that missing name raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            ContentAreaBase(
                slug="test",
            )

        errors = exc_info.value.errors()
        assert any("name" in str(err["loc"]) for err in errors)

    def test_missing_required_slug(self):
        """Test that missing slug raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            ContentAreaBase(
                name="Test",
            )

        errors = exc_info.value.errors()
        assert any("slug" in str(err["loc"]) for err in errors)


class TestContentAreaResponse:
    """Tests for ContentAreaResponse schema."""

    def test_valid_content_area_response(self):
        """Test creating content area response with valid data."""
        now = datetime.now(timezone.utc)
        response = ContentAreaResponse(
            content_area_id=1,
            name="Technology",
            slug="technology",
            description="Tech news",
            icon_name="cpu",
            display_order=1,
            is_active=True,
            created_at=now,
            updated_at=now,
        )

        assert response.content_area_id == 1
        assert response.name == "Technology"
        assert response.created_at == now
        assert response.updated_at == now

    def test_content_area_response_camelcase_alias_input(self):
        """Test that camelCase aliases work for input."""
        now = datetime.now(timezone.utc)
        data = {
            "contentAreaId": 1,
            "name": "Technology",
            "slug": "technology",
            "iconName": "cpu",
            "displayOrder": 1,
            "isActive": True,
            "createdAt": now,
            "updatedAt": now,
        }

        response = ContentAreaResponse(**data)

        assert response.content_area_id == 1
        assert response.icon_name == "cpu"

    def test_content_area_response_from_attributes(self):
        """Test creating response from ORM model attributes."""
        now = datetime.now(timezone.utc)

        class MockContentArea:
            content_area_id = 1
            name = "Sports"
            slug = "sports"
            description = "Sports news"
            icon_name = "trophy"
            display_order = 2
            is_active = True
            created_at = now
            updated_at = now

        response = ContentAreaResponse.model_validate(MockContentArea())

        assert response.content_area_id == 1
        assert response.name == "Sports"
        assert response.slug == "sports"

    def test_content_area_response_serialization(self):
        """Test response serialization to camelCase."""
        now = datetime.now(timezone.utc)
        response = ContentAreaResponse(
            content_area_id=1,
            name="Test",
            slug="test",
            display_order=0,
            is_active=True,
            created_at=now,
            updated_at=now,
        )

        data = response.model_dump(by_alias=True)

        assert "contentAreaId" in data
        assert "iconName" in data
        assert "displayOrder" in data
        assert "isActive" in data
        assert "createdAt" in data
        assert "updatedAt" in data

    def test_content_area_response_nullable_fields(self):
        """Test response with nullable fields."""
        now = datetime.now(timezone.utc)
        response = ContentAreaResponse(
            content_area_id=1,
            name="Test",
            slug="test",
            description=None,
            icon_name=None,
            display_order=0,
            is_active=True,
            created_at=now,
            updated_at=now,
        )

        assert response.description is None
        assert response.icon_name is None
