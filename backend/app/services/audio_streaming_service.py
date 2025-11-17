"""
Audio Streaming Service

Serves local audio files via HTTP with range request support for seeking.
"""

from pathlib import Path
from typing import Optional
from fastapi import HTTPException, status
from fastapi.responses import FileResponse
import structlog

logger = structlog.get_logger(__name__)


class AudioStreamingService:
    """
    Service for streaming local audio files.

    Features:
    - Stream audio files from /output directory
    - Support range requests for seeking
    - Validate file:// URIs
    - Security: Prevent path traversal attacks
    """

    def __init__(self, base_path: str = "/output"):
        """
        Initialize audio streaming service.

        Args:
            base_path: Base directory for audio files (default: /output)
        """
        self.base_path = Path(base_path)

        if not self.base_path.exists():
            logger.warning("audio_base_path_missing", path=str(self.base_path))
            # Create directory if missing
            self.base_path.mkdir(parents=True, exist_ok=True)

        logger.info("audio_streaming_service_initialized", base_path=str(self.base_path))

    def parse_file_uri(self, file_uri: str) -> Path:
        """
        Parse file:// URI to absolute path.

        Args:
            file_uri: File URI (file:///output/episodes/ep42/final.mp3)

        Returns:
            Absolute Path object

        Raises:
            ValueError: If URI is invalid or path traversal detected
        """
        if not file_uri.startswith("file://"):
            raise ValueError(f"Invalid file URI: {file_uri}")

        # Remove file:// prefix
        file_path_str = file_uri[7:]  # Skip "file://"
        file_path = Path(file_path_str)

        # Security: Resolve path and check it's within base_path
        try:
            resolved_path = file_path.resolve()

            # Check if resolved path is within base_path
            # This prevents path traversal attacks
            resolved_path.relative_to(self.base_path.resolve())

            return resolved_path
        except (ValueError, RuntimeError) as e:
            logger.error(
                "path_traversal_detected",
                file_uri=file_uri,
                base_path=str(self.base_path),
                error=str(e)
            )
            raise ValueError(f"Path traversal detected or invalid path: {file_uri}")

    async def stream_audio_file(self, file_uri: str) -> FileResponse:
        """
        Stream audio file with range request support.

        Args:
            file_uri: File URI from database

        Returns:
            FileResponse with audio data

        Raises:
            HTTPException: 400 for invalid URI, 404 if file not found
        """
        try:
            file_path = self.parse_file_uri(file_uri)
        except ValueError as e:
            logger.error("invalid_file_uri", file_uri=file_uri, error=str(e))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid file URI: {str(e)}"
            )

        if not file_path.exists():
            logger.warning("audio_file_not_found", file_path=str(file_path))
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Audio file not found"
            )

        # Determine content type
        content_type = self._get_content_type(file_path)

        logger.info(
            "streaming_audio_file",
            file_path=str(file_path),
            size_bytes=file_path.stat().st_size,
            content_type=content_type
        )

        # Return FileResponse with range support
        # FastAPI's FileResponse automatically handles range requests
        return FileResponse(
            path=file_path,
            media_type=content_type,
            headers={
                "Accept-Ranges": "bytes",
                "Cache-Control": "public, max-age=3600",  # 1 hour cache
                "Content-Disposition": f'inline; filename="{file_path.name}"'
            }
        )

    def _get_content_type(self, file_path: Path) -> str:
        """
        Determine audio content type from file extension.

        Args:
            file_path: Path to audio file

        Returns:
            MIME type string
        """
        extension = file_path.suffix.lower()

        content_types = {
            ".mp3": "audio/mpeg",
            ".wav": "audio/wav",
            ".ogg": "audio/ogg",
            ".m4a": "audio/mp4",
            ".aac": "audio/aac",
            ".flac": "audio/flac"
        }

        return content_types.get(extension, "audio/mpeg")  # Default to MP3
