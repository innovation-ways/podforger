"""
Integration tests for StorageFactory.

Tests storage backend selection and instantiation based on configuration.
"""

import pytest
from unittest.mock import patch, MagicMock

from app.services.storage_factory import create_storage_service
from app.services.local_audio_storage_service import LocalAudioStorageService
from app.services.audio_storage_service import AudioStorageService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestStorageFactory:
    """Tests for storage factory functionality."""

    # =========================================================================
    # create_storage_service Tests
    # =========================================================================

    async def test_create_local_storage_service(self, tmp_path):
        """Test creating local storage service when STORAGE_MODE=local."""
        mock_settings = MagicMock()
        mock_settings.STORAGE_MODE = "local"
        mock_settings.LOCAL_STORAGE_PATH = str(tmp_path)
        mock_settings.LOCAL_STORAGE_BASE_URL = "http://localhost:8000/audio"

        with patch("app.services.storage_factory.settings", mock_settings):
            service = create_storage_service()

        assert isinstance(service, LocalAudioStorageService)
        assert service.base_path.as_posix() == tmp_path.as_posix()
        assert service.base_url == "http://localhost:8000/audio"

    async def test_create_local_storage_without_base_url(self, tmp_path):
        """Test creating local storage service without base URL."""
        mock_settings = MagicMock()
        mock_settings.STORAGE_MODE = "local"
        mock_settings.LOCAL_STORAGE_PATH = str(tmp_path)
        mock_settings.LOCAL_STORAGE_BASE_URL = None

        with patch("app.services.storage_factory.settings", mock_settings):
            service = create_storage_service()

        assert isinstance(service, LocalAudioStorageService)
        assert service.base_url is None

    async def test_create_s3_storage_service(self):
        """Test creating S3 storage service when STORAGE_MODE=s3."""
        mock_settings = MagicMock()
        mock_settings.STORAGE_MODE = "s3"
        mock_settings.S3_EPISODE_BUCKET = "test-bucket"
        mock_settings.AWS_REGION = "us-east-1"

        with patch("app.services.storage_factory.settings", mock_settings):
            # Mock boto3 client creation to avoid AWS credential issues
            with patch("app.services.audio_storage_service.boto3"):
                service = create_storage_service()

        assert isinstance(service, AudioStorageService)
        assert service.bucket == "test-bucket"
        assert service.region == "us-east-1"

    async def test_create_storage_case_insensitive(self, tmp_path):
        """Test storage mode is case-insensitive."""
        mock_settings = MagicMock()
        mock_settings.STORAGE_MODE = "LOCAL"
        mock_settings.LOCAL_STORAGE_PATH = str(tmp_path)
        mock_settings.LOCAL_STORAGE_BASE_URL = None

        with patch("app.services.storage_factory.settings", mock_settings):
            service = create_storage_service()

        assert isinstance(service, LocalAudioStorageService)

    async def test_create_storage_invalid_mode(self):
        """Test invalid storage mode raises ValueError."""
        mock_settings = MagicMock()
        mock_settings.STORAGE_MODE = "invalid"

        with patch("app.services.storage_factory.settings", mock_settings):
            with pytest.raises(ValueError, match="Invalid STORAGE_MODE"):
                create_storage_service()

    async def test_create_storage_empty_mode(self):
        """Test empty storage mode raises ValueError."""
        mock_settings = MagicMock()
        mock_settings.STORAGE_MODE = ""

        with patch("app.services.storage_factory.settings", mock_settings):
            with pytest.raises(ValueError, match="Invalid STORAGE_MODE"):
                create_storage_service()

    # =========================================================================
    # Configuration Validation Tests
    # =========================================================================

    async def test_local_storage_creates_directory(self, tmp_path):
        """Test local storage creates base directory if missing."""
        non_existent = tmp_path / "new_storage_dir"

        mock_settings = MagicMock()
        mock_settings.STORAGE_MODE = "local"
        mock_settings.LOCAL_STORAGE_PATH = str(non_existent)
        mock_settings.LOCAL_STORAGE_BASE_URL = None

        with patch("app.services.storage_factory.settings", mock_settings):
            service = create_storage_service()

        assert non_existent.exists()
        assert isinstance(service, LocalAudioStorageService)

    async def test_s3_storage_bucket_configured(self):
        """Test S3 storage uses configured bucket name."""
        mock_settings = MagicMock()
        mock_settings.STORAGE_MODE = "s3"
        mock_settings.S3_EPISODE_BUCKET = "my-custom-bucket"
        mock_settings.AWS_REGION = "eu-west-1"

        with patch("app.services.storage_factory.settings", mock_settings):
            with patch("app.services.audio_storage_service.boto3"):
                service = create_storage_service()

        assert service.bucket == "my-custom-bucket"
        assert service.region == "eu-west-1"

    # =========================================================================
    # Service Interface Tests
    # =========================================================================

    async def test_local_storage_interface_methods(self, tmp_path):
        """Test local storage service has required interface methods."""
        mock_settings = MagicMock()
        mock_settings.STORAGE_MODE = "local"
        mock_settings.LOCAL_STORAGE_PATH = str(tmp_path)
        mock_settings.LOCAL_STORAGE_BASE_URL = None

        with patch("app.services.storage_factory.settings", mock_settings):
            service = create_storage_service()

        # Verify interface methods exist
        assert hasattr(service, "upload_audio")
        assert hasattr(service, "download_audio")
        assert hasattr(service, "file_exists")
        assert hasattr(service, "generate_public_url")
        assert hasattr(service, "get_audio_duration")

    async def test_s3_storage_interface_methods(self):
        """Test S3 storage service has required interface methods."""
        mock_settings = MagicMock()
        mock_settings.STORAGE_MODE = "s3"
        mock_settings.S3_EPISODE_BUCKET = "test-bucket"
        mock_settings.AWS_REGION = "us-east-1"

        with patch("app.services.storage_factory.settings", mock_settings):
            with patch("app.services.audio_storage_service.boto3"):
                service = create_storage_service()

        # Verify interface methods exist
        assert hasattr(service, "upload_audio")
        assert hasattr(service, "download_audio")
        assert hasattr(service, "file_exists")
        assert hasattr(service, "generate_public_url")
        assert hasattr(service, "get_audio_duration")

    # =========================================================================
    # Environment Switching Tests
    # =========================================================================

    async def test_switch_between_storage_modes(self, tmp_path):
        """Test that storage mode can be switched dynamically."""
        # First create local
        mock_settings = MagicMock()
        mock_settings.STORAGE_MODE = "local"
        mock_settings.LOCAL_STORAGE_PATH = str(tmp_path)
        mock_settings.LOCAL_STORAGE_BASE_URL = None

        with patch("app.services.storage_factory.settings", mock_settings):
            local_service = create_storage_service()

        assert isinstance(local_service, LocalAudioStorageService)

        # Then create S3
        mock_settings.STORAGE_MODE = "s3"
        mock_settings.S3_EPISODE_BUCKET = "bucket"
        mock_settings.AWS_REGION = "us-east-1"

        with patch("app.services.storage_factory.settings", mock_settings):
            with patch("app.services.audio_storage_service.boto3"):
                s3_service = create_storage_service()

        assert isinstance(s3_service, AudioStorageService)
