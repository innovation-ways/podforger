"""
Unit tests for AudioFileService.

Tests S3 presigned URL generation for audio file downloads.
"""

import pytest
from unittest.mock import MagicMock, patch
from botocore.exceptions import ClientError


class TestAudioFileServiceInit:
    """Tests for AudioFileService initialization."""

    def test_init_with_defaults(self):
        """
        GIVEN valid s3_bucket
        WHEN AudioFileService is initialized without optional params
        THEN uses default values for s3_prefix and expiration
        """
        with patch("app.services.audio_file_service.boto3.client") as mock_client:
            from app.services.audio_file_service import AudioFileService

            service = AudioFileService(s3_bucket="test-bucket")

            assert service.s3_bucket == "test-bucket"
            assert service.s3_prefix == "episodes/"
            assert service.url_expiration_seconds == 24 * 3600

    def test_init_with_custom_values(self):
        """
        GIVEN valid s3_bucket with custom settings
        WHEN AudioFileService is initialized
        THEN uses custom values
        """
        with patch("app.services.audio_file_service.boto3.client") as mock_client:
            from app.services.audio_file_service import AudioFileService

            service = AudioFileService(
                s3_bucket="custom-bucket",
                s3_prefix="audio/",
                url_expiration_hours=12,
            )

            assert service.s3_bucket == "custom-bucket"
            assert service.s3_prefix == "audio/"
            assert service.url_expiration_seconds == 12 * 3600


class TestParseS3Path:
    """Tests for parse_s3_path method."""

    def test_parse_s3_path_valid(self):
        """
        GIVEN a valid s3:// path
        WHEN parse_s3_path is called
        THEN returns tuple of (bucket, key)
        """
        with patch("app.services.audio_file_service.boto3.client") as mock_client:
            from app.services.audio_file_service import AudioFileService

            service = AudioFileService(s3_bucket="test-bucket")

            bucket, key = service.parse_s3_path("s3://my-bucket/path/to/file.mp3")

            assert bucket == "my-bucket"
            assert key == "path/to/file.mp3"

    def test_parse_s3_path_invalid_prefix(self):
        """
        GIVEN a path without s3:// prefix
        WHEN parse_s3_path is called
        THEN raises ValueError
        """
        with patch("app.services.audio_file_service.boto3.client") as mock_client:
            from app.services.audio_file_service import AudioFileService

            service = AudioFileService(s3_bucket="test-bucket")

            with pytest.raises(ValueError, match="Invalid S3 path format"):
                service.parse_s3_path("https://s3.amazonaws.com/bucket/key")

    def test_parse_s3_path_missing_key(self):
        """
        GIVEN a path with only bucket (no key)
        WHEN parse_s3_path is called
        THEN raises ValueError
        """
        with patch("app.services.audio_file_service.boto3.client") as mock_client:
            from app.services.audio_file_service import AudioFileService

            service = AudioFileService(s3_bucket="test-bucket")

            with pytest.raises(ValueError, match="Invalid S3 path format"):
                service.parse_s3_path("s3://bucket-only")

    def test_parse_s3_path_nested_key(self):
        """
        GIVEN a path with deeply nested key
        WHEN parse_s3_path is called
        THEN correctly parses bucket and full key path
        """
        with patch("app.services.audio_file_service.boto3.client") as mock_client:
            from app.services.audio_file_service import AudioFileService

            service = AudioFileService(s3_bucket="test-bucket")

            bucket, key = service.parse_s3_path(
                "s3://audio-bucket/podcast/123/episodes/456/final.mp3"
            )

            assert bucket == "audio-bucket"
            assert key == "podcast/123/episodes/456/final.mp3"


class TestGenerateDownloadUrl:
    """Tests for generate_download_url method."""

    def test_generate_download_url_success(self):
        """
        GIVEN a valid S3 audio path
        WHEN generate_download_url is called
        THEN returns presigned URL
        """
        with patch("app.services.audio_file_service.boto3.client") as mock_boto:
            mock_s3 = MagicMock()
            mock_boto.return_value = mock_s3
            mock_s3.generate_presigned_url.return_value = (
                "https://s3.amazonaws.com/bucket/key?signature=abc123"
            )

            from app.services.audio_file_service import AudioFileService

            service = AudioFileService(s3_bucket="test-bucket")

            url = service.generate_download_url("s3://my-bucket/episodes/ep1.mp3")

            assert "https://s3.amazonaws.com" in url
            mock_s3.generate_presigned_url.assert_called_once()

    def test_generate_download_url_empty_path_raises_error(self):
        """
        GIVEN an empty audio path
        WHEN generate_download_url is called
        THEN raises ValueError
        """
        with patch("app.services.audio_file_service.boto3.client") as mock_boto:
            from app.services.audio_file_service import AudioFileService

            service = AudioFileService(s3_bucket="test-bucket")

            with pytest.raises(ValueError, match="Audio file path is required"):
                service.generate_download_url("")

    def test_generate_download_url_none_path_raises_error(self):
        """
        GIVEN a None audio path
        WHEN generate_download_url is called
        THEN raises ValueError
        """
        with patch("app.services.audio_file_service.boto3.client") as mock_boto:
            from app.services.audio_file_service import AudioFileService

            service = AudioFileService(s3_bucket="test-bucket")

            with pytest.raises(ValueError, match="Audio file path is required"):
                service.generate_download_url(None)

    def test_generate_download_url_s3_error(self):
        """
        GIVEN an S3 client error
        WHEN generate_download_url is called
        THEN raises ClientError
        """
        with patch("app.services.audio_file_service.boto3.client") as mock_boto:
            mock_s3 = MagicMock()
            mock_boto.return_value = mock_s3
            mock_s3.generate_presigned_url.side_effect = ClientError(
                {"Error": {"Code": "NoSuchBucket", "Message": "Bucket not found"}},
                "GetObject",
            )

            from app.services.audio_file_service import AudioFileService

            service = AudioFileService(s3_bucket="test-bucket")

            with pytest.raises(ClientError):
                service.generate_download_url("s3://nonexistent-bucket/key.mp3")

    def test_generate_download_url_uses_configured_expiration(self):
        """
        GIVEN custom expiration time
        WHEN generate_download_url is called
        THEN uses configured expiration in presigned URL request
        """
        with patch("app.services.audio_file_service.boto3.client") as mock_boto:
            mock_s3 = MagicMock()
            mock_boto.return_value = mock_s3
            mock_s3.generate_presigned_url.return_value = "https://presigned.url"

            from app.services.audio_file_service import AudioFileService

            service = AudioFileService(
                s3_bucket="test-bucket",
                url_expiration_hours=6,
            )

            service.generate_download_url("s3://bucket/key.mp3")

            call_kwargs = mock_s3.generate_presigned_url.call_args
            assert call_kwargs[1]["ExpiresIn"] == 6 * 3600
