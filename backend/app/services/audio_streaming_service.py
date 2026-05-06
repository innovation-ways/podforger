"""
Audio Streaming Service

Serves audio files via HTTP with range request support for seeking.
Supports both local files and S3-stored audio (including Cloudflare R2).
"""

import tempfile
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

import structlog
from fastapi import HTTPException, Request, status
from fastapi.responses import StreamingResponse

from app.core.config import settings

logger = structlog.get_logger(__name__)


class AudioStreamingService:
    """
    Service for streaming audio files from local storage or S3.

    Features:
    - Stream audio files from /output directory (local mode)
    - Stream audio files from S3/R2 (s3 mode)
    - Support range requests for seeking
    - Validate file:// URIs and S3 URIs
    - Security: Prevent path traversal attacks
    """

    def __init__(self, base_path: str = "/output"):
        """
        Initialize audio streaming service.

        Args:
            base_path: Base directory for audio files (default: /output)
        """
        self.base_path = Path(base_path)
        self._s3_client = None

        # Only create base_path for local storage mode
        if settings.STORAGE_MODE.lower() != "s3":
            if not self.base_path.exists():
                logger.warning("audio_base_path_missing", path=str(self.base_path))
                self.base_path.mkdir(parents=True, exist_ok=True)

        logger.info(
            "audio_streaming_service_initialized",
            base_path=str(self.base_path),
            storage_mode=settings.STORAGE_MODE,
        )

    @property
    def s3_client(self) -> Any:
        """Lazy-load S3 client only when needed."""
        if self._s3_client is None:
            import boto3

            # Configure for R2/MinIO if endpoint URL is set
            client_kwargs = {
                "region_name": settings.AWS_REGION,
            }
            if settings.S3_ENDPOINT_URL:
                client_kwargs["endpoint_url"] = settings.S3_ENDPOINT_URL

            self._s3_client = boto3.client("s3", **client_kwargs)
        return self._s3_client

    def _is_s3_uri(self, uri: str) -> bool:
        """Check if URI is an S3 URI."""
        return uri.startswith("s3://")

    def _parse_s3_uri(self, s3_uri: str) -> tuple[str, str]:
        """
        Parse S3 URI into bucket and key.

        Args:
            s3_uri: S3 URI (s3://bucket/key)

        Returns:
            Tuple of (bucket, key)

        Raises:
            ValueError: If URI format is invalid
        """
        if not s3_uri.startswith("s3://"):
            raise ValueError(f"Invalid S3 URI: {s3_uri}")

        parts = s3_uri[5:].split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid S3 URI format: {s3_uri}")

        return parts[0], parts[1]

    async def _download_s3_to_temp(self, s3_uri: str) -> Path:
        """
        Download S3 file to temporary location.

        Args:
            s3_uri: S3 URI to download

        Returns:
            Path to temporary file

        Raises:
            HTTPException: If download fails
        """
        bucket, key = self._parse_s3_uri(s3_uri)

        # Determine file extension from key
        extension = Path(key).suffix or ".mp3"

        # Create temp file
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=extension)
        temp_path = Path(temp_file.name)
        temp_file.close()

        try:
            logger.info("downloading_s3_audio", bucket=bucket, key=key, temp_path=str(temp_path))
            self.s3_client.download_file(bucket, key, str(temp_path))
            return temp_path
        except Exception as e:
            logger.error("s3_download_failed", bucket=bucket, key=key, error=str(e))
            # Clean up temp file on error
            if temp_path.exists():
                temp_path.unlink()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to download audio from storage: {str(e)}",
            ) from e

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

        Supports both local files (file:// URIs) and S3 storage (s3:// URIs).
        For S3 URIs, downloads to a temp file then streams.

        Args:
            file_uri: File URI from database (s3://bucket/key or file:///path)
            request: Optional FastAPI Request to check for Range header

        Returns:
            StreamingResponse with audio data (HTTP 200 or 206 for range requests)

        Raises:
            HTTPException: 400 for invalid URI, 404 if file not found, 416 for invalid range
        """
        temp_file_to_cleanup: Path | None = None

        # Handle S3 URIs by downloading to temp file first
        if self._is_s3_uri(file_uri):
            logger.info("streaming_s3_audio", s3_uri=file_uri)
            file_path = await self._download_s3_to_temp(file_uri)
            temp_file_to_cleanup = file_path
        else:
            # Handle local file URIs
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

            # Generator function for streaming partial content with temp file cleanup
            async def stream_range() -> AsyncGenerator[bytes, None]:
                try:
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
                finally:
                    # Clean up temp file if this was an S3 download
                    if temp_file_to_cleanup and temp_file_to_cleanup.exists():
                        try:
                            temp_file_to_cleanup.unlink()
                            logger.debug("temp_file_cleaned_up", path=str(temp_file_to_cleanup))
                        except Exception as cleanup_error:
                            logger.warning("temp_file_cleanup_failed", error=str(cleanup_error))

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
            try:
                chunk_size = 64 * 1024  # 64KB chunks
                with open(file_path, "rb") as f:
                    while True:
                        data = f.read(chunk_size)
                        if not data:
                            break
                        yield data
            finally:
                # Clean up temp file if this was an S3 download
                if temp_file_to_cleanup and temp_file_to_cleanup.exists():
                    try:
                        temp_file_to_cleanup.unlink()
                        logger.debug("temp_file_cleaned_up", path=str(temp_file_to_cleanup))
                    except Exception as cleanup_error:
                        logger.warning("temp_file_cleanup_failed", error=str(cleanup_error))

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
