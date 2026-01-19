"""
Audio Streaming Service

Serves local audio files via HTTP with range request support for seeking.
"""

from collections.abc import AsyncGenerator
from pathlib import Path

import structlog
from fastapi import HTTPException, Request, status
from fastapi.responses import StreamingResponse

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
        Parse file:// URI or absolute path to Path object.

        Args:
            file_uri: File URI (file:///output/episodes/ep42/final.mp3) or
                     absolute path (/output/segments/123/456.mp3)

        Returns:
            Absolute Path object

        Raises:
            ValueError: If URI is invalid or path traversal detected
        """
        # Handle both file:// URIs and plain absolute paths
        if file_uri.startswith("file://"):
            # Remove file:// prefix
            file_path_str = file_uri[7:]  # Skip "file://"
        elif file_uri.startswith("/"):
            # Plain absolute path (used by segment audio paths)
            file_path_str = file_uri
        else:
            raise ValueError(f"Invalid file URI or path: {file_uri}")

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
                error=str(e),
            )
            raise ValueError(f"Path traversal detected or invalid path: {file_uri}") from e

    def _parse_range_header(self, range_header: str, file_size: int) -> tuple[int, int]:
        """
        Parse HTTP Range header and return (start, end) byte positions.

        Args:
            range_header: The Range header value (e.g., "bytes=0-1023")
            file_size: Total size of the file in bytes

        Returns:
            Tuple of (start_byte, end_byte)

        Raises:
            ValueError: If range header is invalid
        """
        if not range_header.startswith("bytes="):
            raise ValueError("Invalid range header format")

        range_spec = range_header[6:]  # Remove "bytes=" prefix

        # Handle "bytes=start-end" or "bytes=start-" or "bytes=-suffix"
        if range_spec.startswith("-"):
            # Suffix range: last N bytes
            suffix_length = int(range_spec[1:])
            start = max(0, file_size - suffix_length)
            end = file_size - 1
        elif range_spec.endswith("-"):
            # Open-ended range: from start to end of file
            start = int(range_spec[:-1])
            end = file_size - 1
        else:
            # Explicit range: start-end
            parts = range_spec.split("-")
            start = int(parts[0])
            end = int(parts[1]) if parts[1] else file_size - 1

        # Validate range
        if start < 0 or end >= file_size or start > end:
            raise ValueError(f"Invalid range: {start}-{end} for file size {file_size}")

        return start, end

    async def stream_audio_file(
        self, file_uri: str, request: Request | None = None
    ) -> StreamingResponse:
        """
        Stream audio file with range request support for seeking.

        Args:
            file_uri: File URI from database
            request: Optional FastAPI Request to check for Range header

        Returns:
            StreamingResponse with audio data (HTTP 200 or 206 for range requests)

        Raises:
            HTTPException: 400 for invalid URI, 404 if file not found, 416 for invalid range
        """
        try:
            file_path = self.parse_file_uri(file_uri)
        except ValueError as e:
            logger.error("invalid_file_uri", file_uri=file_uri, error=str(e))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid file URI: {str(e)}"
            ) from e

        if not file_path.exists():
            logger.warning("audio_file_not_found", file_path=str(file_path))
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Audio file not found"
            )

        # Get file info
        file_size = file_path.stat().st_size
        content_type = self._get_content_type(file_path)

        # Check for Range header
        range_header = request.headers.get("range") if request else None

        if range_header:
            # Handle range request (HTTP 206 Partial Content)
            try:
                start, end = self._parse_range_header(range_header, file_size)
            except ValueError as e:
                logger.warning(
                    "invalid_range_header",
                    file_path=str(file_path),
                    range_header=range_header,
                    error=str(e),
                )
                raise HTTPException(
                    status_code=status.HTTP_416_RANGE_NOT_SATISFIABLE,
                    detail=f"Invalid range: {str(e)}",
                    headers={"Content-Range": f"bytes */{file_size}"},
                ) from e

            content_length = end - start + 1

            logger.info(
                "streaming_audio_file_range",
                file_path=str(file_path),
                range=f"{start}-{end}",
                content_length=content_length,
                file_size=file_size,
            )

            # Generator function for streaming partial content
            async def stream_range() -> AsyncGenerator[bytes, None]:
                with open(file_path, "rb") as f:
                    f.seek(start)
                    remaining = content_length
                    chunk_size = 64 * 1024  # 64KB chunks
                    while remaining > 0:
                        read_size = min(chunk_size, remaining)
                        data = f.read(read_size)
                        if not data:
                            break
                        remaining -= len(data)
                        yield data

            return StreamingResponse(
                stream_range(),
                status_code=206,
                media_type=content_type,
                headers={
                    "Accept-Ranges": "bytes",
                    "Content-Range": f"bytes {start}-{end}/{file_size}",
                    "Content-Length": str(content_length),
                    "Cache-Control": "public, max-age=3600",
                    "Content-Disposition": f'inline; filename="{file_path.name}"',
                },
            )

        # No range header - return full file (HTTP 200)
        logger.info(
            "streaming_audio_file_full",
            file_path=str(file_path),
            size_bytes=file_size,
            content_type=content_type,
        )

        async def stream_full() -> AsyncGenerator[bytes, None]:
            chunk_size = 64 * 1024  # 64KB chunks
            with open(file_path, "rb") as f:
                while True:
                    data = f.read(chunk_size)
                    if not data:
                        break
                    yield data

        return StreamingResponse(
            stream_full(),
            status_code=200,
            media_type=content_type,
            headers={
                "Accept-Ranges": "bytes",
                "Content-Length": str(file_size),
                "Cache-Control": "public, max-age=3600",
                "Content-Disposition": f'inline; filename="{file_path.name}"',
            },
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
            ".flac": "audio/flac",
        }

        return content_types.get(extension, "audio/mpeg")  # Default to MP3
