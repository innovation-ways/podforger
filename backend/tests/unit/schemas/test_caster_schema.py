"""
Unit tests for Caster Pydantic schemas.

Tests validation, serialization, and field constraints for caster CRUD operations.
"""

import pytest
from pydantic import ValidationError

from app.schemas.caster import (
    CasterBase,
    CasterCreateRequest,
    CasterUpdateRequest,
)


class TestCasterBase:
    """Tests for CasterBase schema."""

    def test_valid_caster_base(self):
        """Test creating caster with valid data."""
        caster = CasterBase(
            caster_name="Alex Thompson",
            caster_bio="Tech journalist with 10 years experience",
            role="host",
            personality_traits={"traits": ["Analytical", "curious"]},
            expertise_areas=["AI", "Software Engineering"],
            voice_provider="vibevoice",
            voice_filename="alex_voice.wav",
            voice_speed=100,
            voice_pitch=100,
            language_code="en",
            is_active=True,
        )

        assert caster.caster_name == "Alex Thompson"
        assert caster.role == "host"
        assert caster.voice_speed == 100
        assert "AI" in caster.expertise_areas

    def test_caster_role_host(self):
        """Test caster with host role."""
        caster = CasterBase(
            caster_name="Host",
            caster_bio="Main host",
            role="host",
            voice_provider="vibevoice",
            voice_filename="host.wav",
        )

        assert caster.role == "host"

    def test_caster_role_guest(self):
        """Test caster with guest role."""
        caster = CasterBase(
            caster_name="Guest",
            caster_bio="Guest speaker",
            role="guest",
            voice_provider="vibevoice",
            voice_filename="guest.wav",
        )

        assert caster.role == "guest"

    def test_invalid_role_rejected(self):
        """Test that invalid role is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            CasterBase(
                caster_name="Test",
                caster_bio="Test bio",
                role="invalid_role",
                voice_provider="vibevoice",
                voice_filename="test.wav",
            )

        errors = exc_info.value.errors()
        assert any("role" in str(err["loc"]) for err in errors)

    def test_caster_name_min_length(self):
        """Test caster_name minimum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            CasterBase(
                caster_name="",
                caster_bio="Test bio",
                role="host",
                voice_provider="vibevoice",
                voice_filename="test.wav",
            )

        errors = exc_info.value.errors()
        assert any("caster_name" in str(err["loc"]) for err in errors)

    def test_caster_name_max_length(self):
        """Test caster_name maximum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            CasterBase(
                caster_name="A" * 201,
                caster_bio="Test bio",
                role="host",
                voice_provider="vibevoice",
                voice_filename="test.wav",
            )

        errors = exc_info.value.errors()
        assert any("caster_name" in str(err["loc"]) for err in errors)

    def test_caster_bio_min_length(self):
        """Test caster_bio minimum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            CasterBase(
                caster_name="Test",
                caster_bio="",
                role="host",
                voice_provider="vibevoice",
                voice_filename="test.wav",
            )

        errors = exc_info.value.errors()
        assert any("caster_bio" in str(err["loc"]) for err in errors)

    def test_voice_speed_min(self):
        """Test voice_speed minimum value (50)."""
        with pytest.raises(ValidationError) as exc_info:
            CasterBase(
                caster_name="Test",
                caster_bio="Bio",
                role="host",
                voice_provider="vibevoice",
                voice_filename="test.wav",
                voice_speed=49,
            )

        errors = exc_info.value.errors()
        assert any("voice_speed" in str(err["loc"]) for err in errors)

    def test_voice_speed_max(self):
        """Test voice_speed maximum value (200)."""
        with pytest.raises(ValidationError) as exc_info:
            CasterBase(
                caster_name="Test",
                caster_bio="Bio",
                role="host",
                voice_provider="vibevoice",
                voice_filename="test.wav",
                voice_speed=201,
            )

        errors = exc_info.value.errors()
        assert any("voice_speed" in str(err["loc"]) for err in errors)

    def test_voice_pitch_min(self):
        """Test voice_pitch minimum value (50)."""
        with pytest.raises(ValidationError) as exc_info:
            CasterBase(
                caster_name="Test",
                caster_bio="Bio",
                role="host",
                voice_provider="vibevoice",
                voice_filename="test.wav",
                voice_pitch=49,
            )

        errors = exc_info.value.errors()
        assert any("voice_pitch" in str(err["loc"]) for err in errors)

    def test_voice_pitch_max(self):
        """Test voice_pitch maximum value (200)."""
        with pytest.raises(ValidationError) as exc_info:
            CasterBase(
                caster_name="Test",
                caster_bio="Bio",
                role="host",
                voice_provider="vibevoice",
                voice_filename="test.wav",
                voice_pitch=201,
            )

        errors = exc_info.value.errors()
        assert any("voice_pitch" in str(err["loc"]) for err in errors)

    def test_default_values(self):
        """Test default values for optional fields."""
        caster = CasterBase(
            caster_name="Test",
            caster_bio="Bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="test.wav",
        )

        assert caster.voice_speed == 100
        assert caster.voice_pitch == 100
        assert caster.language_code == "en"
        assert caster.is_active is True
        assert caster.personality_traits is None
        assert caster.expertise_areas is None

    def test_camelcase_serialization(self):
        """Test that fields serialize to camelCase."""
        caster = CasterBase(
            caster_name="Test",
            caster_bio="Bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="test.wav",
        )

        data = caster.model_dump(by_alias=True)

        assert "casterName" in data
        assert "casterBio" in data
        assert "voiceProvider" in data
        assert "voiceFilename" in data
        assert "voiceSpeed" in data
        assert "voicePitch" in data
        assert "languageCode" in data
        assert "isActive" in data

    def test_camelcase_input(self):
        """Test that camelCase input is accepted."""
        data = {
            "casterName": "Test",
            "casterBio": "Bio",
            "role": "host",
            "voiceProvider": "vibevoice",
            "voiceFilename": "test.wav",
            "voiceSpeed": 110,
            "voicePitch": 90,
            "languageCode": "es",
            "isActive": False,
        }

        caster = CasterBase(**data)

        assert caster.caster_name == "Test"
        assert caster.voice_speed == 110
        assert caster.is_active is False

    def test_language_code_min_length(self):
        """Test language_code minimum length (2)."""
        with pytest.raises(ValidationError) as exc_info:
            CasterBase(
                caster_name="Test",
                caster_bio="Bio",
                role="host",
                voice_provider="vibevoice",
                voice_filename="test.wav",
                language_code="e",
            )

        errors = exc_info.value.errors()
        assert any("language_code" in str(err["loc"]) for err in errors)

    def test_language_code_max_length(self):
        """Test language_code maximum length (10)."""
        with pytest.raises(ValidationError) as exc_info:
            CasterBase(
                caster_name="Test",
                caster_bio="Bio",
                role="host",
                voice_provider="vibevoice",
                voice_filename="test.wav",
                language_code="a" * 11,
            )

        errors = exc_info.value.errors()
        assert any("language_code" in str(err["loc"]) for err in errors)


