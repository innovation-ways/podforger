"""
Unit tests for FilenameGenerator utility class.

Tests the generation of structured filenames for segment and episode audio files
following TDD (RED-GREEN-REFACTOR) methodology.
"""

import pytest
from datetime import datetime

from tts_service.utils.file_naming import FilenameGenerator


class TestGenerateSegmentPath:
    """Test segment file path generation."""

    def test_generate_segment_path_happy_path(self):
        """Test segment file path follows correct structure."""
        # Arrange
        podcast_id = 42
        episode_number = 5
        segment_type = "intro"
        segment_order = 1
        test_date = datetime(2025, 11, 9)

        # Act
        path = FilenameGenerator.generate_segment_path(
            podcast_id=podcast_id,
            episode_number=episode_number,
            segment_type=segment_type,
            segment_order=segment_order,
            date=test_date,
        )

        # Assert
        assert path == "podcast_42/episode_5/20251109_Episode_5_intro_1.mp3"
        assert "podcast_42/episode_5" in path
        assert "Episode_5_intro_1.mp3" in path

    def test_generate_segment_path_all_segment_types(self):
        """Test path generation for all valid segment types."""
        # Arrange
        podcast_id = 1
        episode_number = 10
        test_date = datetime(2025, 11, 9)
        valid_types = ['intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro']

        # Act & Assert
        for idx, segment_type in enumerate(valid_types, start=1):
            path = FilenameGenerator.generate_segment_path(
                podcast_id=podcast_id,
                episode_number=episode_number,
                segment_type=segment_type,
                segment_order=idx,
                date=test_date,
            )

            assert f"20251109_Episode_10_{segment_type}_{idx}.mp3" in path

    def test_generate_segment_path_validates_positive_podcast_id(self):
        """Test validation rejects negative podcast_id."""
        # Arrange
        invalid_podcast_ids = [0, -1, -100]

        # Act & Assert
        for podcast_id in invalid_podcast_ids:
            with pytest.raises(ValueError, match="podcast_id must be positive"):
                FilenameGenerator.generate_segment_path(
                    podcast_id=podcast_id,
                    episode_number=5,
                    segment_type="intro",
                    segment_order=1,
                )

    def test_generate_segment_path_validates_positive_episode_number(self):
        """Test validation rejects negative episode_number."""
        # Arrange
        invalid_episode_numbers = [0, -1, -50]

        # Act & Assert
        for episode_number in invalid_episode_numbers:
            with pytest.raises(ValueError, match="episode_number must be positive"):
                FilenameGenerator.generate_segment_path(
                    podcast_id=1,
                    episode_number=episode_number,
                    segment_type="intro",
                    segment_order=1,
                )

    def test_generate_segment_path_validates_segment_type(self):
        """Test validation rejects invalid segment_type."""
        # Arrange
        invalid_types = ["invalid", "test", "random", ""]

        # Act & Assert
        for segment_type in invalid_types:
            with pytest.raises(ValueError, match="Invalid segment_type"):
                FilenameGenerator.generate_segment_path(
                    podcast_id=1,
                    episode_number=5,
                    segment_type=segment_type,
                    segment_order=1,
                )

    def test_generate_segment_path_validates_positive_segment_order(self):
        """Test validation rejects negative segment_order."""
        # Arrange
        invalid_orders = [0, -1, -10]

        # Act & Assert
        for segment_order in invalid_orders:
            with pytest.raises(ValueError, match="segment_order must be positive"):
                FilenameGenerator.generate_segment_path(
                    podcast_id=1,
                    episode_number=5,
                    segment_type="intro",
                    segment_order=segment_order,
                )

    def test_generate_segment_path_date_formatting(self):
        """Test date formatting in YYYYMMDD format."""
        # Arrange
        test_dates = [
            (datetime(2025, 1, 1), "20250101"),
            (datetime(2025, 12, 31), "20251231"),
            (datetime(2025, 11, 9), "20251109"),
        ]

        # Act & Assert
        for test_date, expected_date_str in test_dates:
            path = FilenameGenerator.generate_segment_path(
                podcast_id=1,
                episode_number=5,
                segment_type="intro",
                segment_order=1,
                date=test_date,
            )

            assert expected_date_str in path

    def test_generate_segment_path_uses_current_date_when_none(self):
        """Test that current date is used when date parameter is None."""
        # Act
        path = FilenameGenerator.generate_segment_path(
            podcast_id=1,
            episode_number=5,
            segment_type="intro",
            segment_order=1,
            date=None,  # Should use current date
        )

        # Assert - verify format matches expected pattern
        assert "podcast_1/episode_5/" in path
        assert "Episode_5_intro_1.mp3" in path
        # Date should be in YYYYMMDD format (8 digits)
        assert path.split("/")[-1][:8].isdigit()


