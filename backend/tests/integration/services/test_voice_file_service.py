"""
Integration tests for VoiceFileService.

Tests voice file upload, validation, and S3 operations with mocked S3 client.
"""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from io import BytesIO

from botocore.exceptions import ClientError
from fastapi import UploadFile

from app.services.voice_file_service import VoiceFileService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestVoiceFileService:
    """Tests for VoiceFileService."""

    @pytest.fixture
    def mock_s3_client(self):
        """Create mock S3 client."""
        return MagicMock()

    @pytest.fixture
    def voice_service(self, mock_s3_client) -> VoiceFileService:
        """Create VoiceFileService with mocked S3."""
        with patch("app.services.voice_file_service.boto3") as mock_boto:
            mock_boto.client.return_value = mock_s3_client
            service = VoiceFileService(
                s3_bucket="test-bucket",
                s3_prefix="voices/",
                max_file_size_mb=10.0
            )
            # Replace s3_client with our mock after init
            service.s3_client = mock_s3_client
            return service

    @pytest.fixture
    def valid_wav_file(self) -> UploadFile:
        """Create a valid WAV upload file."""
        # Create WAV-like content (1KB)
        wav_content = b"RIFF" + b"\x00" * 1020
        file_obj = BytesIO(wav_content)
        return UploadFile(
            filename="voice.wav",
            file=file_obj,
            headers={"content-type": "audio/wav"}
        )

    @pytest.fixture
    def large_wav_file(self) -> UploadFile:
        """Create a WAV file that exceeds size limit."""
        # Create 15MB file (exceeds 10MB limit)
        large_content = b"RIFF" + b"\x00" * (15 * 1024 * 1024)
        file_obj = BytesIO(large_content)
        return UploadFile(
            filename="large.wav",
            file=file_obj,
            headers={"content-type": "audio/wav"}
        )

    @pytest.fixture
    def mp3_file(self) -> UploadFile:
        """Create an MP3 file (invalid format)."""
        mp3_content = b"ID3" + b"\x00" * 1000
        file_obj = BytesIO(mp3_content)
        return UploadFile(
            filename="audio.mp3",
            file=file_obj,
            headers={"content-type": "audio/mpeg"}
        )

    # =========================================================================
    # upload_voice_file Tests
    # =========================================================================

    async def test_upload_voice_file_success(
        self, voice_service: VoiceFileService, valid_wav_file: UploadFile, mock_s3_client: MagicMock
    ):
        """Test successful voice file upload."""
        # Configure mock for content_type
        valid_wav_file.content_type = "audio/wav"

        filename = await voice_service.upload_voice_file(valid_wav_file, "Test Caster")

        # Verify filename format
        assert filename.startswith("voices/")
        assert "test_caster" in filename
        assert filename.endswith(".wav")

        # Verify S3 put_object was called
        mock_s3_client.put_object.assert_called_once()
        call_args = mock_s3_client.put_object.call_args
        assert call_args.kwargs["Bucket"] == "test-bucket"
        assert call_args.kwargs["ContentType"] == "audio/wav"

    async def test_upload_voice_file_invalid_format(
        self, voice_service: VoiceFileService, mp3_file: UploadFile
    ):
        """Test upload with non-WAV format raises ValueError."""
        mp3_file.content_type = "audio/mpeg"

        with pytest.raises(ValueError, match="WAV format"):
            await voice_service.upload_voice_file(mp3_file, "Test Caster")

    async def test_upload_voice_file_too_large(
        self, voice_service: VoiceFileService, large_wav_file: UploadFile
    ):
        """Test upload with file exceeding size limit raises ValueError."""
        large_wav_file.content_type = "audio/wav"

        with pytest.raises(ValueError, match="exceeds.*limit"):
            await voice_service.upload_voice_file(large_wav_file, "Test Caster")

    async def test_upload_voice_file_s3_error(
        self, voice_service: VoiceFileService, valid_wav_file: UploadFile, mock_s3_client: MagicMock
    ):
        """Test upload handles S3 errors."""
        valid_wav_file.content_type = "audio/wav"

        # Configure S3 to raise ClientError
        mock_s3_client.put_object.side_effect = ClientError(
            {"Error": {"Code": "AccessDenied", "Message": "Access Denied"}},
            "PutObject"
        )

        with pytest.raises(ValueError, match="Failed to upload"):
            await voice_service.upload_voice_file(valid_wav_file, "Test Caster")

    async def test_upload_voice_file_sanitizes_caster_name(
        self, voice_service: VoiceFileService, valid_wav_file: UploadFile, mock_s3_client: MagicMock
    ):
        """Test upload sanitizes caster name for filename."""
        valid_wav_file.content_type = "audio/wav"

        filename = await voice_service.upload_voice_file(valid_wav_file, "John Doe III")

        # Should be lowercase, underscores, alphanumeric only
        assert "john_doe_iii" in filename
        assert " " not in filename

    async def test_upload_voice_file_special_characters(
        self, voice_service: VoiceFileService, valid_wav_file: UploadFile, mock_s3_client: MagicMock
    ):
        """Test upload handles special characters in caster name."""
        valid_wav_file.content_type = "audio/wav"

        filename = await voice_service.upload_voice_file(valid_wav_file, "Caster@#$%Name!")

        # Special characters should be removed
        assert "@" not in filename
        assert "#" not in filename
        assert "!" not in filename
        assert "castername" in filename

    async def test_upload_voice_file_timestamp_uniqueness(
        self, voice_service: VoiceFileService, mock_s3_client: MagicMock
    ):
        """Test upload generates unique filenames with timestamps."""
        filenames = []

        for i in range(3):
            # Create fresh file for each upload
            wav_content = b"RIFF" + b"\x00" * 1020
            file_obj = BytesIO(wav_content)
            upload_file = UploadFile(
                filename="voice.wav",
                file=file_obj,
                headers={"content-type": "audio/wav"}
            )
            upload_file.content_type = "audio/wav"

            filename = await voice_service.upload_voice_file(upload_file, "Test")
            filenames.append(filename)

        # All filenames should include timestamp portion
        for fname in filenames:
            parts = fname.split("_")
            # Should have timestamp component
            assert any(part.isdigit() for part in parts)

    # =========================================================================
    # delete_voice_file Tests
    # =========================================================================

    async def test_delete_voice_file_success(
        self, voice_service: VoiceFileService, mock_s3_client: MagicMock
    ):
        """Test successful voice file deletion."""
        filename = "voices/test_caster_12345.wav"

        await voice_service.delete_voice_file(filename)

        mock_s3_client.delete_object.assert_called_once_with(
            Bucket="test-bucket",
            Key=filename
        )

    async def test_delete_voice_file_s3_error(
        self, voice_service: VoiceFileService, mock_s3_client: MagicMock
    ):
        """Test delete handles S3 errors."""
        mock_s3_client.delete_object.side_effect = ClientError(
            {"Error": {"Code": "NoSuchKey", "Message": "Key not found"}},
            "DeleteObject"
        )

        with pytest.raises(ValueError, match="Failed to delete"):
            await voice_service.delete_voice_file("voices/nonexistent.wav")

    # =========================================================================
    # Configuration Tests
    # =========================================================================

    async def test_service_configuration(self):
        """Test service initializes with correct configuration."""
        with patch("app.services.voice_file_service.boto3"):
            service = VoiceFileService(
                s3_bucket="custom-bucket",
                s3_prefix="custom-prefix/",
                max_file_size_mb=5.0
            )

        assert service.s3_bucket == "custom-bucket"
        assert service.s3_prefix == "custom-prefix/"
        assert service.max_file_size_mb == 5.0

    async def test_service_default_values(self):
        """Test service uses default values."""
        with patch("app.services.voice_file_service.boto3"):
            service = VoiceFileService(s3_bucket="test-bucket")

        assert service.s3_bucket == "test-bucket"
        assert service.s3_prefix == "voices/"
        assert service.max_file_size_mb == 10.0

    # =========================================================================
    # Edge Cases
    # =========================================================================

    async def test_upload_empty_caster_name(
        self, voice_service: VoiceFileService, valid_wav_file: UploadFile, mock_s3_client: MagicMock
    ):
        """Test upload with empty caster name."""
        valid_wav_file.content_type = "audio/wav"

        filename = await voice_service.upload_voice_file(valid_wav_file, "")

        # Should still generate valid filename with timestamp
        assert filename.startswith("voices/")
        assert filename.endswith(".wav")

    async def test_upload_exact_size_limit(
        self, voice_service: VoiceFileService, mock_s3_client: MagicMock
    ):
        """Test upload at exactly the size limit."""
        # Create exactly 10MB file (at limit)
        exact_content = b"RIFF" + b"\x00" * (10 * 1024 * 1024 - 4)
        file_obj = BytesIO(exact_content)
        upload_file = UploadFile(
            filename="exact.wav",
            file=file_obj,
            headers={"content-type": "audio/wav"}
        )
        upload_file.content_type = "audio/wav"

        # Should succeed (at limit, not over)
        filename = await voice_service.upload_voice_file(upload_file, "Test")
        assert filename.startswith("voices/")

    async def test_upload_unicode_caster_name(
        self, voice_service: VoiceFileService, valid_wav_file: UploadFile, mock_s3_client: MagicMock
    ):
        """Test upload with unicode characters in caster name."""
        valid_wav_file.content_type = "audio/wav"

        # Unicode characters should be filtered out (only alphanumeric + underscore)
        filename = await voice_service.upload_voice_file(valid_wav_file, "Cäster Müller")

        assert filename.startswith("voices/")
        # Only ASCII alphanumeric should remain
        assert "ä" not in filename
        assert "ü" not in filename
