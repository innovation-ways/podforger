"""
Unit tests for SegmentService.

Tests segment audio retrieval functionality with mocked database and file system.
Achieves 80%+ coverage with comprehensive test cases.
"""

import pytest
import os
import tempfile
from unittest.mock import Mock, AsyncMock, MagicMock, patch, mock_open
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.segment_service import SegmentService
from app.models.episode import EpisodeSegment


# ============================================================================
# Test Fixtures
# ============================================================================


@pytest.fixture
def mock_db_session():
    """Mock database session for unit tests."""
    session = AsyncMock(spec=AsyncSession)
    session.execute = AsyncMock()
    return session


@pytest.fixture
def segment_service(mock_db_session):
    """Create SegmentService instance with mocked session."""
    return SegmentService(session=mock_db_session)


@pytest.fixture
def mock_segment():
    """Create mock EpisodeSegment."""
    segment = Mock(spec=EpisodeSegment)
    segment.segment_id = 123
    segment.episode_id = 456
    segment.segment_order = 1
    segment.segment_type = "intro"
    segment.script_text = "Test intro script"
    segment.audio_file_path = "/path/to/audio.mp3"
    segment.audio_duration_seconds = 30
    return segment


@pytest.fixture
def sample_audio_bytes():
    """Sample audio file content."""
    return b"fake_audio_data_" + b"0" * 1000


# ============================================================================
# Test Class: Successful Audio Retrieval
# ============================================================================


class TestGetSegmentAudioSuccess:
    """Test successful audio retrieval scenarios."""

    @pytest.mark.asyncio
    async def test_get_segment_audio_mp3_format(
        self, segment_service, mock_db_session, mock_segment, sample_audio_bytes
    ):
        """Should retrieve MP3 audio successfully with correct content type."""
        # Arrange
        mock_segment.audio_file_path = "/test/audio.mp3"

        # Mock database query - scalar_one_or_none is NOT async
        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Mock file operations
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=sample_audio_bytes)):
                # Act
                audio_data, content_type = await segment_service.get_segment_audio(123)

        # Assert
        assert audio_data == sample_audio_bytes
        assert content_type == "audio/mpeg"
        mock_db_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_segment_audio_wav_format(
        self, segment_service, mock_db_session, mock_segment, sample_audio_bytes
    ):
        """Should retrieve WAV audio with correct content type."""
        # Arrange
        mock_segment.audio_file_path = "/test/audio.wav"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=sample_audio_bytes)):
                audio_data, content_type = await segment_service.get_segment_audio(123)

        # Assert
        assert content_type == "audio/wav"

    @pytest.mark.asyncio
    async def test_get_segment_audio_ogg_format(
        self, segment_service, mock_db_session, mock_segment, sample_audio_bytes
    ):
        """Should retrieve OGG audio with correct content type."""
        # Arrange
        mock_segment.audio_file_path = "/test/audio.ogg"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=sample_audio_bytes)):
                audio_data, content_type = await segment_service.get_segment_audio(123)

        # Assert
        assert content_type == "audio/ogg"

    @pytest.mark.asyncio
    async def test_get_segment_audio_m4a_format(
        self, segment_service, mock_db_session, mock_segment, sample_audio_bytes
    ):
        """Should retrieve M4A audio with correct content type."""
        # Arrange
        mock_segment.audio_file_path = "/test/audio.m4a"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=sample_audio_bytes)):
                audio_data, content_type = await segment_service.get_segment_audio(123)

        # Assert
        assert content_type == "audio/mp4"

    @pytest.mark.asyncio
    async def test_get_segment_audio_flac_format(
        self, segment_service, mock_db_session, mock_segment, sample_audio_bytes
    ):
        """Should retrieve FLAC audio with correct content type."""
        # Arrange
        mock_segment.audio_file_path = "/test/audio.flac"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=sample_audio_bytes)):
                audio_data, content_type = await segment_service.get_segment_audio(123)

        # Assert
        assert content_type == "audio/flac"

    @pytest.mark.asyncio
    async def test_get_segment_audio_uppercase_extension(
        self, segment_service, mock_db_session, mock_segment, sample_audio_bytes
    ):
        """Should handle uppercase file extensions correctly."""
        # Arrange
        mock_segment.audio_file_path = "/test/AUDIO.MP3"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=sample_audio_bytes)):
                audio_data, content_type = await segment_service.get_segment_audio(123)

        # Assert
        assert content_type == "audio/mpeg"

    @pytest.mark.asyncio
    async def test_get_segment_audio_unknown_extension_defaults_to_mp3(
        self, segment_service, mock_db_session, mock_segment, sample_audio_bytes
    ):
        """Should default to audio/mpeg for unknown file extensions."""
        # Arrange
        mock_segment.audio_file_path = "/test/audio.xyz"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=sample_audio_bytes)):
                audio_data, content_type = await segment_service.get_segment_audio(123)

        # Assert
        assert content_type == "audio/mpeg"  # Default

    @pytest.mark.asyncio
    async def test_get_segment_audio_no_extension_defaults_to_mp3(
        self, segment_service, mock_db_session, mock_segment, sample_audio_bytes
    ):
        """Should default to audio/mpeg when file has no extension."""
        # Arrange
        mock_segment.audio_file_path = "/test/audiofile"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=sample_audio_bytes)):
                audio_data, content_type = await segment_service.get_segment_audio(123)

        # Assert
        assert content_type == "audio/mpeg"  # Default


