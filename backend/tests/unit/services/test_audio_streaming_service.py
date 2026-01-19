"""
Unit tests for AudioStreamingService.

Tests audio file streaming with range request support and path traversal prevention.
Follows TDD Red-Green-Refactor methodology.
"""

import pytest
from pathlib import Path
from fastapi import HTTPException
from fastapi.responses import StreamingResponse
import tempfile
import os


class TestAudioStreamingServiceParseFileUri:
    """Test parse_file_uri() method."""

    def test_parse_file_uri_valid_path(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a valid file:// URI within base path
        WHEN parse_file_uri() is called
        THEN returns resolved Path object
        """
        from app.services.audio_streaming_service import AudioStreamingService

        # Create test file
        test_file = tmp_path / "test.mp3"
        test_file.write_text("fake audio")

        service = AudioStreamingService(base_path=str(tmp_path))
        file_uri = f"file://{test_file}"

        result = service.parse_file_uri(file_uri)

        assert isinstance(result, Path)
        assert result.exists()
        assert result == test_file

    def test_parse_file_uri_valid_absolute_path(self, tmp_path):
        """
        GIVEN a valid absolute path without file:// prefix (segment audio format)
        WHEN parse_file_uri() is called
        THEN returns resolved Path object
        """
        from app.services.audio_streaming_service import AudioStreamingService

        # Create test file
        test_file = tmp_path / "segments" / "123" / "456.mp3"
        test_file.parent.mkdir(parents=True, exist_ok=True)
        test_file.write_text("fake audio")

        service = AudioStreamingService(base_path=str(tmp_path))
        # Plain absolute path (as stored for segment audio)
        absolute_path = str(test_file)

        result = service.parse_file_uri(absolute_path)

        assert isinstance(result, Path)
        assert result.exists()
        assert result == test_file

    def test_parse_file_uri_invalid_scheme_raises_error(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a URI without file:// scheme or absolute path
        WHEN parse_file_uri() is called
        THEN raises ValueError
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))

        with pytest.raises(ValueError, match="Invalid file URI or path"):
            service.parse_file_uri("https://example.com/audio.mp3")

    def test_parse_file_uri_relative_path_raises_error(self, tmp_path):
        """
        GIVEN a relative path (not starting with / or file://)
        WHEN parse_file_uri() is called
        THEN raises ValueError
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))

        with pytest.raises(ValueError, match="Invalid file URI or path"):
            service.parse_file_uri("relative/path/to/audio.mp3")

    def test_parse_file_uri_path_traversal_raises_error(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a file:// URI with path traversal attempt (../)
        WHEN parse_file_uri() is called
        THEN raises ValueError for path traversal
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))

        # Try to escape base path
        evil_uri = f"file://{tmp_path}/../../../etc/passwd"

        with pytest.raises(ValueError, match="Path traversal"):
            service.parse_file_uri(evil_uri)

    def test_parse_file_uri_outside_base_path_raises_error(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a file:// URI pointing outside base path
        WHEN parse_file_uri() is called
        THEN raises ValueError
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))

        # Create file outside base path
        other_dir = tmp_path.parent / "other"
        other_dir.mkdir(exist_ok=True)
        other_file = other_dir / "audio.mp3"
        other_file.write_text("fake audio")

        evil_uri = f"file://{other_file}"

        with pytest.raises(ValueError, match="Path traversal"):
            service.parse_file_uri(evil_uri)


