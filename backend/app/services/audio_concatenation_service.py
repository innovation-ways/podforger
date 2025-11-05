"""
Audio Concatenation Service

Concatenates episode segments with crossfade transitions into final episode audio.
"""

import subprocess
import tempfile
from pathlib import Path
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import structlog

from app.models.episode import Episode, EpisodeSegment
from app.services.audio_storage_service import AudioStorageService

logger = structlog.get_logger(__name__)


class ConcatenationError(Exception):
    """Audio concatenation error"""
    pass


class AudioConcatenationService:
    """
    Service for concatenating episode segments into final audio

    Features:
    - Segment ordering validation
    - Crossfade transitions between segments
    - Episode metadata updates
    - Public URL generation
    """

    def __init__(
        self,
        db_session: AsyncSession,
        crossfade_ms: int = 500,
        storage_service: Optional[AudioStorageService] = None,
    ):
        """
        Initialize audio concatenation service

        Args:
            db_session: Database session
            crossfade_ms: Crossfade duration in milliseconds (default: 500)
            storage_service: Audio storage service (optional, will create default)

        Raises:
            RuntimeError: If FFmpeg is not installed or missing acrossfade filter
        """
        self.db = db_session
        self.crossfade_ms = crossfade_ms
        self.storage = storage_service or AudioStorageService(bucket="podcast-audio")

        # Validate FFmpeg availability
        self._validate_ffmpeg()

    async def concatenate_episode(
        self,
        episode_id: int,
    ) -> str:
        """
        Concatenate all segment audio into final episode

        Args:
            episode_id: Episode database ID

        Returns:
            S3 URI of final episode audio

        Raises:
            ConcatenationError: If segments missing or concatenation fails
        """
        # Fetch episode
        episode = await self.db.get(Episode, episode_id)
        if not episode:
            raise ConcatenationError(f"Episode {episode_id} not found")

        # Fetch all segments ordered by segment_order
        result = await self.db.execute(
            select(EpisodeSegment)
            .where(EpisodeSegment.episode_id == episode_id)
            .where(EpisodeSegment.status == "completed")
            .order_by(EpisodeSegment.segment_order)
        )
        segments = list(result.scalars().all())

        if not segments:
            raise ConcatenationError(f"No completed segments for episode {episode_id}")

        # Validate all segments have processed audio
        segment_uris = []
        for segment in segments:
            # Use processed audio if available, otherwise raw audio
            audio_uri = segment.audio_file_path
            if not audio_uri:
                raise ConcatenationError(
                    f"Segment {segment.segment_id} has no audio file"
                )

            # Check if processed version exists
            processed_uri = audio_uri.replace(".wav", "_processed.wav")
            if self.storage.file_exists(processed_uri):
                segment_uris.append(processed_uri)
            else:
                segment_uris.append(audio_uri)

        logger.info(
            "concatenation_started",
            episode_id=episode_id,
            segment_count=len(segment_uris),
            crossfade_ms=self.crossfade_ms,
        )

        # Update episode status
        episode.status = "concatenating_audio"
        await self.db.commit()

        try:
            # Concatenate with crossfades
            final_audio = await self._concatenate_with_crossfades(
                segment_uris,
                crossfade_ms=self.crossfade_ms,
            )

            # Upload final episode audio
            object_key = f"episodes/{episode_id}/final.wav"
            final_s3_uri = await self.storage.upload_audio(final_audio, object_key)

            # Extract duration
            final_duration = await self.storage.get_audio_duration(final_s3_uri)

            # Generate public URL
            public_url = self.storage.generate_public_url(final_s3_uri)

            # Update episode
            episode.audio_file_path = final_s3_uri
            episode.total_duration_seconds = final_duration
            episode.final_audio_url = public_url
            episode.status = "completed"
            await self.db.commit()

            logger.info(
                "episode_concatenation_completed",
                episode_id=episode_id,
                final_s3_uri=final_s3_uri,
                final_duration_seconds=final_duration,
                final_size_bytes=len(final_audio),
            )

            return final_s3_uri

        except Exception as e:
            episode.status = "failed"
            await self.db.commit()

            logger.error(
                "episode_concatenation_failed",
                episode_id=episode_id,
                error=str(e),
            )
            raise ConcatenationError(f"Concatenation failed for episode {episode_id}: {e}")

    async def _concatenate_with_crossfades(
        self,
        audio_uris: List[str],
        crossfade_ms: int = 500,
    ) -> bytes:
        """
        Concatenate audio files with crossfade transitions using FFmpeg

        Args:
            audio_uris: List of S3 URIs for audio files (in order)
            crossfade_ms: Crossfade duration in milliseconds

        Returns:
            Concatenated audio as bytes

        Raises:
            RuntimeError: If FFmpeg fails
        """
        if not audio_uris:
            raise ValueError("No audio files to concatenate")

        if len(audio_uris) == 1:
            # Single file - just download and return
            return await self.storage.download_audio(audio_uris[0])

        # Download all audio files to temp directory
        temp_dir = Path(tempfile.mkdtemp())
        temp_files = []

        try:
            for i, uri in enumerate(audio_uris):
                audio_data = await self.storage.download_audio(uri)
                temp_file = temp_dir / f"segment_{i}.wav"
                temp_file.write_bytes(audio_data)
                temp_files.append(temp_file)

            # Build FFmpeg filter chain for crossfades
            crossfade_seconds = crossfade_ms / 1000.0

            # Create input list
            inputs = " ".join([f"-i {f}" for f in temp_files])

            # Build crossfade filter chain
            # For N files: [0][1]acrossfade=d=0.5[a01];[a01][2]acrossfade=d=0.5[a02];...
            filter_parts = []
            last_label = "0"

            for i in range(1, len(temp_files)):
                current_label = f"a{i-1}{i}" if i < len(temp_files) - 1 else "out"
                filter_parts.append(
                    f"[{last_label}][{i}]acrossfade=d={crossfade_seconds}[{current_label}]"
                )
                last_label = current_label

            filter_complex = ";".join(filter_parts)

            # Output file
            output_file = temp_dir / "final.wav"

            # Build FFmpeg command
            cmd = [
                "ffmpeg",
                *[arg for f in temp_files for arg in ["-i", str(f)]],
                "-filter_complex", filter_complex,
                "-map", f"[{last_label}]",
                "-y",
                str(output_file),
            ]

            logger.debug(
                "ffmpeg_concatenation_command",
                cmd=" ".join(cmd),
                file_count=len(temp_files),
            )

            # Run FFmpeg
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
            )

            # Read final audio
            final_audio = output_file.read_bytes()

            logger.info(
                "crossfade_concatenation_completed",
                segments_concatenated=len(audio_uris),
                final_size_bytes=len(final_audio),
            )

            return final_audio

        except subprocess.CalledProcessError as e:
            logger.error(
                "ffmpeg_concatenation_failed",
                error=e.stderr,
            )
            raise RuntimeError(f"FFmpeg concatenation failed: {e.stderr}")

        except FileNotFoundError:
            logger.error("ffmpeg_not_found")
            raise RuntimeError(
                "FFmpeg not installed. Please install: sudo apt-get install -y ffmpeg"
            )

        finally:
            # Cleanup temp files
            for temp_file in temp_files:
                if temp_file.exists():
                    temp_file.unlink()
            if temp_dir.exists():
                temp_dir.rmdir()

    async def validate_segment_order(
        self,
        episode_id: int,
    ) -> bool:
        """
        Validate that all segments are in correct order

        Args:
            episode_id: Episode database ID

        Returns:
            True if valid, False otherwise
        """
        result = await self.db.execute(
            select(EpisodeSegment)
            .where(EpisodeSegment.episode_id == episode_id)
            .order_by(EpisodeSegment.segment_order)
        )
        segments = list(result.scalars().all())

        if not segments:
            return False

        # Check for gaps in ordering
        expected_orders = set(range(1, len(segments) + 1))
        actual_orders = {seg.segment_order for seg in segments}

        if expected_orders != actual_orders:
            logger.warning(
                "segment_order_invalid",
                episode_id=episode_id,
                expected=sorted(expected_orders),
                actual=sorted(actual_orders),
            )
            return False

        # Check segment types are in expected order
        expected_sequence = ["intro", "news", "main_transition"]
        actual_sequence = [seg.segment_type for seg in segments[:3]]

        # Allow flexibility in middle segments (topic, quick_transition)
        # But ensure intro is first and outro is last
        if segments[0].segment_type != "intro":
            logger.warning(
                "first_segment_not_intro",
                episode_id=episode_id,
                actual_first=segments[0].segment_type,
            )
            return False

        if segments[-1].segment_type != "outro":
            logger.warning(
                "last_segment_not_outro",
                episode_id=episode_id,
                actual_last=segments[-1].segment_type,
            )
            return False

        return True

    def _validate_ffmpeg(self) -> None:
        """
        Validate FFmpeg installation and acrossfade filter availability

        Raises:
            RuntimeError: If FFmpeg is not installed or missing acrossfade filter
        """
        try:
            # Check FFmpeg is installed
            result = subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                text=True,
                check=True,
            )

            logger.info("ffmpeg_version_detected", version=result.stdout.split('\n')[0])

            # Check for acrossfade filter
            result_filters = subprocess.run(
                ["ffmpeg", "-filters"],
                capture_output=True,
                text=True,
                check=True,
            )

            if "acrossfade" not in result_filters.stdout:
                raise RuntimeError("FFmpeg missing required filter: acrossfade")

            logger.info("ffmpeg_validation_successful", required_filter="acrossfade")

        except FileNotFoundError:
            raise RuntimeError(
                "FFmpeg not installed. Install with: sudo apt-get install -y ffmpeg"
            )
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"FFmpeg validation failed: {e.stderr}")
