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

from tts_service.core.vibevoice_client import VibeVoiceClient
from tts_service.db.database import Database
from tts_service.config.settings import get_settings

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
        vibevoice: VibeVoiceClient,
        db: Database,
        output_dir: Path,
        poll_interval_seconds: int = 5,
    ):
        """
        Initialize TTS job processor.

        Args:
            vibevoice: VibeVoice client for audio generation
            db: Database connection
            output_dir: Output directory for generated audio files
            poll_interval_seconds: Seconds to sleep when no work available
        """
        self.vibevoice = vibevoice
        self.db = db
        self.output_dir = output_dir
        self.poll_interval_seconds = poll_interval_seconds

        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            "tts_job_processor_initialized",
            output_dir=str(output_dir),
            poll_interval_seconds=poll_interval_seconds,
        )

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
                ORDER BY submitted_at ASC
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
        Process a single TTS job.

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
            # Generate audio using VibeVoice
            audio_path, metadata = await self.vibevoice.generate(
                script=script_text,
                voice_files=voice_files,
                num_speakers=num_speakers,
                output_dir=str(self.output_dir),
            )

            # Get audio file metadata
            audio_file_size = os.path.getsize(audio_path)
            audio_duration = metadata.get("duration", 0.0)

            logger.info(
                "tts_job_audio_generated",
                job_id=job_id,
                audio_path=audio_path,
                duration_seconds=audio_duration,
                file_size_bytes=audio_file_size,
            )

            # Mark job as completed
            await self.mark_job_completed(
                job_id=job_id,
                audio_file_path=audio_path,
                audio_duration_seconds=audio_duration,
                audio_file_size_bytes=audio_file_size,
            )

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
