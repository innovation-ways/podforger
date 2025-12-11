"""
Segment Processor - orchestrates complete segment processing pipeline.

Handles polling for pending segments, generating audio, processing, storing,
and updating database with progress tracking.
"""

import asyncio
from typing import Any, Optional

import structlog

from tts_service.core.audio_processor import AudioProcessor
from tts_service.core.episode_concatenator import EpisodeConcatenator
from tts_service.core.vibevoice_client import VibeVoiceClient
from tts_service.db.database import Database
from tts_service.db.queries import (
    CHECK_EPISODE_COMPLETION,
    GET_CASTERS_FOR_SEGMENT,
    GET_EPISODE_METADATA,
    GET_EPISODE_SEGMENTS,
    INCREMENT_SEGMENT_RETRY,
    MARK_SEGMENT_FAILED,
    POLL_PENDING_SEGMENT,
    UPDATE_EPISODE_COMPLETED,
    UPDATE_SEGMENT_COMPLETED,
    UPDATE_SEGMENT_PROGRESS,
    UPDATE_SEGMENT_STATUS_GENERATING,
)
from tts_service.utils.file_naming import FilenameGenerator
from tts_service.storage.file_storage import FileStorage

logger = structlog.get_logger()


class SegmentProcessor:
    """
    Segment processor orchestrates complete TTS pipeline.

    Polls database for pending segments, generates audio via VibeVoice,
    processes with FFmpeg, stores files, and updates database.
    """

    def __init__(
        self,
        vibevoice: VibeVoiceClient,
        audio_processor: AudioProcessor,
        concatenator: EpisodeConcatenator,
        storage: FileStorage,
        db: Database,
        max_retries: int = 3,
    ):
        """
        Initialize segment processor.

        Args:
            vibevoice: VibeVoice client for audio generation
            audio_processor: Audio processor for normalization/conversion
            concatenator: Episode concatenator for final assembly
            storage: File storage for saving audio files
            db: Database connection
            max_retries: Maximum retry attempts per segment
        """
        self.vibevoice = vibevoice
        self.audio_processor = audio_processor
        self.concatenator = concatenator
        self.storage = storage
        self.db = db
        self.max_retries = max_retries

        logger.info("segment_processor_initialized", max_retries=max_retries)

    async def poll_for_work(self) -> Optional[dict[str, Any]]:
        """
        Poll database for pending segment work and immediately update status.

        Uses FOR UPDATE SKIP LOCKED to prevent race conditions between
        multiple workers. The poll and status update are wrapped in a single
        transaction to ensure the lock is released immediately after claiming.

        Returns:
            Segment dictionary if work available, None otherwise
        """
        try:
            # Wrap poll + update in explicit transaction to ensure lock is released
            async with self.db.pool.acquire() as conn:
                async with conn.transaction():
                    # Poll for work (locks the row)
                    row = await conn.fetchrow(POLL_PENDING_SEGMENT)

                    if row is None:
                        return None

                    segment = dict(row)
                    segment_id = segment["segment_id"]

                    # Immediately update status to 'generating' (release lock on commit)
                    await conn.execute(UPDATE_SEGMENT_STATUS_GENERATING, segment_id)

                    logger.info(
                        "segment_claimed",
                        segment_id=segment_id,
                        episode_id=segment["episode_id"],
                        segment_type=segment["segment_type"],
                    )

                    # Transaction commits here, releasing the lock
                    return segment

        except Exception as e:
            logger.error("poll_failed", error=str(e))
            raise

    async def process_segment(self, segment: dict[str, Any]) -> None:
        """
        Process segment through complete pipeline.

        Pipeline stages:
        1. Update status to 'generating'
        2. Generate audio via VibeVoice
        3. Process audio (normalize + convert to MP3)
        4. Store file
        5. Update database with completion
        6. Check if episode is complete

        Args:
            segment: Segment dictionary from database

        Raises:
            Exception: If processing fails (triggers retry logic)
        """
        segment_id = segment["segment_id"]
        episode_id = segment["episode_id"]

        try:
            # Note: retry_count column doesn't exist yet in database (DD-14 migration pending)
            # For now, retry logic is handled by INCREMENT_SEGMENT_RETRY which resets status to 'pending'

            # Status is already set to 'generating' by poll_for_work()
            # Stage 1: Generate audio via VibeVoice
            await self._update_progress(segment_id, "vibevoice_generation", 20)

            audio_path, metadata = await self._generate_audio(segment)

            # Stage 3: Process audio
            await self._update_progress(segment_id, "audio_processing", 50)

            processed_path = await self._process_audio(audio_path)

            # Stage 4: Store file
            await self._update_progress(segment_id, "storing", 80)

            stored_path = await self._store_file(segment, processed_path)

            # Stage 5: Update database with completion
            duration = metadata.get("duration", 0.0)
            await self._mark_completed(segment_id, stored_path, duration)

            logger.info(
                "segment_completed",
                segment_id=segment_id,
                episode_id=episode_id,
                duration=duration,
            )

            # Stage 6: Check if episode is complete
            await self._check_episode_completion(episode_id)

        except Exception as e:
            logger.error(
                "segment_processing_failed",
                segment_id=segment_id,
                error=str(e),
            )

            # Increment retry count
            await self._increment_retry(segment_id, str(e))
            raise

    async def _update_status_generating(self, segment_id: int) -> None:
        """Update segment status to 'generating'."""
        await self.db.execute(UPDATE_SEGMENT_STATUS_GENERATING, segment_id)
        logger.debug("status_updated_generating", segment_id=segment_id)

    async def _update_progress(
        self, segment_id: int, stage: str, percent: int
    ) -> None:
        """Update segment progress tracking."""
        # Validate progress percent
        if not 0 <= percent <= 100:
            raise ValueError(f"Progress percent must be 0-100, got {percent}")

        # Validate stage name (prevent SQL injection)
        valid_stages = {
            "queued", "vibevoice_generation", "audio_processing",
            "storing", "done", "failed"
        }
        if stage not in valid_stages:
            raise ValueError(f"Invalid stage: {stage}. Must be one of {valid_stages}")

        await self.db.execute(UPDATE_SEGMENT_PROGRESS, segment_id, stage, percent)
        logger.debug(
            "progress_updated", segment_id=segment_id, stage=stage, percent=percent
        )

    async def _generate_audio(self, segment: dict[str, Any]) -> tuple[str, dict]:
        """Generate audio via VibeVoice."""
        script = segment["script_text"]
        participating_casters = segment.get("participating_casters", {})

        # Validate script
        if not script or not script.strip():
            raise ValueError("Script content cannot be empty")

        # Validate script length (reasonable limits)
        if len(script) > 50000:  # ~10,000 words max
            raise ValueError(f"Script too long: {len(script)} characters (max 50,000)")

        if len(script) < 10:  # At least a few words
            raise ValueError(f"Script too short: {len(script)} characters (min 10)")

        # Extract voice files and count speakers
        # participating_casters is INTEGER[] from database, returns as list: [1, 2, 3]
        # Handle both list (current schema) and dict (legacy format) for compatibility
        if isinstance(participating_casters, dict):
            caster_ids = list(participating_casters.values())
        elif isinstance(participating_casters, list):
            caster_ids = participating_casters
        else:
            raise ValueError(f"Invalid participating_casters format: {type(participating_casters)}")

        num_speakers = len(caster_ids)

        # Validate number of speakers
        if not 1 <= num_speakers <= 4:
            raise ValueError(f"Number of speakers must be 1-4, got {num_speakers}")

        # Query database for actual voice file paths
        casters = await self.db.fetch_all(GET_CASTERS_FOR_SEGMENT, caster_ids)

        if len(casters) != num_speakers:
            raise ValueError(
                f"Expected {num_speakers} casters, found {len(casters)} in database"
            )

        # Extract voice filenames to use as voice files
        # voice_filename from database should be complete filename (e.g., "en-Carter_man.wav")
        voice_files = []
        for caster in casters:
            voice_filename = caster.get("voice_filename")
            if not voice_filename:
                raise ValueError(
                    f"Caster {caster['caster_id']} ('{caster.get('caster_name', 'Unknown')}') "
                    f"has no voice_filename configured in the database. "
                    f"Please update the casters table with a valid voice filename."
                )

            # Validate voice filenames (prevent path traversal)
            if ".." in voice_filename or "/" in voice_filename or "\\" in voice_filename:
                raise ValueError(
                    f"Invalid voice_filename for caster {caster['caster_id']}: '{voice_filename}' "
                    f"(contains path traversal characters)"
                )

            # Extract stem name (filename without extension) for VibeVoice
            # VibeVoice looks up files by stem name in voices_dir
            voice_stem = voice_filename.rsplit(".", 1)[0] if "." in voice_filename else voice_filename
            voice_files.append(voice_stem)

        logger.info(
            "generating_audio",
            segment_id=segment["segment_id"],
            num_speakers=num_speakers,
            script_length=len(script),
        )

        audio_path, metadata = await self.vibevoice.generate(
            script=script,
            voice_files=voice_files,
            num_speakers=num_speakers,
            output_dir="/tmp",
        )

        return audio_path, metadata

    async def _process_audio(self, audio_path: str) -> str:
        """Process audio (normalize + convert to MP3)."""
        logger.info("processing_audio", audio_path=audio_path)

        # Run in executor to avoid blocking
        # Apply compression (dynaudnorm) per-segment to level out volume differences
        # between speakers within each segment. This must happen BEFORE loudnorm
        # because loudnorm only adjusts integrated loudness uniformly - it doesn't
        # fix relative volume differences between speakers.
        loop = asyncio.get_event_loop()
        processed_path = await loop.run_in_executor(
            None, self.audio_processor.process, audio_path, True, -16.0, "192k", True, True
        )

        return processed_path

    async def _store_file(self, segment: dict[str, Any], file_path: str) -> str:
        """Store file in storage with proper path structure."""
        podcast_id = segment["podcast_id"]
        episode_number = segment["episode_number"]
        segment_type = segment["segment_type"]
        segment_order = segment["segment_order"]
        segment_id = segment["segment_id"]

        # Generate structured path using FilenameGenerator
        relative_path = FilenameGenerator.generate_segment_path(
            podcast_id=podcast_id,
            episode_number=episode_number,
            segment_type=segment_type,
            segment_order=segment_order,
        )

        logger.info(
            "storing_file",
            segment_id=segment_id,
            relative_path=relative_path,
        )

        # Run in executor to avoid blocking
        loop = asyncio.get_event_loop()
        stored_path = await loop.run_in_executor(
            None, self.storage.save, file_path, relative_path
        )

        return stored_path

    async def _mark_completed(
        self, segment_id: int, audio_path: str, duration: float
    ) -> None:
        """Mark segment as completed."""
        await self.db.execute(
            UPDATE_SEGMENT_COMPLETED, segment_id, audio_path, duration
        )

        logger.info(
            "segment_marked_completed",
            segment_id=segment_id,
            audio_path=audio_path,
            duration=duration,
        )

    async def _increment_retry(self, segment_id: int, error_message: str) -> None:
        """Mark segment as failed to prevent infinite retry loop.

        TODO DD-14: Once retry_count column exists, implement proper retry logic
        with max_retries threshold. For now, mark as failed immediately to prevent
        infinite loops when script format is invalid or other non-recoverable errors occur.
        """
        # Directly mark as failed instead of resetting to pending
        await self.db.execute(MARK_SEGMENT_FAILED, segment_id, error_message)

        logger.error("segment_marked_failed_no_retry", segment_id=segment_id, error=error_message)

    async def _mark_failed(self, segment_id: int, error_message: str) -> None:
        """Mark segment as permanently failed."""
        await self.db.execute(MARK_SEGMENT_FAILED, segment_id, error_message)

        logger.error("segment_marked_failed", segment_id=segment_id)

    async def _check_episode_completion(self, episode_id: int) -> None:
        """
        Check if all episode segments are completed and trigger concatenation.

        Args:
            episode_id: Episode ID to check
        """
        # Check completion status
        result = await self.db.fetch_one(CHECK_EPISODE_COMPLETION, episode_id)

        if not result:
            return

        total = result["total_segments"]
        completed = result["completed_segments"]

        logger.info(
            "checking_episode_completion",
            episode_id=episode_id,
            total_segments=total,
            completed_segments=completed,
        )

        # If all segments are complete, trigger concatenation
        if total > 0 and completed == total:
            await self._concatenate_episode(episode_id)

    async def _concatenate_episode(self, episode_id: int) -> None:
        """
        Concatenate all episode segments into final audio.

        Args:
            episode_id: Episode ID to concatenate
        """
        logger.info("concatenating_episode", episode_id=episode_id)

        # Get all completed segments
        segments = await self.db.fetch_all(GET_EPISODE_SEGMENTS, episode_id)

        if not segments:
            logger.warning("no_segments_found", episode_id=episode_id)
            return

        # Verify all segments are completed
        if not all(seg["status"] == "completed" for seg in segments):
            logger.warning(
                "not_all_segments_done",
                episode_id=episode_id,
                segments=[s["segment_id"] for s in segments if s["status"] != "completed"],
            )
            return

        # Get podcast metadata for filename generation
        episode_meta = await self.db.fetch_one(GET_EPISODE_METADATA, episode_id)

        if not episode_meta:
            logger.error("episode_metadata_not_found", episode_id=episode_id)
            return

        podcast_id = episode_meta["podcast_id"]
        podcast_title = episode_meta["podcast_title"]
        episode_number = episode_meta["episode_number"]

        # Build structured output path using FilenameGenerator
        relative_path = FilenameGenerator.generate_episode_path(
            podcast_id=podcast_id,
            podcast_title=podcast_title,
            episode_number=episode_number,
        )

        # Temporary output for concatenation
        output_path = f"/tmp/episode_{episode_id}_final.mp3"

        # Run concatenation in executor
        # Compression is applied here (not per-segment) so the compressor sees all
        # speakers together and can balance their volumes against each other.
        # This matches the approach that worked in test_normalize.py (05_compressor.wav)
        loop = asyncio.get_event_loop()
        final_path, duration = await loop.run_in_executor(
            None,
            self.concatenator.concatenate,
            episode_id,
            segments,
            output_path,
            True,   # normalize - apply loudnorm after compression
            True,   # apply_compression - balance all speakers together
        )

        # Store final episode audio with structured path
        stored_path = await loop.run_in_executor(
            None, self.storage.save, final_path, relative_path
        )

        # Generate URL
        final_url = self.storage.get_url(relative_path)

        # Update episode with final audio
        await self.db.execute(
            UPDATE_EPISODE_COMPLETED, episode_id, stored_path, duration, final_url
        )

        logger.info(
            "episode_completed",
            episode_id=episode_id,
            final_path=stored_path,
            duration=duration,
        )
