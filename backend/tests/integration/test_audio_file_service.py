"""
Unit tests for AudioFileService.

Tests S3 presigned URL generation for episode and segment audio downloads,
URL expiration handling, and S3 path parsing logic.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

from app.services.audio_file_service import AudioFileService
from botocore.exceptions import ClientError


@pytest.fixture
def audio_service() -> AudioFileService:
    """Provide AudioFileService instance."""
    return AudioFileService(s3_bucket="test-bucket", s3_prefix="episodes/", url_expiration_hours=24)


# Test 1: Generate episode audio URL
@patch("app.services.audio_file_service.boto3")
async def test_generate_episode_audio_url(
    mock_boto3: Mock, audio_service: AudioFileService
) -> None:
    """Should generate presigned S3 URL for episode audio."""
    # Mock S3 client
    mock_s3_client = MagicMock()
    mock_s3_client.generate_presigned_url.return_value = (
        "https://s3.amazonaws.com/test-bucket/episode1.mp3?signature=xyz"
    )
    mock_boto3.client.return_value = mock_s3_client
    audio_service.s3_client = mock_s3_client

    # Generate URL
    audio_path = "s3://test-bucket/episodes/episode1.mp3"
    url = audio_service.generate_download_url(audio_path)

    # Verify
    assert url.startswith("https://")
    assert "test-bucket" in url
    mock_s3_client.generate_presigned_url.assert_called_once()

    # Verify expiration time (24 hours = 86400 seconds)
    call_args = mock_s3_client.generate_presigned_url.call_args
    assert call_args[1]["ExpiresIn"] == 86400


# Test 2: Generate segment audio URL
@patch("app.services.audio_file_service.boto3")
async def test_generate_segment_audio_url(
    mock_boto3: Mock, audio_service: AudioFileService
) -> None:
    """Should generate presigned S3 URL for segment audio."""
    # Mock S3 client
    mock_s3_client = MagicMock()
    mock_s3_client.generate_presigned_url.return_value = (
        "https://s3.amazonaws.com/test-bucket/segment1.mp3?signature=xyz"
    )
    mock_boto3.client.return_value = mock_s3_client
    audio_service.s3_client = mock_s3_client

    # Generate URL
    audio_path = "s3://test-bucket/episodes/segments/segment1.mp3"
    url = audio_service.generate_download_url(audio_path)

    # Verify
    assert url.startswith("https://")
    assert "test-bucket" in url
    mock_s3_client.generate_presigned_url.assert_called_once()


# Test 3: URL expiration time
@patch("app.services.audio_file_service.boto3")
async def test_url_expiration_time(mock_boto3: Mock) -> None:
    """Should verify 24-hour expiration for download URLs."""
    # Create service with 24-hour expiration
    service = AudioFileService(
        s3_bucket="test-bucket", s3_prefix="episodes/", url_expiration_hours=24
    )

    # Mock S3 client
    mock_s3_client = MagicMock()
    mock_s3_client.generate_presigned_url.return_value = "https://s3.amazonaws.com/url"
    mock_boto3.client.return_value = mock_s3_client
    service.s3_client = mock_s3_client

    # Generate URL
    audio_path = "s3://test-bucket/episodes/episode1.mp3"
    service.generate_download_url(audio_path)

    # Verify expiration is 24 hours (86400 seconds)
    call_args = mock_s3_client.generate_presigned_url.call_args
    assert call_args[1]["ExpiresIn"] == 86400

    # Create service with 1-hour expiration
    service_1h = AudioFileService(
        s3_bucket="test-bucket", s3_prefix="episodes/", url_expiration_hours=1
    )
    service_1h.s3_client = mock_s3_client

    # Generate URL
    service_1h.generate_download_url(audio_path)

    # Verify expiration is 1 hour (3600 seconds)
    call_args = mock_s3_client.generate_presigned_url.call_args
    assert call_args[1]["ExpiresIn"] == 3600


# Test 4: Handle missing audio path
async def test_handle_missing_audio_path(audio_service: AudioFileService) -> None:
    """Should raise error for missing audio path."""
    # Test with None
    with pytest.raises(ValueError, match="Audio file path is required"):
        audio_service.generate_download_url(None)

    # Test with empty string
    with pytest.raises(ValueError, match="Audio file path is required"):
        audio_service.generate_download_url("")


# Test 5: Parse S3 path
async def test_parse_s3_path(audio_service: AudioFileService) -> None:
    """Should parse S3 bucket and key from path."""
    # Valid S3 path
    bucket, key = audio_service.parse_s3_path("s3://my-bucket/path/to/file.mp3")
    assert bucket == "my-bucket"
    assert key == "path/to/file.mp3"

    # Another valid path
    bucket, key = audio_service.parse_s3_path("s3://test-bucket/episodes/ep1.mp3")
    assert bucket == "test-bucket"
    assert key == "episodes/ep1.mp3"

    # Invalid path - missing s3:// prefix
    with pytest.raises(ValueError, match="Invalid S3 path format"):
        audio_service.parse_s3_path("https://bucket/key")

    # Invalid path - no key
    with pytest.raises(ValueError, match="Invalid S3 path format"):
        audio_service.parse_s3_path("s3://bucket-only")
