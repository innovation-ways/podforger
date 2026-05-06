"""Unit tests for caster reference helper functions (DD-F004).

Tests caster reference browsing operations for the podcast wizard.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.caster_reference_service import (
    get_casters_by_content_areas,
    get_all_active_casters,
    build_caster_response,
    get_caster_ref_by_id,
    get_caster_avatar,
    get_caster_voice_sample,
    validate_casters_exist,
)
from app.models.caster_ref import CasterRef
from app.schemas.podcast_wizard import CasterReferenceResponse


class TestCasterReferenceHelperFunctions:
    """Tests for DD-F004 helper functions."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def mock_caster_ref(self):
        """Create mock CasterRef."""
        caster = MagicMock(spec=CasterRef)
        caster.caster_ref_id = 1
        caster.content_area_slug = "tech-news"
        caster.caster_name = "Tech Host"
        caster.caster_bio = "Tech expert"
        caster.personality_traits = '["analytical"]'  # JSON string format
        caster.expertise_areas = ["technology"]
        caster.voice_filename = "tech_host.wav"
        caster.language_code = "en"
        caster.is_active = True
        caster.has_avatar = True
        caster.has_voice_sample = True
        # F105: profile_pic replaces binary avatar storage
        caster.profile_pic = "tech_host_avatar.png"
        return caster

    @pytest.mark.asyncio
    async def test_get_casters_by_content_areas(self, mock_session, mock_caster_ref):
        """Test get_casters_by_content_areas returns filtered casters."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_caster_ref]
        mock_session.execute.return_value = mock_result

        # Act
        result = await get_casters_by_content_areas(mock_session, ["tech-news", "business"])

        # Assert
        assert len(result) == 1
        assert result[0].caster_name == "Tech Host"

    @pytest.mark.asyncio
    async def test_get_all_active_casters(self, mock_session, mock_caster_ref):
        """Test get_all_active_casters returns all active casters."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_caster_ref]
        mock_session.execute.return_value = mock_result

        # Act
        result = await get_all_active_casters(mock_session)

        # Assert
        assert len(result) == 1
        assert result[0].is_active is True

    def test_build_caster_response_with_media(self, mock_caster_ref):
        """Test build_caster_response builds response with media URLs."""
        # Mock has_voice_sample_file to return True
        with patch(
            "app.services.caster_reference_service.has_voice_sample_file", return_value=True
        ):
            # Act
            response = build_caster_response(mock_caster_ref, base_url="https://api.example.com")

        # Assert
        assert isinstance(response, CasterReferenceResponse)
        assert response.casterRefId == 1
        assert response.casterName == "Tech Host"
        assert response.avatarUrl == "https://api.example.com/casters/references/1/avatar"
        assert (
            response.voiceSampleUrl == "https://api.example.com/casters/references/1/voice-sample"
        )

    def test_build_caster_response_without_media(self, mock_caster_ref):
        """Test build_caster_response handles missing media."""
        # Arrange
        mock_caster_ref.has_avatar = False
        mock_caster_ref.has_voice_sample = False

        # Act
        response = build_caster_response(mock_caster_ref, base_url="https://api.example.com")

        # Assert
        assert response.avatarUrl is None
        assert response.voiceSampleUrl is None

    @pytest.mark.asyncio
    async def test_get_caster_ref_by_id_returns_caster(self, mock_session, mock_caster_ref):
        """Test get_caster_ref_by_id returns caster."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster_ref
        mock_session.execute.return_value = mock_result

        # Act
        result = await get_caster_ref_by_id(mock_session, caster_ref_id=1)

        # Assert
        assert result == mock_caster_ref

    @pytest.mark.asyncio
    async def test_get_caster_ref_by_id_returns_none_when_not_found(self, mock_session):
        """Test get_caster_ref_by_id returns None when not found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        result = await get_caster_ref_by_id(mock_session, caster_ref_id=999)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_get_caster_avatar_returns_profile_pic(self, mock_session, mock_caster_ref):
        """Test get_caster_avatar returns profile_pic filename.

        F105: get_caster_avatar now returns profile_pic filename (str | None)
        instead of binary avatar data.
        """
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster_ref
        mock_session.execute.return_value = mock_result

        # Act
        profile_pic = await get_caster_avatar(mock_session, caster_ref_id=1)

        # Assert
        assert profile_pic == "tech_host_avatar.png"

    @pytest.mark.asyncio
    async def test_get_caster_avatar_raises_for_not_found(self, mock_session):
        """Test get_caster_avatar raises ValueError when caster not found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="not found"):
            await get_caster_avatar(mock_session, caster_ref_id=999)

    @pytest.mark.asyncio
    async def test_get_caster_avatar_returns_none_when_no_profile_pic(
        self, mock_session, mock_caster_ref
    ):
        """Test get_caster_avatar returns None when no profile_pic.

        F105: get_caster_avatar returns None instead of raising when
        profile_pic is not set, allowing API to fall back to default avatar.
        """
        # Arrange
        mock_caster_ref.profile_pic = None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster_ref
        mock_session.execute.return_value = mock_result

        # Act
        result = await get_caster_avatar(mock_session, caster_ref_id=1)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_get_caster_voice_sample_returns_bytes(self, mock_session, mock_caster_ref):
        """Test get_caster_voice_sample returns voice sample bytes."""
        from pathlib import Path

        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster_ref
        mock_session.execute.return_value = mock_result

        # Mock the voice sample path and file content
        mock_path = MagicMock(spec=Path)
        mock_path.suffix = ".wav"
        mock_path.read_bytes.return_value = b"voice_bytes"

        with patch(
            "app.services.caster_reference_service.get_voice_sample_path", return_value=mock_path
        ):
            # Act
            voice_bytes, content_type = await get_caster_voice_sample(mock_session, caster_ref_id=1)

        # Assert
        assert voice_bytes == b"voice_bytes"
        assert content_type == "audio/wav"

    @pytest.mark.asyncio
    async def test_get_caster_voice_sample_raises_for_not_found(self, mock_session):
        """Test get_caster_voice_sample raises ValueError when not found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="not found"):
            await get_caster_voice_sample(mock_session, caster_ref_id=999)

    @pytest.mark.asyncio
    async def test_get_caster_voice_sample_raises_for_no_voice_filename(
        self, mock_session, mock_caster_ref
    ):
        """Test get_caster_voice_sample raises ValueError when no voice_filename.

        F105: get_caster_voice_sample now reads from filesystem based on voice_filename.
        If voice_filename is not set, it raises ValueError.
        """
        # Arrange
        mock_caster_ref.voice_filename = None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster_ref
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="has no voice filename"):
            await get_caster_voice_sample(mock_session, caster_ref_id=1)

    @pytest.mark.asyncio
    async def test_validate_casters_exist_returns_true_when_all_exist(self, mock_session):
        """Test validate_casters_exist returns True when all casters exist."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar.return_value = 3  # All 3 casters exist
        mock_session.execute.return_value = mock_result

        # Act
        result = await validate_casters_exist(mock_session, [1, 2, 3])

        # Assert
        assert result is True

    @pytest.mark.asyncio
    async def test_validate_casters_exist_returns_false_when_some_missing(self, mock_session):
        """Test validate_casters_exist returns False when some casters missing."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar.return_value = 2  # Only 2 of 3 exist
        mock_session.execute.return_value = mock_result

        # Act
        result = await validate_casters_exist(mock_session, [1, 2, 999])

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_validate_casters_exist_handles_empty_list(self, mock_session):
        """Test validate_casters_exist handles empty list."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar.return_value = 0
        mock_session.execute.return_value = mock_result

        # Act
        result = await validate_casters_exist(mock_session, [])

        # Assert
        assert result is True  # 0 == 0
