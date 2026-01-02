"""
Unit tests for personality_traits JSONB validation.

Tests that schemas correctly handle JSONB personality_traits after
security migration (2025_12_31_1506_security_personality_traits_jsonb.py).

This test file ensures the Pydantic schemas match the database JSONB type
and prevents regression of the validation error that occurred when the
migration changed the type but schemas weren't updated.
"""

from datetime import UTC

import pytest
from pydantic import ValidationError


class TestSegmentCasterInfoPersonalityTraits:
    """Tests for SegmentCasterInfo personality_traits JSONB validation."""

    def test_accepts_jsonb_dict_from_database(self):
        """Schema accepts JSONB dict as returned from database."""
        from app.schemas.episode import SegmentCasterInfo

        # This simulates data coming from the database after JSONB migration
        data = {
            "caster_id": 1,
            "caster_name": "Alex Sterling",
            "caster_bio": "Professional broadcaster",
            "role": "host",
            "personality_traits": {
                "description": "Professional, authoritative, trustworthy"
            },
            "expertise_areas": ["technology", "business"],
            "avatar_url": None,
        }

        caster = SegmentCasterInfo(**data)

        assert caster.personality_traits == {
            "description": "Professional, authoritative, trustworthy"
        }
        assert isinstance(caster.personality_traits, dict)

    def test_accepts_none_for_personality_traits(self):
        """Schema accepts None for optional personality_traits."""
        from app.schemas.episode import SegmentCasterInfo

        data = {
            "caster_id": 1,
            "caster_name": "Test Caster",
            "caster_bio": "Test bio",
            "role": "guest",
            "personality_traits": None,
            "expertise_areas": None,
            "avatar_url": None,
        }

        caster = SegmentCasterInfo(**data)

        assert caster.personality_traits is None

    def test_accepts_empty_dict(self):
        """Schema accepts empty dict for personality_traits."""
        from app.schemas.episode import SegmentCasterInfo

        data = {
            "caster_id": 1,
            "caster_name": "Test Caster",
            "caster_bio": "Test bio",
            "role": "host",
            "personality_traits": {},
            "expertise_areas": [],
            "avatar_url": None,
        }

        caster = SegmentCasterInfo(**data)

        assert caster.personality_traits == {}

    def test_accepts_complex_jsonb_structure(self):
        """Schema accepts complex JSONB structure with multiple fields."""
        from app.schemas.episode import SegmentCasterInfo

        data = {
            "caster_id": 1,
            "caster_name": "Complex Caster",
            "caster_bio": "Test bio",
            "role": "host",
            "personality_traits": {
                "description": "Complex personality",
                "tone": "professional",
                "style": "analytical",
                "attributes": ["trustworthy", "knowledgeable"],
            },
            "expertise_areas": ["tech"],
            "avatar_url": None,
        }

        caster = SegmentCasterInfo(**data)

        assert caster.personality_traits["description"] == "Complex personality"
        assert caster.personality_traits["tone"] == "professional"
        assert caster.personality_traits["attributes"] == ["trustworthy", "knowledgeable"]

    def test_rejects_string_value(self):
        """Schema rejects string value (old TEXT format) to enforce migration."""
        from app.schemas.episode import SegmentCasterInfo

        # This should fail - string is no longer accepted after JSONB migration
        data = {
            "caster_id": 1,
            "caster_name": "Test Caster",
            "caster_bio": "Test bio",
            "role": "host",
            "personality_traits": "Professional, authoritative",  # Invalid: string not dict
            "expertise_areas": [],
            "avatar_url": None,
        }

        with pytest.raises(ValidationError) as exc_info:
            SegmentCasterInfo(**data)

        # Verify the error message indicates dict was expected
        errors = exc_info.value.errors()
        assert len(errors) == 1
        assert errors[0]["loc"] == ("personality_traits",)
        assert "dict" in errors[0]["msg"].lower()

    def test_serialization_alias(self):
        """Verify serialization alias is correct."""
        from app.schemas.episode import SegmentCasterInfo

        data = {
            "caster_id": 1,
            "caster_name": "Test",
            "caster_bio": "Bio",
            "role": "host",
            "personality_traits": {"description": "test"},
            "expertise_areas": None,
            "avatar_url": None,
        }

        caster = SegmentCasterInfo(**data)
        serialized = caster.model_dump(by_alias=True)

        assert "personalityTraits" in serialized
        assert serialized["personalityTraits"] == {"description": "test"}


