"""
Voice File Service for managing voice file uploads.

Handles WAV file validation, S3 upload, and file cleanup.
"""

import os
import time

import boto3
import structlog
from botocore.exceptions import ClientError
from fastapi import UploadFile

from app.core.metrics import (
    voice_file_deletes_total,
    voice_file_size_bytes,
    voice_file_upload_duration_seconds,
    voice_file_uploads_total,
)

logger = structlog.get_logger()


class VoiceFileService:
    """
    Service for voice file upload and validation.

    Features:
    - WAV file format validation
    - File size limit (10MB default)
    - Secure filename generation
    - S3 upload with error handling
    """

    def __init__(
        self,
        s3_bucket: str,
        s3_prefix: str = "voices/",
        max_file_size_mb: float = 10.0,
    ) -> None:
        """
        Initialize VoiceFileService.

        Args:
            s3_bucket: S3 bucket name for voice file storage
            s3_prefix: Prefix for voice files in S3
            max_file_size_mb: Maximum file size in megabytes
        """
        self.s3_bucket = s3_bucket
        self.s3_prefix = s3_prefix
        self.max_file_size_mb = max_file_size_mb

        self.s3_client = boto3.client(
            "s3",
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
            region_name=os.getenv("AWS_REGION", "us-east-1"),
        )

    async def upload_voice_file(self, file: UploadFile, caster_name: str) -> str:
        """
        Upload voice file to S3 with validation.

        Args:
            file: Uploaded WAV file
            caster_name: Caster name for filename generation

        Returns:
            S3 filename (voices/caster_timestamp.wav)

        Raises:
            ValueError: Invalid file format or size
        """
        start_time = time.time()

        # Validate file format
        if not file.content_type == "audio/wav":
            logger.warning(
                "invalid_voice_file_format",
                content_type=file.content_type,
                caster_name=caster_name,
            )
            voice_file_uploads_total.labels(status="failure").inc()
            raise ValueError("Voice file must be WAV format")

        # Read and validate file size
        content = await file.read()
        file_size_mb = len(content) / (1024 * 1024)
        file_size_bytes_value = len(content)

        if file_size_mb > self.max_file_size_mb:
            logger.warning(
                "voice_file_too_large",
                file_size_mb=file_size_mb,
                limit_mb=self.max_file_size_mb,
                caster_name=caster_name,
            )
            voice_file_uploads_total.labels(status="failure").inc()
            raise ValueError(
                f"Voice file exceeds {self.max_file_size_mb}MB limit (got {file_size_mb:.2f}MB)"
            )

        # Generate secure filename
        sanitized_name = caster_name.replace(" ", "_").lower()
        # Remove special characters (keep only ASCII alphanumeric and underscore)
        sanitized_name = "".join(
            c for c in sanitized_name if (c.isalnum() and c.isascii()) or c == "_"
        )
        timestamp = int(time.time())
        filename = f"{self.s3_prefix}{sanitized_name}_{timestamp}.wav"

        # Upload to S3
        try:
            self.s3_client.put_object(
                Bucket=self.s3_bucket, Key=filename, Body=content, ContentType="audio/wav"
            )

            # Record success metrics
            duration = time.time() - start_time
            voice_file_uploads_total.labels(status="success").inc()
            voice_file_upload_duration_seconds.observe(duration)
            voice_file_size_bytes.observe(file_size_bytes_value)

            logger.info(
                "voice_file_uploaded",
                filename=filename,
                file_size_mb=file_size_mb,
                caster_name=caster_name,
                duration_seconds=duration,
            )

            return filename

        except ClientError as e:
            voice_file_uploads_total.labels(status="failure").inc()
            logger.error(
                "s3_upload_failed",
                error=str(e),
                filename=filename,
                caster_name=caster_name,
            )
            raise ValueError(f"Failed to upload voice file: {e}") from e
        except Exception:
            voice_file_uploads_total.labels(status="failure").inc()
            raise

    async def delete_voice_file(self, filename: str) -> None:
        """
        Delete voice file from S3.

        Args:
            filename: S3 filename to delete

        Raises:
            ValueError: Failed to delete file
        """
        try:
            self.s3_client.delete_object(Bucket=self.s3_bucket, Key=filename)
            voice_file_deletes_total.labels(status="success").inc()
            logger.info("voice_file_deleted", filename=filename)
        except ClientError as e:
            voice_file_deletes_total.labels(status="failure").inc()
            logger.error("s3_delete_failed", error=str(e), filename=filename)
            raise ValueError(f"Failed to delete voice file: {e}") from e
