"""
Storage Factory (DD-F007 Phase 1 Step 1.2)

Factory for creating storage service instances based on configuration.
"""

from typing import Optional
from .storage_service import StorageService
from .local_storage import LocalStorageService
from .s3_storage import S3StorageService


class StorageFactory:
    """Factory for creating storage service instances"""

    @staticmethod
    def create(storage_type: str, **config) -> StorageService:
        """
        Create storage service based on type.

        Args:
            storage_type: "local", "s3", or "minio"
            **config: Storage-specific configuration

        Returns:
            StorageService instance

        Raises:
            ValueError: If storage_type is unknown

        Examples:
            # Local storage
            storage = StorageFactory.create("local", output_dir="/output")

            # MinIO storage
            storage = StorageFactory.create(
                "minio",
                endpoint="http://minio:9000",
                access_key="minioadmin",
                secret_key="minioadmin",
                bucket="podforger-audio"
            )

            # AWS S3 storage
            storage = StorageFactory.create(
                "s3",
                endpoint="https://s3.amazonaws.com",
                access_key="AKIAIOSFODNN7EXAMPLE",
                secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                bucket="my-podcast-bucket",
                region="us-east-1"
            )
        """
        if storage_type == "local":
            return LocalStorageService(
                output_dir=config.get("output_dir", "/output")
            )

        elif storage_type in ("s3", "minio"):
            return S3StorageService(
                endpoint=config["endpoint"],
                access_key=config["access_key"],
                secret_key=config["secret_key"],
                bucket=config["bucket"],
                region=config.get("region", "us-east-1"),
                use_ssl=config.get("use_ssl", True)
            )

        else:
            raise ValueError(f"Unknown storage type: {storage_type}")
