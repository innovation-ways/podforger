"""Unit tests for F105 - Caster Reference Service Profile Picture Refactor.

Tests service changes for profile_pic field and file-based voice samples.
"""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, mock_open, patch

import pytest

from app.models.caster_ref import CasterRef
from app.schemas.podcast_wizard import CasterReferenceResponse
from app.services.caster_reference_service import (
    build_caster_response,
    get_caster_avatar,
    get_caster_voice_sample,
)


class TestBuildCasterResponseF105:
    """Tests for build_caster_response with F105 changes."""

    @pytest.fixture
    def mock_caster_ref_with_profile_pic(self):
        """Create mock CasterRef with profile_pic set."""
        caster = MagicMock(spec=CasterRef)
        caster.caster_ref_id = 1
        caster.content_area_slug = "tech-news"
        caster.caster_name = "Alex Sterling"
        caster.caster_bio = "Tech expert and AI researcher"
        caster.personality_traits = {"description": "Analytical and curious"}
        caster.expertise_areas = ["AI", "Technology"]
        caster.voice_filename = "alex_voice"
        caster.language_code = "en"
        caster.is_active = True
        caster.profile_pic = "alex_sterling.png"
        caster.has_avatar = True  # Now checks profile_pic
        caster.has_voice_sample = True
        return caster

    @pytest.fixture
    def mock_caster_ref_without_profile_pic(self):
        """Create mock CasterRef without profile_pic."""
        caster = MagicMock(spec=CasterRef)
        caster.caster_ref_id = 2
        caster.content_area_slug = "business"
        caster.caster_name = "Jordan Chen"
        caster.caster_bio = "Business analyst"
        caster.personality_traits = None
        caster.expertise_areas = ["Finance"]
        caster.voice_filename = "jordan_voice"
        caster.language_code = "en"
        caster.is_active = True
        caster.profile_pic = None
        caster.has_avatar = False  # No profile_pic set
        caster.has_voice_sample = True
        return caster

    def test_build_caster_response_includes_profile_pic(self, mock_caster_ref_with_profile_pic):
        """Test that build_caster_response includes profilePic field."""
        response = build_caster_response(
            mock_caster_ref_with_profile_pic, base_url="/api/v1/podcasts"
        )

        assert isinstance(response, CasterReferenceResponse)
        assert response.profilePic == "alex_sterling.png"

    def test_build_caster_response_profile_pic_none_when_not_set(
        self, mock_caster_ref_without_profile_pic
    ):
        """Test that profilePic is None when not set."""
        response = build_caster_response(
            mock_caster_ref_without_profile_pic, base_url="/api/v1/podcasts"
        )

        assert response.profilePic is None

    def test_build_caster_response_has_avatar_checks_profile_pic(
        self, mock_caster_ref_with_profile_pic
    ):
        """Test hasAvatar is True when profile_pic is set."""
        response = build_caster_response(
            mock_caster_ref_with_profile_pic, base_url="/api/v1/podcasts"
        )

        assert response.hasAvatar is True

    def test_build_caster_response_has_avatar_false_when_no_profile_pic(
        self, mock_caster_ref_without_profile_pic
    ):
        """Test hasAvatar is False when profile_pic is None."""
        response = build_caster_response(
            mock_caster_ref_without_profile_pic, base_url="/api/v1/podcasts"
        )

        assert response.hasAvatar is False

    def test_build_caster_response_avatar_url_set_when_has_avatar(
        self, mock_caster_ref_with_profile_pic
    ):
        """Test avatarUrl is set when hasAvatar is True."""
        response = build_caster_response(
            mock_caster_ref_with_profile_pic, base_url="/api/v1/podcasts"
        )

        assert response.avatarUrl == "/api/v1/podcasts/casters/references/1/avatar"

    def test_build_caster_response_avatar_url_none_when_no_avatar(
        self, mock_caster_ref_without_profile_pic
    ):
        """Test avatarUrl is None when hasAvatar is False."""
        response = build_caster_response(
            mock_caster_ref_without_profile_pic, base_url="/api/v1/podcasts"
        )

        assert response.avatarUrl is None


class TestGetCasterAvatarF105:
    """Tests for get_caster_avatar with F105 changes."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def mock_caster_with_profile_pic(self):
        """Create mock CasterRef with profile_pic."""
        caster = MagicMock(spec=CasterRef)
        caster.caster_ref_id = 1
        caster.profile_pic = "alex_sterling.png"
        return caster

    @pytest.mark.asyncio
    async def test_get_caster_avatar_returns_profile_pic_filename(
        self, mock_session, mock_caster_with_profile_pic
    ):
        """Test get_caster_avatar returns profile_pic filename."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster_with_profile_pic
        mock_session.execute.return_value = mock_result

        # Act
        with patch("app.services.caster_reference_service.get_caster_ref_by_id") as mock_get:
            mock_get.return_value = mock_caster_with_profile_pic
            result = await get_caster_avatar(mock_session, caster_ref_id=1)

        # Assert - should return filename string
        assert result == "alex_sterling.png"

    @pytest.mark.asyncio
    async def test_get_caster_avatar_returns_none_when_no_profile_pic(self, mock_session):
        """Test get_caster_avatar returns None when no profile_pic."""
        # Arrange
        caster = MagicMock(spec=CasterRef)
        caster.caster_ref_id = 1
        caster.profile_pic = None

        # Act
        with patch("app.services.caster_reference_service.get_caster_ref_by_id") as mock_get:
            mock_get.return_value = caster
            result = await get_caster_avatar(mock_session, caster_ref_id=1)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_get_caster_avatar_raises_when_not_found(self, mock_session):
        """Test get_caster_avatar raises ValueError when caster not found."""
        # Act & Assert
        with patch("app.services.caster_reference_service.get_caster_ref_by_id") as mock_get:
            mock_get.return_value = None
            with pytest.raises(ValueError, match="not found"):
                await get_caster_avatar(mock_session, caster_ref_id=999)


