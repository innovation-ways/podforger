"""
Unit tests for Caster Reference Pydantic schemas.

Tests validation and serialization for DD-17 Phase 7 caster reference browsing.
"""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.caster_reference import (
    CasterReferenceSummary,
    CasterReferenceListResponse,
    CasterReferenceStatistics,
)


class TestCasterReferenceSummary:
    """Tests for CasterReferenceSummary schema."""

    def test_valid_caster_reference_summary(self):
        """Test creating caster reference summary with valid data."""
        now = datetime.now(timezone.utc)
        summary = CasterReferenceSummary(
            caster_ref_id=1,
            caster_name="Alex Thompson",
            voice_provider="vibevoice",
            voice_model="neural-v2",
            voice_filename="alex_voice.wav",
            personality_traits="Analytical, curious",
            speaking_style="Professional and engaging",
            bio="Tech journalist with 10 years experience",
            gender="male",
            age_range="30-40",
            accent="American",
            language="en",
            is_active=True,
            created_at=now,
            updated_at=now,
        )

        assert summary.caster_ref_id == 1
        assert summary.caster_name == "Alex Thompson"
        assert summary.voice_provider == "vibevoice"
        assert summary.language == "en"
        assert summary.is_active is True

    def test_caster_reference_nullable_fields(self):
        """Test caster reference with nullable fields."""
        now = datetime.now(timezone.utc)
        summary = CasterReferenceSummary(
            caster_ref_id=1,
            caster_name="Test",
            voice_provider="vibevoice",
            voice_model=None,
            voice_filename=None,
            personality_traits=None,
            speaking_style=None,
            bio=None,
            gender=None,
            age_range=None,
            accent=None,
            language="en",
            is_active=True,
            created_at=now,
            updated_at=now,
        )

        assert summary.voice_model is None
        assert summary.voice_filename is None
        assert summary.personality_traits is None
        assert summary.speaking_style is None
        assert summary.bio is None
        assert summary.gender is None
        assert summary.age_range is None
        assert summary.accent is None

    def test_caster_reference_from_attributes(self):
        """Test creating caster reference from ORM model attributes."""
        now = datetime.now(timezone.utc)

        class MockCasterReference:
            caster_ref_id = 1
            caster_name = "Test Caster"
            voice_provider = "vibevoice"
            voice_model = "neural"
            voice_filename = "test.wav"
            personality_traits = "Friendly"
            speaking_style = "Casual"
            bio = "Test bio"
            gender = "female"
            age_range = "25-35"
            accent = "British"
            language = "en"
            is_active = True
            created_at = now
            updated_at = now

        summary = CasterReferenceSummary.model_validate(MockCasterReference())

        assert summary.caster_ref_id == 1
        assert summary.caster_name == "Test Caster"
        assert summary.gender == "female"

    def test_caster_reference_required_fields(self):
        """Test that required fields must be provided."""
        now = datetime.now(timezone.utc)

        with pytest.raises(ValidationError) as exc_info:
            CasterReferenceSummary(
                caster_ref_id=1,
                # Missing caster_name
                voice_provider="vibevoice",
                language="en",
                is_active=True,
                created_at=now,
                updated_at=now,
            )

        errors = exc_info.value.errors()
        assert any("caster_name" in str(err["loc"]) for err in errors)


class TestCasterReferenceListResponse:
    """Tests for CasterReferenceListResponse schema."""

    def test_caster_reference_list_response(self):
        """Test creating caster reference list response."""
        now = datetime.now(timezone.utc)
        item = CasterReferenceSummary(
            caster_ref_id=1,
            caster_name="Test",
            voice_provider="vibevoice",
            voice_model=None,
            voice_filename=None,
            personality_traits=None,
            speaking_style=None,
            bio=None,
            gender=None,
            age_range=None,
            accent=None,
            language="en",
            is_active=True,
            created_at=now,
            updated_at=now,
        )

        response = CasterReferenceListResponse(
            items=[item],
            total=1,
        )

        assert len(response.items) == 1
        assert response.total == 1
        assert response.items[0].caster_name == "Test"

    def test_empty_list_response(self):
        """Test empty caster reference list."""
        response = CasterReferenceListResponse(
            items=[],
            total=0,
        )

        assert len(response.items) == 0
        assert response.total == 0

    def test_multiple_items_in_list(self):
        """Test list with multiple caster references."""
        now = datetime.now(timezone.utc)
        items = [
            CasterReferenceSummary(
                caster_ref_id=i,
                caster_name=f"Caster {i}",
                voice_provider="vibevoice",
                voice_model=None,
                voice_filename=None,
                personality_traits=None,
                speaking_style=None,
                bio=None,
                gender=None,
                age_range=None,
                accent=None,
                language="en",
                is_active=True,
                created_at=now,
                updated_at=now,
            )
            for i in range(1, 4)
        ]

        response = CasterReferenceListResponse(
            items=items,
            total=3,
        )

        assert len(response.items) == 3
        assert response.total == 3
        assert response.items[0].caster_ref_id == 1
        assert response.items[2].caster_ref_id == 3


class TestCasterReferenceStatistics:
    """Tests for CasterReferenceStatistics schema."""

    def test_caster_reference_statistics(self):
        """Test creating caster reference statistics."""
        stats = CasterReferenceStatistics(
            total_casters=50,
            active_casters=45,
            languages=["en", "es", "fr", "de"],
            voice_providers=["vibevoice", "elevenlabs", "openai"],
        )

        assert stats.total_casters == 50
        assert stats.active_casters == 45
        assert len(stats.languages) == 4
        assert "en" in stats.languages
        assert len(stats.voice_providers) == 3

    def test_statistics_empty_lists(self):
        """Test statistics with empty languages and providers."""
        stats = CasterReferenceStatistics(
            total_casters=0,
            active_casters=0,
            languages=[],
            voice_providers=[],
        )

        assert stats.total_casters == 0
        assert len(stats.languages) == 0
        assert len(stats.voice_providers) == 0

    def test_statistics_required_fields(self):
        """Test that all fields are required."""
        with pytest.raises(ValidationError) as exc_info:
            CasterReferenceStatistics(
                total_casters=50,
                # Missing other required fields
            )

        errors = exc_info.value.errors()
        assert len(errors) > 0
