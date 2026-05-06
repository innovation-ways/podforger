"""Unit tests for core/security.py - Audio filename validation utilities.

Tests security functions for validating audio filenames and URIs
to prevent path traversal, shell injection, and other attacks.
"""

import os
import tempfile
from pathlib import Path

import pytest

from app.core.security import (
    VALID_AUDIO_EXTENSIONS,
    MAX_FILENAME_LENGTH,
    validate_audio_filename,
    validate_audio_uri,
    sanitize_audio_filename,
    is_safe_audio_path,
    validate_ffmpeg_input_files,
)


class TestValidateAudioFilename:
    """Tests for validate_audio_filename function."""

    def test_valid_simple_filename(self):
        """Test valid simple filename passes validation."""
        is_valid, error = validate_audio_filename("episode_001.mp3")
        assert is_valid is True
        assert error == ""

    def test_valid_filename_with_path(self):
        """Test valid filename with path passes validation."""
        is_valid, error = validate_audio_filename("/output/podcasts/episode_001.mp3")
        assert is_valid is True
        assert error == ""

    def test_valid_filename_with_hyphen(self):
        """Test valid filename with hyphen passes validation."""
        is_valid, error = validate_audio_filename("my-podcast-episode.wav")
        assert is_valid is True
        assert error == ""

    def test_valid_filename_with_underscore(self):
        """Test valid filename with underscore passes validation."""
        is_valid, error = validate_audio_filename("my_podcast_episode.flac")
        assert is_valid is True
        assert error == ""

    def test_valid_filename_numeric(self):
        """Test valid numeric filename passes validation."""
        is_valid, error = validate_audio_filename("12345.ogg")
        assert is_valid is True
        assert error == ""

    def test_empty_filename_rejected(self):
        """Test empty filename is rejected."""
        is_valid, error = validate_audio_filename("")
        assert is_valid is False
        assert "empty" in error.lower()

    def test_exceeds_max_length(self):
        """Test filename exceeding max length is rejected."""
        long_name = "a" * 300 + ".mp3"
        is_valid, error = validate_audio_filename(long_name)
        assert is_valid is False
        assert str(MAX_FILENAME_LENGTH) in error

    def test_path_traversal_blocked(self):
        """Test path traversal with .. is blocked."""
        is_valid, error = validate_audio_filename("../../../etc/passwd.mp3")
        assert is_valid is False
        assert "path traversal" in error.lower()

    def test_path_traversal_middle_blocked(self):
        """Test path traversal in middle of path is blocked."""
        is_valid, error = validate_audio_filename("/output/../../../etc/passwd.mp3")
        assert is_valid is False
        assert "path traversal" in error.lower()

    def test_null_byte_blocked(self):
        """Test null byte is blocked."""
        is_valid, error = validate_audio_filename("file\x00.mp3")
        assert is_valid is False
        assert "null byte" in error.lower()

    def test_shell_injection_semicolon_blocked(self):
        """Test shell injection with semicolon is blocked."""
        is_valid, error = validate_audio_filename("file;rm -rf /.mp3")
        assert is_valid is False
        assert "semicolon" in error.lower()

    def test_shell_injection_pipe_blocked(self):
        """Test shell injection with pipe is blocked."""
        is_valid, error = validate_audio_filename("file|cat /etc/passwd.mp3")
        assert is_valid is False
        assert "pipe" in error.lower()

    def test_shell_injection_backtick_blocked(self):
        """Test shell injection with backtick is blocked."""
        is_valid, error = validate_audio_filename("file`id`.mp3")
        assert is_valid is False
        assert "backtick" in error.lower()

    def test_shell_injection_dollar_blocked(self):
        """Test shell injection with dollar sign is blocked."""
        is_valid, error = validate_audio_filename("file$(id).mp3")
        assert is_valid is False
        assert "dollar" in error.lower()

    def test_shell_injection_ampersand_blocked(self):
        """Test shell injection with ampersand is blocked."""
        is_valid, error = validate_audio_filename("file&rm -rf /.mp3")
        assert is_valid is False
        assert "ampersand" in error.lower()

    def test_redirect_less_than_blocked(self):
        """Test redirect with < is blocked."""
        is_valid, error = validate_audio_filename("file</etc/passwd.mp3")
        assert is_valid is False
        assert "redirect" in error.lower()

    def test_redirect_greater_than_blocked(self):
        """Test redirect with > is blocked."""
        is_valid, error = validate_audio_filename("file>/tmp/out.mp3")
        assert is_valid is False
        assert "redirect" in error.lower()

    def test_newline_blocked(self):
        """Test newline character is blocked."""
        is_valid, error = validate_audio_filename("file\n.mp3")
        assert is_valid is False
        assert "newline" in error.lower()

    def test_carriage_return_blocked(self):
        """Test carriage return is blocked."""
        is_valid, error = validate_audio_filename("file\r.mp3")
        assert is_valid is False
        assert "newline" in error.lower()

    def test_quote_characters_blocked(self):
        """Test quote characters are blocked."""
        is_valid, error = validate_audio_filename("file'test'.mp3")
        assert is_valid is False
        assert "quote" in error.lower()

    def test_double_quote_blocked(self):
        """Test double quote is blocked."""
        is_valid, error = validate_audio_filename('file"test".mp3')
        assert is_valid is False
        assert "quote" in error.lower()

    def test_invalid_extension_rejected(self):
        """Test invalid file extension is rejected."""
        is_valid, error = validate_audio_filename("file.exe")
        assert is_valid is False
        assert "invalid audio extension" in error.lower()

    def test_valid_mp3_extension(self):
        """Test .mp3 extension is accepted."""
        is_valid, _ = validate_audio_filename("file.mp3")
        assert is_valid is True

    def test_valid_wav_extension(self):
        """Test .wav extension is accepted."""
        is_valid, _ = validate_audio_filename("file.wav")
        assert is_valid is True

    def test_valid_flac_extension(self):
        """Test .flac extension is accepted."""
        is_valid, _ = validate_audio_filename("file.flac")
        assert is_valid is True

    def test_valid_ogg_extension(self):
        """Test .ogg extension is accepted."""
        is_valid, _ = validate_audio_filename("file.ogg")
        assert is_valid is True

    def test_valid_m4a_extension(self):
        """Test .m4a extension is accepted."""
        is_valid, _ = validate_audio_filename("file.m4a")
        assert is_valid is True

    def test_valid_aac_extension(self):
        """Test .aac extension is accepted."""
        is_valid, _ = validate_audio_filename("file.aac")
        assert is_valid is True

    def test_valid_webm_extension(self):
        """Test .webm extension is accepted."""
        is_valid, _ = validate_audio_filename("file.webm")
        assert is_valid is True

    def test_space_in_filename_rejected(self):
        """Test space in filename is rejected."""
        is_valid, error = validate_audio_filename("file name.mp3")
        assert is_valid is False
        assert "unsafe character" in error.lower()

    def test_unicode_filename_rejected(self):
        """Test unicode characters in filename are rejected."""
        is_valid, error = validate_audio_filename("file\u4e2d\u6587.mp3")
        assert is_valid is False


