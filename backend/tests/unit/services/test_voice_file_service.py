"""
Unit tests for Voice File Service.

Tests voice file upload validation and S3 operations.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from io import BytesIO
from fastapi import UploadFile
from botocore.exceptions import ClientError


@pytest.fixture
def voice_service():
    """Create VoiceFileService instance with mocked S3 client."""
    from app.services.voice_file_service import VoiceFileService

    service = VoiceFileService(
        s3_bucket="test-bucket",
        s3_prefix="voices/",
        max_file_size_mb=10.0
    )

    # Mock S3 client
    service.s3_client = Mock()

    return service


@pytest.fixture
def valid_wav_file():
    """Create valid WAV file upload."""
    content = b"RIFF" + b"0" * 1000  # Small valid WAV file
    file = UploadFile(
        file=BytesIO(content),
        filename="test.wav",
    )
    # Mock content_type property
    type(file).content_type = property(lambda self: "audio/wav")
    return file


@pytest.fixture
def large_wav_file():
    """Create WAV file that exceeds size limit."""
    content = b"RIFF" + b"0" * (11 * 1024 * 1024)  # 11MB file
    file = UploadFile(
        file=BytesIO(content),
        filename="large.wav",
    )
    # Mock content_type property
    type(file).content_type = property(lambda self: "audio/wav")
    return file


@pytest.fixture
def invalid_format_file():
    """Create file with invalid format."""
    content = b"invalid content"
    file = UploadFile(
        file=BytesIO(content),
        filename="test.mp3",
    )
    # Mock content_type property
    type(file).content_type = property(lambda self: "audio/mp3")
    return file


class TestVoiceFileUpload:
    """Test voice file upload functionality."""

    @pytest.mark.asyncio
    async def test_upload_voice_file_success(self, voice_service, valid_wav_file):
        """Should upload valid WAV file to S3 successfully."""
        # Arrange
        voice_service.s3_client.put_object = Mock()
        caster_name = "Test Caster"

        # Act
        result = await voice_service.upload_voice_file(valid_wav_file, caster_name)

        # Assert
        assert result.startswith("voices/test_caster_")
        assert result.endswith(".wav")
        voice_service.s3_client.put_object.assert_called_once()
        call_args = voice_service.s3_client.put_object.call_args
        assert call_args[1]["Bucket"] == "test-bucket"
        assert call_args[1]["ContentType"] == "audio/wav"

    @pytest.mark.asyncio
    async def test_upload_voice_file_invalid_format(
        self, voice_service, invalid_format_file
    ):
        """Should reject non-WAV file format."""
        # Arrange
        caster_name = "Test Caster"

        # Act & Assert
        with pytest.raises(ValueError, match="Voice file must be WAV format"):
            await voice_service.upload_voice_file(invalid_format_file, caster_name)

        voice_service.s3_client.put_object.assert_not_called()

    @pytest.mark.asyncio
    async def test_upload_voice_file_too_large(self, voice_service, large_wav_file):
        """Should reject file exceeding size limit."""
        # Arrange
        caster_name = "Test Caster"

        # Act & Assert
        with pytest.raises(ValueError, match="Voice file exceeds 10.0MB limit"):
            await voice_service.upload_voice_file(large_wav_file, caster_name)

        voice_service.s3_client.put_object.assert_not_called()

    @pytest.mark.asyncio
    async def test_upload_voice_file_sanitizes_filename(
        self, voice_service, valid_wav_file
    ):
        """Should sanitize caster name for secure filename."""
        # Arrange
        voice_service.s3_client.put_object = Mock()
        caster_name = "Test Caster!@#$%"

        # Act
        result = await voice_service.upload_voice_file(valid_wav_file, caster_name)

        # Assert
        assert "test_caster_" in result
        assert not any(char in result for char in "!@#$%")

    @pytest.mark.asyncio
    async def test_upload_voice_file_s3_error(self, voice_service, valid_wav_file):
        """Should handle S3 upload failure."""
        # Arrange
        voice_service.s3_client.put_object = Mock(
            side_effect=ClientError(
                {"Error": {"Code": "AccessDenied"}},
                "PutObject"
            )
        )
        caster_name = "Test Caster"

        # Act & Assert
        with pytest.raises(ValueError, match="Failed to upload voice file"):
            await voice_service.upload_voice_file(valid_wav_file, caster_name)

    @pytest.mark.asyncio
    async def test_delete_voice_file_success(self, voice_service):
        """Should delete voice file from S3 successfully."""
        # Arrange
        voice_service.s3_client.delete_object = Mock()
        filename = "voices/test_caster_123.wav"

        # Act
        await voice_service.delete_voice_file(filename)

        # Assert
        voice_service.s3_client.delete_object.assert_called_once_with(
            Bucket="test-bucket",
            Key=filename
        )

    @pytest.mark.asyncio
    async def test_delete_voice_file_s3_error(self, voice_service):
        """Should handle S3 delete failure."""
        # Arrange
        voice_service.s3_client.delete_object = Mock(
            side_effect=ClientError(
                {"Error": {"Code": "NoSuchKey"}},
                "DeleteObject"
            )
        )
        filename = "voices/nonexistent.wav"

        # Act & Assert
        with pytest.raises(ValueError, match="Failed to delete voice file"):
            await voice_service.delete_voice_file(filename)
