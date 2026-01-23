"""
Unit tests for F113: ContentArea model default_cover_filename field.

Tests the new default_cover_filename column added to the ContentArea model
for content-area-specific default podcast covers.
"""

import pytest
from sqlalchemy import inspect

from app.models.content_area import ContentArea


class TestContentAreaDefaultCoverFilename:
    """Tests for the default_cover_filename field on ContentArea model."""

    def test_content_area_model_has_default_cover_filename_column(self):
        """Verify ContentArea model has default_cover_filename column."""
        mapper = inspect(ContentArea)
        column_names = [col.key for col in mapper.columns]
        assert "default_cover_filename" in column_names

    def test_content_area_default_cover_filename_is_nullable(self):
        """Verify default_cover_filename column is nullable."""
        mapper = inspect(ContentArea)
        column = mapper.columns["default_cover_filename"]
        assert column.nullable is True

    def test_content_area_default_cover_filename_is_string_type(self):
        """Verify default_cover_filename column is String type with max length 100."""
        mapper = inspect(ContentArea)
        column = mapper.columns["default_cover_filename"]
        assert str(column.type) == "VARCHAR(100)"

    def test_content_area_instance_with_default_cover_filename(self):
        """Verify ContentArea can be instantiated with default_cover_filename."""
        content_area = ContentArea(
            name="Test Area",
            slug="test-area",
            default_cover_filename="test_cover.png"
        )
        assert content_area.default_cover_filename == "test_cover.png"

    def test_content_area_instance_without_default_cover_filename(self):
        """Verify ContentArea can be instantiated without default_cover_filename."""
        content_area = ContentArea(
            name="Test Area",
            slug="test-area"
        )
        assert content_area.default_cover_filename is None

    def test_content_area_default_cover_filename_with_various_filenames(self):
        """Test ContentArea with various valid filename patterns."""
        test_cases = [
            "tech_ai.png",
            "society_culture.png",
            "health_wellness.png",
            "lyfestyle_hobbies.png",  # Note: intentional typo as per spec
            "news_events.png",
        ]

        for filename in test_cases:
            content_area = ContentArea(
                name=f"Test Area for {filename}",
                slug=f"test-area-{filename.replace('.', '-')}",
                default_cover_filename=filename
            )
            assert content_area.default_cover_filename == filename

    def test_content_area_all_fields_populated(self):
        """Test ContentArea with all fields including default_cover_filename."""
        content_area = ContentArea(
            name="Technology & AI",
            slug="technology-ai",
            description="Tech trends and AI",
            icon_name="cpu",
            display_order=7,
            is_active=True,
            default_cover_filename="tech_ai.png"
        )

        assert content_area.name == "Technology & AI"
        assert content_area.slug == "technology-ai"
        assert content_area.description == "Tech trends and AI"
        assert content_area.icon_name == "cpu"
        assert content_area.display_order == 7
        assert content_area.is_active is True
        assert content_area.default_cover_filename == "tech_ai.png"