class TestGetCasterVoiceSampleF105:
    """Tests for get_caster_voice_sample with F105 changes."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def mock_caster_with_voice_filename(self):
        """Create mock CasterRef with voice_filename."""
        caster = MagicMock(spec=CasterRef)
        caster.caster_ref_id = 1
        caster.voice_filename = "alex_voice"
        return caster

    @pytest.mark.asyncio
    async def test_get_caster_voice_sample_reads_from_file(
        self, mock_session, mock_caster_with_voice_filename
    ):
        """Test get_caster_voice_sample reads from file system."""
        # Create mock path with read_bytes method
        mock_path = MagicMock(spec=Path)
        mock_path.suffix = ".wav"
        mock_path.read_bytes.return_value = b"voice_bytes"

        # Mock the functions
        with patch(
            "app.services.caster_reference_service.get_caster_ref_by_id"
        ) as mock_get:
            mock_get.return_value = mock_caster_with_voice_filename
            with patch(
                "app.services.caster_reference_service.get_voice_sample_path",
                return_value=mock_path,
            ):
                # Act
                voice_bytes, content_type = await get_caster_voice_sample(
                    mock_session, caster_ref_id=1
                )

        # Assert
        assert voice_bytes == b"voice_bytes"
        assert content_type == "audio/wav"

    @pytest.mark.asyncio
    async def test_get_caster_voice_sample_raises_when_no_filename(self, mock_session):
        """Test get_caster_voice_sample raises when no voice_filename."""
        # Arrange
        caster = MagicMock(spec=CasterRef)
        caster.caster_ref_id = 1
        caster.voice_filename = None

        # Act & Assert
        with patch(
            "app.services.caster_reference_service.get_caster_ref_by_id"
        ) as mock_get:
            mock_get.return_value = caster
            with pytest.raises(ValueError, match="has no voice filename"):
                await get_caster_voice_sample(mock_session, caster_ref_id=1)

    @pytest.mark.asyncio
    async def test_get_caster_voice_sample_raises_when_file_not_found(
        self, mock_session, mock_caster_with_voice_filename
    ):
        """Test get_caster_voice_sample raises when file not found."""
        # Mock get_voice_sample_path to return None (file not found)
        with patch(
            "app.services.caster_reference_service.get_caster_ref_by_id"
        ) as mock_get:
            mock_get.return_value = mock_caster_with_voice_filename
            with patch(
                "app.services.caster_reference_service.get_voice_sample_path",
                return_value=None,
            ):
                # Act & Assert
                with pytest.raises(ValueError, match="Voice sample file not found"):
                    await get_caster_voice_sample(mock_session, caster_ref_id=1)

    @pytest.mark.asyncio
    async def test_get_caster_voice_sample_mp3_content_type(
        self, mock_session, mock_caster_with_voice_filename
    ):
        """Test get_caster_voice_sample returns correct content type for mp3."""
        mock_path = MagicMock(spec=Path)
        mock_path.suffix = ".mp3"
        mock_path.read_bytes.return_value = b"mp3_bytes"

        with patch(
            "app.services.caster_reference_service.get_caster_ref_by_id"
        ) as mock_get:
            mock_get.return_value = mock_caster_with_voice_filename
            with patch(
                "app.services.caster_reference_service.get_voice_sample_path",
                return_value=mock_path,
            ):
                # Act
                _, content_type = await get_caster_voice_sample(mock_session, caster_ref_id=1)

        # Assert
        assert content_type == "audio/mpeg"

    @pytest.mark.asyncio
    async def test_get_caster_voice_sample_ogg_content_type(
        self, mock_session, mock_caster_with_voice_filename
    ):
        """Test get_caster_voice_sample returns correct content type for ogg."""
        mock_path = MagicMock(spec=Path)
        mock_path.suffix = ".ogg"
        mock_path.read_bytes.return_value = b"ogg_bytes"

        with patch(
            "app.services.caster_reference_service.get_caster_ref_by_id"
        ) as mock_get:
            mock_get.return_value = mock_caster_with_voice_filename
            with patch(
                "app.services.caster_reference_service.get_voice_sample_path",
                return_value=mock_path,
            ):
                # Act
                _, content_type = await get_caster_voice_sample(mock_session, caster_ref_id=1)

        # Assert
        assert content_type == "audio/ogg"
