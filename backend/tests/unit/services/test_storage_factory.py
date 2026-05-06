"""
Unit tests for storage_factory.

Tests storage service factory pattern for creating appropriate storage backends.
"""

import pytest
from unittest.mock import MagicMock, patch

from app.services.storage_factory import create_storage_service


class TestCreateStorageService:
    """Tests for create_storage_service factory function."""

    @pytest.fixture
    def mock_settings(self):
        """Create mock settings object."""
        settings = MagicMock()
        settings.STORAGE_MODE = "local"
        settings.LOCAL_STORAGE_PATH = "/tmp/audio"
        settings.LOCAL_STORAGE_BASE_URL = "http://localhost:8000/audio"
        settings.S3_EPISODE_BUCKET = "test-bucket"
        settings.AWS_REGION = "us-east-1"
        settings.S3_ENDPOINT_URL = None  # Explicitly set to None for S3 tests
        return settings

    def test_create_local_storage_service(self, mock_settings):
        """Test creating local storage service."""
        mock_settings.STORAGE_MODE = "local"

        with patch("app.services.storage_factory.settings", mock_settings):
            with patch("app.services.storage_factory.LocalAudioStorageService") as MockLocal:
                mock_instance = MagicMock()
                MockLocal.return_value = mock_instance

                result = create_storage_service()

                MockLocal.assert_called_once_with(
                    base_path=mock_settings.LOCAL_STORAGE_PATH,
                    base_url=mock_settings.LOCAL_STORAGE_BASE_URL,
                )
                assert result is mock_instance

    def test_create_local_storage_service_uppercase(self, mock_settings):
        """Test that STORAGE_MODE is case-insensitive (LOCAL)."""
        mock_settings.STORAGE_MODE = "LOCAL"

        with patch("app.services.storage_factory.settings", mock_settings):
            with patch("app.services.storage_factory.LocalAudioStorageService") as MockLocal:
                mock_instance = MagicMock()
                MockLocal.return_value = mock_instance

                result = create_storage_service()

                MockLocal.assert_called_once()
                assert result is mock_instance

    def test_create_s3_storage_service(self, mock_settings):
        """Test creating S3 storage service."""
        mock_settings.STORAGE_MODE = "s3"

        with patch("app.services.storage_factory.settings", mock_settings):
            with patch("app.services.storage_factory.AudioStorageService") as MockS3:
                mock_instance = MagicMock()
                MockS3.return_value = mock_instance

                result = create_storage_service()

                MockS3.assert_called_once_with(
                    bucket=mock_settings.S3_EPISODE_BUCKET,
                    endpoint_url=None,
                    region=mock_settings.AWS_REGION,
                    cdn_base_url=None,
                )
                assert result is mock_instance

    def test_create_s3_storage_service_uppercase(self, mock_settings):
        """Test that STORAGE_MODE is case-insensitive (S3)."""
        mock_settings.STORAGE_MODE = "S3"

        with patch("app.services.storage_factory.settings", mock_settings):
            with patch("app.services.storage_factory.AudioStorageService") as MockS3:
                mock_instance = MagicMock()
                MockS3.return_value = mock_instance

                result = create_storage_service()

                MockS3.assert_called_once()
                assert result is mock_instance

    def test_invalid_storage_mode_raises_error(self, mock_settings):
        """Test that invalid STORAGE_MODE raises ValueError."""
        mock_settings.STORAGE_MODE = "invalid_mode"

        with patch("app.services.storage_factory.settings", mock_settings):
            with pytest.raises(ValueError) as exc_info:
                create_storage_service()

            assert "Invalid STORAGE_MODE" in str(exc_info.value)
            assert "invalid_mode" in str(exc_info.value)
            assert "'local' or 's3'" in str(exc_info.value)

    def test_invalid_storage_mode_azure(self, mock_settings):
        """Test that unsupported storage backends raise ValueError."""
        mock_settings.STORAGE_MODE = "azure"

        with patch("app.services.storage_factory.settings", mock_settings):
            with pytest.raises(ValueError) as exc_info:
                create_storage_service()

            assert "Invalid STORAGE_MODE" in str(exc_info.value)

    def test_invalid_storage_mode_gcs(self, mock_settings):
        """Test that GCS storage mode raises ValueError."""
        mock_settings.STORAGE_MODE = "gcs"

        with patch("app.services.storage_factory.settings", mock_settings):
            with pytest.raises(ValueError) as exc_info:
                create_storage_service()

            assert "Invalid STORAGE_MODE" in str(exc_info.value)

    def test_invalid_storage_mode_empty_string(self, mock_settings):
        """Test that empty STORAGE_MODE raises ValueError."""
        mock_settings.STORAGE_MODE = ""

        with patch("app.services.storage_factory.settings", mock_settings):
            with pytest.raises(ValueError) as exc_info:
                create_storage_service()

            assert "Invalid STORAGE_MODE" in str(exc_info.value)

    def test_local_storage_logs_info(self, mock_settings):
        """Test that local storage creation logs info."""
        mock_settings.STORAGE_MODE = "local"

        with patch("app.services.storage_factory.settings", mock_settings):
            with patch("app.services.storage_factory.LocalAudioStorageService"):
                with patch("app.services.storage_factory.logger") as mock_logger:
                    create_storage_service()

                    mock_logger.info.assert_called_once()
                    call_args = mock_logger.info.call_args
                    assert "storage_factory_creating_local" in call_args[0]

    def test_s3_storage_logs_info(self, mock_settings):
        """Test that S3 storage creation logs info."""
        mock_settings.STORAGE_MODE = "s3"

        with patch("app.services.storage_factory.settings", mock_settings):
            with patch("app.services.storage_factory.AudioStorageService"):
                with patch("app.services.storage_factory.logger") as mock_logger:
                    create_storage_service()

                    mock_logger.info.assert_called_once()
                    call_args = mock_logger.info.call_args
                    assert "storage_factory_creating_s3" in call_args[0]

    def test_local_storage_passes_correct_settings(self, mock_settings):
        """Test local storage is created with correct path and URL."""
        mock_settings.STORAGE_MODE = "local"
        mock_settings.LOCAL_STORAGE_PATH = "/custom/path"
        mock_settings.LOCAL_STORAGE_BASE_URL = "https://custom.url/audio"

        with patch("app.services.storage_factory.settings", mock_settings):
            with patch("app.services.storage_factory.LocalAudioStorageService") as MockLocal:
                create_storage_service()

                MockLocal.assert_called_once_with(
                    base_path="/custom/path",
                    base_url="https://custom.url/audio",
                )

    def test_s3_storage_passes_correct_settings(self, mock_settings):
        """Test S3 storage is created with correct bucket and region."""
        mock_settings.STORAGE_MODE = "s3"
        mock_settings.S3_EPISODE_BUCKET = "custom-bucket"
        mock_settings.AWS_REGION = "eu-west-1"

        with patch("app.services.storage_factory.settings", mock_settings):
            with patch("app.services.storage_factory.AudioStorageService") as MockS3:
                create_storage_service()

                MockS3.assert_called_once_with(
                    bucket="custom-bucket",
                    endpoint_url=None,
                    region="eu-west-1",
                    cdn_base_url=None,
                )
