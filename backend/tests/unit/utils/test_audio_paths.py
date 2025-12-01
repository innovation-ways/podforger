"""Unit tests for audio_paths module."""

from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from app.utils.audio_paths import (
    ensure_directory_exists,
    get_episode_audio_path,
    get_segment_audio_path,
    sanitize_filename,
)


class TestSanitizeFilename:
    """Tests for sanitize_filename function."""

    def test_normal_text(self):
        """Test sanitization of normal text."""
        result = sanitize_filename("hello_world")
        assert result == "hello_world"

    def test_text_with_spaces(self):
        """Test spaces are converted to underscores."""
        result = sanitize_filename("hello world")
        assert result == "hello_world"

    def test_text_with_multiple_spaces(self):
        """Test multiple spaces become single underscore."""
        result = sanitize_filename("hello   world")
        assert result == "hello_world"

    def test_invalid_chars_less_than(self):
        """Test less-than character is removed."""
        result = sanitize_filename("hello<world")
        assert result == "helloworld"

    def test_invalid_chars_greater_than(self):
        """Test greater-than character is removed."""
        result = sanitize_filename("hello>world")
        assert result == "helloworld"

    def test_invalid_chars_colon(self):
        """Test colon character is removed."""
        result = sanitize_filename("hello:world")
        assert result == "helloworld"

    def test_invalid_chars_double_quote(self):
        """Test double quote character is removed."""
        result = sanitize_filename('hello"world')
        assert result == "helloworld"

    def test_invalid_chars_forward_slash(self):
        """Test forward slash character is removed."""
        result = sanitize_filename("hello/world")
        assert result == "helloworld"

    def test_invalid_chars_backslash(self):
        """Test backslash character is removed."""
        result = sanitize_filename("hello\\world")
        assert result == "helloworld"

    def test_invalid_chars_pipe(self):
        """Test pipe character is removed."""
        result = sanitize_filename("hello|world")
        assert result == "helloworld"

    def test_invalid_chars_question_mark(self):
        """Test question mark character is removed."""
        result = sanitize_filename("hello?world")
        assert result == "helloworld"

    def test_invalid_chars_asterisk(self):
        """Test asterisk character is removed."""
        result = sanitize_filename("hello*world")
        assert result == "helloworld"

    def test_multiple_invalid_chars(self):
        """Test multiple invalid characters are removed."""
        result = sanitize_filename('hello<>:"/\\|?*world')
        assert result == "helloworld"

    def test_multiple_underscores_collapsed(self):
        """Test multiple underscores are collapsed to single."""
        result = sanitize_filename("hello___world")
        assert result == "hello_world"

    def test_leading_underscore_stripped(self):
        """Test leading underscore is stripped."""
        result = sanitize_filename("_hello_world")
        assert result == "hello_world"

    def test_trailing_underscore_stripped(self):
        """Test trailing underscore is stripped."""
        result = sanitize_filename("hello_world_")
        assert result == "hello_world"

    def test_leading_and_trailing_underscores_stripped(self):
        """Test both leading and trailing underscores are stripped."""
        result = sanitize_filename("__hello_world__")
        assert result == "hello_world"

    def test_text_truncated_to_100_chars(self):
        """Test text is truncated to 100 characters."""
        long_text = "a" * 150
        result = sanitize_filename(long_text)
        assert len(result) == 100
        assert result == "a" * 100

    def test_empty_string(self):
        """Test empty string returns empty string."""
        result = sanitize_filename("")
        assert result == ""

    def test_only_invalid_chars(self):
        """Test string with only invalid characters returns empty string."""
        result = sanitize_filename('<>:"/\\|?*')
        assert result == ""

    def test_only_spaces(self):
        """Test string with only spaces returns empty string."""
        result = sanitize_filename("   ")
        assert result == ""

    def test_spaces_and_invalid_chars(self):
        """Test string with spaces that become underscores then get stripped."""
        result = sanitize_filename(" hello world ")
        assert result == "hello_world"

    def test_mixed_invalid_and_spaces(self):
        """Test combination of invalid chars and spaces."""
        result = sanitize_filename("hello <world> test")
        assert result == "hello_world_test"

    def test_unicode_preserved(self):
        """Test unicode characters are preserved."""
        result = sanitize_filename("hello_wörld")
        assert result == "hello_wörld"

    def test_numbers_preserved(self):
        """Test numbers are preserved."""
        result = sanitize_filename("hello123world456")
        assert result == "hello123world456"

    def test_special_chars_preserved(self):
        """Test allowed special characters are preserved."""
        result = sanitize_filename("hello-world.test")
        assert result == "hello-world.test"


