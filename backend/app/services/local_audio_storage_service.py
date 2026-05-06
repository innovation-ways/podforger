"""
Local File System Audio Storage Service

Development-only storage service that saves audio files to local /output directory.
Compatible with AudioStorageService interface for easy switching to S3 in production.
"""

import json
import re
import subprocess
from pathlib import Path

import structlog

logger = structlog.get_logger(__name__)


class LocalAudioStorageService:
    """
    Local file system audio storage service for development.

    Features:
    - Save/load audio files to /output directory
    - Public URL generation (file:// URLs for dev)
    - Audio metadata extraction via FFprobe
    - File existence checking
    - Compatible with AudioStorageService interface
    """

    def __init__(
        self,
        base_path: str = "/output",
        base_url: str | None = None,
    ):
        """
        Initialize local audio storage service

        Args:
            base_path: Base directory for audio files (default: /output)
            base_url: Optional base URL for serving files (for development server)
        """
        self.base_path = Path(base_path)
        self.base_url = base_url

        # Create base directory if it doesn't exist
        self.base_path.mkdir(parents=True, exist_ok=True)

        logger.info(
            "local_storage_initialized",
            base_path=str(self.base_path),
            base_url=base_url,
        )

    def _validate_object_key(self, key: str) -> None:
        """
        Validate object key for security

        Prevents path traversal attacks and ensures safe key format.

        Args:
            key: Object key to validate

        Raises:
            ValueError: If key contains unsafe patterns
        """
        # Check for path traversal attempts
        if ".." in key:
            raise ValueError(f"Invalid object key (path traversal detected): {key}")

        # Check for absolute paths
        if key.startswith("/"):
            raise ValueError(f"Invalid object key (absolute path not allowed): {key}")

        # Ensure key is not empty (check this before regex to give more specific error)
        if not key.strip():
            raise ValueError("Object key cannot be empty")

        # Validate characters (alphanumeric, dash, underscore, slash, dot)
        if not re.match(r"^[a-zA-Z0-9/_.-]+$", key):
            raise ValueError(f"Invalid characters in object key: {key}")

    async def upload_audio(
        self,
        audio_data: bytes,
        object_key: str,
    ) -> str:
        """
        Save audio file to local filesystem

        Args:
            audio_data: Audio file content as bytes
            object_key: File path within base directory

        Returns:
            Local file URI (file:///output/path/to/file.wav)

        Raises:
            ValueError: If object_key is invalid
            OSError: If file write fails
        """
        # Validate object key for security
        self._validate_object_key(object_key)

        try:
            # Construct full file path
            file_path = self.base_path / object_key

            # Create parent directories if needed
            file_path.parent.mkdir(parents=True, exist_ok=True)

            # Write audio data to file
            file_path.write_bytes(audio_data)

            # Generate file URI
            file_uri = f"file://{file_path}"

            logger.info(
                "audio_save_success",
                file_uri=file_uri,
                file_path=str(file_path),
                size_bytes=len(audio_data),
            )

            return file_uri

        except OSError as e:
            logger.error(
                "audio_save_failed",
                object_key=object_key,
                error=str(e),
            )
            raise

    async def download_audio(
        self,
        file_uri: str,
    ) -> bytes:
        """
        Load audio file from local filesystem

        Args:
            file_uri: File URI (file:///output/path/to/file.wav)

        Returns:
            Audio file content as bytes

        Raises:
            ValueError: If file URI is invalid
            FileNotFoundError: If file doesn't exist
        """
        # Parse file URI
        if not file_uri.startswith("file://"):
            raise ValueError(f"Invalid file URI: {file_uri}")

        file_path = Path(file_uri[7:])  # Remove "file://" prefix

        try:
            audio_data = file_path.read_bytes()

            logger.info(
                "audio_load_success",
                file_uri=file_uri,
                size_bytes=len(audio_data),
            )

            return audio_data

        except FileNotFoundError as e:
            logger.error(
                "audio_load_failed",
                file_uri=file_uri,
                error=str(e),
            )
            raise

    def file_exists(
        self,
        file_uri: str,
    ) -> bool:
        """
        Check if audio file exists

        Args:
            file_uri: File URI (file:///output/path/to/file.wav)

        Returns:
            True if file exists, False otherwise
        """
        # Parse file URI
        if not file_uri.startswith("file://"):
            return False

        file_path = Path(file_uri[7:])
        return file_path.exists()

    def get_file_size(
        self,
        file_uri: str,
    ) -> int:
        """
        Get file size in bytes

        Args:
            file_uri: File URI (file:///output/path/to/file.wav)

        Returns:
            File size in bytes

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file URI is invalid
        """
        if not file_uri.startswith("file://"):
            raise ValueError(f"Invalid file URI: {file_uri}")

        file_path = Path(file_uri[7:])
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_uri}")

        return file_path.stat().st_size

    def delete_file(
        self,
        file_uri: str,
    ) -> bool:
        """
        Delete audio file from local storage

        Args:
            file_uri: File URI (file:///output/path/to/file.wav)

        Returns:
            True if file was deleted, False if it didn't exist

        Raises:
            ValueError: If file URI is invalid
        """
        if not file_uri.startswith("file://"):
            raise ValueError(f"Invalid file URI: {file_uri}")

        file_path = Path(file_uri[7:])
        if file_path.exists():
            file_path.unlink()
            logger.debug("file_deleted", file_uri=file_uri)
            return True
        return False

    def generate_public_url(
        self,
        file_uri: str,
    ) -> str:
        """
        Generate public URL for audio file

        For development, returns either:
        - HTTP URL if base_url is configured
        - file:// URL for direct access

        Args:
            file_uri: File URI (file:///output/path/to/file.wav)

        Returns:
            Public URL (HTTP or file://)

        Raises:
            ValueError: If file URI is invalid
        """
        # Parse file URI
        if not file_uri.startswith("file://"):
            raise ValueError(f"Invalid file URI: {file_uri}")

        file_path = Path(file_uri[7:])

        if self.base_url:
            # Generate HTTP URL using base_url
            # Extract relative path from base_path
            try:
                relative_path = file_path.relative_to(self.base_path)
                http_url = f"{self.base_url}/{relative_path}"
                logger.debug("generated_http_url", file_uri=file_uri, http_url=http_url)
                return http_url
            except ValueError:
                # File is outside base_path, return file URI
                logger.warning(
                    "file_outside_base_path",
                    file_path=str(file_path),
                    base_path=str(self.base_path),
                )
                return file_uri
        else:
            # Return file:// URL for direct access
            logger.debug("generated_file_url", file_uri=file_uri)
            return file_uri

    async def get_audio_duration(
        self,
        file_uri: str,
    ) -> int:
        """
        Extract audio duration using FFprobe

        Args:
            file_uri: File URI (file:///output/path/to/file.wav)

        Returns:
            Duration in seconds (rounded)

        Raises:
            RuntimeError: If FFprobe fails or is not installed
        """
        # Parse file URI
        if not file_uri.startswith("file://"):
            raise ValueError(f"Invalid file URI: {file_uri}")

        file_path = Path(file_uri[7:])

        if not file_path.exists():
            raise FileNotFoundError(f"Audio file not found: {file_path}")

        try:
            # Use FFprobe to extract duration
            result = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "json",
                    str(file_path),
                ],
                capture_output=True,
                text=True,
                check=True,
            )

            # Parse duration from JSON output
            ffprobe_data = json.loads(result.stdout)
            duration_seconds = float(ffprobe_data["format"]["duration"])

            logger.info(
                "audio_duration_extracted",
                file_uri=file_uri,
                duration_seconds=duration_seconds,
            )

            return int(duration_seconds)

        except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError) as e:
            logger.error(
                "audio_duration_extraction_failed",
                file_uri=file_uri,
                error=str(e),
            )
            raise RuntimeError(f"Failed to extract audio duration: {e}") from e
