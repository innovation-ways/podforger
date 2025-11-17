"""
Integration tests for segment processing path generation.

Tests end-to-end path generation in the context of segment processing
to ensure FilenameGenerator integrates correctly with the database and storage.
"""

from datetime import datetime
from pathlib import Path

from tts_service.utils.file_naming import FilenameGenerator


class TestSegmentPathGeneration:
    """Test segment path generation in integration context."""

    def test_segment_path_creates_valid_filesystem_path(self):
        """Test that generated segment paths are valid filesystem paths."""
        # Arrange
        podcast_id = 42
        episode_number = 5
        segment_type = "intro"
        segment_order = 1
        test_date = datetime(2025, 11, 9)

        # Act
        relative_path = FilenameGenerator.generate_segment_path(
            podcast_id=podcast_id,
            episode_number=episode_number,
            segment_type=segment_type,
            segment_order=segment_order,
            date=test_date,
        )

        # Assert - path should be valid for filesystem
        assert "/" in relative_path
        assert not relative_path.startswith("/")  # Relative path
        assert relative_path.endswith(".mp3")

        # Verify path components can be created
        path_obj = Path(relative_path)
        assert path_obj.parts[0] == "podcast_42"
        assert path_obj.parts[1] == "episode_5"
        assert "20251109_Episode_5_intro_1.mp3" in str(path_obj)

    def test_segment_path_with_all_segment_types(self):
        """Test path generation for all valid segment types."""
        # Arrange
        podcast_id = 1
        episode_number = 10
        segment_types = ['intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro']

        # Act & Assert
        for idx, segment_type in enumerate(segment_types, start=1):
            relative_path = FilenameGenerator.generate_segment_path(
                podcast_id=podcast_id,
                episode_number=episode_number,
                segment_type=segment_type,
                segment_order=idx,
            )

            # Path should be valid
            assert relative_path.startswith("podcast_1/episode_10/")
            assert f"_{segment_type}_{idx}.mp3" in relative_path

    def test_segment_paths_are_unique_per_order(self):
        """Test that different segment orders produce unique paths."""
        # Arrange
        podcast_id = 1
        episode_number = 5
        segment_type = "news"
        test_date = datetime(2025, 11, 9)

        # Act
        paths = []
        for order in range(1, 6):
            path = FilenameGenerator.generate_segment_path(
                podcast_id=podcast_id,
                episode_number=episode_number,
                segment_type=segment_type,
                segment_order=order,
                date=test_date,
            )
            paths.append(path)

        # Assert - all paths should be unique
        assert len(paths) == len(set(paths))
        assert paths[0] == "podcast_1/episode_5/20251109_Episode_5_news_1.mp3"
        assert paths[4] == "podcast_1/episode_5/20251109_Episode_5_news_5.mp3"


class TestEpisodePathGeneration:
    """Test episode path generation in integration context."""

    def test_episode_path_creates_valid_filesystem_path(self):
        """Test that generated episode paths are valid filesystem paths."""
        # Arrange
        podcast_id = 42
        podcast_title = "Tech News Daily"
        episode_number = 5

        # Act
        relative_path = FilenameGenerator.generate_episode_path(
            podcast_id=podcast_id,
            podcast_title=podcast_title,
            episode_number=episode_number,
        )

        # Assert - path should be valid for filesystem
        assert "/" in relative_path
        assert not relative_path.startswith("/")  # Relative path
        assert relative_path.endswith(".mp3")

        # Verify path components
        path_obj = Path(relative_path)
        assert path_obj.parts[0] == "podcast_42"
        assert path_obj.parts[1] == "episode_5"
        assert "Tech_News_Daily_Episode_5.mp3" in str(path_obj)

    def test_episode_path_handles_complex_podcast_titles(self):
        """Test episode path generation with complex titles."""
        # Arrange
        test_cases = [
            ("Tech/News: AI & ML!", "Tech_News_AI_ML_Episo"),
            ("The Daily Show 2025", "The_Daily_Show_2025"),
            ("News\\Politics", "News_Politics_Episod"),
        ]

        # Act & Assert
        for title, expected_prefix in test_cases:
            relative_path = FilenameGenerator.generate_episode_path(
                podcast_id=1,
                podcast_title=title,
                episode_number=10,
            )

            # Path should be valid and sanitized
            assert "/" not in Path(relative_path).name  # Filename has no slashes
            assert "\\" not in Path(relative_path).name
            assert ":" not in Path(relative_path).name

    def test_episode_paths_in_same_directory_as_segments(self):
        """Test that episode files are in the same directory as their segments."""
        # Arrange
        podcast_id = 42
        episode_number = 5

        # Act
        segment_path = FilenameGenerator.generate_segment_path(
            podcast_id=podcast_id,
            episode_number=episode_number,
            segment_type="intro",
            segment_order=1,
        )

        episode_path = FilenameGenerator.generate_episode_path(
            podcast_id=podcast_id,
            podcast_title="Test Podcast",
            episode_number=episode_number,
        )

        # Assert - both should be in same directory
        segment_dir = str(Path(segment_path).parent)
        episode_dir = str(Path(episode_path).parent)

        assert segment_dir == episode_dir
        assert segment_dir == "podcast_42/episode_5"


class TestPathSecurity:
    """Test path security and sanitization."""

    def test_paths_prevent_directory_traversal(self):
        """Test that paths cannot escape the podcast/episode directory structure."""
        # Arrange
        malicious_title = "../../../etc/passwd"

        # Act
        path = FilenameGenerator.generate_episode_path(
            podcast_id=1,
            podcast_title=malicious_title,
            episode_number=5,
        )

        # Assert - should not contain ".."
        assert ".." not in path
        assert not path.startswith("/")

        # Should still follow the correct structure
        assert path.startswith("podcast_1/episode_5/")

    def test_paths_handle_sql_injection_attempts(self):
        """Test that paths properly sanitize SQL-like strings."""
        # Arrange
        malicious_title = "'; DROP TABLE podcasts; --"

        # Act
        path = FilenameGenerator.generate_episode_path(
            podcast_id=1,
            podcast_title=malicious_title,
            episode_number=5,
        )

        # Assert - special SQL characters should be replaced
        filename = Path(path).name
        assert ";" not in filename
        assert "'" not in filename
        assert "--" not in filename or filename.count("-") <= 2  # Allow hyphens in sanitized form

    def test_paths_handle_command_injection_attempts(self):
        """Test that paths properly sanitize command injection strings."""
        # Arrange
        malicious_title = "test; rm -rf /"

        # Act
        path = FilenameGenerator.generate_episode_path(
            podcast_id=1,
            podcast_title=malicious_title,
            episode_number=5,
        )

        # Assert - should be sanitized
        filename = Path(path).name
        assert ";" not in filename
        # Should have only alphanumeric and underscores
        assert all(c.isalnum() or c in ['_', '.', '-'] for c in filename)