class TestGetSegmentAudioPath:
    """Tests for get_segment_audio_path function."""

    def test_basic_path_generation(self):
        """Test basic segment audio path generation."""
        episode_date = datetime(2024, 1, 15, 12, 0, 0)
        result = get_segment_audio_path(
            podcast_id=1,
            episode_number=5,
            episode_date=episode_date,
            segment_type="intro",
            segment_order=1,
        )
        expected = "/output/podcast_1/episode_5/20240115_Episode_5_intro_1.mp3"
        assert result == expected

    def test_different_segment_types(self):
        """Test path generation with different segment types."""
        episode_date = datetime(2024, 6, 20)
        segment_types = ["intro", "news", "topic", "outro", "main_transition", "quick_transition"]

        for segment_type in segment_types:
            result = get_segment_audio_path(
                podcast_id=2,
                episode_number=10,
                episode_date=episode_date,
                segment_type=segment_type,
                segment_order=1,
            )
            assert segment_type in result
            assert result.startswith("/output/podcast_2/episode_10/")

    def test_date_formatting(self):
        """Test date is formatted as YYYYMMDD."""
        dates_to_test = [
            (datetime(2024, 1, 1), "20240101"),
            (datetime(2024, 12, 31), "20241231"),
            (datetime(2025, 7, 15), "20250715"),
        ]

        for date, expected_str in dates_to_test:
            result = get_segment_audio_path(
                podcast_id=1,
                episode_number=1,
                episode_date=date,
                segment_type="intro",
                segment_order=1,
            )
            assert expected_str in result

    def test_segment_order_in_filename(self):
        """Test segment order is included in filename."""
        episode_date = datetime(2024, 3, 10)
        for order in [1, 5, 10, 99]:
            result = get_segment_audio_path(
                podcast_id=1,
                episode_number=1,
                episode_date=episode_date,
                segment_type="topic",
                segment_order=order,
            )
            assert f"_topic_{order}.mp3" in result

    def test_large_podcast_and_episode_ids(self):
        """Test with large podcast and episode IDs."""
        episode_date = datetime(2024, 5, 5)
        result = get_segment_audio_path(
            podcast_id=9999,
            episode_number=1000,
            episode_date=episode_date,
            segment_type="news",
            segment_order=50,
        )
        expected = "/output/podcast_9999/episode_1000/20240505_Episode_1000_news_50.mp3"
        assert result == expected

    def test_path_ends_with_mp3(self):
        """Test path always ends with .mp3 extension."""
        episode_date = datetime(2024, 1, 1)
        result = get_segment_audio_path(
            podcast_id=1,
            episode_number=1,
            episode_date=episode_date,
            segment_type="outro",
            segment_order=1,
        )
        assert result.endswith(".mp3")

    def test_path_structure(self):
        """Test path follows expected directory structure."""
        episode_date = datetime(2024, 8, 25)
        result = get_segment_audio_path(
            podcast_id=3,
            episode_number=7,
            episode_date=episode_date,
            segment_type="topic",
            segment_order=2,
        )
        parts = result.split("/")
        assert parts[0] == ""  # Leading slash
        assert parts[1] == "output"
        assert parts[2] == "podcast_3"
        assert parts[3] == "episode_7"
        assert parts[4] == "20240825_Episode_7_topic_2.mp3"


