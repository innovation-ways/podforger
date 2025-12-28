"""
VibeVoice TTS Client - Direct Database Pattern (F090)

Submits jobs to tts_jobs table for async processing by tts_vibevoice worker.
Replaces legacy HTTP calls to tts-api.

Timeout behavior:
- Queue timeout: Maximum time a job can wait in 'pending' status (default: 3600s / 1 hour)
- Processing timeout: Maximum time a job can spend in 'processing' status (default: 900s / 15 min)
- Timeouts are configured via podforger_config table (module='worker')
"""

import asyncio
import json
from collections.abc import Callable
from datetime import UTC, datetime
from typing import cast

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = structlog.get_logger(__name__)

# Default timeout values (used if config not available)
DEFAULT_QUEUE_TIMEOUT = 3600  # 1 hour - time job can wait in queue
DEFAULT_PROCESSING_TIMEOUT = 900  # 15 minutes - time for actual processing


class TTSJobStatus:
    """TTS job status constants."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VibeVoiceClient:
    """
    VibeVoice TTS client using direct database pattern.

    Jobs are inserted into tts_jobs table and processed asynchronously
    by the tts_vibevoice worker service.

    Timeout behavior:
    - queue_timeout: Max time job can wait in 'pending' status before being picked up
    - processing_timeout: Max time job can spend in 'processing' status (actual TTS generation)
    - Total allowed time = queue_timeout + processing_timeout
    """

    def __init__(
        self,
        poll_interval: int = 5,
        queue_timeout: int | None = None,
        processing_timeout: int | None = None,
    ):
        """
        Initialize VibeVoice client.

        Args:
            poll_interval: Seconds between job status polls
            queue_timeout: Max seconds job can wait in queue (None = load from config)
            processing_timeout: Max seconds for processing (None = load from config)
        """
        self.poll_interval = poll_interval
        # Store None to indicate "load from config at runtime"
        self._queue_timeout = queue_timeout
        self._processing_timeout = processing_timeout

    async def _get_timeout_config(self, db: AsyncSession) -> tuple[int, int]:
        """
        Get timeout configuration from podforger_config table.

        Returns:
            Tuple of (queue_timeout, processing_timeout) in seconds
        """
        # If explicitly set in constructor, use those values
        if self._queue_timeout is not None and self._processing_timeout is not None:
            return (self._queue_timeout, self._processing_timeout)

        # Load from config table
        from app.services.config_service import get_config_value

        queue_timeout = self._queue_timeout
        if queue_timeout is None:
            queue_timeout = await get_config_value(
                db, "worker", "tts_job_queue_timeout", DEFAULT_QUEUE_TIMEOUT
            )

        processing_timeout = self._processing_timeout
        if processing_timeout is None:
            processing_timeout = await get_config_value(
                db, "worker", "tts_job_processing_timeout", DEFAULT_PROCESSING_TIMEOUT
            )

        return (int(queue_timeout), int(processing_timeout))

    async def submit_tts_job(
        self,
        db: AsyncSession,
        segment_id: int,
        script_text: str,
        voice_files: list[str],
        num_speakers: int,
        language: str = "en",
        tts_provider: str = "vibevoice",
    ) -> int:
        """
        Submit TTS job to database queue.

        Args:
            db: Database session
            segment_id: Episode segment ID
            script_text: Script text to synthesize
            voice_files: List of voice file names (ordered by speaker)
            num_speakers: Number of speakers (1-4)
            language: Language code (ISO 639-1)
            tts_provider: TTS provider to use (vibevoice, chatterbox, etc.)

        Returns:
            job_id: Unique job ID for polling

        Raises:
            ValueError: If input validation fails
        """
        # Validation
        if not script_text or not script_text.strip():
            raise ValueError("Script text cannot be empty")
        if not voice_files:
            raise ValueError("At least one voice file required")
        if num_speakers < 1 or num_speakers > 4:
            raise ValueError("num_speakers must be between 1 and 4")

        # Insert job into tts_jobs table
        result = await db.execute(
            text("""
                INSERT INTO tts_jobs (
                    segment_id,
                    script_text,
                    voice_files,
                    num_speakers,
                    language_code,
                    tts_provider,
                    status,
                    retry_count,
                    max_retries,
                    submitted_at,
                    created_at,
                    updated_at
                ) VALUES (
                    :segment_id,
                    :script_text,
                    :voice_files,
                    :num_speakers,
                    :language_code,
                    :tts_provider,
                    'pending',
                    0,
                    3,
                    NOW(),
                    NOW(),
                    NOW()
                )
                RETURNING job_id
            """),
            {
                "segment_id": segment_id,
                "script_text": script_text,
                "voice_files": json.dumps(voice_files),
                "num_speakers": num_speakers,
                "language_code": language,
                "tts_provider": tts_provider,
            },
        )
        job_id = cast(int, result.scalar_one())
        await db.commit()

        logger.info(
            "tts_job_submitted",
            job_id=job_id,
            segment_id=segment_id,
            tts_provider=tts_provider,
            num_speakers=num_speakers,
            script_length=len(script_text),
        )

        return job_id

    async def poll_tts_job(
        self,
        db: AsyncSession,
        job_id: int,
    ) -> dict:
        """
        Poll TTS job status from database.

        Args:
            db: Database session
            job_id: Job ID from submit_tts_job()

        Returns:
            Job status dictionary with keys:
                - job_id, status, audio_file_path, error_message, etc.

        Raises:
            ValueError: If job not found
        """
        result = await db.execute(
            text("""
                SELECT
                    job_id,
                    segment_id,
                    status,
                    audio_file_path,
                    audio_duration_seconds,
                    audio_file_size_bytes,
                    error_message,
                    error_details,
                    retry_count,
                    max_retries,
                    submitted_at,
                    started_at,
                    completed_at
                FROM tts_jobs
                WHERE job_id = :job_id
            """),
            {"job_id": job_id},
        )
        row = result.mappings().first()

        if not row:
            raise ValueError(f"TTS job {job_id} not found")

        return dict(row)

    async def wait_for_tts_job_completion(
        self,
        db: AsyncSession,
        job_id: int,
        progress_callback: Callable | None = None,
    ) -> str:
        """
        Wait for TTS job to complete by polling database.

        Timeout behavior:
        - Queue timeout: Applies while job is in 'pending' status (waiting in queue)
        - Processing timeout: Applies while job is in 'processing' status (actual TTS work)
        - Timeouts are loaded from podforger_config table (module='worker')

        Args:
            db: Database session
            job_id: Job ID from submit_tts_job()
            progress_callback: Optional callback function(progress_percent)

        Returns:
            audio_file_path: Path to generated audio file

        Raises:
            TimeoutError: If job times out (either queue or processing timeout)
            RuntimeError: If job fails
        """
        # Get timeout configuration
        queue_timeout, processing_timeout = await self._get_timeout_config(db)

        # Track when we started waiting (for queue timeout)
        queue_start_time = asyncio.get_event_loop().time()

        if progress_callback:
            progress_callback(0)

        logger.info(
            "tts_job_wait_started",
            job_id=job_id,
            queue_timeout=queue_timeout,
            processing_timeout=processing_timeout,
        )

        while True:
            job_data = await self.poll_tts_job(db, job_id)
            status = job_data["status"]
            _submitted_at = job_data.get("submitted_at")
            started_at = job_data.get("started_at")

            if status == TTSJobStatus.COMPLETED:
                audio_file_path = job_data["audio_file_path"]
                if progress_callback:
                    progress_callback(100)
                logger.info(
                    "tts_job_completed",
                    job_id=job_id,
                    audio_file_path=audio_file_path,
                    duration=job_data.get("audio_duration_seconds"),
                )
                return cast(str, audio_file_path)

            elif status == TTSJobStatus.FAILED:
                error_msg = job_data.get("error_message", "Unknown error")
                raise RuntimeError(f"TTS job {job_id} failed: {error_msg}")

            elif status == TTSJobStatus.PENDING:
                # Check queue timeout (time waiting to be picked up)
                if queue_timeout > 0:
                    queue_elapsed = asyncio.get_event_loop().time() - queue_start_time
                    if queue_elapsed > queue_timeout:
                        raise TimeoutError(
                            f"TTS job {job_id} timed out waiting in queue after {int(queue_elapsed)}s "
                            f"(queue_timeout={queue_timeout}s)"
                        )

                if progress_callback:
                    # Show progress based on queue time (0-20%)
                    if queue_timeout > 0:
                        queue_elapsed = asyncio.get_event_loop().time() - queue_start_time
                        progress = min(20, int(20 * queue_elapsed / queue_timeout))
                    else:
                        progress = 10
                    progress_callback(progress)

                await asyncio.sleep(self.poll_interval)

            elif status == TTSJobStatus.PROCESSING:
                # Check processing timeout (time since job started processing)
                if started_at and processing_timeout > 0:
                    # Convert started_at to timestamp if it's a datetime
                    if isinstance(started_at, datetime):
                        started_ts = started_at.timestamp()
                    else:
                        started_ts = started_at

                    now_ts = datetime.now(UTC).timestamp()
                    processing_elapsed = now_ts - started_ts

                    if processing_elapsed > processing_timeout:
                        raise TimeoutError(
                            f"TTS job {job_id} timed out during processing after {int(processing_elapsed)}s "
                            f"(processing_timeout={processing_timeout}s)"
                        )

                    if progress_callback:
                        # Show progress based on processing time (20-90%)
                        progress = min(90, 20 + int(70 * processing_elapsed / processing_timeout))
                        progress_callback(progress)
                else:
                    if progress_callback:
                        progress_callback(50)

                await asyncio.sleep(self.poll_interval)

            else:
                raise RuntimeError(f"TTS job {job_id} has unknown status: {status}")

    async def retry_tts_job(
        self,
        db: AsyncSession,
        job_id: int,
    ) -> dict:
        """
        Retry a failed TTS job.

        Resets job status to 'pending' and increments retry_count.

        Args:
            db: Database session
            job_id: Job ID to retry

        Returns:
            Updated job data

        Raises:
            ValueError: If job not found or cannot be retried
        """
        # Check current job status
        job_data = await self.poll_tts_job(db, job_id)

        if job_data["status"] != TTSJobStatus.FAILED:
            raise ValueError(
                f"Cannot retry job {job_id}: status is '{job_data['status']}', not 'failed'"
            )

        if job_data["retry_count"] >= job_data["max_retries"]:
            raise ValueError(
                f"Cannot retry job {job_id}: max retries ({job_data['max_retries']}) exceeded"
            )

        # Reset to pending
        await db.execute(
            text("""
                UPDATE tts_jobs
                SET
                    status = 'pending',
                    retry_count = retry_count + 1,
                    error_message = NULL,
                    error_details = NULL,
                    started_at = NULL,
                    completed_at = NULL,
                    updated_at = NOW()
                WHERE job_id = :job_id
            """),
            {"job_id": job_id},
        )
        await db.commit()

        logger.info(
            "tts_job_retry_scheduled",
            job_id=job_id,
            retry_count=job_data["retry_count"] + 1,
        )

        return await self.poll_tts_job(db, job_id)
