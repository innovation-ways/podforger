"""
Unit tests for File Storage.

Tests local filesystem storage with proper path handling.
Following TDD: Write tests FIRST, then implement to make them pass.
"""

import pytest
from pathlib import Path

from tts_service.storage.file_storage import FileStorage
from tests.conftest import create_test_audio_file


class TestFileStorage:
    """Test suite for FileStorage"""

    def test_save_file_to_correct_location(self, tmp_output_dir, tmp_audio_dir):
        """Should save file to correct nested location"""
        # Arrange
        storage = FileStorage(output_dir=str(tmp_output_dir))

        # Create source file
        source_file = create_test_audio_file(tmp_audio_dir / "source.mp3")

        # Act
        relative_path = "podcast_1/episode_123/segment_456.mp3"
        saved_path = storage.save(str(source_file), relative_path)

        # Assert
        assert Path(saved_path).exists()
        assert "podcast_1" in saved_path
        assert "episode_123" in saved_path
        assert "segment_456.mp3" in saved_path

    def test_creates_nested_directories(self, tmp_output_dir, tmp_audio_dir):
        """Should create nested directories if they don't exist"""
        # Arrange
        storage = FileStorage(output_dir=str(tmp_output_dir))

        source_file = create_test_audio_file(tmp_audio_dir / "source.mp3")

        # Act
        relative_path = "deep/nested/path/file.mp3"
        saved_path = storage.save(str(source_file), relative_path)

        # Assert
        assert Path(saved_path).exists()
        assert Path(saved_path).parent.name == "path"
        assert Path(saved_path).parent.parent.name == "nested"

    def test_get_url_returns_correct_path(self, tmp_output_dir):
        """Should generate correct URL for file"""
        # Arrange
        storage = FileStorage(output_dir=str(tmp_output_dir))

        # Act
        url = storage.get_url("podcast_1/episode_123/final.mp3")

        # Assert
        assert "podcast_1/episode_123/final.mp3" in url

    def test_source_file_not_found_raises_error(self, tmp_output_dir):
        """Should raise FileNotFoundError if source file doesn't exist"""
        # Arrange
        storage = FileStorage(output_dir=str(tmp_output_dir))

        # Act & Assert
        with pytest.raises(FileNotFoundError):
            storage.save("/nonexistent/file.mp3", "output.mp3")

    def test_validates_path_security(self, tmp_output_dir, tmp_audio_dir):
        """Should prevent directory traversal attacks"""
        # Arrange
        storage = FileStorage(output_dir=str(tmp_output_dir))
        source_file = create_test_audio_file(tmp_audio_dir / "source.mp3")

        # Act & Assert
        # Attempting to use .. in path should be blocked or normalized
        with pytest.raises(ValueError, match="Invalid path"):
            storage.save(str(source_file), "../../../etc/passwd")
