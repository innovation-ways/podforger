"""Unit tests for CasterService.

Tests CRUD operations for podcast casters with voice file management.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

from app.services.caster_service import CasterService
from app.models.caster import Caster
from app.models.caster_ref import CasterRef


class TestCasterService:
    """Tests for CasterService."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        session.get = AsyncMock()
        session.add = MagicMock()
        session.commit = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.fixture
    def mock_voice_service(self):
        """Create mock VoiceFileService."""
        service = AsyncMock()
        service.upload_voice_file = AsyncMock(return_value="uploaded_voice.wav")
        service.delete_voice_file = AsyncMock()
        return service

    @pytest.fixture
    def mock_voice_file(self):
        """Create mock UploadFile."""
        file = MagicMock()
        file.filename = "voice.wav"
        file.content_type = "audio/wav"
        return file

    @pytest.fixture
    def mock_caster(self):
        """Create mock Caster."""
        caster = MagicMock(spec=Caster)
        caster.caster_id = 1
        caster.caster_name = "Test Host"
        caster.caster_bio = "Test bio"
        caster.role = "host"
        caster.voice_filename = "test_voice.wav"
        caster.language_code = "en"
        caster.personality_traits = {"traits": ["enthusiastic"]}  # JSONB (dict)
        caster.expertise_areas = ["technology"]
        caster.is_active = True
        caster.caster_ref_id = 1
        return caster

    @pytest.fixture
    def service(self, mock_session, mock_voice_service):
        """Create CasterService instance."""
        return CasterService(mock_session, mock_voice_service)

    @pytest.mark.asyncio
    async def test_create_caster_success(self, service, mock_session, mock_voice_file):
        """Test create_caster creates caster with voice file."""
        # Arrange
        mock_session.refresh = AsyncMock()

        # Act
        result = await service.create_caster(
            caster_name="New Host",
            caster_bio="Host biography",
            role="host",
            voice_file=mock_voice_file,
            language_code="en",
            personality_traits={"traits": ["analytical"]},
            expertise_areas=["tech"],
        )

        # Assert
        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_caster_invalid_role_raises_error(self, service, mock_voice_file):
        """Test create_caster raises error for invalid role."""
        # Act & Assert
        with pytest.raises(ValueError, match="Invalid role"):
            await service.create_caster(
                caster_name="Test",
                caster_bio="Bio",
                role="invalid_role",
                voice_file=mock_voice_file,
            )

    @pytest.mark.asyncio
    async def test_create_caster_invalid_language_code_raises_error(self, service, mock_voice_file):
        """Test create_caster raises error for invalid language code."""
        # Act & Assert - language code too long
        with pytest.raises(ValueError, match="Invalid language code"):
            await service.create_caster(
                caster_name="Test",
                caster_bio="Bio",
                role="host",
                voice_file=mock_voice_file,
                language_code="english",  # Should be "en"
            )

    @pytest.mark.asyncio
    async def test_create_caster_invalid_language_code_type_raises_error(
        self, service, mock_voice_file
    ):
        """Test create_caster raises error for non-string language code."""
        # Act & Assert - language code not a string
        with pytest.raises(ValueError, match="Invalid language code"):
            await service.create_caster(
                caster_name="Test",
                caster_bio="Bio",
                role="host",
                voice_file=mock_voice_file,
                language_code=123,  # Should be string
            )

    @pytest.mark.asyncio
    async def test_get_caster_returns_caster(self, service, mock_session, mock_caster):
        """Test get_caster returns caster by ID."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.get_caster(caster_id=1)

        # Assert
        assert result == mock_caster

    @pytest.mark.asyncio
    async def test_get_caster_returns_none_when_not_found(self, service, mock_session):
        """Test get_caster returns None when not found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.get_caster(caster_id=999)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_update_caster_success(self, service, mock_session, mock_caster):
        """Test update_caster updates caster fields."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.update_caster(
            caster_id=1,
            caster_name="Updated Name",
            caster_bio="Updated bio",
        )

        # Assert
        assert mock_caster.caster_name == "Updated Name"
        assert mock_caster.caster_bio == "Updated bio"
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_caster_not_found_raises_error(self, service, mock_session):
        """Test update_caster raises error when caster not found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="not found"):
            await service.update_caster(caster_id=999, caster_name="New Name")

    @pytest.mark.asyncio
    async def test_update_caster_invalid_role_raises_error(
        self, service, mock_session, mock_caster
    ):
        """Test update_caster raises error for invalid role."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid role"):
            await service.update_caster(caster_id=1, role="invalid")

    @pytest.mark.asyncio
    async def test_update_caster_invalid_language_code_raises_error(
        self, service, mock_session, mock_caster
    ):
        """Test update_caster raises error for invalid language code."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid language code"):
            await service.update_caster(caster_id=1, language_code="english")

    @pytest.mark.asyncio
    async def test_update_caster_replaces_voice_file(
        self, service, mock_session, mock_caster, mock_voice_file, mock_voice_service
    ):
        """Test update_caster replaces voice file."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.update_caster(caster_id=1, voice_file=mock_voice_file)

        # Assert
        mock_voice_service.delete_voice_file.assert_called_once_with("test_voice.wav")
        mock_voice_service.upload_voice_file.assert_called_once()
        assert mock_caster.voice_filename == "uploaded_voice.wav"

    @pytest.mark.asyncio
    async def test_update_caster_handles_voice_delete_failure(
        self, service, mock_session, mock_caster, mock_voice_file, mock_voice_service
    ):
        """Test update_caster handles voice file delete failure gracefully."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster
        mock_session.execute.return_value = mock_result

        mock_voice_service.delete_voice_file.side_effect = Exception("Delete failed")

        # Act - should not raise, logs warning instead
        result = await service.update_caster(caster_id=1, voice_file=mock_voice_file)

        # Assert - still uploads new file
        mock_voice_service.upload_voice_file.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_caster_updates_personality_traits(
        self, service, mock_session, mock_caster
    ):
        """Test update_caster updates personality traits."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster
        mock_session.execute.return_value = mock_result

        new_traits = {"traits": ["analytical", "technical"]}

        # Act
        await service.update_caster(caster_id=1, personality_traits=new_traits)

        # Assert - personality_traits is stored as native dict (JSONB)
        assert mock_caster.personality_traits == new_traits

    @pytest.mark.asyncio
    async def test_update_caster_updates_expertise_areas(self, service, mock_session, mock_caster):
        """Test update_caster updates expertise areas."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster
        mock_session.execute.return_value = mock_result

        # Act
        await service.update_caster(caster_id=1, expertise_areas=["AI", "ML"])

        # Assert
        assert mock_caster.expertise_areas == ["AI", "ML"]

    @pytest.mark.asyncio
    async def test_delete_caster_soft_deletes(self, service, mock_session, mock_caster):
        """Test delete_caster soft deletes by setting is_active=False."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster
        mock_session.execute.return_value = mock_result

        # Act
        await service.delete_caster(caster_id=1)

        # Assert
        assert mock_caster.is_active is False
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_caster_not_found_raises_error(self, service, mock_session):
        """Test delete_caster raises error when caster not found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="not found"):
            await service.delete_caster(caster_id=999)

    @pytest.mark.asyncio
    async def test_list_casters_returns_paginated_results(self, service, mock_session, mock_caster):
        """Test list_casters returns paginated results."""
        # Arrange
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1

        mock_list_result = MagicMock()
        mock_list_result.scalars.return_value.all.return_value = [mock_caster]

        mock_session.execute.side_effect = [mock_count_result, mock_list_result]

        # Act
        result = await service.list_casters(page=1, page_size=20)

        # Assert
        assert result["total_count"] == 1
        assert result["page"] == 1
        assert result["page_size"] == 20
        assert len(result["items"]) == 1

    @pytest.mark.asyncio
    async def test_list_casters_filters_by_is_active(self, service, mock_session, mock_caster):
        """Test list_casters filters by is_active."""
        # Arrange
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1

        mock_list_result = MagicMock()
        mock_list_result.scalars.return_value.all.return_value = [mock_caster]

        mock_session.execute.side_effect = [mock_count_result, mock_list_result]

        # Act
        result = await service.list_casters(is_active=True)

        # Assert
        assert result["total_count"] == 1

    @pytest.mark.asyncio
    async def test_list_casters_filters_by_role(self, service, mock_session, mock_caster):
        """Test list_casters filters by role."""
        # Arrange
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1

        mock_list_result = MagicMock()
        mock_list_result.scalars.return_value.all.return_value = [mock_caster]

        mock_session.execute.side_effect = [mock_count_result, mock_list_result]

        # Act
        result = await service.list_casters(role="host")

        # Assert
        assert result["total_count"] == 1

    @pytest.mark.asyncio
    async def test_list_casters_filters_by_language_code(self, service, mock_session, mock_caster):
        """Test list_casters filters by language_code."""
        # Arrange
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1

        mock_list_result = MagicMock()
        mock_list_result.scalars.return_value.all.return_value = [mock_caster]

        mock_session.execute.side_effect = [mock_count_result, mock_list_result]

        # Act
        result = await service.list_casters(language_code="en")

        # Assert
        assert result["total_count"] == 1

    @pytest.mark.asyncio
    async def test_list_casters_invalid_role_filter_raises_error(self, service, mock_session):
        """Test list_casters raises error for invalid role filter."""
        # Act & Assert
        with pytest.raises(ValueError, match="Invalid role filter"):
            await service.list_casters(role="invalid")

    @pytest.mark.asyncio
    async def test_list_casters_pagination_offset(self, service, mock_session):
        """Test list_casters calculates correct offset for pagination."""
        # Arrange
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 50

        mock_list_result = MagicMock()
        mock_list_result.scalars.return_value.all.return_value = []

        mock_session.execute.side_effect = [mock_count_result, mock_list_result]

        # Act
        result = await service.list_casters(page=3, page_size=10)

        # Assert - page 3 with size 10 = offset 20
        assert result["page"] == 3
        assert result["page_size"] == 10

    @pytest.mark.asyncio
    async def test_get_voice_sample_success(self, service, mock_session, mock_caster):
        """Test get_voice_sample returns voice sample bytes from filesystem (F105)."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster
        mock_session.execute.return_value = mock_result

        # Mock CasterRef with voice_filename (F105: no longer binary)
        mock_caster_ref = MagicMock(spec=CasterRef)
        mock_caster_ref.voice_filename = "test_voice"

        mock_ref_result = MagicMock()
        mock_ref_result.scalar_one_or_none.return_value = mock_caster_ref

        mock_session.execute.side_effect = [mock_result, mock_ref_result]

        # F105: Mock the filesystem access
        mock_path = MagicMock()
        mock_path.suffix = ".wav"
        mock_path.read_bytes.return_value = b"voice_sample_bytes"

        with patch(
            "app.services.caster_reference_service.get_voice_sample_path",
            return_value=mock_path,
        ):
            # Act
            voice_bytes, content_type = await service.get_voice_sample(caster_id=1)

        # Assert
        assert voice_bytes == b"voice_sample_bytes"
        assert content_type == "audio/wav"

    @pytest.mark.asyncio
    async def test_get_voice_sample_caster_not_found_raises_error(self, service, mock_session):
        """Test get_voice_sample raises error when caster not found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="not found"):
            await service.get_voice_sample(caster_id=999)

    @pytest.mark.asyncio
    async def test_get_voice_sample_no_caster_ref_raises_error(
        self, service, mock_session, mock_caster
    ):
        """Test get_voice_sample raises error when no caster_ref_id."""
        # Arrange
        mock_caster.caster_ref_id = None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="not available"):
            await service.get_voice_sample(caster_id=1)

    @pytest.mark.asyncio
    async def test_get_voice_sample_no_voice_filename_raises_error(
        self, service, mock_session, mock_caster
    ):
        """Test get_voice_sample raises error when caster_ref has no voice_filename (F105)."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster

        # F105: voice_filename is None (no voice file configured)
        mock_caster_ref = MagicMock(spec=CasterRef)
        mock_caster_ref.voice_filename = None

        mock_ref_result = MagicMock()
        mock_ref_result.scalar_one_or_none.return_value = mock_caster_ref

        mock_session.execute.side_effect = [mock_result, mock_ref_result]

        # Act & Assert
        with pytest.raises(ValueError, match="not available"):
            await service.get_voice_sample(caster_id=1)

    @pytest.mark.asyncio
    async def test_get_voice_sample_file_not_found_raises_error(
        self, service, mock_session, mock_caster
    ):
        """Test get_voice_sample raises error when voice file doesn't exist on disk (F105)."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster

        # F105: voice_filename exists but file not on disk
        mock_caster_ref = MagicMock(spec=CasterRef)
        mock_caster_ref.voice_filename = "nonexistent_voice"

        mock_ref_result = MagicMock()
        mock_ref_result.scalar_one_or_none.return_value = mock_caster_ref

        mock_session.execute.side_effect = [mock_result, mock_ref_result]

        # F105: Mock get_voice_sample_path returning None (file not found)
        with patch(
            "app.services.caster_reference_service.get_voice_sample_path",
            return_value=None,
        ):
            # Act & Assert
            with pytest.raises(ValueError, match="not found"):
                await service.get_voice_sample(caster_id=1)

    @pytest.mark.asyncio
    async def test_get_voice_sample_caster_ref_not_found_raises_error(
        self, service, mock_session, mock_caster
    ):
        """Test get_voice_sample raises error when caster_ref not found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster

        mock_ref_result = MagicMock()
        mock_ref_result.scalar_one_or_none.return_value = None

        mock_session.execute.side_effect = [mock_result, mock_ref_result]

        # Act & Assert
        with pytest.raises(ValueError, match="not available"):
            await service.get_voice_sample(caster_id=1)

    @pytest.mark.asyncio
    async def test_create_caster_with_default_values(self, service, mock_session, mock_voice_file):
        """Test create_caster uses default values correctly."""
        # Arrange
        mock_session.refresh = AsyncMock()

        # Act
        await service.create_caster(
            caster_name="Host",
            caster_bio="Bio",
            role="guest",
            voice_file=mock_voice_file,
        )

        # Assert - should use defaults for language_code, personality_traits, expertise_areas
        mock_session.add.assert_called_once()
        added_caster = mock_session.add.call_args[0][0]
        assert added_caster.language_code == "en"
        assert added_caster.personality_traits is None  # None when not provided
        assert added_caster.expertise_areas == []
        assert added_caster.voice_filename == "uploaded_voice.wav"