class TestCasterCreateRequest:
    """Tests for CasterCreateRequest schema."""

    def test_create_with_podcast_id(self):
        """Test creating caster with podcast_id."""
        request = CasterCreateRequest(
            caster_name="Test",
            caster_bio="Bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="test.wav",
            podcast_id=1,
        )

        assert request.podcast_id == 1

    def test_create_without_podcast_id(self):
        """Test creating standalone caster without podcast_id."""
        request = CasterCreateRequest(
            caster_name="Test",
            caster_bio="Bio",
            role="guest",
            voice_provider="vibevoice",
            voice_filename="test.wav",
        )

        assert request.podcast_id is None

    def test_create_inherits_base_validation(self):
        """Test that create request inherits base validation."""
        with pytest.raises(ValidationError):
            CasterCreateRequest(
                caster_name="",
                caster_bio="Bio",
                role="host",
                voice_provider="vibevoice",
                voice_filename="test.wav",
            )


class TestCasterUpdateRequest:
    """Tests for CasterUpdateRequest schema."""

    def test_update_all_fields_optional(self):
        """Test that all fields are optional for update."""
        update = CasterUpdateRequest()

        assert update.caster_name is None
        assert update.caster_bio is None
        assert update.role is None
        assert update.voice_provider is None
        assert update.voice_filename is None
        assert update.voice_speed is None
        assert update.voice_pitch is None
        assert update.language_code is None
        assert update.is_active is None
        assert update.podcast_id is None

    def test_update_partial_fields(self):
        """Test partial update with some fields."""
        update = CasterUpdateRequest(
            caster_name="Updated Name",
            voice_speed=120,
        )

        assert update.caster_name == "Updated Name"
        assert update.voice_speed == 120
        assert update.caster_bio is None

    def test_update_role_validation(self):
        """Test that role validation still applies on update."""
        with pytest.raises(ValidationError) as exc_info:
            CasterUpdateRequest(role="invalid")

        errors = exc_info.value.errors()
        assert any("role" in str(err["loc"]) for err in errors)

    def test_update_voice_speed_validation(self):
        """Test voice_speed validation on update."""
        with pytest.raises(ValidationError):
            CasterUpdateRequest(voice_speed=49)

        with pytest.raises(ValidationError):
            CasterUpdateRequest(voice_speed=201)

    def test_update_voice_pitch_validation(self):
        """Test voice_pitch validation on update."""
        with pytest.raises(ValidationError):
            CasterUpdateRequest(voice_pitch=49)

        with pytest.raises(ValidationError):
            CasterUpdateRequest(voice_pitch=201)

    def test_update_camelcase_input(self):
        """Test that camelCase input is accepted."""
        data = {
            "isActive": False,
            "voicePitch": 85,
        }

        update = CasterUpdateRequest(**data)

        assert update.is_active is False
        assert update.voice_pitch == 85

    def test_update_camelcase_serialization(self):
        """Test that fields serialize to camelCase."""
        update = CasterUpdateRequest(
            caster_name="Test",
            is_active=False,
        )

        data = update.model_dump(by_alias=True, exclude_none=True)

        assert "casterName" in data
        assert "isActive" in data

    def test_update_caster_name_min_length(self):
        """Test caster_name minimum length on update."""
        with pytest.raises(ValidationError):
            CasterUpdateRequest(caster_name="")

    def test_update_language_code_validation(self):
        """Test language_code validation on update."""
        with pytest.raises(ValidationError):
            CasterUpdateRequest(language_code="a")

        with pytest.raises(ValidationError):
            CasterUpdateRequest(language_code="a" * 11)
