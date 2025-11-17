"""
Storage Service Interface (DD-F007 Phase 1 Step 1.2)

Abstract base class for audio file storage backends.
Supports Local, S3, and MinIO storage.
"""

from abc import ABC, abstractmethod
from typing import Optional


class StorageService(ABC):
    """Abstract base class for audio file storage backends"""

    @abstractmethod
    async def save(self, local_path: str, key: str) -> str:
        """
        Save file from local path to storage backend.

        Args:
            local_path: Absolute path to local file
            key: Storage key (e.g., "episodes/123/segment_456.wav")

        Returns:
            URI string indicating storage location:
            - Local: "file:///output/episodes/123/segment_456.wav"
            - S3: "s3://bucket-name/episodes/123/segment_456.wav"
            - MinIO: "s3://bucket-name/episodes/123/segment_456.wav"

        Raises:
            StorageError: If save operation fails
        """
        pass

    @abstractmethod
    async def get_download_url(self, key: str, ttl_seconds: int = 3600) -> str:
        """
        Get URL for downloading file.

        Args:
            key: Storage key
            ttl_seconds: URL validity duration (default: 1 hour)

        Returns:
            Download URL:
            - Local: "/api/v1/audio/download/{key}"
            - S3/MinIO: Pre-signed URL with expiration

        Raises:
            StorageError: If file not found or URL generation fails
        """
        pass

    @abstractmethod
    async def get_streaming_url(self, key: str) -> str:
        """
        Get URL for streaming file (audio playback).

        Args:
            key: Storage key

        Returns:
            Streaming URL:
            - Local: "/api/v1/audio/stream/{key}"
            - S3/MinIO: Direct object URL or CDN URL

        Raises:
            StorageError: If file not found
        """
        pass

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """
        Check if file exists in storage.

        Args:
            key: Storage key

        Returns:
            True if file exists, False otherwise
        """
        pass

    @abstractmethod
    async def delete(self, key: str) -> None:
        """
        Delete file from storage.

        Args:
            key: Storage key

        Raises:
            StorageError: If deletion fails (file not found is OK)
        """
        pass


class StorageError(Exception):
    """Storage operation error"""
    pass
