"""
Integration tests for CasterReferenceService.

Tests caster reference data management with real database.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.caster_reference_service import (
    get_casters_by_content_areas,
    get_all_active_casters,
    get_caster_ref_by_id,
    get_caster_avatar,
    get_caster_voice_sample,
    validate_casters_exist,
    build_caster_response,
)
from app.models.caster_ref import CasterRef
from app.models.content_area import ContentArea

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestCasterReferenceService:
    """Tests for CasterReferenceService functions."""

    @pytest.fixture
    async def test_content_area_tech(self, session: AsyncSession) -> ContentArea:
        """Create a test technology content area."""
        content_area = ContentArea(
            name="Technology",
            slug="technology",
            description="Tech news and updates",
            is_active=True,
        )
        session.add(content_area)
        await session.commit()
        await session.refresh(content_area)
        return content_area

    @pytest.fixture
    async def test_content_area_business(self, session: AsyncSession) -> ContentArea:
        """Create a test business content area."""
        content_area = ContentArea(
            name="Business",
            slug="business",
            description="Business news and updates",
            is_active=True,
        )
        session.add(content_area)
        await session.commit()
        await session.refresh(content_area)
        return content_area

    @pytest.fixture
    async def sample_caster_ref(
        self, session: AsyncSession, test_content_area_tech: ContentArea
    ) -> CasterRef:
        """Create a sample caster reference for testing."""
        caster = CasterRef(
            content_area_slug="technology",
            caster_name="Tech Host",
            caster_bio="Expert in technology topics",
            personality_traits="Enthusiastic and knowledgeable. Conversational style with tech expertise.",
            expertise_areas=["AI", "cloud computing"],
            voice_filename="tech_host.wav",
            language_code="en",
            is_active=True
            # has_avatar and has_voice_sample are computed properties
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)
        return caster

    @pytest.fixture
    async def caster_with_avatar(
        self, session: AsyncSession, test_content_area_business: ContentArea
    ) -> CasterRef:
        """Create a caster reference with avatar."""
        caster = CasterRef(
            content_area_slug="business",
            caster_name="Business Analyst",
            caster_bio="Expert in business analysis",
            personality_traits="Analytical and precise. Professional delivery with business focus.",
            expertise_areas=["finance"],
            voice_filename="business_host.wav",
            language_code="en",
            is_active=True,
            avatar=b"\x89PNG\r\n\x1a\n" + b"\x00" * 100,  # Fake PNG data
            avatar_content_type="image/png",
            voice_sample=b"RIFF" + b"\x00" * 100,  # Fake WAV data
            voice_sample_content_type="audio/wav"
            # has_avatar and has_voice_sample are computed properties
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)
        return caster

    @pytest.fixture
    async def inactive_caster(
        self, session: AsyncSession, test_content_area_tech: ContentArea
    ) -> CasterRef:
        """Create an inactive caster reference."""
        caster = CasterRef(
            content_area_slug="technology",
            caster_name="Retired Host",
            caster_bio="Formerly active",
            personality_traits=None,
            expertise_areas=[],
            voice_filename="retired.wav",
            language_code="en",
            is_active=False
            # has_avatar and has_voice_sample are computed properties
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)
        return caster

    # =========================================================================
    # get_casters_by_content_areas Tests
    # =========================================================================

    async def test_get_casters_by_content_areas_single(
        self, session: AsyncSession, sample_caster_ref: CasterRef
    ):
        """Test getting casters by single content area."""
        casters = await get_casters_by_content_areas(session, ["technology"])

        assert len(casters) >= 1
        assert any(c.caster_name == "Tech Host" for c in casters)

    async def test_get_casters_by_content_areas_multiple(
        self, session: AsyncSession, sample_caster_ref: CasterRef, caster_with_avatar: CasterRef
    ):
        """Test getting casters by multiple content areas."""
        casters = await get_casters_by_content_areas(session, ["technology", "business"])

        assert len(casters) >= 2
        names = [c.caster_name for c in casters]
        assert "Tech Host" in names
        assert "Business Analyst" in names

    async def test_get_casters_by_content_areas_excludes_inactive(
        self, session: AsyncSession, sample_caster_ref: CasterRef, inactive_caster: CasterRef
    ):
        """Test that inactive casters are excluded."""
        casters = await get_casters_by_content_areas(session, ["technology"])

        # Should not include inactive caster
        names = [c.caster_name for c in casters]
        assert "Retired Host" not in names

    async def test_get_casters_by_content_areas_empty_slug_list(self, session: AsyncSession):
        """Test with empty content area list returns empty."""
        casters = await get_casters_by_content_areas(session, [])

        assert len(casters) == 0

    async def test_get_casters_by_content_areas_nonexistent(self, session: AsyncSession):
        """Test with non-existent content area returns empty."""
        casters = await get_casters_by_content_areas(session, ["nonexistent_area"])

        assert len(casters) == 0

    # =========================================================================
    # get_all_active_casters Tests
    # =========================================================================

    async def test_get_all_active_casters(
        self, session: AsyncSession, sample_caster_ref: CasterRef, caster_with_avatar: CasterRef
    ):
        """Test getting all active casters."""
        casters = await get_all_active_casters(session)

        assert len(casters) >= 2
        # All should be active
        for caster in casters:
            assert caster.is_active is True

    async def test_get_all_active_casters_excludes_inactive(
        self, session: AsyncSession, sample_caster_ref: CasterRef, inactive_caster: CasterRef
    ):
        """Test that inactive casters are excluded."""
        casters = await get_all_active_casters(session)

        names = [c.caster_name for c in casters]
        assert "Retired Host" not in names

    async def test_get_all_active_casters_ordered(
        self, session: AsyncSession, sample_caster_ref: CasterRef, caster_with_avatar: CasterRef
    ):
        """Test casters are ordered by content_area_slug, then name."""
        casters = await get_all_active_casters(session)

        if len(casters) >= 2:
            # Should be ordered by content_area_slug first
            slugs = [c.content_area_slug for c in casters]
            assert slugs == sorted(slugs)

    # =========================================================================
    # get_caster_ref_by_id Tests
    # =========================================================================

    async def test_get_caster_ref_by_id_exists(
        self, session: AsyncSession, sample_caster_ref: CasterRef
    ):
        """Test getting caster by ID when it exists."""
        caster = await get_caster_ref_by_id(session, sample_caster_ref.caster_ref_id)

        assert caster is not None
        assert caster.caster_ref_id == sample_caster_ref.caster_ref_id
        assert caster.caster_name == "Tech Host"

    async def test_get_caster_ref_by_id_not_found(self, session: AsyncSession):
        """Test getting non-existent caster returns None."""
        caster = await get_caster_ref_by_id(session, 999999)

        assert caster is None

    # =========================================================================
    # get_caster_avatar Tests
    # =========================================================================

    async def test_get_caster_avatar_exists(
        self, session: AsyncSession, caster_with_avatar: CasterRef
    ):
        """Test getting avatar when it exists."""
        avatar_data, content_type = await get_caster_avatar(
            session, caster_with_avatar.caster_ref_id
        )

        assert avatar_data is not None
        assert len(avatar_data) > 0
        assert content_type == "image/png"

    async def test_get_caster_avatar_not_found(self, session: AsyncSession):
        """Test getting avatar for non-existent caster."""
        with pytest.raises(ValueError, match="not found"):
            await get_caster_avatar(session, 999999)

    async def test_get_caster_avatar_no_avatar(
        self, session: AsyncSession, sample_caster_ref: CasterRef
    ):
        """Test getting avatar when caster has no avatar."""
        with pytest.raises(ValueError, match="no avatar"):
            await get_caster_avatar(session, sample_caster_ref.caster_ref_id)

    # =========================================================================
    # get_caster_voice_sample Tests
    # =========================================================================

    async def test_get_caster_voice_sample_exists(
        self, session: AsyncSession, caster_with_avatar: CasterRef
    ):
        """Test getting voice sample when it exists."""
        voice_data, content_type = await get_caster_voice_sample(
            session, caster_with_avatar.caster_ref_id
        )

        assert voice_data is not None
        assert len(voice_data) > 0
        assert content_type == "audio/wav"

    async def test_get_caster_voice_sample_not_found(self, session: AsyncSession):
        """Test getting voice sample for non-existent caster."""
        with pytest.raises(ValueError, match="not found"):
            await get_caster_voice_sample(session, 999999)

    async def test_get_caster_voice_sample_no_sample(
        self, session: AsyncSession, sample_caster_ref: CasterRef
    ):
        """Test getting voice sample when caster has no sample."""
        with pytest.raises(ValueError, match="no voice sample"):
            await get_caster_voice_sample(session, sample_caster_ref.caster_ref_id)

    # =========================================================================
    # validate_casters_exist Tests
    # =========================================================================

    async def test_validate_casters_exist_all_valid(
        self, session: AsyncSession, sample_caster_ref: CasterRef, caster_with_avatar: CasterRef
    ):
        """Test validation passes for existing active casters."""
        result = await validate_casters_exist(
            session,
            [sample_caster_ref.caster_ref_id, caster_with_avatar.caster_ref_id]
        )

        assert result is True

    async def test_validate_casters_exist_some_invalid(
        self, session: AsyncSession, sample_caster_ref: CasterRef
    ):
        """Test validation fails when some IDs don't exist."""
        result = await validate_casters_exist(
            session,
            [sample_caster_ref.caster_ref_id, 999999]
        )

        assert result is False

    async def test_validate_casters_exist_includes_inactive(
        self, session: AsyncSession, sample_caster_ref: CasterRef, inactive_caster: CasterRef
    ):
        """Test validation fails for inactive casters."""
        result = await validate_casters_exist(
            session,
            [sample_caster_ref.caster_ref_id, inactive_caster.caster_ref_id]
        )

        assert result is False

    async def test_validate_casters_exist_empty_list(self, session: AsyncSession):
        """Test validation with empty list."""
        result = await validate_casters_exist(session, [])

        assert result is True  # Empty list is valid (no casters required)

    async def test_validate_casters_exist_single(
        self, session: AsyncSession, sample_caster_ref: CasterRef
    ):
        """Test validation with single caster."""
        result = await validate_casters_exist(
            session,
            [sample_caster_ref.caster_ref_id]
        )

        assert result is True

    # =========================================================================
    # build_caster_response Tests
    # =========================================================================

    async def test_build_caster_response_basic(
        self, session: AsyncSession, sample_caster_ref: CasterRef
    ):
        """Test building response for caster without media."""
        response = build_caster_response(sample_caster_ref, "https://api.example.com")

        assert response.casterRefId == sample_caster_ref.caster_ref_id
        assert response.casterName == "Tech Host"
        assert response.contentAreaSlug == "technology"
        assert response.avatarUrl is None  # No avatar
        assert response.voiceSampleUrl is None  # No voice sample

    async def test_build_caster_response_with_media(
        self, session: AsyncSession, caster_with_avatar: CasterRef
    ):
        """Test building response for caster with media."""
        response = build_caster_response(caster_with_avatar, "https://api.example.com")

        assert response.casterRefId == caster_with_avatar.caster_ref_id
        assert response.hasAvatar is True
        assert response.hasVoiceSample is True
        # URLs should be constructed
        assert response.avatarUrl == f"https://api.example.com/casters/references/{caster_with_avatar.caster_ref_id}/avatar"
        assert response.voiceSampleUrl == f"https://api.example.com/casters/references/{caster_with_avatar.caster_ref_id}/voice-sample"

    async def test_build_caster_response_includes_all_fields(
        self, session: AsyncSession, sample_caster_ref: CasterRef
    ):
        """Test that response includes all expected fields."""
        response = build_caster_response(sample_caster_ref, "https://api.example.com")

        # Check all fields are present
        assert hasattr(response, 'casterRefId')
        assert hasattr(response, 'contentAreaSlug')
        assert hasattr(response, 'casterName')
        assert hasattr(response, 'casterBio')
        assert hasattr(response, 'personalityTraits')
        assert hasattr(response, 'expertiseAreas')
        assert hasattr(response, 'voiceFilename')
        assert hasattr(response, 'languageCode')
        assert hasattr(response, 'isActive')
        assert hasattr(response, 'hasAvatar')
        assert hasattr(response, 'hasVoiceSample')

    # =========================================================================
    # Edge Cases
    # =========================================================================

    async def test_caster_with_unicode_name(self, session: AsyncSession):
        """Test caster with unicode characters in name."""
        # Create content area first
        content_area = ContentArea(
            name="International",
            slug="international",
            description="International news",
            is_active=True,
        )
        session.add(content_area)
        await session.commit()

        caster = CasterRef(
            content_area_slug="international",
            caster_name="Müller Björk",
            caster_bio="International correspondent",
            personality_traits=None,
            expertise_areas=[],
            voice_filename="intl.wav",
            language_code="de",
            is_active=True
            # has_avatar and has_voice_sample are computed properties
        )
        session.add(caster)
        await session.commit()

        found = await get_caster_ref_by_id(session, caster.caster_ref_id)
        assert found.caster_name == "Müller Björk"

    async def test_caster_with_empty_arrays(self, session: AsyncSession):
        """Test caster with empty personality/expertise arrays."""
        # Create content area first
        content_area = ContentArea(
            name="Minimal",
            slug="minimal",
            description="Minimal content area",
            is_active=True,
        )
        session.add(content_area)
        await session.commit()

        caster = CasterRef(
            content_area_slug="minimal",
            caster_name="Minimal Host",
            caster_bio="Minimal bio",
            personality_traits=None,
            expertise_areas=[],
            voice_filename="minimal.wav",
            language_code="en",
            is_active=True
            # has_avatar and has_voice_sample are computed properties
        )
        session.add(caster)
        await session.commit()

        response = build_caster_response(caster, "https://api.example.com")
        assert response.personalityTraits is None
        assert response.expertiseAreas == []