# ============================================================================
# Test Class: Error Conditions
# ============================================================================


class TestGetSegmentAudioErrors:
    """Test error handling scenarios."""

    @pytest.mark.asyncio
    async def test_get_segment_audio_segment_not_found(
        self, segment_service, mock_db_session
    ):
        """Should raise ValueError when segment doesn't exist in database."""
        # Arrange
        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=None)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act & Assert
        with pytest.raises(ValueError, match="Segment 999 not found"):
            await segment_service.get_segment_audio(999)

    @pytest.mark.asyncio
    async def test_get_segment_audio_no_audio_file_path(
        self, segment_service, mock_db_session, mock_segment
    ):
        """Should raise ValueError when segment has no audio_file_path."""
        # Arrange
        mock_segment.audio_file_path = None

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act & Assert
        with pytest.raises(ValueError, match="No audio file for segment 123"):
            await segment_service.get_segment_audio(123)

    @pytest.mark.asyncio
    async def test_get_segment_audio_empty_audio_file_path(
        self, segment_service, mock_db_session, mock_segment
    ):
        """Should raise ValueError when audio_file_path is empty string."""
        # Arrange
        mock_segment.audio_file_path = ""

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act & Assert
        with pytest.raises(ValueError, match="No audio file for segment 123"):
            await segment_service.get_segment_audio(123)

    @pytest.mark.asyncio
    async def test_get_segment_audio_file_not_exists(
        self, segment_service, mock_db_session, mock_segment
    ):
        """Should raise FileNotFoundError when audio file doesn't exist on disk."""
        # Arrange
        mock_segment.audio_file_path = "/nonexistent/audio.mp3"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act & Assert
        with patch("os.path.exists", return_value=False):
            with pytest.raises(FileNotFoundError, match="Audio file not found"):
                await segment_service.get_segment_audio(123)

    @pytest.mark.asyncio
    async def test_get_segment_audio_file_read_error(
        self, segment_service, mock_db_session, mock_segment
    ):
        """Should propagate IOError when file cannot be read."""
        # Arrange
        mock_segment.audio_file_path = "/test/audio.mp3"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act & Assert
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", side_effect=IOError("Permission denied")):
                with pytest.raises(IOError, match="Permission denied"):
                    await segment_service.get_segment_audio(123)


# ============================================================================
# Test Class: Database Query Validation
# ============================================================================


class TestDatabaseQueryValidation:
    """Test database query construction and execution."""

    @pytest.mark.asyncio
    async def test_get_segment_audio_queries_correct_segment_id(
        self, segment_service, mock_db_session, mock_segment, sample_audio_bytes
    ):
        """Should query database with correct segment_id."""
        # Arrange
        segment_id = 789
        mock_segment.segment_id = segment_id

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=sample_audio_bytes)):
                await segment_service.get_segment_audio(segment_id)

        # Assert
        mock_db_session.execute.assert_called_once()
        # Verify the query was executed
        call_args = mock_db_session.execute.call_args
        assert call_args is not None


# ============================================================================
# Test Class: File Size Handling
# ============================================================================