class TestGenerateEpisodePath:
    """Test episode file path generation."""

    def test_generate_episode_path_happy_path(self):
        """Test final episode path follows correct structure."""
        # Arrange
        podcast_title = "Tech News Daily"
        podcast_id = 42
        episode_number = 5

        # Act
        path = FilenameGenerator.generate_episode_path(
            podcast_id=podcast_id,
            podcast_title=podcast_title,
            episode_number=episode_number,
        )

        # Assert
        assert path == "podcast_42/episode_5/Tech_News_Daily_Episode_5.mp3"

    def test_episode_path_truncates_long_title(self):
        """Test podcast title truncated to 20 characters."""
        # Arrange
        long_title = "This Is A Very Long Podcast Title That Exceeds Twenty Characters"
        podcast_id = 1
        episode_number = 10

        # Act
        path = FilenameGenerator.generate_episode_path(
            podcast_id=podcast_id,
            podcast_title=long_title,
            episode_number=episode_number,
        )

        # Assert
        # First 20 characters: "This Is A Very Long "
        assert "This_Is_A_Very_Long" in path
        assert len(path.split("/")[-1].split("_Episode_")[0]) <= 20

    def test_episode_path_sanitizes_special_characters(self):
        """Test special characters replaced with underscores."""
        # Arrange
        titles_and_expected = [
            ("Tech/News: AI & ML!", "Tech_News__AI___ML_"),
            ("News\\Politics", "News_Politics"),
            ('Test"Quote', "Test_Quote"),
            ("Test<>Angle", "Test__Angle"),
            ("Test|Pipe", "Test_Pipe"),
            ("Test*Star", "Test_Star"),
            ("Test?Question", "Test_Question"),
        ]

        # Act & Assert
        for title, expected_sanitized in titles_and_expected:
            path = FilenameGenerator.generate_episode_path(
                podcast_id=5,
                podcast_title=title,
                episode_number=3,
            )

            filename = path.split("/")[-1]
            # Check that special chars are not in filename
            for char in ['/', '\\', ':', '*', '?', '"', '<', '>', '|']:
                assert char not in filename

    def test_episode_path_validates_positive_podcast_id(self):
        """Test validation rejects negative podcast_id."""
        # Arrange
        invalid_ids = [0, -1, -100]

        # Act & Assert
        for podcast_id in invalid_ids:
            with pytest.raises(ValueError, match="podcast_id must be positive"):
                FilenameGenerator.generate_episode_path(
                    podcast_id=podcast_id,
                    podcast_title="Tech News",
                    episode_number=5,
                )

    def test_episode_path_validates_positive_episode_number(self):
        """Test validation rejects negative episode_number."""
        # Arrange
        invalid_numbers = [0, -1, -50]

        # Act & Assert
        for episode_number in invalid_numbers:
            with pytest.raises(ValueError, match="episode_number must be positive"):
                FilenameGenerator.generate_episode_path(
                    podcast_id=1,
                    podcast_title="Tech News",
                    episode_number=episode_number,
                )

    def test_episode_path_validates_empty_title(self):
        """Test validation rejects empty podcast_title."""
        # Arrange
        invalid_titles = ["", "   ", "\t", "\n"]

        # Act & Assert
        for title in invalid_titles:
            with pytest.raises(ValueError, match="podcast_title cannot be empty"):
                FilenameGenerator.generate_episode_path(
                    podcast_id=1,
                    podcast_title=title,
                    episode_number=5,
                )