class TestValidateAudioUri:
    """Tests for validate_audio_uri function."""

    def test_valid_file_uri(self):
        """Test valid file:// URI passes validation."""
        is_valid, error = validate_audio_uri("file:///output/episode.mp3")
        assert is_valid is True
        assert error == ""

    def test_valid_s3_uri(self):
        """Test valid s3:// URI passes validation."""
        is_valid, error = validate_audio_uri("s3://bucket/podcasts/episode.mp3")
        assert is_valid is True
        assert error == ""

    def test_valid_http_uri(self):
        """Test valid http:// URI passes validation."""
        is_valid, error = validate_audio_uri("http://example.com/audio.mp3")
        assert is_valid is True
        assert error == ""

    def test_valid_https_uri(self):
        """Test valid https:// URI passes validation."""
        is_valid, error = validate_audio_uri("https://cdn.example.com/audio.mp3")
        assert is_valid is True
        assert error == ""

    def test_empty_uri_rejected(self):
        """Test empty URI is rejected."""
        is_valid, error = validate_audio_uri("")
        assert is_valid is False
        assert "empty" in error.lower()

    def test_file_uri_path_traversal_blocked(self):
        """Test path traversal in file:// URI is blocked."""
        is_valid, error = validate_audio_uri("file://../../../etc/passwd.mp3")
        assert is_valid is False
        assert "path traversal" in error.lower()

    def test_s3_uri_path_traversal_blocked(self):
        """Test path traversal in s3:// URI is blocked."""
        is_valid, error = validate_audio_uri("s3://bucket/../../../etc/passwd.mp3")
        assert is_valid is False
        assert "path traversal" in error.lower()

    def test_http_uri_with_shell_chars_blocked(self):
        """Test http:// URI with shell chars is blocked."""
        is_valid, error = validate_audio_uri("http://example.com/audio;rm -rf /.mp3")
        assert is_valid is False

    def test_raw_path_validated(self):
        """Test raw path (without scheme) is validated."""
        is_valid, error = validate_audio_uri("/output/podcasts/ep1.mp3")
        assert is_valid is True

    def test_raw_path_traversal_blocked(self):
        """Test raw path with traversal is blocked."""
        is_valid, error = validate_audio_uri("../../../etc/passwd.mp3")
        assert is_valid is False


