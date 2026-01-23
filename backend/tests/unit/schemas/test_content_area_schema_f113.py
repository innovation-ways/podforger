"""
Unit tests for F113: ContentAreaResponse schema default_cover_filename field.

Tests the new defaultCoverFilename field added to the ContentAreaResponse schema
for content-area-specific default podcast covers.
"""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.content_area import ContentAreaResponse


class TestContentAreaResponseDefaultCoverFilename:
    """Tests for default_cover_filename field in ContentAreaResponse schema."""

    def test_content_area_response_includes_default_cover_filename(self):
        """Verify ContentAreaResponse includes default_cover_filename field."""
        now = datetime.now(timezone.utc)
        data = {
            "content_area_id": 1,
            "name": "Technology & AI",
            "slug": "technology-ai",
            "description": "Tech content",
            "icon_name": "cpu",
            "display_order": 1,
            "is_active": True,
            "default_cover_filename": "tech_ai.png",
            "created_at": now,
            "updated_at": now,
        }
        response = ContentAreaResponse(**data)
        assert response.default_cover_filename == "tech_ai.png"

    def test_content_area_response_serialization_alias(self):
        """Verify default_cover_filename uses camelCase alias in serialization."""
        now = datetime.now(timezone.utc)
        data = {
            "content_area_id": 1,
            "name": "Technology & AI",
            "slug": "technology-ai",
            "display_order": 1,
            "is_active": True,
            "default_cover_filename": "tech_ai.png",
            "created_at": now,
            "updated_at": now,
        }
        response = ContentAreaResponse(**data)
        json_data = response.model_dump(by_alias=True)
        assert "defaultCoverFilename" in json_data
        assert json_data["defaultCoverFilename"] == "tech_ai.png"

    def test_content_area_response_null_default_cover_filename(self):
        """Verify ContentAreaResponse handles null default_cover_filename."""
        now = datetime.now(timezone.utc)
        data = {
            "content_area_id": 1,
            "name": "Technology & AI",
            "slug": "technology-ai",
            "display_order": 1,
            "is_active": True,
            "default_cover_filename": None,
            "created_at": now,
            "updated_at": now,
        }
        response = ContentAreaResponse(**data)
        assert response.default_cover_filename is None

    def test_content_area_response_omitted_default_cover_filename(self):
        """Verify ContentAreaResponse handles omitted default_cover_filename."""
        now = datetime.now(timezone.utc)
        data = {
            "content_area_id": 1,
            "name": "Technology & AI",
            "slug": "technology-ai",
            "display_order": 1,
            "is_active": True,
            "created_at": now,
            "updated_at": now,
        }
        response = ContentAreaResponse(**data)
        assert response.default_cover_filename is None

    def test_content_area_response_camelcase_alias_input(self):
        """Verify defaultCoverFilename camelCase alias is accepted for input."""
        now = datetime.now(timezone.utc)
        data = {
            "contentAreaId": 1,
            "name": "Technology & AI",
            "slug": "technology-ai",
            "displayOrder": 1,
            "isActive": True,
            "defaultCoverFilename": "tech_ai.png",
            "createdAt": now,
            "updatedAt": now,
        }
        response = ContentAreaResponse(**data)
        assert response.default_cover_filename == "tech_ai.png"

    def test_content_area_response_from_orm_attributes(self):
        """Verify ContentAreaResponse can be created from ORM model attributes."""
        now = datetime.now(timezone.utc)

        class MockContentArea:
            content_area_id = 7
            name = "Technology & AI"
            slug = "technology-ai"
            description = "Tech trends and AI"
            icon_name = "cpu"
            display_order = 7
            is_active = True
            default_cover_filename = "tech_ai.png"
            created_at = now
            updated_at = now

        response = ContentAreaResponse.model_validate(MockContentArea())

        assert response.content_area_id == 7
        assert response.name == "Technology & AI"
        assert response.slug == "technology-ai"
        assert response.default_cover_filename == "tech_ai.png"

    def test_content_area_response_serializes_null_default_cover(self):
        """Verify null default_cover_filename is included in serialization."""
        now = datetime.now(timezone.utc)
        data = {
            "content_area_id": 1,
            "name": "Test Area",
            "slug": "test-area",
            "display_order": 1,
            "is_active": True,
            "default_cover_filename": None,
            "created_at": now,
            "updated_at": now,
        }
        response = ContentAreaResponse(**data)
        json_data = response.model_dump(by_alias=True)

        # Field should be present even when null
        assert "defaultCoverFilename" in json_data
        assert json_data["defaultCoverFilename"] is None

    def test_content_area_response_all_content_area_filenames(self):
        """Test schema with all expected content area filenames from F113 spec."""
        now = datetime.now(timezone.utc)

        # All filenames from the F113 design document
        expected_filenames = [
            "society_culture.png",
            "health_wellness.png",
            "science_discovery.png",
            "history_ideas.png",
            "business_career.png",
            "finance_investing.png",
            "tech_ai.png",
            "lyfestyle_hobbies.png",  # Note: intentional typo as per spec
            "parenting_family.png",
            "arts_creativity.png",
            "news_events.png",
        ]

        for i, filename in enumerate(expected_filenames):
            data = {
                "content_area_id": i + 1,
                "name": f"Content Area {i + 1}",
                "slug": f"content-area-{i + 1}",
                "display_order": i + 1,
                "is_active": True,
                "default_cover_filename": filename,
                "created_at": now,
                "updated_at": now,
            }
            response = ContentAreaResponse(**data)
            assert response.default_cover_filename == filename

            # Also verify serialization
            json_data = response.model_dump(by_alias=True)
            assert json_data["defaultCoverFilename"] == filename
