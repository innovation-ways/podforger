"""
Audio File Service - S3 presigned URL generation for audio downloads.

Generates time-limited, secure S3 presigned URLs for episode and segment audio
downloads. URLs expire after 24 hours for security.
"""

from typing import cast

import boto3
import structlog
from botocore.exceptions import ClientError

logger = structlog.get_logger(__name__)


class AudioFileService:
    """Service for generating S3 presigned URLs for audio file downloads."""

    def __init__(
        self, s3_bucket: str, s3_prefix: str = "episodes/", url_expiration_hours: int = 24
    ) -> None:
        """Initialize AudioFileService.

        Args:
            s3_bucket: S3 bucket name for audio files.
            s3_prefix: S3 key prefix for episodes (default: "episodes/").
            url_expiration_hours: URL expiration time in hours (default: 24).

        Example:
            >>> service = AudioFileService(
            ...     s3_bucket="podforger-audio",
            ...     s3_prefix="episodes/",
            ...     url_expiration_hours=24
            ... )
        """
        self.s3_bucket = s3_bucket
        self.s3_prefix = s3_prefix
        self.url_expiration_seconds = url_expiration_hours * 3600

        # Initialize S3 client
        self.s3_client = boto3.client("s3")

        logger.info(
            "audio_file_service_initialized",
            s3_bucket=s3_bucket,
            s3_prefix=s3_prefix,
            expiration_hours=url_expiration_hours,
        )

    def generate_download_url(self, audio_path: str) -> str:
        """Generate presigned S3 URL for audio file download.

        Args:
            audio_path: Full S3 path (s3://bucket/key).

        Returns:
            Presigned URL string valid for configured expiration time.

        Raises:
            ValueError: If audio_path is invalid or empty.
            ClientError: If S3 operation fails.

        Example:
            >>> url = service.generate_download_url("s3://bucket/episodes/ep1.mp3")
            >>> print(url)
            "https://s3.amazonaws.com/bucket/episodes/ep1.mp3?signature=..."
        """
        if not audio_path:
            raise ValueError("Audio file path is required")

        logger.info("generating_download_url", audio_path=audio_path)

        try:
            # Parse S3 path
            bucket, key = self.parse_s3_path(audio_path)

            # Generate presigned URL
            presigned_url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket, "Key": key},
                ExpiresIn=self.url_expiration_seconds,
            )

            logger.info(
                "download_url_generated",
                audio_path=audio_path,
                expires_in=self.url_expiration_seconds,
            )

            return cast(str, presigned_url)

        except ClientError as e:
            logger.error("s3_presigned_url_generation_failed", audio_path=audio_path, error=str(e))
            raise

    def parse_s3_path(self, s3_path: str) -> tuple[str, str]:
        """Parse S3 bucket and key from s3:// path.

        Args:
            s3_path: S3 path in format s3://bucket/key.

        Returns:
            Tuple of (bucket_name, object_key).

        Raises:
            ValueError: If s3_path format is invalid.

        Example:
            >>> bucket, key = service.parse_s3_path("s3://my-bucket/path/to/file.mp3")
            >>> print(f"Bucket: {bucket}, Key: {key}")
            "Bucket: my-bucket, Key: path/to/file.mp3"
        """
        if not s3_path.startswith("s3://"):
            raise ValueError("Invalid S3 path format. Must start with 's3://'")

        # Remove s3:// prefix
        path_without_prefix = s3_path[5:]

        # Split into bucket and key
        parts = path_without_prefix.split("/", 1)

        if len(parts) != 2:
            raise ValueError("Invalid S3 path format. Must be 's3://bucket/key'")

        bucket = parts[0]
        key = parts[1]

        return bucket, key