class TestAudioStreamingServiceStreamAudioFile:
    """Test stream_audio_file() method."""

    async def test_stream_audio_file_success(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a valid audio file
        WHEN stream_audio_file() is called
        THEN returns FileResponse with correct headers
        """
        from app.services.audio_streaming_service import AudioStreamingService

        # Create test audio file
        audio_file = tmp_path / "episode.mp3"
        audio_file.write_bytes(b"fake mp3 audio content" * 1000)

        service = AudioStreamingService(base_path=str(tmp_path))
        file_uri = f"file://{audio_file}"

        response = await service.stream_audio_file(file_uri)

        assert isinstance(response, StreamingResponse)
        assert response.media_type == "audio/mpeg"
        assert "Accept-Ranges" in response.headers
        assert response.headers["Accept-Ranges"] == "bytes"
        assert "Cache-Control" in response.headers

    async def test_stream_audio_file_absolute_path_success(self, tmp_path):
        """
        GIVEN a valid audio file with absolute path (segment audio format)
        WHEN stream_audio_file() is called with plain absolute path
        THEN returns StreamingResponse with correct headers

        This tests the fix for segment audio download where paths are stored
        without the file:// prefix (e.g., /output/segments/123/456.mp3)
        """
        from app.services.audio_streaming_service import AudioStreamingService

        # Create test segment audio file (mimics segment audio path structure)
        segments_dir = tmp_path / "segments" / "727"
        segments_dir.mkdir(parents=True, exist_ok=True)
        audio_file = segments_dir / "2178.mp3"
        audio_file.write_bytes(b"fake segment audio content" * 1000)

        service = AudioStreamingService(base_path=str(tmp_path))
        # Plain absolute path without file:// prefix (as stored for segments)
        absolute_path = str(audio_file)

        response = await service.stream_audio_file(absolute_path)

        assert isinstance(response, StreamingResponse)
        assert response.media_type == "audio/mpeg"
        assert "Accept-Ranges" in response.headers
        assert response.headers["Accept-Ranges"] == "bytes"
        assert "Cache-Control" in response.headers

    async def test_stream_audio_file_not_found_raises_404(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a file URI for non-existent file
        WHEN stream_audio_file() is called
        THEN raises HTTPException with 404 status
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))
        file_uri = f"file://{tmp_path}/nonexistent.mp3"

        with pytest.raises(HTTPException) as exc_info:
            await service.stream_audio_file(file_uri)

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail.lower()

    async def test_stream_audio_file_invalid_uri_raises_400(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN an invalid file URI
        WHEN stream_audio_file() is called
        THEN raises HTTPException with 400 status
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))
        invalid_uri = "not-a-file-uri"

        with pytest.raises(HTTPException) as exc_info:
            await service.stream_audio_file(invalid_uri)

        assert exc_info.value.status_code == 400
        assert "Invalid file URI or path" in exc_info.value.detail

    async def test_stream_audio_file_path_traversal_raises_400(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a file URI with path traversal
        WHEN stream_audio_file() is called
        THEN raises HTTPException with 400 status
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))
        evil_uri = f"file://{tmp_path}/../../../etc/passwd"

        with pytest.raises(HTTPException) as exc_info:
            await service.stream_audio_file(evil_uri)

        assert exc_info.value.status_code == 400

    async def test_stream_audio_file_wav_format(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a .wav audio file
        WHEN stream_audio_file() is called
        THEN returns FileResponse with audio/wav content type
        """
        from app.services.audio_streaming_service import AudioStreamingService

        # Create test WAV file
        audio_file = tmp_path / "episode.wav"
        audio_file.write_bytes(b"fake wav audio content")

        service = AudioStreamingService(base_path=str(tmp_path))
        file_uri = f"file://{audio_file}"

        response = await service.stream_audio_file(file_uri)

        assert response.media_type == "audio/wav"

    async def test_stream_audio_file_ogg_format(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a .ogg audio file
        WHEN stream_audio_file() is called
        THEN returns FileResponse with audio/ogg content type
        """
        from app.services.audio_streaming_service import AudioStreamingService

        # Create test OGG file
        audio_file = tmp_path / "episode.ogg"
        audio_file.write_bytes(b"fake ogg audio content")

        service = AudioStreamingService(base_path=str(tmp_path))
        file_uri = f"file://{audio_file}"

        response = await service.stream_audio_file(file_uri)

        assert response.media_type == "audio/ogg"


class TestAudioStreamingServiceGetContentType:
    """Test _get_content_type() method."""

    def test_get_content_type_mp3(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a file with .mp3 extension
        WHEN _get_content_type() is called
        THEN returns 'audio/mpeg'
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))
        file_path = Path("/path/to/file.mp3")

        content_type = service._get_content_type(file_path)

        assert content_type == "audio/mpeg"

    def test_get_content_type_wav(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a file with .wav extension
        WHEN _get_content_type() is called
        THEN returns 'audio/wav'
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))
        file_path = Path("/path/to/file.wav")

        content_type = service._get_content_type(file_path)

        assert content_type == "audio/wav"

    def test_get_content_type_ogg(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a file with .ogg extension
        WHEN _get_content_type() is called
        THEN returns 'audio/ogg'
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))
        file_path = Path("/path/to/file.ogg")

        content_type = service._get_content_type(file_path)

        assert content_type == "audio/ogg"

    def test_get_content_type_m4a(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a file with .m4a extension
        WHEN _get_content_type() is called
        THEN returns 'audio/mp4'
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))
        file_path = Path("/path/to/file.m4a")

        content_type = service._get_content_type(file_path)

        assert content_type == "audio/mp4"

    def test_get_content_type_unknown_defaults_to_mpeg(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a file with unknown extension
        WHEN _get_content_type() is called
        THEN returns 'audio/mpeg' as default
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))
        file_path = Path("/path/to/file.unknown")

        content_type = service._get_content_type(file_path)

        assert content_type == "audio/mpeg"


class TestParseRangeHeader:
    """Tests for _parse_range_header method."""

    def test_parse_range_header_explicit_range(self, tmp_path):
        """
        GIVEN a range header with explicit start and end
        WHEN _parse_range_header is called
        THEN returns correct byte range
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))
        file_size = 1000

        start, end = service._parse_range_header("bytes=0-499", file_size)

        assert start == 0
        assert end == 499

    def test_parse_range_header_suffix_range(self, tmp_path):
        """
        GIVEN a range header with suffix (last N bytes)
        WHEN _parse_range_header is called
        THEN returns correct byte range from end
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))
        file_size = 1000

        start, end = service._parse_range_header("bytes=-200", file_size)

        assert start == 800
        assert end == 999

    def test_parse_range_header_open_ended_range(self, tmp_path):
        """
        GIVEN a range header with open end (bytes=500-)
        WHEN _parse_range_header is called
        THEN returns range from start to end of file
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))
        file_size = 1000

        start, end = service._parse_range_header("bytes=500-", file_size)

        assert start == 500
        assert end == 999

    def test_parse_range_header_invalid_format(self, tmp_path):
        """
        GIVEN a range header without bytes= prefix
        WHEN _parse_range_header is called
        THEN raises ValueError
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))

        with pytest.raises(ValueError, match="Invalid range header"):
            service._parse_range_header("0-100", 1000)

    def test_parse_range_header_invalid_range_values(self, tmp_path):
        """
        GIVEN a range header with start > end
        WHEN _parse_range_header is called
        THEN raises ValueError
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))

        with pytest.raises(ValueError, match="Invalid range"):
            service._parse_range_header("bytes=500-100", 1000)

    def test_parse_range_header_range_exceeds_file_size(self, tmp_path):
        """
        GIVEN a range header exceeding file size
        WHEN _parse_range_header is called
        THEN raises ValueError
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))

        with pytest.raises(ValueError, match="Invalid range"):
            service._parse_range_header("bytes=0-2000", 1000)


class TestStreamAudioFileRangeRequests:
    """Tests for range request handling in stream_audio_file."""

    @pytest.mark.asyncio
    async def test_stream_audio_file_with_range_request(self, tmp_path):
        """
        GIVEN a valid audio file and range header
        WHEN stream_audio_file is called with range request
        THEN returns HTTP 206 with partial content
        """
        from app.services.audio_streaming_service import AudioStreamingService
        from unittest.mock import MagicMock

        # Create test audio file
        audio_file = tmp_path / "episode.mp3"
        audio_content = b"fake mp3 audio content" * 100  # 2200 bytes
        audio_file.write_bytes(audio_content)

        service = AudioStreamingService(base_path=str(tmp_path))
        file_uri = f"file://{audio_file}"

        # Create mock request with range header
        mock_request = MagicMock()
        mock_request.headers = {"range": "bytes=0-499"}

        response = await service.stream_audio_file(file_uri, request=mock_request)

        assert response.status_code == 206
        assert "Content-Range" in response.headers
        assert response.headers["Content-Range"].startswith("bytes 0-499/")

    @pytest.mark.asyncio
    async def test_stream_audio_file_range_invalid_raises_416(self, tmp_path):
        """
        GIVEN a valid audio file and invalid range header
        WHEN stream_audio_file is called
        THEN raises HTTPException with 416 status
        """
        from app.services.audio_streaming_service import AudioStreamingService
        from unittest.mock import MagicMock

        # Create test audio file
        audio_file = tmp_path / "episode.mp3"
        audio_file.write_bytes(b"short content")  # Only 13 bytes

        service = AudioStreamingService(base_path=str(tmp_path))
        file_uri = f"file://{audio_file}"

        # Create mock request with range exceeding file size
        mock_request = MagicMock()
        mock_request.headers = {"range": "bytes=0-10000"}

        with pytest.raises(HTTPException) as exc_info:
            await service.stream_audio_file(file_uri, request=mock_request)

        assert exc_info.value.status_code == 416

    @pytest.mark.asyncio
    async def test_stream_audio_file_full_content_reads_data(self, tmp_path):
        """
        GIVEN a valid audio file with no range header
        WHEN stream_audio_file is called
        THEN returns HTTP 200 with full content
        """
        from app.services.audio_streaming_service import AudioStreamingService

        # Create test audio file
        audio_file = tmp_path / "episode.mp3"
        audio_content = b"fake mp3 audio content" * 50
        audio_file.write_bytes(audio_content)

        service = AudioStreamingService(base_path=str(tmp_path))
        file_uri = f"file://{audio_file}"

        response = await service.stream_audio_file(file_uri, request=None)

        assert response.status_code == 200
        assert response.headers["Accept-Ranges"] == "bytes"

    @pytest.mark.asyncio
    async def test_stream_audio_file_range_content_streaming(self, tmp_path):
        """
        GIVEN a valid audio file and range request
        WHEN iterating the response body
        THEN yields correct range of bytes
        """
        from app.services.audio_streaming_service import AudioStreamingService
        from unittest.mock import MagicMock

        # Create test audio file
        audio_file = tmp_path / "episode.mp3"
        audio_content = b"A" * 100 + b"B" * 100 + b"C" * 100  # 300 bytes total
        audio_file.write_bytes(audio_content)

        service = AudioStreamingService(base_path=str(tmp_path))
        file_uri = f"file://{audio_file}"

        # Create mock request with range header
        mock_request = MagicMock()
        mock_request.headers = {"range": "bytes=100-199"}  # Request only B's

        response = await service.stream_audio_file(file_uri, request=mock_request)

        # Read all chunks from the streaming response
        chunks = []
        async for chunk in response.body_iterator:
            chunks.append(chunk)

        full_content = b"".join(chunks)
        assert full_content == b"B" * 100


class TestAudioStreamingServiceInitialization:
    """Test AudioStreamingService initialization."""

    def test_initialization_with_valid_path(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a valid base path
        WHEN AudioStreamingService is initialized
        THEN service is created successfully
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))

        assert service.base_path == tmp_path
        assert tmp_path.exists()

    def test_initialization_creates_missing_directory(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a non-existent base path
        WHEN AudioStreamingService is initialized
        THEN directory is created automatically
        """
        from app.services.audio_streaming_service import AudioStreamingService

        missing_path = tmp_path / "missing" / "directory"
        assert not missing_path.exists()

        service = AudioStreamingService(base_path=str(missing_path))

        assert missing_path.exists()
        assert missing_path.is_dir()
