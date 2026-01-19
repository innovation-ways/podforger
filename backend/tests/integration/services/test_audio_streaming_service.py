"""
Integration tests for AudioStreamingService.

Tests audio file streaming, range requests, and content-type handling.
"""

import pytest
from pathlib import Path
from unittest.mock import MagicMock

from fastapi import HTTPException

from app.services.audio_streaming_service import AudioStreamingService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestAudioStreamingService:
    """Tests for AudioStreamingService."""

    @pytest.fixture
    def temp_audio_dir(self, tmp_path: Path) -> Path:
        """Create a temporary directory for audio files."""
        audio_dir = tmp_path / "output"
        audio_dir.mkdir(parents=True, exist_ok=True)
        return audio_dir

    @pytest.fixture
    def audio_service(self, temp_audio_dir: Path) -> AudioStreamingService:
        """Create AudioStreamingService with temp directory."""
        return AudioStreamingService(base_path=str(temp_audio_dir))

    @pytest.fixture
    def sample_mp3_file(self, temp_audio_dir: Path) -> Path:
        """Create a sample MP3 file for testing."""
        # Create a fake MP3 file with recognizable content
        mp3_path = temp_audio_dir / "episodes" / "ep42" / "final.mp3"
        mp3_path.parent.mkdir(parents=True, exist_ok=True)
        # Create 1KB of fake audio data
        mp3_path.write_bytes(b"ID3" + b"\x00" * 1021)  # MP3 files start with ID3
        return mp3_path

    @pytest.fixture
    def sample_wav_file(self, temp_audio_dir: Path) -> Path:
        """Create a sample WAV file for testing."""
        wav_path = temp_audio_dir / "segments" / "seg1.wav"
        wav_path.parent.mkdir(parents=True, exist_ok=True)
        # Create fake WAV header + data
        wav_path.write_bytes(b"RIFF" + b"\x00" * 1020)
        return wav_path

    # =========================================================================
    # parse_file_uri Tests
    # =========================================================================

    async def test_parse_file_uri_valid(
        self, audio_service: AudioStreamingService, temp_audio_dir: Path
    ):
        """Test parsing valid file URI."""
        # Create the test file
        test_file = temp_audio_dir / "test.mp3"
        test_file.write_bytes(b"test data")

        file_uri = f"file://{temp_audio_dir}/test.mp3"
        result = audio_service.parse_file_uri(file_uri)

        assert result.exists()
        assert result.name == "test.mp3"

    async def test_parse_file_uri_absolute_path(
        self, audio_service: AudioStreamingService, temp_audio_dir: Path
    ):
        """Test parsing plain absolute path (segment audio format)."""
        # Create the test file in segment path structure
        segment_file = temp_audio_dir / "segments" / "727" / "2178.mp3"
        segment_file.parent.mkdir(parents=True, exist_ok=True)
        segment_file.write_bytes(b"test segment data")

        # Plain absolute path without file:// prefix
        absolute_path = str(segment_file)
        result = audio_service.parse_file_uri(absolute_path)

        assert result.exists()
        assert result.name == "2178.mp3"

    async def test_parse_file_uri_invalid_scheme(self, audio_service: AudioStreamingService):
        """Test parsing URI with invalid scheme raises ValueError."""
        with pytest.raises(ValueError, match="Invalid file URI or path"):
            audio_service.parse_file_uri("http://example.com/file.mp3")

    async def test_parse_file_uri_path_traversal_blocked(
        self, audio_service: AudioStreamingService, temp_audio_dir: Path
    ):
        """Test that path traversal attacks are blocked."""
        # Try to escape base path
        malicious_uri = f"file://{temp_audio_dir}/../../../etc/passwd"

        with pytest.raises(ValueError, match="Path traversal detected"):
            audio_service.parse_file_uri(malicious_uri)

    async def test_parse_file_uri_absolute_path_outside_base(
        self, audio_service: AudioStreamingService
    ):
        """Test that paths outside base_path are rejected."""
        with pytest.raises(ValueError, match="Path traversal detected"):
            audio_service.parse_file_uri("file:///etc/passwd")

    # =========================================================================
    # _parse_range_header Tests
    # =========================================================================

    async def test_parse_range_header_explicit_range(self, audio_service: AudioStreamingService):
        """Test parsing explicit byte range."""
        start, end = audio_service._parse_range_header("bytes=0-1023", 2000)
        assert start == 0
        assert end == 1023

    async def test_parse_range_header_open_ended(self, audio_service: AudioStreamingService):
        """Test parsing open-ended range (bytes=0-)."""
        start, end = audio_service._parse_range_header("bytes=500-", 2000)
        assert start == 500
        assert end == 1999  # file_size - 1

    async def test_parse_range_header_suffix(self, audio_service: AudioStreamingService):
        """Test parsing suffix range (bytes=-500 = last 500 bytes)."""
        start, end = audio_service._parse_range_header("bytes=-500", 2000)
        assert start == 1500  # 2000 - 500
        assert end == 1999

    async def test_parse_range_header_invalid_format(self, audio_service: AudioStreamingService):
        """Test invalid range header format raises ValueError."""
        with pytest.raises(ValueError, match="Invalid range header format"):
            audio_service._parse_range_header("invalid=0-100", 2000)

    async def test_parse_range_header_invalid_range(self, audio_service: AudioStreamingService):
        """Test invalid range (start > end) raises ValueError."""
        with pytest.raises(ValueError, match="Invalid range"):
            audio_service._parse_range_header("bytes=1000-500", 2000)

    async def test_parse_range_header_beyond_file_size(self, audio_service: AudioStreamingService):
        """Test range beyond file size raises ValueError."""
        with pytest.raises(ValueError, match="Invalid range"):
            audio_service._parse_range_header("bytes=0-5000", 2000)

    # =========================================================================
    # stream_audio_file Tests
    # =========================================================================

    async def test_stream_audio_file_full(
        self, audio_service: AudioStreamingService, sample_mp3_file: Path
    ):
        """Test streaming full audio file (no range header)."""
        file_uri = f"file://{sample_mp3_file}"

        response = await audio_service.stream_audio_file(file_uri, request=None)

        assert response.status_code == 200
        assert response.media_type == "audio/mpeg"
        assert "Accept-Ranges" in response.headers
        assert response.headers["Accept-Ranges"] == "bytes"

    async def test_stream_audio_file_with_range(
        self, audio_service: AudioStreamingService, sample_mp3_file: Path
    ):
        """Test streaming with range request returns 206."""
        file_uri = f"file://{sample_mp3_file}"

        # Create mock request with Range header
        mock_request = MagicMock()
        mock_request.headers.get.return_value = "bytes=0-511"

        response = await audio_service.stream_audio_file(file_uri, request=mock_request)

        assert response.status_code == 206
        assert "Content-Range" in response.headers
        assert response.headers["Content-Range"].startswith("bytes 0-511/")

    async def test_stream_audio_file_not_found(
        self, audio_service: AudioStreamingService, temp_audio_dir: Path
    ):
        """Test streaming non-existent file raises 404."""
        file_uri = f"file://{temp_audio_dir}/nonexistent.mp3"

        with pytest.raises(HTTPException) as exc_info:
            await audio_service.stream_audio_file(file_uri, request=None)

        assert exc_info.value.status_code == 404
        assert "Audio file not found" in exc_info.value.detail

    async def test_stream_audio_file_invalid_uri(self, audio_service: AudioStreamingService):
        """Test streaming with invalid URI raises 400."""
        with pytest.raises(HTTPException) as exc_info:
            await audio_service.stream_audio_file("http://invalid.com/file.mp3", request=None)

        assert exc_info.value.status_code == 400
        assert "Invalid file URI or path" in exc_info.value.detail

    async def test_stream_audio_file_absolute_path(
        self, audio_service: AudioStreamingService, temp_audio_dir: Path
    ):
        """Test streaming segment audio with plain absolute path (no file:// prefix).

        This tests the fix for segment audio download where paths are stored
        without the file:// prefix (e.g., /output/segments/123/456.mp3)
        """
        # Create segment audio file
        segment_file = temp_audio_dir / "segments" / "727" / "2178.mp3"
        segment_file.parent.mkdir(parents=True, exist_ok=True)
        segment_file.write_bytes(b"ID3" + b"\x00" * 1021)  # Fake MP3 content

        # Plain absolute path without file:// prefix
        absolute_path = str(segment_file)

        response = await audio_service.stream_audio_file(absolute_path, request=None)

        assert response.status_code == 200
        assert response.media_type == "audio/mpeg"
        assert "Accept-Ranges" in response.headers
        assert response.headers["Accept-Ranges"] == "bytes"

    async def test_stream_audio_file_invalid_range(
        self, audio_service: AudioStreamingService, sample_mp3_file: Path
    ):
        """Test streaming with invalid range returns 416."""
        file_uri = f"file://{sample_mp3_file}"

        # Create mock request with invalid Range header
        mock_request = MagicMock()
        mock_request.headers.get.return_value = "bytes=5000-10000"  # Beyond file size

        with pytest.raises(HTTPException) as exc_info:
            await audio_service.stream_audio_file(file_uri, request=mock_request)

        assert exc_info.value.status_code == 416

    # =========================================================================
    # _get_content_type Tests
    # =========================================================================

    async def test_get_content_type_mp3(self, audio_service: AudioStreamingService, tmp_path: Path):
        """Test content type detection for MP3."""
        mp3_path = tmp_path / "test.mp3"
        assert audio_service._get_content_type(mp3_path) == "audio/mpeg"

    async def test_get_content_type_wav(self, audio_service: AudioStreamingService, tmp_path: Path):
        """Test content type detection for WAV."""
        wav_path = tmp_path / "test.wav"
        assert audio_service._get_content_type(wav_path) == "audio/wav"

    async def test_get_content_type_ogg(self, audio_service: AudioStreamingService, tmp_path: Path):
        """Test content type detection for OGG."""
        ogg_path = tmp_path / "test.ogg"
        assert audio_service._get_content_type(ogg_path) == "audio/ogg"

    async def test_get_content_type_m4a(self, audio_service: AudioStreamingService, tmp_path: Path):
        """Test content type detection for M4A."""
        m4a_path = tmp_path / "test.m4a"
        assert audio_service._get_content_type(m4a_path) == "audio/mp4"

    async def test_get_content_type_unknown_defaults_to_mp3(
        self, audio_service: AudioStreamingService, tmp_path: Path
    ):
        """Test unknown extensions default to audio/mpeg."""
        unknown_path = tmp_path / "test.xyz"
        assert audio_service._get_content_type(unknown_path) == "audio/mpeg"

    # =========================================================================
    # Edge Cases
    # =========================================================================

    async def test_stream_large_file_chunked(
        self, audio_service: AudioStreamingService, temp_audio_dir: Path
    ):
        """Test that large files are streamed in chunks."""
        # Create a larger file (256KB)
        large_file = temp_audio_dir / "large.mp3"
        large_file.write_bytes(b"x" * (256 * 1024))

        file_uri = f"file://{large_file}"

        response = await audio_service.stream_audio_file(file_uri, request=None)

        assert response.status_code == 200
        # Verify content length matches file size
        assert response.headers["Content-Length"] == str(256 * 1024)

    async def test_stream_zero_byte_range(
        self, audio_service: AudioStreamingService, sample_mp3_file: Path
    ):
        """Test streaming with range requesting single byte."""
        file_uri = f"file://{sample_mp3_file}"

        mock_request = MagicMock()
        mock_request.headers.get.return_value = "bytes=0-0"  # Single byte

        response = await audio_service.stream_audio_file(file_uri, request=mock_request)

        assert response.status_code == 206
        assert response.headers["Content-Length"] == "1"
