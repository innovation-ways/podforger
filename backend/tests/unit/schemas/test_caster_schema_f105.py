"""Unit tests for F105 - Caster Schema Profile Picture Refactor.

Tests schema changes for profilePic field in CasterReferenceResponse.
"""

import pytest
from pydantic import ValidationError

from app.schemas.podcast_wizard import CasterReferenceResponse


class TestCasterReferenceResponseF105:
    """Tests for CasterReferenceResponse F105 changes."""

    def test_caster_reference_response_has_profile_pic_field(self):
        """Test CasterReferenceResponse schema includes profilePic field."""
        response = CasterReferenceResponse(
            casterRefId=1,
            contentAreaSlug="tech-news",
            casterName="Alex Sterling",
            casterBio="Tech expert",
            voiceFilename="alex_voice",
            languageCode="en",
            isActive=True,
            hasAvatar=True,
            hasVoiceSample=True,
            profilePic="alex_sterling.png",
        )

        assert response.profilePic == "alex_sterling.png"

    def test_caster_reference_response_profile_pic_optional(self):
        """Test profilePic field is optional (can be None)."""
        response = CasterReferenceResponse(
            casterRefId=1,
            contentAreaSlug="tech-news",
            casterName="Alex Sterling",
            casterBio="Tech expert",
            voiceFilename="alex_voice",
            languageCode="en",
            isActive=True,
            hasAvatar=False,
            hasVoiceSample=True,
            profilePic=None,
        )

        assert response.profilePic is None

    def test_caster_reference_response_profile_pic_in_serialization(self):
        """Test profilePic is included in model serialization."""
        response = CasterReferenceResponse(
            casterRefId=1,
            contentAreaSlug="tech-news",
            casterName="Alex Sterling",
            casterBio="Tech expert",
            voiceFilename="alex_voice",
            languageCode="en",
            isActive=True,
            hasAvatar=True,
            hasVoiceSample=True,
            profilePic="avatar.png",
        )

        data = response.model_dump(by_alias=True)
        assert "profilePic" in data
        assert data["profilePic"] == "avatar.png"

    def test_caster_reference_response_profile_pic_from_attributes(self):
        """Test profilePic can be set from attributes mode."""

        # Create a mock object with camelCase attributes matching schema field names.
        # Note: CasterReferenceResponse uses camelCase field names with from_attributes=True,
        # so the mock attributes must also be camelCase.
        class MockCasterRef:
            casterRefId = 1
            contentAreaSlug = "tech-news"
            casterName = "Alex Sterling"
            casterBio = "Tech expert"
            personalityTraits = None
            expertiseAreas = None
            voiceFilename = "alex_voice"
            languageCode = "en"
            isActive = True
            hasAvatar = True
            hasVoiceSample = True
            avatarUrl = None
            voiceSampleUrl = None
            profilePic = "alex_sterling.png"

        # This tests the from_attributes config
        response = CasterReferenceResponse.model_validate(MockCasterRef())
        assert response.profilePic == "alex_sterling.png"

    def test_caster_reference_response_no_avatar_binary_fields(self):
        """Test CasterReferenceResponse does NOT have avatar binary fields."""
        # Get all field names
        field_names = CasterReferenceResponse.model_fields.keys()

        # Should NOT have binary data fields
        assert "avatar" not in field_names
        assert "avatarContentType" not in field_names

    def test_caster_reference_response_no_voice_sample_binary_fields(self):
        """Test CasterReferenceResponse does NOT have voice_sample binary fields."""
        field_names = CasterReferenceResponse.model_fields.keys()

        # Should NOT have binary data fields
        assert "voiceSample" not in field_names
        assert "voiceSampleContentType" not in field_names

    def test_caster_reference_response_has_avatar_url_field(self):
        """Test CasterReferenceResponse still has avatarUrl field (for API URLs)."""
        response = CasterReferenceResponse(
            casterRefId=1,
            contentAreaSlug="tech-news",
            casterName="Alex Sterling",
            casterBio="Tech expert",
            voiceFilename="alex_voice",
            languageCode="en",
            isActive=True,
            hasAvatar=True,
            hasVoiceSample=True,
            avatarUrl="/api/v1/podcasts/casters/references/1/avatar",
        )

        assert response.avatarUrl == "/api/v1/podcasts/casters/references/1/avatar"

    def test_caster_reference_response_default_profile_pic_none(self):
        """Test profilePic defaults to None when not provided."""
        response = CasterReferenceResponse(
            casterRefId=1,
            contentAreaSlug="tech-news",
            casterName="Alex Sterling",
            casterBio="Tech expert",
            voiceFilename="alex_voice",
            languageCode="en",
            isActive=True,
            hasAvatar=False,
            hasVoiceSample=False,
        )

        assert response.profilePic is None