class TestSanitizeTitle:
    """Test title sanitization functionality."""

    def test_sanitize_title_replaces_spaces(self):
        """Test spaces replaced with underscores."""
        # Arrange
        title = "Tech News Daily"

        # Act
        sanitized = FilenameGenerator.sanitize_title(title)

        # Assert
        assert sanitized == "Tech_News_Daily"

    def test_sanitize_title_removes_consecutive_underscores(self):
        """Test multiple consecutive underscores collapsed to one."""
        # Arrange - use max_length=30 to test collapse without truncation interference
        titles_and_expected = [
            ("Test   Multiple   Spaces", "Test_Multiple_Spaces"),
            ("Test___Underscores", "Test_Underscores"),
            ("A  B  C", "A_B_C"),
        ]

        # Act & Assert
        for title, expected in titles_and_expected:
            sanitized = FilenameGenerator.sanitize_title(title, max_length=30)
            assert sanitized == expected

    def test_sanitize_title_truncates_to_max_length(self):
        """Test title truncated to max_length (default 20)."""
        # Arrange
        long_title = "This Is A Very Long Podcast Title That Exceeds Limits"

        # Act
        sanitized = FilenameGenerator.sanitize_title(long_title, max_length=20)

        # Assert
        assert len(sanitized) <= 20
        assert sanitized == "This_Is_A_Very_Long"

    def test_sanitize_title_replaces_special_characters(self):
        """Test all non-alphanumeric characters replaced with underscores."""
        # Arrange
        title_with_specials = "News/Tech: AI & ML!"

        # Act
        sanitized = FilenameGenerator.sanitize_title(title_with_specials, max_length=30)

        # Assert
        # Special chars should be replaced with underscores
        for char in ['/', '\\', ':', '*', '?', '"', '<', '>', '|', '&', '!']:
            assert char not in sanitized

        # Should have only alphanumeric and underscores
        assert all(c.isalnum() or c == '_' for c in sanitized)

        # Should be "News_Tech_AI_ML" after sanitization and collapse
        assert sanitized == "News_Tech_AI_ML"

    def test_sanitize_title_strips_leading_trailing_underscores(self):
        """Test leading and trailing underscores are removed."""
        # Arrange
        titles_and_expected = [
            ("_Leading Underscore", "Leading_Underscore"),
            ("Trailing Underscore_", "Trailing_Underscore"),
            ("_Both Sides_", "Both_Sides"),
        ]

        # Act & Assert
        for title, expected in titles_and_expected:
            sanitized = FilenameGenerator.sanitize_title(title)
            assert sanitized == expected

    def test_sanitize_title_custom_max_length(self):
        """Test custom max_length parameter."""
        # Arrange
        title = "This Is A Test Title"

        # Act
        sanitized_10 = FilenameGenerator.sanitize_title(title, max_length=10)
        sanitized_15 = FilenameGenerator.sanitize_title(title, max_length=15)

        # Assert
        assert len(sanitized_10) <= 10
        assert len(sanitized_15) <= 15
        assert sanitized_10 == "This_Is_A"
        assert sanitized_15 == "This_Is_A_Test"


class TestPathStructure:
    """Test overall path structure and format."""

    def test_segment_path_structure_matches_spec(self):
        """Test segment path matches specification format."""
        # Arrange
        test_date = datetime(2025, 11, 9)

        # Act
        path = FilenameGenerator.generate_segment_path(
            podcast_id=42,
            episode_number=5,
            segment_type="intro",
            segment_order=1,
            date=test_date,
        )

        # Assert
        parts = path.split("/")
        assert len(parts) == 3
        assert parts[0] == "podcast_42"
        assert parts[1] == "episode_5"
        assert parts[2] == "20251109_Episode_5_intro_1.mp3"

    def test_episode_path_structure_matches_spec(self):
        """Test episode path matches specification format."""
        # Act
        path = FilenameGenerator.generate_episode_path(
            podcast_id=42,
            podcast_title="Tech News Daily",
            episode_number=5,
        )

        # Assert
        parts = path.split("/")
        assert len(parts) == 3
        assert parts[0] == "podcast_42"
        assert parts[1] == "episode_5"
        assert parts[2] == "Tech_News_Daily_Episode_5.mp3"

    def test_paths_are_relative_not_absolute(self):
        """Test all generated paths are relative (don't start with /)."""
        # Act
        segment_path = FilenameGenerator.generate_segment_path(
            podcast_id=1,
            episode_number=5,
            segment_type="intro",
            segment_order=1,
        )

        episode_path = FilenameGenerator.generate_episode_path(
            podcast_id=1,
            podcast_title="Test",
            episode_number=5,
        )

        # Assert
        assert not segment_path.startswith("/")
        assert not episode_path.startswith("/")

    def test_paths_end_with_mp3_extension(self):
        """Test all paths end with .mp3 extension."""
        # Act
        segment_path = FilenameGenerator.generate_segment_path(
            podcast_id=1,
            episode_number=5,
            segment_type="intro",
            segment_order=1,
        )

        episode_path = FilenameGenerator.generate_episode_path(
            podcast_id=1,
            podcast_title="Test",
            episode_number=5,
        )

        # Assert
        assert segment_path.endswith(".mp3")
        assert episode_path.endswith(".mp3")