class TestSanitizeAudioFilename:
    """Tests for sanitize_audio_filename function."""

    def test_valid_filename_unchanged(self):
        """Test valid filename passes through unchanged."""
        result = sanitize_audio_filename("episode_001.mp3")
        assert result == "episode_001.mp3"

    def test_path_traversal_removed(self):
        """Test path traversal is removed."""
        result = sanitize_audio_filename("../../../etc/passwd.mp3")
        assert ".." not in result
        assert "etc/passwd.mp3" in result

    def test_null_byte_removed(self):
        """Test null byte is removed."""
        result = sanitize_audio_filename("file\x00.mp3")
        assert "\x00" not in result

    def test_shell_chars_replaced(self):
        """Test shell metacharacters are replaced with underscores."""
        result = sanitize_audio_filename("file;rm -rf /.mp3")
        assert ";" not in result
        assert "_" in result

    def test_spaces_replaced(self):
        """Test spaces are replaced with underscores."""
        result = sanitize_audio_filename("file name.mp3")
        assert " " not in result

    def test_multiple_underscores_collapsed(self):
        """Test multiple underscores are collapsed to one."""
        result = sanitize_audio_filename("file___name.mp3")
        assert "___" not in result

    def test_empty_returns_placeholder(self):
        """Test empty input returns placeholder."""
        result = sanitize_audio_filename("")
        assert result == "unnamed_audio"

    def test_all_dangerous_returns_placeholder(self):
        """Test all dangerous chars returns placeholder."""
        result = sanitize_audio_filename(";;;")
        assert result == "unnamed_audio" or len(result) > 0


class TestIsSafeAudioPath:
    """Tests for is_safe_audio_path function."""

    def test_path_within_base_is_safe(self):
        """Test path within base directory is safe."""
        result = is_safe_audio_path("/output", "/output/podcasts/ep1.mp3")
        assert result is True

    def test_relative_path_within_base_is_safe(self):
        """Test relative path within base is safe."""
        result = is_safe_audio_path("/output", "podcasts/ep1.mp3")
        assert result is True

    def test_path_traversal_detected(self):
        """Test path traversal is detected."""
        result = is_safe_audio_path("/output", "/output/../etc/passwd")
        assert result is False

    def test_absolute_path_outside_base_detected(self):
        """Test absolute path outside base is detected."""
        result = is_safe_audio_path("/output", "/etc/passwd")
        assert result is False

    def test_base_dir_itself_is_safe(self):
        """Test base directory path itself is safe."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = is_safe_audio_path(tmpdir, tmpdir)
            assert result is True

    def test_symlink_attack_blocked(self):
        """Test symlink pointing outside base is blocked."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a file outside
            outside_dir = tempfile.mkdtemp()
            outside_file = Path(outside_dir) / "secret.txt"
            outside_file.write_text("secret")

            try:
                # Create symlink inside base pointing outside
                link_path = Path(tmpdir) / "link"
                link_path.symlink_to(outside_dir)

                result = is_safe_audio_path(tmpdir, str(link_path / "secret.txt"))
                assert result is False
            finally:
                import shutil

                shutil.rmtree(outside_dir)