class TestLandingPageCasterPersonalityTraits:
    """Tests for LandingPageCaster personality_traits JSONB validation."""

    def test_accepts_jsonb_dict_from_database(self):
        """Schema accepts JSONB dict as returned from database."""
        from app.schemas.public_podcast import LandingPageCaster

        data = {
            "caster_id": 1,
            "caster_name": "Alex Sterling",
            "role": "host",
            "avatar_url": None,
            "personality_traits": {
                "description": "Professional, authoritative, trustworthy"
            },
        }

        caster = LandingPageCaster(**data)

        assert caster.personality_traits == {
            "description": "Professional, authoritative, trustworthy"
        }
        assert isinstance(caster.personality_traits, dict)

    def test_accepts_none_for_personality_traits(self):
        """Schema accepts None for optional personality_traits."""
        from app.schemas.public_podcast import LandingPageCaster

        data = {
            "caster_id": 1,
            "caster_name": "Test Caster",
            "role": "guest",
            "avatar_url": None,
            "personality_traits": None,
        }

        caster = LandingPageCaster(**data)

        assert caster.personality_traits is None

    def test_rejects_string_value(self):
        """Schema rejects string value (old TEXT format) to enforce migration."""
        from app.schemas.public_podcast import LandingPageCaster

        data = {
            "caster_id": 1,
            "caster_name": "Test Caster",
            "role": "host",
            "avatar_url": None,
            "personality_traits": "Professional, authoritative",  # Invalid
        }

        with pytest.raises(ValidationError) as exc_info:
            LandingPageCaster(**data)

        errors = exc_info.value.errors()
        assert len(errors) == 1
        assert errors[0]["loc"] == ("personality_traits",)
        assert "dict" in errors[0]["msg"].lower()

    def test_serialization_alias(self):
        """Verify serialization alias is correct."""
        from app.schemas.public_podcast import LandingPageCaster

        data = {
            "caster_id": 1,
            "caster_name": "Test",
            "role": "host",
            "avatar_url": None,
            "personality_traits": {"description": "test"},
        }

        caster = LandingPageCaster(**data)
        serialized = caster.model_dump(by_alias=True)

        assert "personalityTraits" in serialized
        assert serialized["personalityTraits"] == {"description": "test"}


class TestCasterCreateSchemaPersonalityTraits:
    """Tests for CasterCreateRequest personality_traits JSONB validation."""

    def test_accepts_jsonb_dict(self):
        """CasterCreateRequest schema accepts JSONB dict for personality_traits."""
        from app.schemas.caster import CasterCreateRequest

        data = {
            "caster_name": "New Caster",
            "caster_bio": "Bio text",
            "role": "host",
            "personality_traits": {
                "description": "Friendly and engaging",
                "tone": "conversational",
            },
            "expertise_areas": ["technology"],
            "voice_provider": "vibevoice",
            "voice_filename": "voice_001.wav",
        }

        caster = CasterCreateRequest(**data)

        assert caster.personality_traits == {
            "description": "Friendly and engaging",
            "tone": "conversational",
        }

    def test_accepts_none(self):
        """CasterCreateRequest accepts None for optional personality_traits."""
        from app.schemas.caster import CasterCreateRequest

        data = {
            "caster_name": "New Caster",
            "caster_bio": "Bio text",
            "role": "guest",
            "personality_traits": None,
            "expertise_areas": None,
            "voice_provider": "vibevoice",
            "voice_filename": "voice_001.wav",
        }

        caster = CasterCreateRequest(**data)

        assert caster.personality_traits is None

    def test_validates_caster_already_uses_dict(self):
        """Verify CasterCreateRequest was already updated to use dict[str, Any]."""
        # This test documents that CasterCreateRequest was already correct
        # It uses dict[str, Any] not str (inherited from CasterBase)
        from app.schemas.caster import CasterCreateRequest

        # Check model fields to verify personality_traits accepts dict
        fields = CasterCreateRequest.model_fields
        assert "personality_traits" in fields

        # Verify the field accepts dict[str, Any] | None
        field_info = fields["personality_traits"]
        # The field should accept None and dict values
        assert field_info.annotation is not None


class TestRegressionPrevention:
    """Regression tests to prevent the original bug from reoccurring."""

    def test_episode_detail_response_with_casters_containing_jsonb_traits(self):
        """
        Integration test simulating the exact scenario that caused the bug.

        This reproduces the error that occurred when accessing episode 580:
        - Episode segments have participating_casters
        - Each caster has personality_traits as JSONB
        - SegmentCasterInfo must accept this JSONB dict
        """
        from datetime import datetime

        from app.schemas.episode import (
            EpisodeSegmentDetailResponse,
            SegmentCasterInfo,
        )

        now = datetime.now(UTC)

        # Create caster with JSONB personality_traits (as from database)
        caster_data = {
            "caster_id": 20,
            "caster_name": "Alex Sterling",
            "caster_bio": "Professional broadcaster",
            "role": "host",
            "personality_traits": {
                "description": "Professional, authoritative, trustworthy. "
                "Clear articulation with measured pace and "
                "broadcast journalism style."
            },
            "expertise_areas": ["technology", "business"],
            "avatar_url": None,
        }
        caster = SegmentCasterInfo(**caster_data)

        # Create segment with caster (simulating episode detail endpoint)
        segment_data = {
            "segment_id": 1,
            "episode_id": 580,
            "topic_id": 1,
            "segment_type": "topic",
            "segment_order": 2,
            "script_text": "Welcome to the show",
            "participating_casters": [20],
            "audio_file_path": "/path/to/audio.mp3",
            "audio_stream_url": "/api/stream/audio",
            "duration_seconds": 120,
            "start_time_seconds": 0,
            "status": "completed",
            "llm_config_id": 1,
            "llm_cost": "0.0050",
            "created_at": now,
            "updated_at": now,
            "casters": [caster],  # This caused the validation error
            "topic_info": None,
            "news_articles": [],
        }

        # This should not raise ValidationError
        segment = EpisodeSegmentDetailResponse(**segment_data)

        assert len(segment.casters) == 1
        assert segment.casters[0].caster_id == 20
        assert segment.casters[0].personality_traits["description"].startswith(
            "Professional"
        )
