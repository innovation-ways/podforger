"""
Storage module for TTS service (DD-F007 Phase 1)

Provides storage abstraction for Local, S3, and MinIO backends.
"""

from .storage_service import StorageService, StorageError
from .local_storage import LocalStorageService
from .s3_storage import S3StorageService
from .storage_factory import StorageFactory

__all__ = [
    "StorageService",
    "StorageError",
    "LocalStorageService",
    "S3StorageService",
    "StorageFactory",
]
