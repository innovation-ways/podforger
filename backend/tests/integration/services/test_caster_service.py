"""
Unit tests for Caster Service.

Tests caster CRUD operations with voice file management.
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch
from io import BytesIO
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
async def db_session():
    """Create mock database session."""
    session = AsyncMock(spec=AsyncSession)
    session.add = Mock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.execute = AsyncMock()
    return session


@pytest.fixture
def voice_service():
    """Create mock voice file service."""
    service = Mock()
    service.upload_voice_file = AsyncMock(return_value="voices/test_caster_123.wav")
    service.delete_voice_file = AsyncMock()
    return service


@pytest.fixture
def caster_service(db_session, voice_service):
    """Create CasterService instance."""
    from app.services.caster_service import CasterService
    return CasterService(db_session, voice_service)


@pytest.fixture
def valid_wav_file():
    """Create valid WAV file upload."""
    content = b"RIFF" + b"0" * 1000
    file = UploadFile(
        file=BytesIO(content),
        filename="test.wav",
    )
    # Mock content_type property
    type(file).content_type = property(lambda self: "audio/wav")
    return file


class TestCasterCreate:
    """Test caster creation."""

    @pytest.mark.asyncio
    async def test_create_caster_success(
        self, caster_service, db_session, voice_service, valid_wav_file
    ):
        """Should create caster with valid data and voice file."""
        # Arrange
        caster_name = "Test Caster"
        caster_bio = "Expert in technology"
        role = "host"
        language_code = "en"

        # Mock Caster model
        with patch("app.services.caster_service.Caster") as MockCaster:
            mock_instance = Mock()
            mock_instance.caster_id = 1
            MockCaster.return_value = mock_instance

            # Act
            result = await caster_service.create_caster(
                caster_name=caster_name,
                caster_bio=caster_bio,
                role=role,
                voice_file=valid_wav_file,
                language_code=language_code
            )

            # Assert
            voice_service.upload_voice_file.assert_called_once_with(
                valid_wav_file, caster_name
            )
            MockCaster.assert_called_once()
            call_args = MockCaster.call_args[1]
            assert call_args["caster_name"] == caster_name
            assert call_args["caster_bio"] == caster_bio
            assert call_args["role"] == role
            assert call_args["voice_file"] == "voices/test_caster_123.wav"
            assert call_args["language_code"] == language_code
            assert call_args["is_active"] is True
            db_session.add.assert_called_once()
            db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_caster_invalid_role(
        self, caster_service, valid_wav_file
    ):
        """Should reject invalid role."""
        # Arrange
        caster_name = "Test Caster"
        caster_bio = "Expert"
        role = "invalid_role"

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid role: invalid_role. Must be 'host' or 'guest'"):
            await caster_service.create_caster(
                caster_name=caster_name,
                caster_bio=caster_bio,
                role=role,
                voice_file=valid_wav_file
            )

    @pytest.mark.asyncio
    async def test_create_caster_invalid_language_code(
        self, caster_service, valid_wav_file
    ):
        """Should reject invalid language code."""
        # Arrange
        caster_name = "Test Caster"
        caster_bio = "Expert"
        role = "host"
        language_code = "english"  # Should be 2-letter ISO code

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid language code"):
            await caster_service.create_caster(
                caster_name=caster_name,
                caster_bio=caster_bio,
                role=role,
                voice_file=valid_wav_file,
                language_code=language_code
            )

    @pytest.mark.asyncio
    async def test_create_caster_with_personality_traits(
        self, caster_service, db_session, voice_service, valid_wav_file
    ):
        """Should create caster with personality traits."""
        # Arrange
        caster_name = "Test Caster"
        caster_bio = "Expert"
        role = "host"
        personality_traits = {"tone": "professional", "humor": "light"}
        expertise_areas = ["technology", "AI"]

        with patch("app.services.caster_service.Caster") as MockCaster:
            mock_instance = Mock()
            MockCaster.return_value = mock_instance

            # Act
            await caster_service.create_caster(
                caster_name=caster_name,
                caster_bio=caster_bio,
                role=role,
                voice_file=valid_wav_file,
                personality_traits=personality_traits,
                expertise_areas=expertise_areas
            )

            # Assert
            call_args = MockCaster.call_args[1]
            assert call_args["personality_traits"] == str(personality_traits)  # Stored as Text
            assert call_args["expertise_areas"] == expertise_areas


class TestCasterRead:
    """Test caster retrieval."""

    @pytest.mark.asyncio
    async def test_get_caster_found(self, caster_service, db_session):
        """Should retrieve caster by ID."""
        # Arrange
        caster_id = 1
        mock_caster = Mock()
        mock_caster.caster_id = caster_id

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_caster)
        db_session.execute.return_value = mock_result

        # Act
        result = await caster_service.get_caster(caster_id)

        # Assert
        assert result == mock_caster
        db_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_caster_not_found(self, caster_service, db_session):
        """Should return None when caster not found."""
        # Arrange
        caster_id = 999

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=None)
        db_session.execute.return_value = mock_result

        # Act
        result = await caster_service.get_caster(caster_id)

        # Assert
        assert result is None


class TestCasterUpdate:
    """Test caster updates."""

    @pytest.mark.asyncio
    async def test_update_caster_basic_fields(self, caster_service, db_session):
        """Should update caster basic fields."""
        # Arrange
        caster_id = 1
        mock_caster = Mock()
        mock_caster.caster_id = caster_id

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_caster)
        db_session.execute.return_value = mock_result

        new_name = "Updated Caster"
        new_bio = "Updated bio"

        # Act
        result = await caster_service.update_caster(
            caster_id=caster_id,
            caster_name=new_name,
            caster_bio=new_bio
        )

        # Assert
        assert mock_caster.caster_name == new_name
        assert mock_caster.caster_bio == new_bio
        db_session.commit.assert_called_once()
        db_session.refresh.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_caster_voice_file(
        self, caster_service, db_session, voice_service, valid_wav_file
    ):
        """Should replace voice file when provided."""
        # Arrange
        caster_id = 1
        mock_caster = Mock()
        mock_caster.caster_id = caster_id
        mock_caster.caster_name = "Test Caster"
        mock_caster.voice_file = "voices/old_file.wav"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_caster)
        db_session.execute.return_value = mock_result

        # Act
        await caster_service.update_caster(
            caster_id=caster_id,
            voice_file=valid_wav_file
        )

        # Assert
        voice_service.delete_voice_file.assert_called_once_with("voices/old_file.wav")
        voice_service.upload_voice_file.assert_called_once()
        assert mock_caster.voice_file == "voices/test_caster_123.wav"

    @pytest.mark.asyncio
    async def test_update_caster_not_found(self, caster_service, db_session):
        """Should raise error when caster not found."""
        # Arrange
        caster_id = 999

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=None)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Caster 999 not found"):
            await caster_service.update_caster(
                caster_id=caster_id,
                caster_name="New Name"
            )

    @pytest.mark.asyncio
    async def test_update_caster_invalid_role(self, caster_service, db_session):
        """Should reject invalid role in update."""
        # Arrange
        caster_id = 1
        mock_caster = Mock()

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_caster)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid role"):
            await caster_service.update_caster(
                caster_id=caster_id,
                role="invalid_role"
            )


class TestCasterDelete:
    """Test caster deletion (soft delete)."""

    @pytest.mark.asyncio
    async def test_delete_caster_success(self, caster_service, db_session):
        """Should soft delete caster (set is_active=false)."""
        # Arrange
        caster_id = 1
        mock_caster = Mock()
        mock_caster.caster_id = caster_id
        mock_caster.is_active = True

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_caster)
        db_session.execute.return_value = mock_result

        # Act
        await caster_service.delete_caster(caster_id)

        # Assert
        assert mock_caster.is_active is False
        db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_caster_not_found(self, caster_service, db_session):
        """Should raise error when caster not found."""
        # Arrange
        caster_id = 999

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=None)
        db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Caster 999 not found"):
            await caster_service.delete_caster(caster_id)


class TestCasterList:
    """Test caster listing with filtering."""

    @pytest.mark.asyncio
    async def test_list_casters_default_pagination(self, caster_service, db_session):
        """Should list casters with default pagination."""
        # Arrange
        mock_casters = [Mock(), Mock()]

        count_result = Mock()
        count_result.scalar = Mock(return_value=2)

        list_result = Mock()
        list_result.scalars = Mock(return_value=Mock(all=Mock(return_value=mock_casters)))

        db_session.execute.side_effect = [count_result, list_result]

        # Act
        result = await caster_service.list_casters(page=1, page_size=20)

        # Assert
        assert result["items"] == mock_casters
        assert result["total_count"] == 2
        assert result["page"] == 1
        assert result["page_size"] == 20

    @pytest.mark.asyncio
    async def test_list_casters_filter_by_role(self, caster_service, db_session):
        """Should filter casters by role."""
        # Arrange
        mock_casters = [Mock()]

        count_result = Mock()
        count_result.scalar = Mock(return_value=1)

        list_result = Mock()
        list_result.scalars = Mock(return_value=Mock(all=Mock(return_value=mock_casters)))

        db_session.execute.side_effect = [count_result, list_result]

        # Act
        result = await caster_service.list_casters(role="host")

        # Assert
        assert result["total_count"] == 1

    @pytest.mark.asyncio
    async def test_list_casters_filter_by_language(self, caster_service, db_session):
        """Should filter casters by language code."""
        # Arrange
        mock_casters = [Mock()]

        count_result = Mock()
        count_result.scalar = Mock(return_value=1)

        list_result = Mock()
        list_result.scalars = Mock(return_value=Mock(all=Mock(return_value=mock_casters)))

        db_session.execute.side_effect = [count_result, list_result]

        # Act
        result = await caster_service.list_casters(language_code="es")

        # Assert
        assert result["total_count"] == 1

    @pytest.mark.asyncio
    async def test_list_casters_invalid_role_filter(self, caster_service):
        """Should raise error for invalid role filter."""
        # Act & Assert
        with pytest.raises(ValueError, match="Invalid role filter"):
            await caster_service.list_casters(role="invalid_role")


class TestF058VoiceSampleStreaming:
    """Test F058 voice sample streaming with CasterRef fallback"""

    @pytest.mark.asyncio
    async def test_get_voice_sample_from_caster_ref(self, db_session):
        """Should retrieve voice sample from caster_ref when available"""
        from app.services.caster_service import CasterService
        from app.models.caster import Caster
        from app.models.caster_ref import CasterRef
        from PIL import Image
        from io import BytesIO

        # Create voice sample bytes
        img = Image.new('RGB', (100, 100), color='red')
        buffer = BytesIO()
        img.save(buffer, format='JPEG')
        voice_sample_bytes = buffer.getvalue()

        # Create caster_ref with voice sample
        caster_ref = CasterRef(
            caster_name="Test Ref",
            voice_filename="test.wav",
            voice_sample=voice_sample_bytes,
            voice_sample_content_type="audio/wav"
        )
        db_session.add(caster_ref)
        await db_session.commit()
        await db_session.refresh(caster_ref)

        # Create caster linked to caster_ref
        caster = Caster(
            caster_name="Test Caster",
            caster_bio="Test bio",
            role="host",
            voice_filename="test.wav",
            language_code="en",
            caster_ref_id=caster_ref.caster_ref_id,
            is_active=True
        )
        db_session.add(caster)
        await db_session.commit()
        await db_session.refresh(caster)

        service = CasterService(db_session, voice_service=None)

        # Get voice sample
        sample_bytes, content_type = await service.get_voice_sample(caster.caster_id)

        assert sample_bytes == voice_sample_bytes
        assert content_type == "audio/wav"

    @pytest.mark.asyncio
    async def test_get_voice_sample_no_caster_ref(self, db_session):
        """Should raise error when caster has no caster_ref"""
        from app.services.caster_service import CasterService
        from app.models.caster import Caster

        # Create caster WITHOUT caster_ref
        caster = Caster(
            caster_name="Test Caster",
            caster_bio="Test bio",
            role="host",
            voice_filename="test.wav",
            language_code="en",
            caster_ref_id=None,
            is_active=True
        )
        db_session.add(caster)
        await db_session.commit()
        await db_session.refresh(caster)

        service = CasterService(db_session, voice_service=None)

        with pytest.raises(ValueError, match="Voice sample not available"):
            await service.get_voice_sample(caster.caster_id)

    @pytest.mark.asyncio
    async def test_get_voice_sample_caster_ref_no_sample(self, db_session):
        """Should raise error when caster_ref exists but has no voice sample"""
        from app.services.caster_service import CasterService
        from app.models.caster import Caster
        from app.models.caster_ref import CasterRef

        # Create caster_ref WITHOUT voice sample
        caster_ref = CasterRef(
            caster_name="Test Ref",
            voice_filename="test.wav",
            voice_sample=None,
            voice_sample_content_type=None
        )
        db_session.add(caster_ref)
        await db_session.commit()
        await db_session.refresh(caster_ref)

        # Create caster linked to caster_ref
        caster = Caster(
            caster_name="Test Caster",
            caster_bio="Test bio",
            role="host",
            voice_filename="test.wav",
            language_code="en",
            caster_ref_id=caster_ref.caster_ref_id,
            is_active=True
        )
        db_session.add(caster)
        await db_session.commit()
        await db_session.refresh(caster)

        service = CasterService(db_session, voice_service=None)

        with pytest.raises(ValueError, match="Voice sample not available"):
            await service.get_voice_sample(caster.caster_id)

    @pytest.mark.asyncio
    async def test_get_voice_sample_caster_not_found(self, db_session):
        """Should raise error for non-existent caster"""
        from app.services.caster_service import CasterService

        service = CasterService(db_session, voice_service=None)

        with pytest.raises(ValueError, match="Caster .* not found"):
            await service.get_voice_sample(999999)