class TestGetEpisodeAudioPath:
    """Tests for get_episode_audio_path function."""

    def test_basic_path_generation(self):
        """Test basic episode audio path generation."""
        result = get_episode_audio_path(podcast_id=1, episode_number=5)
        expected = "/output/podcast_1/episode_5/episode_5.mp3"
        assert result == expected

    def test_different_podcast_ids(self):
        """Test path generation with different podcast IDs."""
        for podcast_id in [1, 10, 100, 9999]:
            result = get_episode_audio_path(podcast_id=podcast_id, episode_number=1)
            assert f"podcast_{podcast_id}" in result

    def test_different_episode_numbers(self):
        """Test path generation with different episode numbers."""
        for episode_number in [1, 10, 100, 9999]:
            result = get_episode_audio_path(podcast_id=1, episode_number=episode_number)
            assert f"episode_{episode_number}" in result

    def test_path_ends_with_mp3(self):
        """Test path always ends with .mp3 extension."""
        result = get_episode_audio_path(podcast_id=1, episode_number=1)
        assert result.endswith(".mp3")

    def test_path_structure(self):
        """Test path follows expected directory structure."""
        result = get_episode_audio_path(podcast_id=5, episode_number=20)
        parts = result.split("/")
        assert parts[0] == ""  # Leading slash
        assert parts[1] == "output"
        assert parts[2] == "podcast_5"
        assert parts[3] == "episode_20"
        assert parts[4] == "episode_20.mp3"

    def test_episode_number_in_both_directory_and_filename(self):
        """Test episode number appears in both directory and filename."""
        result = get_episode_audio_path(podcast_id=1, episode_number=42)
        assert "/episode_42/" in result
        assert "/episode_42.mp3" in result


class TestEnsureDirectoryExists:
    """Tests for ensure_directory_exists function."""

    @patch("app.utils.audio_paths.Path")
    def test_creates_parent_directory(self, mock_path_class):
        """Test that parent directory is created."""
        mock_path = MagicMock()
        mock_parent = MagicMock()
        mock_path.parent = mock_parent
        mock_path_class.return_value = mock_path

        ensure_directory_exists("/output/podcast_1/episode_5/file.mp3")

        mock_path_class.assert_called_once_with("/output/podcast_1/episode_5/file.mp3")
        mock_parent.mkdir.assert_called_once_with(parents=True, exist_ok=True)

    @patch("app.utils.audio_paths.Path")
    def test_handles_nested_paths(self, mock_path_class):
        """Test handling of deeply nested paths."""
        mock_path = MagicMock()
        mock_parent = MagicMock()
        mock_path.parent = mock_parent
        mock_path_class.return_value = mock_path

        ensure_directory_exists("/a/b/c/d/e/f/file.txt")

        mock_path_class.assert_called_once_with("/a/b/c/d/e/f/file.txt")
        mock_parent.mkdir.assert_called_once_with(parents=True, exist_ok=True)

    @patch("app.utils.audio_paths.Path")
    def test_parents_true_creates_intermediate_dirs(self, mock_path_class):
        """Test that parents=True is passed to create intermediate directories."""
        mock_path = MagicMock()
        mock_parent = MagicMock()
        mock_path.parent = mock_parent
        mock_path_class.return_value = mock_path

        ensure_directory_exists("/new/path/to/file.mp3")

        # Verify parents=True is passed
        call_kwargs = mock_parent.mkdir.call_args[1]
        assert call_kwargs["parents"] is True

    @patch("app.utils.audio_paths.Path")
    def test_exist_ok_true_no_error_if_exists(self, mock_path_class):
        """Test that exist_ok=True is passed to avoid errors if directory exists."""
        mock_path = MagicMock()
        mock_parent = MagicMock()
        mock_path.parent = mock_parent
        mock_path_class.return_value = mock_path

        ensure_directory_exists("/existing/path/file.mp3")

        # Verify exist_ok=True is passed
        call_kwargs = mock_parent.mkdir.call_args[1]
        assert call_kwargs["exist_ok"] is True