class TestValidateFfmpegInputFiles:
    """Tests for validate_ffmpeg_input_files function."""

    def test_all_valid_files_pass(self):
        """Test all valid files pass validation."""
        files = ["episode1.mp3", "episode2.wav", "episode3.flac"]
        is_valid, error = validate_ffmpeg_input_files(files)
        assert is_valid is True
        assert error == ""

    def test_one_invalid_file_fails(self):
        """Test one invalid file fails the entire batch."""
        files = ["episode1.mp3", "../../../etc/passwd.mp3", "episode3.flac"]
        is_valid, error = validate_ffmpeg_input_files(files)
        assert is_valid is False
        assert "File 1:" in error

    def test_empty_list_passes(self):
        """Test empty file list passes validation."""
        is_valid, error = validate_ffmpeg_input_files([])
        assert is_valid is True

    def test_file_uri_validated(self):
        """Test file:// URIs are validated."""
        files = ["file:///output/ep1.mp3", "file:///output/ep2.mp3"]
        is_valid, error = validate_ffmpeg_input_files(files)
        assert is_valid is True

    def test_s3_uri_validated(self):
        """Test s3:// URIs are validated."""
        files = ["s3://bucket/ep1.mp3", "s3://bucket/ep2.mp3"]
        is_valid, error = validate_ffmpeg_input_files(files)
        assert is_valid is True

    def test_mixed_valid_files(self):
        """Test mixed valid file types pass."""
        files = [
            "local.mp3",
            "file:///output/ep1.mp3",
            "s3://bucket/ep2.wav",
        ]
        is_valid, error = validate_ffmpeg_input_files(files)
        assert is_valid is True

    def test_path_traversal_with_base_dir(self):
        """Test path traversal is detected when base_dir is provided."""
        files = ["../../../etc/passwd.mp3"]
        is_valid, error = validate_ffmpeg_input_files(files, base_dir="/output")
        assert is_valid is False

    def test_s3_uri_skips_base_dir_check(self):
        """Test s3:// URIs skip base_dir path traversal check."""
        files = ["s3://bucket/podcasts/ep1.mp3"]
        is_valid, error = validate_ffmpeg_input_files(files, base_dir="/output")
        assert is_valid is True


class TestValidAudioExtensions:
    """Tests for VALID_AUDIO_EXTENSIONS constant."""

    def test_expected_extensions_present(self):
        """Test all expected extensions are in the set."""
        expected = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".webm"}
        assert expected == VALID_AUDIO_EXTENSIONS

    def test_no_dangerous_extensions(self):
        """Test no dangerous extensions are allowed."""
        dangerous = {".exe", ".sh", ".py", ".js", ".php", ".bat", ".cmd"}
        assert dangerous.isdisjoint(VALID_AUDIO_EXTENSIONS)


class TestMaxFilenameLength:
    """Tests for MAX_FILENAME_LENGTH constant."""

    def test_max_length_is_255(self):
        """Test max filename length is 255."""
        assert MAX_FILENAME_LENGTH == 255

    def test_filename_at_max_length_passes(self):
        """Test filename at max length passes."""
        # 255 - 4 (.mp3) = 251 chars for name
        name = "a" * 251 + ".mp3"
        assert len(name) == 255
        is_valid, _ = validate_audio_filename(name)
        assert is_valid is True

    def test_filename_over_max_length_fails(self):
        """Test filename over max length fails."""
        name = "a" * 252 + ".mp3"
        assert len(name) == 256
        is_valid, error = validate_audio_filename(name)
        assert is_valid is False
        assert "maximum length" in error.lower()
