"""
Unit tests for Local Storage Service (DD-F007 Phase 1 Step 1.2)

Tests verify local filesystem storage operations.
"""

import pytest
import tempfile
import shutil
from pathlib import Path


class TestLocalStorageService:
    """Tests for LocalStorageService"""

    @pytest.mark.asyncio
    async def test_save_copies_file_to_output_dir(self):
        """save() should copy file to output directory"""
        from tts_service.storage.local_storage import LocalStorageService

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test input file
            input_file = Path(tmpdir) / "input.wav"
            input_file.write_text("test audio data")

            # Create storage service
            output_dir = Path(tmpdir) / "output"
            storage = LocalStorageService(output_dir=str(output_dir))

            # Save file
            uri = await storage.save(
                local_path=str(input_file),
                key="episodes/123/segment_1.wav"
            )

            # Assert: File copied to correct location
            expected_path = output_dir / "episodes/123/segment_1.wav"
            assert expected_path.exists()
            assert expected_path.read_text() == "test audio data"

            # Assert: URI is file:// URI
            assert uri.startswith("file://")
            assert str(expected_path) in uri

    @pytest.mark.asyncio
    async def test_save_creates_parent_directories(self):
        """save() should create parent directories if they don't exist"""
        from tts_service.storage.local_storage import LocalStorageService

        with tempfile.TemporaryDirectory() as tmpdir:
            input_file = Path(tmpdir) / "input.wav"
            input_file.write_text("test data")

            output_dir = Path(tmpdir) / "output"
            storage = LocalStorageService(output_dir=str(output_dir))

            # Save with nested path
            await storage.save(
                local_path=str(input_file),
                key="deep/nested/path/file.wav"
            )

            # Assert: Directories created
            assert (output_dir / "deep/nested/path/file.wav").exists()

    @pytest.mark.asyncio
    async def test_get_download_url_returns_api_path(self):
        """get_download_url() should return backend API path"""
        from tts_service.storage.local_storage import LocalStorageService

        storage = LocalStorageService(output_dir="/tmp/output")

        url = await storage.get_download_url(
            key="episodes/123/final.mp3"
        )

        assert url == "/api/v1/audio/download/episodes/123/final.mp3"

    @pytest.mark.asyncio
    async def test_get_streaming_url_returns_api_path(self):
        """get_streaming_url() should return backend API streaming path"""
        from tts_service.storage.local_storage import LocalStorageService

        storage = LocalStorageService(output_dir="/tmp/output")

        url = await storage.get_streaming_url(
            key="episodes/123/final.mp3"
        )

        assert url == "/api/v1/audio/stream/episodes/123/final.mp3"

    @pytest.mark.asyncio
    async def test_exists_returns_true_if_file_exists(self):
        """exists() should return True if file exists"""
        from tts_service.storage.local_storage import LocalStorageService

        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir)
            storage = LocalStorageService(output_dir=str(output_dir))

            # Create file
            test_file = output_dir / "test.wav"
            test_file.write_text("data")

            # Check exists
            exists = await storage.exists(key="test.wav")
            assert exists is True

    @pytest.mark.asyncio
    async def test_exists_returns_false_if_file_not_exists(self):
        """exists() should return False if file doesn't exist"""
        from tts_service.storage.local_storage import LocalStorageService

        with tempfile.TemporaryDirectory() as tmpdir:
            storage = LocalStorageService(output_dir=tmpdir)

            exists = await storage.exists(key="nonexistent.wav")
            assert exists is False

    @pytest.mark.asyncio
    async def test_delete_removes_file(self):
        """delete() should remove file from storage"""
        from tts_service.storage.local_storage import LocalStorageService

        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir)
            storage = LocalStorageService(output_dir=str(output_dir))

            # Create file
            test_file = output_dir / "test.wav"
            test_file.write_text("data")
            assert test_file.exists()

            # Delete
            await storage.delete(key="test.wav")

            # Assert: File removed
            assert not test_file.exists()

    @pytest.mark.asyncio
    async def test_delete_does_not_error_if_file_missing(self):
        """delete() should not error if file doesn't exist"""
        from tts_service.storage.local_storage import LocalStorageService

        with tempfile.TemporaryDirectory() as tmpdir:
            storage = LocalStorageService(output_dir=tmpdir)

            # Should not raise
            await storage.delete(key="nonexistent.wav")

    def test_get_local_path_returns_absolute_path(self):
        """get_local_path() should return absolute path for key"""
        from tts_service.storage.local_storage import LocalStorageService

        storage = LocalStorageService(output_dir="/output")

        path = storage.get_local_path(key="episodes/123/final.mp3")

        assert path == Path("/output/episodes/123/final.mp3")
