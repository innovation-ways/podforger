"""
Unit tests for AudioStreamingService.

Tests audio file streaming with range request support and path traversal prevention.
Follows TDD Red-Green-Refactor methodology.
"""

import pytest
from pathlib import Path
from fastapi import HTTPException
from fastapi.responses import FileResponse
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

    def test_parse_file_uri_invalid_scheme_raises_error(self, tmp_path):
        """
        🔴 RED Phase
        GIVEN a URI without file:// scheme
        WHEN parse_file_uri() is called
        THEN raises ValueError
        """
        from app.services.audio_streaming_service import AudioStreamingService

        service = AudioStreamingService(base_path=str(tmp_path))

        with pytest.raises(ValueError, match="Invalid file URI"):
            service.parse_file_uri("https://example.com/audio.mp3")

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

        assert isinstance(response, FileResponse)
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
        assert "Invalid file URI" in exc_info.value.detail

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
