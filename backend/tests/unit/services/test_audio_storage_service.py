"""
Unit tests for AudioStorageService.

Tests S3-compatible storage for podcast audio files with CDN URL generation.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from botocore.exceptions import ClientError


class TestAudioStorageServiceInit:
    """Tests for AudioStorageService initialization."""

    def test_init_with_required_params(self):
        """
        GIVEN required bucket parameter
        WHEN AudioStorageService is initialized
        THEN uses defaults for optional params
        """
        with patch("app.services.audio_storage_service.boto3.client") as mock_boto:
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="test-bucket")

            assert service.bucket == "test-bucket"
            assert service.cdn_base_url is None

    def test_init_with_all_params(self):
        """
        GIVEN all parameters
        WHEN AudioStorageService is initialized
        THEN uses provided values
        """
        with patch("app.services.audio_storage_service.boto3.client") as mock_boto:
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(
                bucket="audio-bucket",
                endpoint_url="http://localhost:9000",
                region="eu-west-1",
                cdn_base_url="https://cdn.example.com",
            )

            assert service.bucket == "audio-bucket"
            assert service.cdn_base_url == "https://cdn.example.com"


class TestValidateObjectKey:
    """Tests for _validate_object_key method."""

    def test_validate_object_key_valid(self):
        """
        GIVEN a valid object key
        WHEN _validate_object_key is called
        THEN no exception is raised
        """
        with patch("app.services.audio_storage_service.boto3.client"):
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="test-bucket")

            # Should not raise
            service._validate_object_key("podcasts/123/episodes/456/audio.wav")

    def test_validate_object_key_path_traversal(self):
        """
        GIVEN an object key with path traversal
        WHEN _validate_object_key is called
        THEN raises ValueError
        """
        with patch("app.services.audio_storage_service.boto3.client"):
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="test-bucket")

            with pytest.raises(ValueError, match="path traversal"):
                service._validate_object_key("../../../etc/passwd")

    def test_validate_object_key_absolute_path(self):
        """
        GIVEN an object key with absolute path
        WHEN _validate_object_key is called
        THEN raises ValueError
        """
        with patch("app.services.audio_storage_service.boto3.client"):
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="test-bucket")

            with pytest.raises(ValueError, match="absolute path"):
                service._validate_object_key("/absolute/path/to/file.wav")

    def test_validate_object_key_invalid_characters(self):
        """
        GIVEN an object key with invalid characters
        WHEN _validate_object_key is called
        THEN raises ValueError
        """
        with patch("app.services.audio_storage_service.boto3.client"):
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="test-bucket")

            with pytest.raises(ValueError, match="Invalid characters"):
                service._validate_object_key("path/with<special>chars.wav")

    def test_validate_object_key_empty(self):
        """
        GIVEN an empty object key
        WHEN _validate_object_key is called
        THEN raises ValueError
        """
        with patch("app.services.audio_storage_service.boto3.client"):
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="test-bucket")

            # Whitespace-only keys fail the character validation regex first
            with pytest.raises(ValueError, match="Invalid characters"):
                service._validate_object_key("   ")


class TestUploadAudio:
    """Tests for upload_audio method."""

    @pytest.mark.asyncio
    async def test_upload_audio_success(self):
        """
        GIVEN valid audio data and object key
        WHEN upload_audio is called
        THEN uploads to S3 and returns URI
        """
        with patch("app.services.audio_storage_service.boto3.client") as mock_boto:
            mock_s3 = MagicMock()
            mock_boto.return_value = mock_s3

            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="audio-bucket")

            result = await service.upload_audio(
                b"audio content",
                "episodes/123/audio.wav",
            )

            assert result == "s3://audio-bucket/episodes/123/audio.wav"
            mock_s3.put_object.assert_called_once()

    @pytest.mark.asyncio
    async def test_upload_audio_invalid_key(self):
        """
        GIVEN invalid object key
        WHEN upload_audio is called
        THEN raises ValueError
        """
        with patch("app.services.audio_storage_service.boto3.client"):
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="audio-bucket")

            with pytest.raises(ValueError, match="path traversal"):
                await service.upload_audio(b"audio", "../../../etc/passwd")

    @pytest.mark.asyncio
    async def test_upload_audio_s3_error(self):
        """
        GIVEN S3 upload fails
        WHEN upload_audio is called
        THEN raises ClientError
        """
        with patch("app.services.audio_storage_service.boto3.client") as mock_boto:
            mock_s3 = MagicMock()
            mock_boto.return_value = mock_s3
            mock_s3.put_object.side_effect = ClientError(
                {"Error": {"Code": "AccessDenied", "Message": "Access denied"}},
                "PutObject",
            )

            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="audio-bucket")

            with pytest.raises(ClientError):
                await service.upload_audio(b"audio", "valid/key.wav")


class TestDownloadAudio:
    """Tests for download_audio method."""

    @pytest.mark.asyncio
    async def test_download_audio_success(self):
        """
        GIVEN valid S3 URI
        WHEN download_audio is called
        THEN returns audio bytes
        """
        with patch("app.services.audio_storage_service.boto3.client") as mock_boto:
            mock_s3 = MagicMock()
            mock_boto.return_value = mock_s3
            mock_response = {"Body": MagicMock()}
            mock_response["Body"].read.return_value = b"audio content"
            mock_s3.get_object.return_value = mock_response

            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="audio-bucket")

            result = await service.download_audio("s3://audio-bucket/episodes/audio.wav")

            assert result == b"audio content"

    @pytest.mark.asyncio
    async def test_download_audio_invalid_uri_prefix(self):
        """
        GIVEN URI without s3:// prefix
        WHEN download_audio is called
        THEN raises ValueError
        """
        with patch("app.services.audio_storage_service.boto3.client"):
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="audio-bucket")

            with pytest.raises(ValueError, match="Invalid S3 URI"):
                await service.download_audio("https://s3.amazonaws.com/bucket/key")

    @pytest.mark.asyncio
    async def test_download_audio_invalid_uri_format(self):
        """
        GIVEN S3 URI with invalid format
        WHEN download_audio is called
        THEN raises ValueError
        """
        with patch("app.services.audio_storage_service.boto3.client"):
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="audio-bucket")

            with pytest.raises(ValueError, match="Invalid S3 URI format"):
                await service.download_audio("s3://bucket-only")

    @pytest.mark.asyncio
    async def test_download_audio_not_found(self):
        """
        GIVEN S3 object doesn't exist
        WHEN download_audio is called
        THEN raises ClientError
        """
        with patch("app.services.audio_storage_service.boto3.client") as mock_boto:
            mock_s3 = MagicMock()
            mock_boto.return_value = mock_s3
            mock_s3.get_object.side_effect = ClientError(
                {"Error": {"Code": "NoSuchKey", "Message": "Key not found"}},
                "GetObject",
            )

            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="audio-bucket")

            with pytest.raises(ClientError):
                await service.download_audio("s3://bucket/nonexistent.wav")


class TestFileExists:
    """Tests for file_exists method."""

    def test_file_exists_true(self):
        """
        GIVEN S3 object exists
        WHEN file_exists is called
        THEN returns True
        """
        with patch("app.services.audio_storage_service.boto3.client") as mock_boto:
            mock_s3 = MagicMock()
            mock_boto.return_value = mock_s3

            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="audio-bucket")

            result = service.file_exists("s3://bucket/key.wav")

            assert result is True
            mock_s3.head_object.assert_called_once()

    def test_file_exists_false(self):
        """
        GIVEN S3 object doesn't exist
        WHEN file_exists is called
        THEN returns False
        """
        with patch("app.services.audio_storage_service.boto3.client") as mock_boto:
            mock_s3 = MagicMock()
            mock_boto.return_value = mock_s3
            mock_s3.head_object.side_effect = ClientError(
                {"Error": {"Code": "404", "Message": "Not found"}},
                "HeadObject",
            )

            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="audio-bucket")

            result = service.file_exists("s3://bucket/nonexistent.wav")

            assert result is False

    def test_file_exists_invalid_uri(self):
        """
        GIVEN invalid URI format
        WHEN file_exists is called
        THEN returns False
        """
        with patch("app.services.audio_storage_service.boto3.client"):
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="audio-bucket")

            result = service.file_exists("https://invalid.url/file.wav")

            assert result is False


class TestGeneratePublicUrl:
    """Tests for generate_public_url method."""

    def test_generate_public_url_with_cdn(self):
        """
        GIVEN CDN base URL is configured
        WHEN generate_public_url is called
        THEN returns CDN URL
        """
        with patch("app.services.audio_storage_service.boto3.client"):
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(
                bucket="audio-bucket",
                cdn_base_url="https://cdn.example.com",
            )

            result = service.generate_public_url("s3://audio-bucket/episodes/audio.wav")

            assert result == "https://cdn.example.com/episodes/audio.wav"

    def test_generate_public_url_without_cdn(self):
        """
        GIVEN no CDN base URL configured
        WHEN generate_public_url is called
        THEN returns S3 URL
        """
        with patch("app.services.audio_storage_service.boto3.client"):
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="audio-bucket")

            result = service.generate_public_url("s3://audio-bucket/episodes/audio.wav")

            assert "s3.amazonaws.com" in result
            assert "episodes/audio.wav" in result

    def test_generate_public_url_invalid_uri(self):
        """
        GIVEN invalid S3 URI
        WHEN generate_public_url is called
        THEN raises ValueError
        """
        with patch("app.services.audio_storage_service.boto3.client"):
            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="audio-bucket")

            with pytest.raises(ValueError, match="Invalid S3 URI"):
                service.generate_public_url("invalid-uri")


class TestGetAudioDuration:
    """Tests for get_audio_duration method."""

    @pytest.mark.asyncio
    async def test_get_audio_duration_success(self):
        """
        GIVEN valid audio file
        WHEN get_audio_duration is called
        THEN returns duration in seconds
        """
        with patch("app.services.audio_storage_service.boto3.client") as mock_boto:
            mock_s3 = MagicMock()
            mock_boto.return_value = mock_s3
            mock_response = {"Body": MagicMock()}
            mock_response["Body"].read.return_value = b"audio content"
            mock_s3.get_object.return_value = mock_response

            from app.services.audio_storage_service import AudioStorageService

            service = AudioStorageService(bucket="audio-bucket")

            with patch("app.services.audio_storage_service.subprocess.run") as mock_run:
                with patch("app.services.audio_storage_service.Path") as mock_path:
                    mock_file = MagicMock()
                    mock_file.exists.return_value = True
                    mock_file.write_bytes = MagicMock()
                    mock_file.unlink = MagicMock()
                    mock_path.return_value = mock_file

                    mock_run.return_value = MagicMock(
                        stdout='{"format": {"duration": "125.5"}}',
                        returncode=0,
                    )

                    result = await service.get_audio_duration("s3://bucket/audio.wav")

                    assert result == 125

    @pytest.mark.asyncio
    async def test_get_audio_duration_ffprobe_error(self):
        """
        GIVEN FFprobe fails
        WHEN get_audio_duration is called
        THEN raises RuntimeError
        """
        with patch("app.services.audio_storage_service.boto3.client") as mock_boto:
            mock_s3 = MagicMock()
            mock_boto.return_value = mock_s3
            mock_response = {"Body": MagicMock()}
            mock_response["Body"].read.return_value = b"audio content"
            mock_s3.get_object.return_value = mock_response

            from app.services.audio_storage_service import AudioStorageService
            import subprocess

            service = AudioStorageService(bucket="audio-bucket")

            with patch("app.services.audio_storage_service.subprocess.run") as mock_run:
                with patch("app.services.audio_storage_service.Path") as mock_path:
                    mock_file = MagicMock()
                    mock_file.exists.return_value = True
                    mock_file.write_bytes = MagicMock()
                    mock_file.unlink = MagicMock()
                    mock_path.return_value = mock_file

                    mock_run.side_effect = subprocess.CalledProcessError(
                        1, "ffprobe", stderr="Error"
                    )

                    with pytest.raises(RuntimeError, match="Failed to extract"):
                        await service.get_audio_duration("s3://bucket/audio.wav")
