"""
Storage Service Factory

Creates appropriate storage service based on configuration.
"""

import structlog

from app.core.config import settings
from app.services.audio_storage_service import AudioStorageService
from app.services.local_audio_storage_service import LocalAudioStorageService

logger = structlog.get_logger(__name__)


def create_storage_service() -> AudioStorageService | LocalAudioStorageService:
    """
    Create storage service based on STORAGE_MODE configuration.

    Returns:
        AudioStorageService (S3) or LocalAudioStorageService (local filesystem)

    Raises:
        ValueError: If STORAGE_MODE is invalid
    """
    storage_mode = settings.STORAGE_MODE.lower()

    if storage_mode == "local":
        logger.info(
            "storage_factory_creating_local",
            base_path=settings.LOCAL_STORAGE_PATH,
            base_url=settings.LOCAL_STORAGE_BASE_URL,
        )
        return LocalAudioStorageService(
            base_path=settings.LOCAL_STORAGE_PATH,
            base_url=settings.LOCAL_STORAGE_BASE_URL,
        )

    elif storage_mode == "s3":
        logger.info(
            "storage_factory_creating_s3",
            bucket=settings.S3_EPISODE_BUCKET,
            region=settings.AWS_REGION,
            endpoint_url=settings.S3_ENDPOINT_URL,
        )
        return AudioStorageService(
            bucket=settings.S3_EPISODE_BUCKET,
            endpoint_url=settings.S3_ENDPOINT_URL,  # For R2/MinIO, None for AWS S3
            region=settings.AWS_REGION,
            cdn_base_url=None,
        )

    else:
        raise ValueError(f"Invalid STORAGE_MODE: {storage_mode}. Must be 'local' or 's3'")
