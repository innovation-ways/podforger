"""
Audio Processing Service

FFmpeg-based audio processing for normalization, noise reduction, and compression.
"""

import subprocess
import tempfile
from pathlib import Path

import structlog

from app.services.audio_storage_service import AudioStorageService
from app.services.local_audio_storage_service import LocalAudioStorageService
from app.services.storage_factory import create_storage_service

logger = structlog.get_logger(__name__)


class AudioProcessingService:
    """
    Service for audio processing using FFmpeg

    Features:
    - Loudness normalization to -16 LUFS
    - Noise reduction (afftdn filter)
    - Dynamic range compression
    - Batch processing capability
    """

    def __init__(
        self,
        storage_service: AudioStorageService | LocalAudioStorageService | None = None,
        target_lufs: float = -16.0,
        noise_floor_db: int = -25,
    ):
        """
        Initialize audio processing service

        Args:
            storage_service: Audio storage service (optional, will create from STORAGE_MODE config)
            target_lufs: Target loudness in LUFS (default: -16.0)
            noise_floor_db: Noise reduction floor in dB (default: -25)

        Raises:
            RuntimeError: If FFmpeg is not installed or missing required filters
        """
        self.storage = storage_service or create_storage_service()
        self.target_lufs = target_lufs
        self.noise_floor_db = noise_floor_db

        # Validate FFmpeg availability and required filters
        self._validate_ffmpeg()

    def _normalize_uri(self, uri: str) -> str:
        """
        Normalize audio URI to ensure compatibility with storage service

        For LocalAudioStorageService:
        - Converts raw paths like /output/file.wav to file:///output/file.wav

        For AudioStorageService (S3):
        - Returns S3 URIs unchanged (s3://bucket/key)

        Args:
            uri: Raw file path or URI

        Returns:
            Normalized URI compatible with current storage service
        """
        # If already a proper URI (file:// or s3://), return as-is
        if uri.startswith(("file://", "s3://", "http://", "https://")):
            return uri

        # If using LocalAudioStorageService, convert raw path to file:// URI
        if isinstance(self.storage, LocalAudioStorageService):
            return f"file://{uri}"

        # For S3, assume raw paths are S3 URIs (shouldn't happen, but handle gracefully)
        return uri

    async def process_audio(
        self,
        input_s3_uri: str,
        normalize: bool = True,
        reduce_noise: bool = True,
        compress: bool = True,
    ) -> str:
        """
        Process audio with FFmpeg filters

        Args:
            input_s3_uri: S3 URI of input audio file
            normalize: Apply loudness normalization to target LUFS
            reduce_noise: Apply noise reduction filter
            compress: Apply dynamic range compression

        Returns:
            S3 URI of processed audio file

        Raises:
            RuntimeError: If FFmpeg processing fails
        """
        # Normalize URI for storage compatibility
        normalized_uri = self._normalize_uri(input_s3_uri)

        # Download input audio
        logger.info("audio_processing_started", s3_uri=input_s3_uri)
        input_audio = await self.storage.download_audio(normalized_uri)

        # Create temporary files
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as input_temp:
            input_path = Path(input_temp.name)
            input_path.write_bytes(input_audio)

        output_path = Path(tempfile.mktemp(suffix=".wav"))

        try:
            # Build FFmpeg filter chain
            filters = []

            if reduce_noise:
                filters.append(f"afftdn=nf={self.noise_floor_db}")

            if normalize:
                filters.append(f"loudnorm=I={self.target_lufs}:TP=-1.5:LRA=11:print_format=summary")

            if compress:
                filters.append("acompressor=threshold=-20dB:ratio=3:attack=5:release=50")

            filter_complex = ",".join(filters) if filters else "anull"

            # Run FFmpeg
            cmd = [
                "ffmpeg",
                "-i",
                str(input_path),
                "-af",
                filter_complex,
                "-ar",
                "44100",  # 44.1kHz sample rate
                "-ac",
                "2",  # Stereo
                "-codec:a",
                "libmp3lame",  # MP3 encoder
                "-b:a",
                "192k",  # 192 kbps bitrate (standard podcast quality)
                "-y",  # Overwrite output
                str(output_path),
            ]

            logger.debug("ffmpeg_command", cmd=" ".join(cmd))

            subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
            )

            # Read processed audio
            processed_audio = output_path.read_bytes()

            # Upload to S3 (same location with _processed suffix)
            # Extract path after /output/ prefix to preserve full directory structure
            if "/output/" in input_s3_uri:
                # For paths like /output/podcast_5/episode_9/file.mp3
                # Extract podcast_5/episode_9/file.mp3
                object_key = input_s3_uri.split("/output/", 1)[1]
            else:
                # Fallback for paths without /output/ prefix
                object_key = input_s3_uri.split("/", 3)[-1]

            # Replace extension with _processed.mp3 (handles both .wav and .mp3 inputs)
            for ext in [".wav", ".mp3"]:
                if object_key.endswith(ext):
                    object_key = object_key.replace(ext, f"_processed{ext}")
                    break

            output_s3_uri = await self.storage.upload_audio(processed_audio, object_key)

            logger.info(
                "audio_processing_completed",
                input_s3_uri=input_s3_uri,
                output_s3_uri=output_s3_uri,
                input_size_bytes=len(input_audio),
                output_size_bytes=len(processed_audio),
                filters_applied=filters,
            )

            return output_s3_uri

        except subprocess.CalledProcessError as e:
            logger.error(
                "ffmpeg_processing_failed",
                s3_uri=input_s3_uri,
                error=e.stderr,
            )
            raise RuntimeError(f"Audio processing failed: {e.stderr}") from None

        except FileNotFoundError:
            logger.error("ffmpeg_not_found", s3_uri=input_s3_uri)
            raise RuntimeError(
                "FFmpeg not installed. Please install: sudo apt-get install -y ffmpeg"
            ) from None

        finally:
            # Cleanup temp files
            if input_path.exists():
                input_path.unlink()
            if output_path.exists():
                output_path.unlink()

    async def process_all_segments(
        self,
        segment_s3_uris: list[str],
    ) -> list[str]:
        """
        Process all segment audio files in batch

        Args:
            segment_s3_uris: List of S3 URIs for segment audio

        Returns:
            List of S3 URIs for processed audio (same order)

        Raises:
            RuntimeError: If any processing fails
        """
        processed_uris = []

        for s3_uri in segment_s3_uris:
            try:
                processed_uri = await self.process_audio(s3_uri)
                processed_uris.append(processed_uri)

            except Exception as e:
                logger.error(
                    "segment_processing_failed",
                    s3_uri=s3_uri,
                    error=str(e),
                )
                raise

        logger.info(
            "batch_processing_completed",
            segments_processed=len(processed_uris),
        )

        return processed_uris

    async def validate_audio_quality(
        self,
        s3_uri: str,
    ) -> dict:
        """
        Validate audio quality metrics using FFmpeg

        Args:
            s3_uri: S3 URI of audio file

        Returns:
            Dictionary with quality metrics:
            - lufs: Integrated loudness
            - peak_db: Peak level in dB
            - duration_seconds: Audio duration

        Raises:
            RuntimeError: If validation fails
        """
        # Normalize URI for storage compatibility
        normalized_uri = self._normalize_uri(s3_uri)

        # Download audio
        audio_data = await self.storage.download_audio(normalized_uri)

        # Create temporary file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            temp_path = Path(temp_file.name)
            temp_path.write_bytes(audio_data)

        try:
            # Get LUFS using loudnorm filter
            cmd = [
                "ffmpeg",
                "-i",
                str(temp_path),
                "-af",
                "loudnorm=print_format=json",
                "-f",
                "null",
                "-",
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
            )

            # Parse LUFS from stderr (FFmpeg outputs to stderr)
            import json
            import re

            # Extract JSON from stderr
            json_match = re.search(r'\{[^}]*"input_i"[^}]*\}', result.stderr)
            if json_match:
                loudness_data = json.loads(json_match.group())
                lufs = float(loudness_data.get("input_i", 0))
            else:
                raise RuntimeError(
                    "Audio quality validation failed: Could not parse LUFS from FFmpeg output"
                )

            # Get peak level
            cmd_peak = [
                "ffmpeg",
                "-i",
                str(temp_path),
                "-af",
                "astats=metadata=1:reset=1",
                "-f",
                "null",
                "-",
            ]

            result_peak = subprocess.run(
                cmd_peak,
                capture_output=True,
                text=True,
            )

            # Parse peak from stderr
            peak_match = re.search(r"Peak level dB:\s*([-\d.]+)", result_peak.stderr)
            peak_db = float(peak_match.group(1)) if peak_match else 0.0

            # Get duration
            duration_seconds = await self.storage.get_audio_duration(normalized_uri)

            metrics = {
                "lufs": lufs,
                "peak_db": peak_db,
                "duration_seconds": duration_seconds,
            }

            logger.info(
                "audio_quality_validated",
                s3_uri=s3_uri,
                metrics=metrics,
            )

            return metrics

        except Exception as e:
            logger.error(
                "audio_quality_validation_failed",
                s3_uri=s3_uri,
                error=str(e),
            )
            raise RuntimeError(f"Audio quality validation failed: {e}") from e

        finally:
            if temp_path.exists():
                temp_path.unlink()

    def _validate_ffmpeg(self) -> None:
        """
        Validate FFmpeg installation and required filters

        Raises:
            RuntimeError: If FFmpeg is not installed or missing required filters
        """
        try:
            # Check FFmpeg is installed
            result = subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                text=True,
                check=True,
            )

            logger.info("ffmpeg_version_detected", version=result.stdout.split("\n")[0])

            # Check for required filters
            result_filters = subprocess.run(
                ["ffmpeg", "-filters"],
                capture_output=True,
                text=True,
                check=True,
            )

            required_filters = ["loudnorm", "afftdn", "acompressor", "astats"]
            missing_filters = []

            for filter_name in required_filters:
                if filter_name not in result_filters.stdout:
                    missing_filters.append(filter_name)

            if missing_filters:
                raise RuntimeError(f"FFmpeg missing required filters: {', '.join(missing_filters)}")

            logger.info("ffmpeg_validation_successful", required_filters=required_filters)

        except FileNotFoundError:
            raise RuntimeError(
                "FFmpeg not installed. Install with: sudo apt-get install -y ffmpeg"
            ) from None
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"FFmpeg validation failed: {e.stderr}") from None
