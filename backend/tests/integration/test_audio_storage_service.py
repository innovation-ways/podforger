"""
Unit tests for Audio Storage Service
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from botocore.exceptions import ClientError

from app.services.audio_storage_service import AudioStorageService


class TestAudioStorageService:
    """Unit tests for Audio Storage Service"""

    def test_init(self):
        """Test service initialization"""
        service = AudioStorageService(
            bucket="test-bucket",
            region="us-west-2",
            cdn_base_url="https://cdn.example.com",
        )

        assert service.bucket == "test-bucket"
        assert service.cdn_base_url == "https://cdn.example.com"

    @pytest.mark.asyncio
    async def test_upload_audio_success(self):
        """Test successful audio upload to S3"""
        service = AudioStorageService(bucket="test-bucket")

        audio_data = b"test audio data"
        object_key = "test/audio.wav"

        with patch.object(service.s3_client, "put_object") as mock_put:
            s3_uri = await service.upload_audio(audio_data, object_key)

            assert s3_uri == "s3://test-bucket/test/audio.wav"
            mock_put.assert_called_once()
            call_kwargs = mock_put.call_args[1]
            assert call_kwargs["Bucket"] == "test-bucket"
            assert call_kwargs["Key"] == object_key
            assert call_kwargs["Body"] == audio_data
            assert call_kwargs["ContentType"] == "audio/wav"

    @pytest.mark.asyncio
    async def test_upload_audio_failure(self):
        """Test audio upload failure handling"""
        service = AudioStorageService(bucket="test-bucket")

        with patch.object(service.s3_client, "put_object") as mock_put:
            mock_put.side_effect = ClientError(
                {"Error": {"Code": "500", "Message": "Internal Error"}},
                "PutObject",
            )

            with pytest.raises(ClientError):
                await service.upload_audio(b"data", "test.wav")

    @pytest.mark.asyncio
    async def test_download_audio_success(self):
        """Test successful audio download from S3"""
        service = AudioStorageService(bucket="test-bucket")

        expected_data = b"downloaded audio data"

        with patch.object(service.s3_client, "get_object") as mock_get:
            mock_response = {
                "Body": MagicMock()
            }
            mock_response["Body"].read.return_value = expected_data
            mock_get.return_value = mock_response

            audio_data = await service.download_audio("s3://test-bucket/test.wav")

            assert audio_data == expected_data
            mock_get.assert_called_once_with(
                Bucket="test-bucket",
                Key="test.wav",
            )

    @pytest.mark.asyncio
    async def test_download_audio_invalid_uri(self):
        """Test download with invalid S3 URI"""
        service = AudioStorageService(bucket="test-bucket")

        with pytest.raises(ValueError, match="Invalid S3 URI"):
            await service.download_audio("http://example.com/test.wav")

        with pytest.raises(ValueError, match="Invalid S3 URI format"):
            await service.download_audio("s3://bucket-only")

    def test_file_exists_true(self):
        """Test file existence check - file exists"""
        service = AudioStorageService(bucket="test-bucket")

        with patch.object(service.s3_client, "head_object") as mock_head:
            mock_head.return_value = {}

            exists = service.file_exists("s3://test-bucket/test.wav")

            assert exists is True
            mock_head.assert_called_once_with(
                Bucket="test-bucket",
                Key="test.wav",
            )

    def test_file_exists_false(self):
        """Test file existence check - file does not exist"""
        service = AudioStorageService(bucket="test-bucket")

        with patch.object(service.s3_client, "head_object") as mock_head:
            mock_head.side_effect = ClientError(
                {"Error": {"Code": "404", "Message": "Not Found"}},
                "HeadObject",
            )

            exists = service.file_exists("s3://test-bucket/missing.wav")

            assert exists is False

    def test_generate_public_url_with_cdn(self):
        """Test public URL generation with CDN configured"""
        service = AudioStorageService(
            bucket="test-bucket",
            cdn_base_url="https://cdn.example.com",
        )

        url = service.generate_public_url("s3://test-bucket/episodes/123/final.wav")

        assert url == "https://cdn.example.com/episodes/123/final.wav"

    def test_generate_public_url_without_cdn(self):
        """Test public URL generation without CDN"""
        service = AudioStorageService(bucket="test-bucket")

        url = service.generate_public_url("s3://test-bucket/episodes/123/final.wav")

        assert url == "https://test-bucket.s3.amazonaws.com/episodes/123/final.wav"

    def test_generate_public_url_invalid_uri(self):
        """Test public URL generation with invalid URI"""
        service = AudioStorageService(bucket="test-bucket")

        with pytest.raises(ValueError, match="Invalid S3 URI"):
            service.generate_public_url("http://example.com/test.wav")
