"""
VibeVoice TTS Client - Direct Database Pattern (F090)

Submits jobs to tts_jobs table for async processing by tts_vibevoice worker.
Replaces legacy HTTP calls to tts-api.
"""

import asyncio
import json
from typing import Optional

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = structlog.get_logger(__name__)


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
    """

    def __init__(
        self,
        poll_interval: int = 5,
        job_timeout: int = 900,  # 15 minutes default
    ):
        """
        Initialize VibeVoice client.

        Args:
            poll_interval: Seconds between job status polls
            job_timeout: Maximum wait time for job completion
        """
        self.poll_interval = poll_interval
        self.job_timeout = job_timeout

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
        job_id = result.scalar_one()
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
        progress_callback: Optional[callable] = None,
    ) -> str:
        """
        Wait for TTS job to complete by polling database.

        Args:
            db: Database session
            job_id: Job ID from submit_tts_job()
            progress_callback: Optional callback function(progress_percent)

        Returns:
            audio_file_path: Path to generated audio file

        Raises:
            TimeoutError: If job times out
            RuntimeError: If job fails
        """
        start_time = asyncio.get_event_loop().time()

        if progress_callback:
            progress_callback(0)

        while True:
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > self.job_timeout:
                raise TimeoutError(
                    f"TTS job {job_id} timed out after {self.job_timeout}s"
                )

            job_data = await self.poll_tts_job(db, job_id)
            status = job_data["status"]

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
                return audio_file_path

            elif status == TTSJobStatus.FAILED:
                error_msg = job_data.get("error_message", "Unknown error")
                raise RuntimeError(f"TTS job {job_id} failed: {error_msg}")

            elif status in (TTSJobStatus.PENDING, TTSJobStatus.PROCESSING):
                if progress_callback:
                    progress = 10 if status == TTSJobStatus.PENDING else 50
                    progress_callback(progress)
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
