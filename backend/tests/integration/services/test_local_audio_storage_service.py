"""
Integration tests for LocalAudioStorageService.

Tests local file storage operations including upload, download, and file management.
"""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
import json

from app.services.local_audio_storage_service import LocalAudioStorageService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestLocalAudioStorageService:
    """Tests for LocalAudioStorageService."""

    @pytest.fixture
    def temp_storage_dir(self, tmp_path: Path) -> Path:
        """Create a temporary storage directory."""
        storage_dir = tmp_path / "audio_storage"
        storage_dir.mkdir(parents=True, exist_ok=True)
        return storage_dir

    @pytest.fixture
    def storage_service(self, temp_storage_dir: Path) -> LocalAudioStorageService:
        """Create LocalAudioStorageService with temp directory."""
        return LocalAudioStorageService(base_path=str(temp_storage_dir), base_url=None)

    @pytest.fixture
    def storage_service_with_url(self, temp_storage_dir: Path) -> LocalAudioStorageService:
        """Create service with base URL configured."""
        return LocalAudioStorageService(
            base_path=str(temp_storage_dir), base_url="http://localhost:8000/audio"
        )

    @pytest.fixture
    def sample_audio_data(self) -> bytes:
        """Create sample audio data."""
        # Simulate WAV file header + content
        return b"RIFF" + b"\x00" * 44 + b"audio_data" * 100

    # =========================================================================
    # _validate_object_key Tests
    # =========================================================================

    async def test_validate_object_key_valid(self, storage_service: LocalAudioStorageService):
        """Test valid object keys pass validation."""
        # Should not raise
        storage_service._validate_object_key("episodes/ep42/final.mp3")
        storage_service._validate_object_key("segments/seg_1.wav")
        storage_service._validate_object_key("podcast-123/audio.m4a")

    async def test_validate_object_key_path_traversal(
        self, storage_service: LocalAudioStorageService
    ):
        """Test path traversal attempts are blocked."""
        with pytest.raises(ValueError, match="path traversal"):
            storage_service._validate_object_key("../etc/passwd")

        with pytest.raises(ValueError, match="path traversal"):
            storage_service._validate_object_key("episodes/../../../secret.txt")

    async def test_validate_object_key_absolute_path(
        self, storage_service: LocalAudioStorageService
    ):
        """Test absolute paths are rejected."""
        with pytest.raises(ValueError, match="absolute path"):
            storage_service._validate_object_key("/etc/passwd")

    async def test_validate_object_key_empty(self, storage_service: LocalAudioStorageService):
        """Test empty key is rejected."""
        with pytest.raises(ValueError, match="cannot be empty"):
            storage_service._validate_object_key("")

        with pytest.raises(ValueError, match="cannot be empty"):
            storage_service._validate_object_key("   ")

    async def test_validate_object_key_invalid_characters(
        self, storage_service: LocalAudioStorageService
    ):
        """Test keys with invalid characters are rejected."""
        with pytest.raises(ValueError, match="Invalid characters"):
            storage_service._validate_object_key("file with spaces.mp3")

        with pytest.raises(ValueError, match="Invalid characters"):
            storage_service._validate_object_key("file@special!chars.wav")

    # =========================================================================
    # upload_audio Tests
    # =========================================================================

    async def test_upload_audio_success(
        self, storage_service: LocalAudioStorageService, sample_audio_data: bytes
    ):
        """Test successful audio upload."""
        object_key = "episodes/ep1/audio.wav"

        file_uri = await storage_service.upload_audio(sample_audio_data, object_key)

        assert file_uri.startswith("file://")
        assert "episodes/ep1/audio.wav" in file_uri

        # Verify file exists
        file_path = Path(file_uri[7:])  # Remove file://
        assert file_path.exists()
        assert file_path.read_bytes() == sample_audio_data

    async def test_upload_audio_creates_directories(
        self, storage_service: LocalAudioStorageService, sample_audio_data: bytes
    ):
        """Test upload creates parent directories."""
        object_key = "deeply/nested/path/audio.mp3"

        file_uri = await storage_service.upload_audio(sample_audio_data, object_key)

        file_path = Path(file_uri[7:])
        assert file_path.exists()
        assert file_path.parent.name == "path"

    async def test_upload_audio_invalid_key(
        self, storage_service: LocalAudioStorageService, sample_audio_data: bytes
    ):
        """Test upload with invalid key raises ValueError."""
        with pytest.raises(ValueError, match="path traversal"):
            await storage_service.upload_audio(sample_audio_data, "../escape.mp3")

    async def test_upload_audio_overwrites_existing(
        self, storage_service: LocalAudioStorageService, sample_audio_data: bytes
    ):
        """Test upload overwrites existing file."""
        object_key = "test/audio.wav"

        # First upload
        await storage_service.upload_audio(b"original data", object_key)

        # Second upload
        file_uri = await storage_service.upload_audio(sample_audio_data, object_key)

        # Verify new data
        file_path = Path(file_uri[7:])
        assert file_path.read_bytes() == sample_audio_data

    # =========================================================================
    # download_audio Tests
    # =========================================================================

    async def test_download_audio_success(
        self, storage_service: LocalAudioStorageService, sample_audio_data: bytes
    ):
        """Test successful audio download."""
        object_key = "test/download.wav"

        # Upload first
        file_uri = await storage_service.upload_audio(sample_audio_data, object_key)

        # Download
        downloaded = await storage_service.download_audio(file_uri)

        assert downloaded == sample_audio_data

    async def test_download_audio_invalid_uri(self, storage_service: LocalAudioStorageService):
        """Test download with invalid URI raises ValueError."""
        with pytest.raises(ValueError, match="Invalid file URI"):
            await storage_service.download_audio("http://wrong/path.mp3")

    async def test_download_audio_not_found(
        self, storage_service: LocalAudioStorageService, temp_storage_dir: Path
    ):
        """Test download non-existent file raises FileNotFoundError."""
        file_uri = f"file://{temp_storage_dir}/nonexistent.mp3"

        with pytest.raises(FileNotFoundError):
            await storage_service.download_audio(file_uri)

    # =========================================================================
    # file_exists Tests
    # =========================================================================

    async def test_file_exists_true(
        self, storage_service: LocalAudioStorageService, sample_audio_data: bytes
    ):
        """Test file_exists returns True for existing file."""
        object_key = "test/exists.wav"
        file_uri = await storage_service.upload_audio(sample_audio_data, object_key)

        assert storage_service.file_exists(file_uri) is True

    async def test_file_exists_false(
        self, storage_service: LocalAudioStorageService, temp_storage_dir: Path
    ):
        """Test file_exists returns False for non-existent file."""
        file_uri = f"file://{temp_storage_dir}/nonexistent.mp3"

        assert storage_service.file_exists(file_uri) is False

    async def test_file_exists_invalid_uri(self, storage_service: LocalAudioStorageService):
        """Test file_exists returns False for invalid URI."""
        assert storage_service.file_exists("http://wrong/path.mp3") is False

    # =========================================================================
    # generate_public_url Tests
    # =========================================================================

    async def test_generate_public_url_with_base_url(
        self, storage_service_with_url: LocalAudioStorageService, temp_storage_dir: Path
    ):
        """Test public URL generation with base URL configured."""
        # Create a file
        file_path = temp_storage_dir / "episodes" / "ep1.mp3"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(b"test")

        file_uri = f"file://{file_path}"

        url = storage_service_with_url.generate_public_url(file_uri)

        assert url == "http://localhost:8000/audio/episodes/ep1.mp3"

    async def test_generate_public_url_without_base_url(
        self, storage_service: LocalAudioStorageService, sample_audio_data: bytes
    ):
        """Test public URL generation without base URL returns file URI."""
        object_key = "test/public.wav"
        file_uri = await storage_service.upload_audio(sample_audio_data, object_key)

        url = storage_service.generate_public_url(file_uri)

        # Without base_url, should return file:// URI
        assert url == file_uri

    async def test_generate_public_url_invalid_uri(self, storage_service: LocalAudioStorageService):
        """Test public URL generation with invalid URI raises ValueError."""
        with pytest.raises(ValueError, match="Invalid file URI"):
            storage_service.generate_public_url("http://wrong/path.mp3")

    # =========================================================================
    # get_audio_duration Tests
    # =========================================================================

    async def test_get_audio_duration_success(
        self, storage_service: LocalAudioStorageService, temp_storage_dir: Path
    ):
        """Test audio duration extraction with mocked ffprobe."""
        # Create a test file
        test_file = temp_storage_dir / "test.wav"
        test_file.write_bytes(b"fake audio data")
        file_uri = f"file://{test_file}"

        # Mock subprocess.run to return ffprobe output
        mock_result = MagicMock()
        mock_result.stdout = json.dumps({"format": {"duration": "125.5"}})

        with patch("subprocess.run", return_value=mock_result):
            duration = await storage_service.get_audio_duration(file_uri)

        assert duration == 125  # Rounded int

    async def test_get_audio_duration_invalid_uri(self, storage_service: LocalAudioStorageService):
        """Test duration extraction with invalid URI raises ValueError."""
        with pytest.raises(ValueError, match="Invalid file URI"):
            await storage_service.get_audio_duration("http://wrong/path.mp3")

    async def test_get_audio_duration_file_not_found(
        self, storage_service: LocalAudioStorageService, temp_storage_dir: Path
    ):
        """Test duration extraction with missing file raises FileNotFoundError."""
        file_uri = f"file://{temp_storage_dir}/nonexistent.mp3"

        with pytest.raises(FileNotFoundError):
            await storage_service.get_audio_duration(file_uri)

    async def test_get_audio_duration_ffprobe_failure(
        self, storage_service: LocalAudioStorageService, temp_storage_dir: Path
    ):
        """Test duration extraction handles ffprobe failures."""
        # Create a test file
        test_file = temp_storage_dir / "corrupt.wav"
        test_file.write_bytes(b"not valid audio")
        file_uri = f"file://{test_file}"

        # Mock subprocess.run to raise CalledProcessError
        import subprocess

        with patch("subprocess.run", side_effect=subprocess.CalledProcessError(1, "ffprobe")):
            with pytest.raises(RuntimeError, match="Failed to extract audio duration"):
                await storage_service.get_audio_duration(file_uri)

    # =========================================================================
    # Integration Scenarios
    # =========================================================================

    async def test_upload_download_roundtrip(
        self, storage_service: LocalAudioStorageService, sample_audio_data: bytes
    ):
        """Test complete upload/download roundtrip."""
        object_key = "roundtrip/test.wav"

        # Upload
        file_uri = await storage_service.upload_audio(sample_audio_data, object_key)

        # Check exists
        assert storage_service.file_exists(file_uri)

        # Download
        downloaded = await storage_service.download_audio(file_uri)
        assert downloaded == sample_audio_data

    async def test_multiple_files_in_same_directory(
        self, storage_service: LocalAudioStorageService
    ):
        """Test storing multiple files in same directory."""
        base_key = "podcast/episodes"

        files = {}
        for i in range(5):
            data = f"audio_content_{i}".encode()
            key = f"{base_key}/ep{i}.mp3"
            uri = await storage_service.upload_audio(data, key)
            files[key] = (uri, data)

        # Verify all files
        for key, (uri, expected_data) in files.items():
            assert storage_service.file_exists(uri)
            downloaded = await storage_service.download_audio(uri)
            assert downloaded == expected_data
