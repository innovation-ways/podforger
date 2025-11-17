"""
Unit tests for Storage Factory (DD-F007 Phase 1 Step 1.2)

Tests verify storage factory creates correct backend based on configuration.
"""

import pytest
import os
from unittest.mock import patch, MagicMock
from pathlib import Path


class TestStorageFactory:
    """Tests for StorageFactory"""

    def test_factory_creates_local_storage(self):
        """Factory should create LocalStorageService for storage_type=local"""
        from tts_service.storage.storage_factory import StorageFactory

        with patch.dict(os.environ, {"STORAGE_TYPE": "local"}):
            storage = StorageFactory.create(
                storage_type="local",
                output_dir="/tmp/test_storage"
            )

            from tts_service.storage.local_storage import LocalStorageService
            assert isinstance(storage, LocalStorageService)

    def test_factory_creates_s3_storage(self):
        """Factory should create S3StorageService for storage_type=s3"""
        from tts_service.storage.storage_factory import StorageFactory

        storage = StorageFactory.create(
            storage_type="s3",
            endpoint="http://minio:9000",
            access_key="test_key",
            secret_key="test_secret",
            bucket="test-bucket"
        )

        from tts_service.storage.s3_storage import S3StorageService
        assert isinstance(storage, S3StorageService)

    def test_factory_creates_minio_storage(self):
        """Factory should create S3StorageService for storage_type=minio (alias)"""
        from tts_service.storage.storage_factory import StorageFactory

        storage = StorageFactory.create(
            storage_type="minio",
            endpoint="http://minio:9000",
            access_key="minioadmin",
            secret_key="minioadmin",
            bucket="podforger-audio"
        )

        from tts_service.storage.s3_storage import S3StorageService
        assert isinstance(storage, S3StorageService)

    def test_factory_raises_on_unknown_type(self):
        """Factory should raise ValueError for unknown storage type"""
        from tts_service.storage.storage_factory import StorageFactory

        with pytest.raises(ValueError, match="Unknown storage type"):
            StorageFactory.create(storage_type="unknown")
