"""
Local filesystem storage for audio files.

Handles file saving, path management, and URL generation for audio files.
"""

import shutil
from pathlib import Path
from typing import Optional

import structlog

logger = structlog.get_logger()


class FileStorage:
    """
    Local filesystem storage for audio files.

    Manages file saving with proper directory structure and URL generation.
    """

    def __init__(self, output_dir: str, base_url: Optional[str] = None):
        """
        Initialize file storage.

        Args:
            output_dir: Base directory for storing audio files
            base_url: Base URL for generating file URLs (optional)
        """
        self.output_dir = Path(output_dir)
        self.base_url = base_url or f"file://{self.output_dir}"

        # Create output directory if it doesn't exist
        self.output_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            "file_storage_initialized",
            output_dir=str(self.output_dir),
            base_url=self.base_url,
        )

    def save(self, source_path: str, relative_path: str) -> str:
        """
        Save file to storage with relative path.

        Args:
            source_path: Path to source file
            relative_path: Relative path within output directory
                          (e.g., "podcast_1/episode_123/segment_456.mp3")

        Returns:
            Absolute path to saved file

        Raises:
            FileNotFoundError: If source file doesn't exist
            ValueError: If relative path contains invalid characters
        """
        source = Path(source_path)

        if not source.exists():
            raise FileNotFoundError(f"Source file not found: {source_path}")

        # Validate path security (prevent directory traversal)
        if ".." in relative_path or relative_path.startswith("/"):
            raise ValueError(
                f"Invalid path: {relative_path}. Path must be relative and cannot contain '..'"
            )

        # Build destination path
        destination = self.output_dir / relative_path

        # Create parent directories
        destination.parent.mkdir(parents=True, exist_ok=True)

        # Copy file
        logger.info(
            "saving_file",
            source=str(source),
            destination=str(destination),
        )

        shutil.copy2(source, destination)

        logger.info("file_saved", path=str(destination), size=destination.stat().st_size)

        return str(destination)

    def get_url(self, relative_path: str) -> str:
        """
        Generate URL for file.

        Args:
            relative_path: Relative path within output directory

        Returns:
            Full URL to file
        """
        if self.base_url.startswith("file://"):
            return f"{self.base_url}/{relative_path}"
        else:
            # HTTP/HTTPS URL
            return f"{self.base_url.rstrip('/')}/{relative_path}"

    def get_path(self, relative_path: str) -> Path:
        """
        Get absolute filesystem path for relative path.

        Args:
            relative_path: Relative path within output directory

        Returns:
            Absolute Path object
        """
        return self.output_dir / relative_path

    def exists(self, relative_path: str) -> bool:
        """
        Check if file exists in storage.

        Args:
            relative_path: Relative path within output directory

        Returns:
            True if file exists, False otherwise
        """
        return self.get_path(relative_path).exists()

    def delete(self, relative_path: str) -> bool:
        """
        Delete file from storage.

        Args:
            relative_path: Relative path within output directory

        Returns:
            True if file was deleted, False if file didn't exist
        """
        path = self.get_path(relative_path)

        if path.exists():
            path.unlink()
            logger.info("file_deleted", path=str(path))
            return True

        return False