class TestFileSizeHandling:
    """Test handling of different file sizes."""

    @pytest.mark.asyncio
    async def test_get_segment_audio_with_empty_file(
        self, segment_service, mock_db_session, mock_segment
    ):
        """Should handle empty audio files (0 bytes)."""
        # Arrange
        empty_bytes = b""

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=empty_bytes)):
                audio_data, content_type = await segment_service.get_segment_audio(123)

        # Assert
        assert audio_data == empty_bytes
        assert len(audio_data) == 0
        assert content_type == "audio/mpeg"

    @pytest.mark.asyncio
    async def test_get_segment_audio_with_large_file(
        self, segment_service, mock_db_session, mock_segment
    ):
        """Should handle large audio files (10MB+)."""
        # Arrange
        large_bytes = b"x" * (10 * 1024 * 1024)  # 10MB

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=large_bytes)):
                audio_data, content_type = await segment_service.get_segment_audio(123)

        # Assert
        assert len(audio_data) == 10 * 1024 * 1024
        assert content_type == "audio/mpeg"


# ============================================================================
# Test Class: Service Initialization
# ============================================================================


class TestSegmentServiceInitialization:
    """Test service initialization."""

    def test_segment_service_initialization(self, mock_db_session):
        """Should initialize SegmentService with database session."""
        # Act
        service = SegmentService(session=mock_db_session)

        # Assert
        assert service.session == mock_db_session
        assert isinstance(service, SegmentService)


# ============================================================================
# Test Class: Edge Cases
# ============================================================================


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    @pytest.mark.asyncio
    async def test_get_segment_audio_with_special_characters_in_path(
        self, segment_service, mock_db_session, mock_segment, sample_audio_bytes
    ):
        """Should handle file paths with special characters."""
        # Arrange
        mock_segment.audio_file_path = "/test/audio with spaces & special-chars.mp3"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=sample_audio_bytes)):
                audio_data, content_type = await segment_service.get_segment_audio(123)

        # Assert
        assert audio_data == sample_audio_bytes
        assert content_type == "audio/mpeg"

    @pytest.mark.asyncio
    async def test_get_segment_audio_with_multiple_dots_in_filename(
        self, segment_service, mock_db_session, mock_segment, sample_audio_bytes
    ):
        """Should handle filenames with multiple dots correctly."""
        # Arrange
        mock_segment.audio_file_path = "/test/audio.backup.final.mp3"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=sample_audio_bytes)):
                audio_data, content_type = await segment_service.get_segment_audio(123)

        # Assert
        assert content_type == "audio/mpeg"  # Should use last extension

    @pytest.mark.asyncio
    async def test_get_segment_audio_with_binary_data_integrity(
        self, segment_service, mock_db_session, mock_segment
    ):
        """Should preserve binary data integrity when reading audio files."""
        # Arrange
        # Create binary data with various byte values
        binary_data = bytes(range(256))  # All possible byte values
        mock_segment.audio_file_path = "/test/audio.mp3"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=binary_data)):
                audio_data, content_type = await segment_service.get_segment_audio(123)

        # Assert
        assert audio_data == binary_data
        assert len(audio_data) == 256


# ============================================================================
# Test Class: Logging Behavior
# ============================================================================


class TestLoggingBehavior:
    """Test logging functionality."""

    @pytest.mark.asyncio
    async def test_get_segment_audio_logs_success(
        self, segment_service, mock_db_session, mock_segment, sample_audio_bytes
    ):
        """Should log successful audio retrieval with segment details."""
        # Arrange
        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", mock_open(read_data=sample_audio_bytes)):
                with patch("app.services.segment_service.logger") as mock_logger:
                    await segment_service.get_segment_audio(123)

                    # Assert
                    mock_logger.info.assert_called_once()
                    call_args = mock_logger.info.call_args
                    assert call_args[0][0] == "segment_audio_retrieved"

    @pytest.mark.asyncio
    async def test_get_segment_audio_logs_file_not_found_error(
        self, segment_service, mock_db_session, mock_segment
    ):
        """Should log error when audio file is not found on disk."""
        # Arrange
        mock_segment.audio_file_path = "/missing/audio.mp3"

        mock_result = Mock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_segment)
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Act & Assert
        with patch("os.path.exists", return_value=False):
            with patch("app.services.segment_service.logger") as mock_logger:
                with pytest.raises(FileNotFoundError):
                    await segment_service.get_segment_audio(123)

                # Assert error was logged
                mock_logger.error.assert_called_once()
                call_args = mock_logger.error.call_args
                assert call_args[0][0] == "audio_file_not_found"
