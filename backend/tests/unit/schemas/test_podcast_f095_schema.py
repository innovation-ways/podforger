"""Unit tests for F095 podcast schema changes.

Tests for the description_llm field added to PodcastCreate, PodcastUpdate, and PodcastResponse.

F095: Podcast Generation Instructions (LLM Description)
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.podcast import PodcastCreate, PodcastUpdate, PodcastResponse


class TestPodcastSchemaF095:
    """Tests for description_llm field validation."""

    def test_podcast_create_with_description_llm(self):
        """PodcastCreate should accept descriptionLlm field."""
        data = PodcastCreate(
            title="Test Podcast",
            description="Short description",
            descriptionLlm="Detailed AI instructions for content generation. Focus on practical applications.",
        )
        assert (
            data.description_llm
            == "Detailed AI instructions for content generation. Focus on practical applications."
        )

    def test_podcast_create_description_llm_optional(self):
        """descriptionLlm should be optional."""
        data = PodcastCreate(title="Test Podcast")
        assert data.description_llm is None

    def test_podcast_create_description_llm_max_length(self):
        """descriptionLlm should enforce 5000 char limit."""
        long_text = "a" * 5001
        with pytest.raises(ValidationError) as exc_info:
            PodcastCreate(title="Test", descriptionLlm=long_text)
        # Validate the error mentions the field
        errors = exc_info.value.errors()
        assert any("description_llm" in str(e) or "descriptionLlm" in str(e) for e in errors)

    def test_podcast_create_description_llm_at_max_length(self):
        """descriptionLlm at exactly 5000 chars should be valid."""
        max_text = "a" * 5000
        data = PodcastCreate(title="Test", descriptionLlm=max_text)
        assert len(data.description_llm) == 5000

    def test_podcast_create_description_max_length_reduced(self):
        """description should enforce 500 char limit (reduced from 1000)."""
        long_text = "a" * 501
        with pytest.raises(ValidationError) as exc_info:
            PodcastCreate(title="Test", description=long_text)
        errors = exc_info.value.errors()
        assert any("description" in str(e) for e in errors)

    def test_podcast_create_description_at_max_length(self):
        """description at exactly 500 chars should be valid."""
        max_text = "a" * 500
        data = PodcastCreate(title="Test", description=max_text)
        assert len(data.description) == 500

    def test_podcast_update_with_description_llm(self):
        """PodcastUpdate should accept descriptionLlm field."""
        data = PodcastUpdate(descriptionLlm="Updated AI instructions")
        assert data.description_llm == "Updated AI instructions"

    def test_podcast_update_description_llm_optional(self):
        """descriptionLlm should be optional in update."""
        data = PodcastUpdate(title="Updated Title")
        assert data.description_llm is None

    def test_podcast_update_description_llm_max_length(self):
        """descriptionLlm in update should enforce 5000 char limit."""
        long_text = "a" * 5001
        with pytest.raises(ValidationError):
            PodcastUpdate(descriptionLlm=long_text)

    def test_podcast_update_description_llm_empty_string(self):
        """descriptionLlm can be set to empty string to clear it."""
        data = PodcastUpdate(descriptionLlm="")
        assert data.description_llm == ""

    def test_podcast_response_includes_description_llm(self):
        """PodcastResponse should include descriptionLlm field."""
        data = PodcastResponse(
            podcast_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=15,
            is_active=True,
            created_date=datetime.now(),
            description_llm="AI instructions for this podcast",
        )
        assert data.description_llm == "AI instructions for this podcast"

    def test_podcast_response_description_llm_optional(self):
        """descriptionLlm should be optional in response (nullable field)."""
        data = PodcastResponse(
            podcast_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=15,
            is_active=True,
            created_date=datetime.now(),
        )
        assert data.description_llm is None

    def test_podcast_response_serializes_to_camel_case(self):
        """descriptionLlm should serialize to camelCase in JSON output."""
        data = PodcastResponse(
            podcast_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=15,
            is_active=True,
            created_date=datetime.now(),
            description_llm="AI instructions",
        )
        json_data = data.model_dump(by_alias=True)
        assert "descriptionLlm" in json_data
        assert json_data["descriptionLlm"] == "AI instructions"

    def test_podcast_response_serializes_podcast_id_to_camel_case(self):
        """Verify podcastId also serializes correctly."""
        data = PodcastResponse(
            podcast_id=42,
            title="Test",
            language_code="en",
            target_duration_minutes=15,
            is_active=True,
            created_date=datetime.now(),
        )
        json_data = data.model_dump(by_alias=True)
        assert "podcastId" in json_data
        assert json_data["podcastId"] == 42


class TestPodcastSchemaF095EdgeCases:
    """Edge case tests for F095 description_llm field."""

    def test_description_llm_with_unicode(self):
        """descriptionLlm should handle unicode characters."""
        unicode_text = "Use Japanese style: \u65e5\u672c\u8a9e. Also emojis: \U0001f604"
        data = PodcastCreate(title="Test", descriptionLlm=unicode_text)
        assert data.description_llm == unicode_text

    def test_description_llm_with_newlines(self):
        """descriptionLlm should preserve newlines."""
        multiline = "Line 1\nLine 2\nLine 3"
        data = PodcastCreate(title="Test", descriptionLlm=multiline)
        assert "\n" in data.description_llm

    def test_description_llm_with_special_characters(self):
        """descriptionLlm should handle special characters."""
        special = "Use quotes: \"double\" and 'single'. Also: {brackets} [arrays] <tags>"
        data = PodcastCreate(title="Test", descriptionLlm=special)
        assert data.description_llm == special

    def test_both_description_fields_can_be_set(self):
        """Both description and descriptionLlm can be set together."""
        data = PodcastCreate(
            title="Test",
            description="Public description visible to everyone",
            descriptionLlm="Private AI instructions not shown to public",
        )
        assert data.description == "Public description visible to everyone"
        assert data.description_llm == "Private AI instructions not shown to public"
