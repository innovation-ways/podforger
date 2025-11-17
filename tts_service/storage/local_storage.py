"""
Local Filesystem Storage Service (DD-F007 Phase 1 Step 1.2)

Implements storage on local filesystem for development environments.
"""

import shutil
from pathlib import Path
from typing import Optional

from .storage_service import StorageService, StorageError


class LocalStorageService(StorageService):
    """Local filesystem storage implementation"""

    def __init__(self, output_dir: str):
        """
        Initialize local storage.

        Args:
            output_dir: Base directory for storage (e.g., "/output")
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def save(self, local_path: str, key: str) -> str:
        """
        Copy file to output directory.

        Args:
            local_path: Source file path
            key: Destination key (relative path)

        Returns:
            file:// URI of saved file
        """
        try:
            dest = self.output_dir / key
            dest.parent.mkdir(parents=True, exist_ok=True)

            # Copy file
            shutil.copy(local_path, dest)

            # Return file:// URI
            return f"file://{dest.absolute()}"

        except Exception as e:
            raise StorageError(f"Failed to save file: {e}") from e

    async def get_download_url(self, key: str, ttl_seconds: int = 3600) -> str:
        """
        Return backend API URL for download.

        For local storage, backend serves files via /api/v1/audio/download/{key}
        """
        return f"/api/v1/audio/download/{key}"

    async def get_streaming_url(self, key: str) -> str:
        """
        Return backend API URL for streaming.

        For local storage, backend serves files via /api/v1/audio/stream/{key}
        """
        return f"/api/v1/audio/stream/{key}"

    async def exists(self, key: str) -> bool:
        """Check if file exists in local storage"""
        file_path = self.output_dir / key
        return file_path.exists()

    async def delete(self, key: str) -> None:
        """Delete file from local filesystem"""
        file_path = self.output_dir / key
        if file_path.exists():
            file_path.unlink()

    def get_local_path(self, key: str) -> Path:
        """
        Get local filesystem path for key.

        Useful for backend streaming without copying.

        Args:
            key: Storage key

        Returns:
            Absolute path to file
        """
        return self.output_dir / key
