"""
Audio Storage Service

S3-compatible storage for podcast audio files with CDN URL generation.
"""

import json
import re
import subprocess
from pathlib import Path
from typing import cast

import boto3
import structlog
from botocore.exceptions import ClientError

logger = structlog.get_logger(__name__)


class AudioStorageService:
    """
    S3-compatible audio file storage service

    Features:
    - Upload/download audio files
    - Public URL generation (CDN support)
    - Audio metadata extraction via FFprobe
    - File existence checking
    """

    def __init__(
        self,
        bucket: str,
        endpoint_url: str | None = None,
        region: str = "us-east-1",
        cdn_base_url: str | None = None,
    ):
        """
        Initialize audio storage service

        Args:
            bucket: S3 bucket name
            endpoint_url: Optional S3-compatible endpoint (for MinIO, etc.)
            region: AWS region
            cdn_base_url: Optional CDN base URL for public URLs
        """
        self.bucket = bucket
        self.region = region
        self.endpoint_url = endpoint_url
        self.cdn_base_url = cdn_base_url

        # Initialize S3 client
        self.s3_client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            region_name=region,
        )

    def _validate_object_key(self, key: str) -> None:
        """
        Validate S3 object key for security

        Prevents path traversal attacks and ensures safe key format.

        Args:
            key: S3 object key to validate

        Raises:
            ValueError: If key contains unsafe patterns
        """
        # Check for path traversal attempts
        if ".." in key:
            raise ValueError(f"Invalid object key (path traversal detected): {key}")

        # Check for absolute paths
        if key.startswith("/"):
            raise ValueError(f"Invalid object key (absolute path not allowed): {key}")

        # Validate characters (alphanumeric, dash, underscore, slash, dot)
        if not re.match(r"^[a-zA-Z0-9/_.-]+$", key):
            raise ValueError(f"Invalid characters in object key: {key}")

        # Ensure key is not empty
        if not key.strip():
            raise ValueError("Object key cannot be empty")

    async def upload_audio(
        self,
        audio_data: bytes,
        object_key: str,
    ) -> str:
        """
        Upload audio file to S3

        Args:
            audio_data: Audio file content as bytes
            object_key: S3 object key (path within bucket)

        Returns:
            S3 URI (s3://bucket/key)

        Raises:
            ValueError: If object_key is invalid
            ClientError: If upload fails
        """
        # Validate object key for security
        self._validate_object_key(object_key)

        try:
            self.s3_client.put_object(
                Bucket=self.bucket,
                Key=object_key,
                Body=audio_data,
                ContentType="audio/wav",
            )

            s3_uri = f"s3://{self.bucket}/{object_key}"

            logger.info(
                "audio_upload_success",
                s3_uri=s3_uri,
                size_bytes=len(audio_data),
            )

            return s3_uri

        except ClientError as e:
            logger.error(
                "audio_upload_failed",
                object_key=object_key,
                error=str(e),
            )
            raise

    async def download_audio(
        self,
        s3_uri: str,
    ) -> bytes:
        """
        Download audio file from S3

        Args:
            s3_uri: S3 URI (s3://bucket/key)

        Returns:
            Audio file content as bytes

        Raises:
            ValueError: If S3 URI is invalid
            ClientError: If download fails
        """
        # Parse S3 URI
        if not s3_uri.startswith("s3://"):
            raise ValueError(f"Invalid S3 URI: {s3_uri}")

        parts = s3_uri[5:].split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid S3 URI format: {s3_uri}")

        bucket, key = parts

        try:
            response = self.s3_client.get_object(
                Bucket=bucket,
                Key=key,
            )

            audio_data = response["Body"].read()

            logger.info(
                "audio_download_success",
                s3_uri=s3_uri,
                size_bytes=len(audio_data),
            )

            return cast(bytes, audio_data)

        except ClientError as e:
            logger.error(
                "audio_download_failed",
                s3_uri=s3_uri,
                error=str(e),
            )
            raise

    def file_exists(
        self,
        s3_uri: str,
    ) -> bool:
        """
        Check if audio file exists in S3

        Args:
            s3_uri: S3 URI (s3://bucket/key)

        Returns:
            True if file exists, False otherwise
        """
        # Parse S3 URI
        if not s3_uri.startswith("s3://"):
            return False

        parts = s3_uri[5:].split("/", 1)
        if len(parts) != 2:
            return False

        bucket, key = parts

        try:
            self.s3_client.head_object(
                Bucket=bucket,
                Key=key,
            )
            return True

        except ClientError:
            return False

    def get_file_size(
        self,
        s3_uri: str,
    ) -> int:
        """
        Get file size in bytes from S3

        Args:
            s3_uri: S3 URI (s3://bucket/key)

        Returns:
            File size in bytes

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If S3 URI is invalid
        """
        if not s3_uri.startswith("s3://"):
            raise ValueError(f"Invalid S3 URI: {s3_uri}")

        parts = s3_uri[5:].split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid S3 URI format: {s3_uri}")

        bucket, key = parts

        try:
            response = self.s3_client.head_object(Bucket=bucket, Key=key)
            return int(response["ContentLength"])
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                raise FileNotFoundError(f"File not found: {s3_uri}") from e
            raise

    def delete_file(
        self,
        s3_uri: str,
    ) -> bool:
        """
        Delete audio file from S3

        Args:
            s3_uri: S3 URI (s3://bucket/key)

        Returns:
            True if file was deleted

        Raises:
            ValueError: If S3 URI is invalid
        """
        if not s3_uri.startswith("s3://"):
            raise ValueError(f"Invalid S3 URI: {s3_uri}")

        parts = s3_uri[5:].split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid S3 URI format: {s3_uri}")

        bucket, key = parts

        try:
            self.s3_client.delete_object(Bucket=bucket, Key=key)
            logger.debug("s3_file_deleted", s3_uri=s3_uri)
            return True
        except ClientError as e:
            logger.warning("s3_delete_failed", s3_uri=s3_uri, error=str(e))
            raise

    def generate_public_url(
        self,
        s3_uri: str,
    ) -> str:
        """
        Generate public URL for audio file

        Uses CDN base URL if configured, otherwise generates S3 URL

        Args:
            s3_uri: S3 URI (s3://bucket/key)

        Returns:
            Public HTTP(S) URL

        Raises:
            ValueError: If S3 URI is invalid
        """
        # Parse S3 URI
        if not s3_uri.startswith("s3://"):
            raise ValueError(f"Invalid S3 URI: {s3_uri}")

        parts = s3_uri[5:].split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid S3 URI format: {s3_uri}")

        bucket, key = parts

        if self.cdn_base_url:
            # Use CDN URL
            cdn_url = f"{self.cdn_base_url}/{key}"
            logger.debug("generated_cdn_url", s3_uri=s3_uri, cdn_url=cdn_url)
            return cdn_url
        else:
            # Generate S3 URL
            s3_url = f"https://{bucket}.s3.amazonaws.com/{key}"
            logger.debug("generated_s3_url", s3_uri=s3_uri, s3_url=s3_url)
            return s3_url

    async def get_audio_duration(
        self,
        s3_uri: str,
    ) -> int:
        """
        Extract audio duration using FFprobe

        Args:
            s3_uri: S3 URI (s3://bucket/key)

        Returns:
            Duration in seconds (rounded)

        Raises:
            RuntimeError: If FFprobe fails or is not installed
        """
        # Download audio temporarily
        audio_data = await self.download_audio(s3_uri)

        # Write to temporary file
        temp_path = Path("/tmp/temp_audio.wav")
        temp_path.write_bytes(audio_data)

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
                    str(temp_path),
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
                s3_uri=s3_uri,
                duration_seconds=duration_seconds,
            )

            return int(duration_seconds)

        except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError) as e:
            logger.error(
                "audio_duration_extraction_failed",
                s3_uri=s3_uri,
                error=str(e),
            )
            raise RuntimeError(f"Failed to extract audio duration: {e}") from e

        finally:
            # Cleanup temp file
            if temp_path.exists():
                temp_path.unlink()
