"""
TTS Job Processor (DD-16)

Processes TTS jobs from the tts_jobs table in async job pattern:
1. Poll for pending jobs
2. Generate audio via VibeVoice
3. Write to shared storage
4. Update job status (completed/failed)
"""

import asyncio
import json
import os
from pathlib import Path
from typing import Optional
import structlog

from tts_service.providers.provider_factory import ProviderFactory
from tts_service.providers.tts_provider import TTSGenerationRequest, TTSGenerationResult
from tts_service.db.database import Database
from tts_service.config.settings import get_settings
from tts_service.worker.progress_tracker import ProgressTracker
from tts_service.worker.audio_validator import AudioValidator
from tts_service.core.audio_processor import AudioProcessor

logger = structlog.get_logger()
settings = get_settings()


class TTSJobProcessor:
    """
    TTS Job Processor - processes async TTS jobs from database queue.

    Implements worker pattern for DD-16 async TTS job architecture:
    - Polls tts_jobs table for pending jobs
    - Generates audio using VibeVoice
    - Writes audio to shared storage (/output or MinIO)
    - Updates job status with results or errors
    """

    def __init__(
        self,
        db: Database,
        output_dir: Path,
        poll_interval_seconds: int = 5,
    ):
        """
        Initialize TTS job processor (DD-F007 Phase 2: with progress + validation).

        Args:
            db: Database connection (for job polling and provider factory)
            output_dir: Output directory for generated audio files
            poll_interval_seconds: Seconds to sleep when no work available
        """
        self.db = db
        self.output_dir = output_dir
        self.poll_interval_seconds = poll_interval_seconds

        # Progress tracking (DD-F007 Phase 2)
        self.progress_tracker = ProgressTracker(threshold_percent=5)

        # Audio validation (DD-F007 Phase 2)
        self.audio_validator = AudioValidator()
        self.max_validation_attempts = 3

        # Audio processor for normalization (compression + loudnorm)
        self.audio_processor = AudioProcessor()

        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            "tts_job_processor_initialized",
            output_dir=str(output_dir),
            poll_interval_seconds=poll_interval_seconds,
            progress_tracker_enabled=True,
            audio_validator_enabled=True,
            max_validation_attempts=self.max_validation_attempts,
        )

    async def _get_podcast_id(self, segment_id: int) -> int:
        """
        Get podcast_id for a given segment_id.

        Args:
            segment_id: Episode segment ID

        Returns:
            Podcast ID

        Raises:
            Exception: If segment not found or query fails
        """
        query = """
            SELECT e.podcast_id
            FROM episode_segments es
            JOIN episodes e ON es.episode_id = e.episode_id
            WHERE es.segment_id = $1
        """

        async with self.db.pool.acquire() as conn:
            row = await conn.fetchrow(query, segment_id)

        if not row:
            raise Exception(f"Segment {segment_id} not found")

        return row["podcast_id"]

    async def poll_for_job(self) -> Optional[dict]:
        """
        Poll database for pending TTS job.

        Uses FOR UPDATE SKIP LOCKED to prevent race conditions between
        multiple workers. Immediately transitions job to 'processing' status.

        Returns:
            Job dictionary if work available, None otherwise
        """
        try:
            query = """
                SELECT
                    job_id,
                    segment_id,
                    script_text,
                    voice_files,
                    num_speakers,
                    language_code,
                    retry_count,
                    max_retries
                FROM tts_jobs
                WHERE status = 'pending'
                ORDER BY priority ASC, submitted_at ASC
                LIMIT 1
                FOR UPDATE SKIP LOCKED
            """

            # Use transaction to claim job and update status atomically
            async with self.db.pool.acquire() as conn:
                async with conn.transaction():
                    row = await conn.fetchrow(query)

                    if row is None:
                        return None

                    job = dict(row)
                    job_id = job["job_id"]

                    # Mark as processing
                    update_query = """
                        UPDATE tts_jobs
                        SET
                            status = 'processing',
                            started_at = NOW()
                        WHERE job_id = $1
                    """
                    await conn.execute(update_query, job_id)

                    logger.info(
                        "tts_job_claimed",
                        job_id=job_id,
                        segment_id=job["segment_id"],
                        num_speakers=job["num_speakers"],
                    )

                    return job

        except Exception as e:
            logger.error("poll_for_job_failed", error=str(e))
            return None

    async def process_job(self, job: dict) -> None:
        """
        Process a single TTS job with progress tracking (DD-F007 Phase 2).

        Args:
            job: Job dictionary from database

        Raises:
            Exception: If job processing fails (will be caught by caller)
        """
        job_id = job["job_id"]
        segment_id = job["segment_id"]
        script_text = job["script_text"]
        voice_files = json.loads(job["voice_files"]) if isinstance(job["voice_files"], str) else job["voice_files"]
        num_speakers = job["num_speakers"]
        language_code = job["language_code"]

        logger.info(
            "processing_tts_job",
            job_id=job_id,
            segment_id=segment_id,
            script_length=len(script_text),
            num_speakers=num_speakers,
        )

        try:
            # Initialize progress: 0%
            await self.progress_tracker.update(job_id, 0, self.db)

            # Get podcast_id for this segment
            podcast_id = await self._get_podcast_id(segment_id)

            logger.info(
                "fetched_podcast_id",
                job_id=job_id,
                segment_id=segment_id,
                podcast_id=podcast_id,
            )

            # Get database connection for provider factory
            async with self.db.pool.acquire() as conn:
                # Create provider for this podcast (uses cache if available)
                provider = await ProviderFactory.create_provider_for_podcast(
                    podcast_id=podcast_id,
                    db=conn,
                    use_cache=True,
                )

            logger.info(
                "provider_created",
                job_id=job_id,
                provider_name=provider.name,
            )

            # Provider loaded: 10%
            await self.progress_tracker.update(job_id, 10, self.db)

            # Build output path
            output_path = str(self.output_dir / f"job_{job_id}.wav")

            logger.info(
                "tts_job_output_path_built",
                job_id=job_id,
                segment_id=segment_id,
                requested_output_path=output_path,
                output_dir=str(self.output_dir),
            )

            # Create progress callback for audio generation (maps 0-100 to 10-90)
            async def generation_progress_callback(percent: int):
                """Map generation progress (0-100) to overall progress (10-90)"""
                overall_percent = 10 + int(percent * 0.8)
                await self.progress_tracker.update(job_id, overall_percent, self.db)

            # Create generation request
            request = TTSGenerationRequest(
                text=script_text,
                voice_id=voice_files[0] if voice_files else "default",
                output_path=output_path,
                language=language_code,
                num_speakers=num_speakers,
                voice_files=voice_files,
            )

            logger.info(
                "tts_job_calling_provider",
                job_id=job_id,
                provider_name=provider.name,
                request_output_path=request.output_path,
            )

            # Generate audio using provider abstraction with progress tracking
            result: TTSGenerationResult = await provider.generate(
                request=request,
                progress_callback=generation_progress_callback,
            )

            logger.info(
                "tts_job_provider_returned",
                job_id=job_id,
                result_success=result.success,
                result_output_path=result.output_path,
                requested_output_path=output_path,
                paths_match=result.output_path == output_path,
            )

            if not result.success:
                error_msg = result.error or "Audio generation failed"
                logger.error(
                    "provider_generation_failed",
                    job_id=job_id,
                    error=error_msg,
                    result_output_path=result.output_path,
                    requested_output_path=output_path,
                )
                raise Exception(error_msg)

            # CRITICAL: Verify file actually exists before proceeding
            from pathlib import Path
            if not Path(result.output_path).exists():
                error_msg = (
                    f"Provider reported success but output file does not exist: {result.output_path}. "
                    f"Requested path was: {output_path}. "
                    f"This indicates a file creation or move operation failed silently in the provider."
                )
                logger.error(
                    "provider_file_missing",
                    job_id=job_id,
                    result_output_path=result.output_path,
                    requested_output_path=output_path,
                    error=error_msg,
                )

                # List files in output directory to help debug
                try:
                    output_dir_files = list(Path(self.output_dir).glob("*"))
                    logger.error(
                        "output_directory_contents",
                        job_id=job_id,
                        output_dir=str(self.output_dir),
                        files=[ str(f) for f in output_dir_files[:20]],  # Limit to 20 files
                    )
                except Exception as e:
                    logger.error("failed_to_list_output_dir", error=str(e))

                raise Exception(error_msg)

            # Post-processing: 90%
            await self.progress_tracker.update(job_id, 90, self.db)

            logger.info(
                "tts_job_audio_generated",
                job_id=job_id,
                audio_path=result.output_path,
                duration_seconds=result.duration_seconds,
                file_size_bytes=result.file_size_bytes,
            )

            # ✅ AUDIO NORMALIZATION (compression + loudnorm for consistent speaker volumes)
            # This applies:
            # 1. Dynamic compression to level out volume differences between speakers
            # 2. Two-pass loudnorm to reach -16 LUFS target
            # 3. MP3 conversion at 192k bitrate
            logger.info("normalizing_audio", job_id=job_id, audio_path=result.output_path)

            loop = asyncio.get_event_loop()
            processed_path = await loop.run_in_executor(
                None,
                self.audio_processor.process,
                result.output_path,  # input_path
                True,                # normalize
                -16.0,               # target_loudness (LUFS)
                "192k",              # bitrate
                True,                # two_pass (more accurate normalization)
                True,                # apply_dynaudnorm (compression for speaker balance)
            )

            logger.info(
                "audio_normalization_complete",
                job_id=job_id,
                original_path=result.output_path,
                processed_path=processed_path,
            )

            # Update result with processed file info
            processed_file = Path(processed_path)
            result.output_path = processed_path
            result.file_size_bytes = processed_file.stat().st_size

            # ✅ VALIDATE AUDIO QUALITY (DD-F007 Phase 2)
            logger.info("validating_audio", job_id=job_id, audio_path=result.output_path)
            validation = await self.audio_validator.validate(result.output_path)

            if not validation.is_valid:
                logger.warning(
                    "audio_validation_failed",
                    job_id=job_id,
                    error=validation.error_message
                )

                # Increment validation attempts
                await self.db.execute("""
                    UPDATE tts_jobs
                    SET validation_attempts = validation_attempts + 1
                    WHERE job_id = $1
                """, job_id)

                # Check retry limit
                async with self.db.pool.acquire() as conn:
                    validation_attempts = await conn.fetchval(
                        "SELECT validation_attempts FROM tts_jobs WHERE job_id = $1",
                        job_id
                    )

                if validation_attempts < self.max_validation_attempts:
                    # Retry: reset to pending
                    await self.db.execute("""
                        UPDATE tts_jobs
                        SET status = 'pending', started_at = NULL
                        WHERE job_id = $1
                    """, job_id)

                    logger.info(
                        "audio_validation_retry",
                        job_id=job_id,
                        attempt=validation_attempts,
                        max_attempts=self.max_validation_attempts,
                        error=validation.error_message
                    )

                    # Reset progress tracker
                    self.progress_tracker.reset(job_id)

                    # Return without marking as completed - job will be re-polled
                    return
                else:
                    # Max retries exceeded - mark as failed
                    logger.error(
                        "audio_validation_max_retries_exceeded",
                        job_id=job_id,
                        attempts=validation_attempts,
                        error=validation.error_message
                    )

                    await self.mark_job_failed(
                        job_id=job_id,
                        error_message=f"Audio validation failed after {validation_attempts} attempts: {validation.error_message}",
                        error_details={"validation_error": validation.error_message}
                    )

                    # Reset progress tracker
                    self.progress_tracker.reset(job_id)

                    # Return without throwing exception - job is marked as failed
                    return

            # Validation passed - continue with completion
            logger.info("audio_validation_passed", job_id=job_id)

            # Storage and finalization: 95%
            await self.progress_tracker.update(job_id, 95, self.db)

            # Mark job as completed
            await self.mark_job_completed(
                job_id=job_id,
                audio_file_path=result.output_path,
                audio_duration_seconds=result.duration_seconds,
                audio_file_size_bytes=result.file_size_bytes,
            )

            # Complete: 100%
            await self.progress_tracker.update(job_id, 100, self.db)

            # Reset progress tracker for this job
            self.progress_tracker.reset(job_id)

            logger.info(
                "tts_job_completed",
                job_id=job_id,
                segment_id=segment_id,
            )

        except Exception as e:
            logger.error(
                "tts_job_processing_failed",
                job_id=job_id,
                segment_id=segment_id,
                error=str(e),
                exc_info=True,
            )

            # Reset progress tracker on failure
            self.progress_tracker.reset(job_id)

            # Mark job as failed
            await self.mark_job_failed(
                job_id=job_id,
                error_message=str(e),
                error_details={"exception_type": type(e).__name__},
            )

            # Check if retry is allowed
            if job["retry_count"] < job["max_retries"]:
                logger.info(
                    "tts_job_will_retry",
                    job_id=job_id,
                    retry_count=job["retry_count"] + 1,
                    max_retries=job["max_retries"],
                )
                # Job can be retried (worker or API can call retry endpoint)
            else:
                logger.error(
                    "tts_job_max_retries_exceeded",
                    job_id=job_id,
                    max_retries=job["max_retries"],
                )

            raise  # Re-raise to be caught by caller

    async def mark_job_completed(
        self,
        job_id: int,
        audio_file_path: str,
        audio_duration_seconds: float,
        audio_file_size_bytes: int,
    ) -> None:
        """
        Mark TTS job as completed with audio metadata.

        Args:
            job_id: Job ID
            audio_file_path: Path to generated audio file
            audio_duration_seconds: Audio duration in seconds
            audio_file_size_bytes: Audio file size in bytes
        """
        query = """
            UPDATE tts_jobs
            SET
                status = 'completed',
                audio_file_path = $2,
                audio_duration_seconds = $3,
                audio_file_size_bytes = $4,
                completed_at = NOW(),
                processing_time_seconds = EXTRACT(EPOCH FROM (NOW() - started_at))
            WHERE job_id = $1
        """

        await self.db.execute(
            query,
            job_id,
            audio_file_path,
            audio_duration_seconds,
            audio_file_size_bytes,
        )

        logger.info(
            "tts_job_marked_completed",
            job_id=job_id,
            audio_file_path=audio_file_path,
        )

    async def mark_job_failed(
        self,
        job_id: int,
        error_message: str,
        error_details: dict | None = None,
    ) -> None:
        """
        Mark TTS job as failed with error information.

        Args:
            job_id: Job ID
            error_message: Human-readable error message
            error_details: Additional error context (optional)
        """
        query = """
            UPDATE tts_jobs
            SET
                status = 'failed',
                error_message = $2,
                error_details = $3,
                completed_at = NOW(),
                processing_time_seconds = EXTRACT(EPOCH FROM (NOW() - started_at)),
                retry_count = retry_count + 1
            WHERE job_id = $1
        """

        await self.db.execute(
            query,
            job_id,
            error_message,
            json.dumps(error_details or {}),
        )

        logger.info(
            "tts_job_marked_failed",
            job_id=job_id,
            error_message=error_message,
        )

    async def run(self, shutdown_event: asyncio.Event) -> None:
        """
        Main worker loop.

        Polls for pending TTS jobs and processes them until shutdown is signaled.

        Args:
            shutdown_event: Asyncio event to signal shutdown
        """
        logger.info("tts_job_processor_started")

        while not shutdown_event.is_set():
            try:
                # Poll for pending job
                job = await self.poll_for_job()

                if job:
                    # Process job
                    try:
                        await self.process_job(job)
                    except Exception as e:
                        logger.error(
                            "job_processing_error",
                            job_id=job["job_id"],
                            error=str(e),
                        )
                        # Continue to next job
                        continue
                else:
                    # No work available, sleep
                    logger.debug(
                        "no_tts_jobs_available",
                        sleep_seconds=self.poll_interval_seconds,
                    )
                    await asyncio.sleep(self.poll_interval_seconds)

            except asyncio.CancelledError:
                logger.info("tts_job_processor_cancelled")
                break
            except Exception as e:
                logger.error("tts_job_processor_error", error=str(e), exc_info=True)
                # Sleep before retrying to avoid tight error loop
                await asyncio.sleep(5)

        logger.info("tts_job_processor_stopped")
