"""Unit tests for CasterReferenceService.

Tests caster reference browsing and DD-F004 helper functions.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timezone

from app.services.caster_reference_service import (
    CasterReferenceService,
    get_casters_by_content_areas,
    get_all_active_casters,
    build_caster_response,
    get_caster_ref_by_id,
    get_caster_avatar,
    get_caster_voice_sample,
    validate_casters_exist,
)
from app.models.caster_reference import CasterReference
from app.models.caster_ref import CasterRef
from app.schemas.podcast_wizard import CasterReferenceResponse


class TestCasterReferenceService:
    """Tests for CasterReferenceService."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def mock_caster_reference(self):
        """Create mock CasterReference."""
        caster = MagicMock(spec=CasterReference)
        caster.caster_ref_id = 1
        caster.caster_name = "Alex Host"
        caster.voice_provider = "vibevoice"
        caster.voice_model = "v1"
        caster.voice_filename = "alex_host.wav"
        caster.personality_traits = ["enthusiastic", "analytical"]
        caster.speaking_style = "conversational"
        caster.bio = "Professional podcast host"
        caster.gender = "male"
        caster.age_range = "30-40"
        caster.accent = "neutral"
        caster.language = "en"
        caster.is_active = True
        caster.created_at = datetime.now(timezone.utc)
        caster.updated_at = datetime.now(timezone.utc)
        return caster

    @pytest.fixture
    def service(self, mock_session):
        """Create CasterReferenceService instance."""
        return CasterReferenceService(mock_session)

    @pytest.mark.asyncio
    async def test_list_caster_references_returns_paginated_results(
        self, service, mock_session, mock_caster_reference
    ):
        """Test list_caster_references returns paginated results."""
        # Arrange
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1

        mock_list_result = MagicMock()
        mock_list_result.scalars.return_value.all.return_value = [mock_caster_reference]

        mock_session.execute.side_effect = [mock_count_result, mock_list_result]

        # Act
        result = await service.list_caster_references(limit=50, offset=0)

        # Assert
        assert result["total"] == 1
        assert len(result["items"]) == 1
        assert result["items"][0]["caster_name"] == "Alex Host"

    @pytest.mark.asyncio
    async def test_list_caster_references_filters_by_active(
        self, service, mock_session, mock_caster_reference
    ):
        """Test list_caster_references filters by active_only."""
        # Arrange
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1

        mock_list_result = MagicMock()
        mock_list_result.scalars.return_value.all.return_value = [mock_caster_reference]

        mock_session.execute.side_effect = [mock_count_result, mock_list_result]

        # Act
        result = await service.list_caster_references(active_only=True)

        # Assert
        assert result["total"] == 1

    @pytest.mark.asyncio
    async def test_list_caster_references_filters_by_language(
        self, service, mock_session, mock_caster_reference
    ):
        """Test list_caster_references filters by language."""
        # Arrange
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1

        mock_list_result = MagicMock()
        mock_list_result.scalars.return_value.all.return_value = [mock_caster_reference]

        mock_session.execute.side_effect = [mock_count_result, mock_list_result]

        # Act
        result = await service.list_caster_references(language="en")

        # Assert
        assert result["total"] == 1

    @pytest.mark.asyncio
    async def test_list_caster_references_filters_by_voice_provider(
        self, service, mock_session, mock_caster_reference
    ):
        """Test list_caster_references filters by voice_provider."""
        # Arrange
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1

        mock_list_result = MagicMock()
        mock_list_result.scalars.return_value.all.return_value = [mock_caster_reference]

        mock_session.execute.side_effect = [mock_count_result, mock_list_result]

        # Act
        result = await service.list_caster_references(voice_provider="vibevoice")

        # Assert
        assert result["total"] == 1

    @pytest.mark.asyncio
    async def test_list_caster_references_filters_by_gender(
        self, service, mock_session, mock_caster_reference
    ):
        """Test list_caster_references filters by gender."""
        # Arrange
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1

        mock_list_result = MagicMock()
        mock_list_result.scalars.return_value.all.return_value = [mock_caster_reference]

        mock_session.execute.side_effect = [mock_count_result, mock_list_result]

        # Act
        result = await service.list_caster_references(gender="male")

        # Assert
        assert result["total"] == 1

    @pytest.mark.asyncio
    async def test_list_caster_references_filters_by_accent(
        self, service, mock_session, mock_caster_reference
    ):
        """Test list_caster_references filters by accent."""
        # Arrange
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1

        mock_list_result = MagicMock()
        mock_list_result.scalars.return_value.all.return_value = [mock_caster_reference]

        mock_session.execute.side_effect = [mock_count_result, mock_list_result]

        # Act
        result = await service.list_caster_references(accent="neutral")

        # Assert
        assert result["total"] == 1

    @pytest.mark.asyncio
    async def test_list_caster_references_returns_empty_when_no_casters(
        self, service, mock_session
    ):
        """Test list_caster_references returns empty list when no casters."""
        # Arrange
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 0

        mock_list_result = MagicMock()
        mock_list_result.scalars.return_value.all.return_value = []

        mock_session.execute.side_effect = [mock_count_result, mock_list_result]

        # Act
        result = await service.list_caster_references()

        # Assert
        assert result["total"] == 0
        assert result["items"] == []

    @pytest.mark.asyncio
    async def test_get_caster_reference_returns_caster(
        self, service, mock_session, mock_caster_reference
    ):
        """Test get_caster_reference returns caster by ID."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster_reference
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.get_caster_reference(caster_ref_id=1)

        # Assert
        assert result is not None
        assert result["caster_ref_id"] == 1
        assert result["caster_name"] == "Alex Host"

    @pytest.mark.asyncio
    async def test_get_caster_reference_returns_none_when_not_found(
        self, service, mock_session
    ):
        """Test get_caster_reference returns None when not found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.get_caster_reference(caster_ref_id=999)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_search_caster_references_returns_matches(
        self, service, mock_session, mock_caster_reference
    ):
        """Test search_caster_references returns matching casters."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_caster_reference]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.search_caster_references(search="Alex")

        # Assert
        assert len(result) == 1
        assert result[0]["caster_name"] == "Alex Host"

    @pytest.mark.asyncio
    async def test_search_caster_references_returns_empty_for_no_matches(
        self, service, mock_session
    ):
        """Test search_caster_references returns empty for no matches."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.search_caster_references(search="NonexistentName")

        # Assert
        assert result == []

    @pytest.mark.asyncio
    async def test_get_caster_statistics_returns_aggregated_stats(
        self, service, mock_session
    ):
        """Test get_caster_statistics returns aggregated statistics."""
        # Arrange
        mock_total = MagicMock()
        mock_total.scalar.return_value = 10

        mock_active = MagicMock()
        mock_active.scalar.return_value = 8

        mock_languages = MagicMock()
        mock_languages.all.return_value = [("en",), ("es",), ("de",)]

        mock_providers = MagicMock()
        mock_providers.all.return_value = [("vibevoice",), ("edge-tts",)]

        mock_session.execute.side_effect = [
            mock_total,
            mock_active,
            mock_languages,
            mock_providers,
        ]

        # Act
        result = await service.get_caster_statistics()

        # Assert
        assert result["total_casters"] == 10
        assert result["active_casters"] == 8
        assert len(result["languages"]) == 3
        assert len(result["voice_providers"]) == 2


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
        caster.avatar = b"avatar_bytes"
        caster.avatar_content_type = "image/png"
        caster.voice_sample = b"voice_bytes"
        caster.voice_sample_content_type = "audio/wav"
        return caster

    @pytest.mark.asyncio
    async def test_get_casters_by_content_areas(self, mock_session, mock_caster_ref):
        """Test get_casters_by_content_areas returns filtered casters."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_caster_ref]
        mock_session.execute.return_value = mock_result

        # Act
        result = await get_casters_by_content_areas(
            mock_session, ["tech-news", "business"]
        )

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
        # Act
        response = build_caster_response(
            mock_caster_ref, base_url="https://api.example.com"
        )

        # Assert
        assert isinstance(response, CasterReferenceResponse)
        assert response.casterRefId == 1
        assert response.casterName == "Tech Host"
        assert response.avatarUrl == "https://api.example.com/casters/references/1/avatar"
        assert response.voiceSampleUrl == "https://api.example.com/casters/references/1/voice-sample"

    def test_build_caster_response_without_media(self, mock_caster_ref):
        """Test build_caster_response handles missing media."""
        # Arrange
        mock_caster_ref.has_avatar = False
        mock_caster_ref.has_voice_sample = False

        # Act
        response = build_caster_response(
            mock_caster_ref, base_url="https://api.example.com"
        )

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
    async def test_get_caster_avatar_returns_bytes(self, mock_session, mock_caster_ref):
        """Test get_caster_avatar returns avatar bytes."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster_ref
        mock_session.execute.return_value = mock_result

        # Act
        avatar_bytes, content_type = await get_caster_avatar(mock_session, caster_ref_id=1)

        # Assert
        assert avatar_bytes == b"avatar_bytes"
        assert content_type == "image/png"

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
    async def test_get_caster_avatar_raises_for_no_avatar(
        self, mock_session, mock_caster_ref
    ):
        """Test get_caster_avatar raises ValueError when no avatar."""
        # Arrange
        mock_caster_ref.avatar = None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster_ref
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="has no avatar"):
            await get_caster_avatar(mock_session, caster_ref_id=1)

    @pytest.mark.asyncio
    async def test_get_caster_voice_sample_returns_bytes(
        self, mock_session, mock_caster_ref
    ):
        """Test get_caster_voice_sample returns voice sample bytes."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster_ref
        mock_session.execute.return_value = mock_result

        # Act
        voice_bytes, content_type = await get_caster_voice_sample(
            mock_session, caster_ref_id=1
        )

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
    async def test_get_caster_voice_sample_raises_for_no_sample(
        self, mock_session, mock_caster_ref
    ):
        """Test get_caster_voice_sample raises ValueError when no sample."""
        # Arrange
        mock_caster_ref.voice_sample = None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster_ref
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="has no voice sample"):
            await get_caster_voice_sample(mock_session, caster_ref_id=1)

    @pytest.mark.asyncio
    async def test_validate_casters_exist_returns_true_when_all_exist(
        self, mock_session
    ):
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
    async def test_validate_casters_exist_returns_false_when_some_missing(
        self, mock_session
    ):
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
