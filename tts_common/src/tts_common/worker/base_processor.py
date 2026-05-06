"""
Base Job Processor for TTS services.

Abstract base class providing common job processing functionality
that specific TTS providers inherit from.
"""

import json
import structlog
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from tts_common.db.database import Database
from tts_common.models.job import TTSJob

logger = structlog.get_logger(__name__)


class BaseJobProcessor(ABC):
    """
    Abstract base class for TTS job processors.

    Provides common functionality for polling jobs, updating status,
    and error handling. Specific TTS providers must implement the
    `process_job` method.

    Attributes:
        PROVIDER_NAME: Name of the TTS provider (must be set by subclass)
        db: Database connection
        output_dir: Directory for output audio files
        poll_interval: Seconds between poll attempts

    Example:
        ```python
        class VibeVoiceProcessor(BaseJobProcessor):
            PROVIDER_NAME = "vibevoice"

            async def process_job(self, job: TTSJob) -> None:
                # Generate audio using VibeVoice
                pass
        ```
    """

    PROVIDER_NAME: str = ""

    def __init__(
        self,
        db: Database,
        output_dir: Path,
        poll_interval: float = 5.0,
    ) -> None:
        """
        Initialize processor.

        Args:
            db: Database connection
            output_dir: Directory for output audio files
            poll_interval: Seconds between poll attempts
        """
        self.db = db
        self.output_dir = output_dir
        self.poll_interval = poll_interval

    async def poll_for_job(self) -> Optional[TTSJob]:
        """
        Poll for pending jobs for this provider.

        Uses FOR UPDATE SKIP LOCKED for safe concurrent access when
        multiple workers are running.

        Returns:
            TTSJob if found, None otherwise
        """
        query = """
            SELECT
                job_id, segment_id, script_text, voice_files,
                num_speakers, language_code, retry_count, max_retries
            FROM tts_jobs
            WHERE status = 'pending'
              AND tts_provider = $1
            ORDER BY submitted_at ASC
            LIMIT 1
            FOR UPDATE SKIP LOCKED
        """

        async with self.db.transaction():
            row = await self.db.fetchrow(query, self.PROVIDER_NAME)

            if row:
                # Mark as processing
                await self.db.execute(
                    """
                    UPDATE tts_jobs
                    SET status = 'processing', started_at = $2
                    WHERE job_id = $1
                    """,
                    row["job_id"],
                    datetime.now(timezone.utc),
                )

                job = TTSJob.from_row(row)
                logger.info(
                    "job_claimed",
                    job_id=job.job_id,
                    segment_id=job.segment_id,
                    provider=self.PROVIDER_NAME,
                )
                return job

        return None

    @abstractmethod
    async def process_job(self, job: TTSJob) -> None:
        """
        Process a single TTS job.

        Must be implemented by subclasses to perform the actual
        TTS generation.

        Args:
            job: Job to process
        """
        pass

    async def mark_completed(
        self,
        job_id: int,
        audio_file_path: str,
        audio_duration_seconds: float,
        audio_file_size_bytes: int,
        processing_time_seconds: float,
    ) -> None:
        """
        Mark job as completed with output details.

        Args:
            job_id: Job ID to update
            audio_file_path: Path to generated audio file
            audio_duration_seconds: Duration of audio in seconds
            audio_file_size_bytes: Size of audio file in bytes
            processing_time_seconds: Time taken to process in seconds
        """
        await self.db.execute(
            """
            UPDATE tts_jobs SET
                status = 'completed',
                completed_at = $2,
                audio_file_path = $3,
                audio_duration_seconds = $4,
                audio_file_size_bytes = $5,
                processing_time_seconds = $6
            WHERE job_id = $1
            """,
            job_id,
            datetime.now(timezone.utc),
            audio_file_path,
            audio_duration_seconds,
            audio_file_size_bytes,
            processing_time_seconds,
        )

        logger.info(
            "job_completed",
            job_id=job_id,
            audio_duration_seconds=audio_duration_seconds,
            processing_time_seconds=processing_time_seconds,
        )

    async def mark_failed(
        self,
        job_id: int,
        error_message: str,
        error_details: dict,
        retry: bool,
    ) -> None:
        """
        Mark job as failed, optionally scheduling retry.

        If retry is True and job hasn't exceeded max_retries, the job
        is reset to 'pending' status with incremented retry count.
        Otherwise, it's marked as permanently 'failed'.

        Args:
            job_id: Job ID to update
            error_message: Human-readable error message
            error_details: Dictionary with error details (traceback, etc.)
            retry: Whether to retry the job
        """
        if retry:
            # Reset to pending with incremented retry count
            await self.db.execute(
                """
                UPDATE tts_jobs SET
                    status = 'pending',
                    retry_count = retry_count + 1,
                    error_message = $2,
                    error_details = $3
                WHERE job_id = $1
                """,
                job_id,
                error_message,
                json.dumps(error_details),
            )
            logger.warning("job_failed_will_retry", job_id=job_id, error=error_message)
        else:
            # Terminal failure
            await self.db.execute(
                """
                UPDATE tts_jobs SET
                    status = 'failed',
                    completed_at = $2,
                    error_message = $3,
                    error_details = $4
                WHERE job_id = $1
                """,
                job_id,
                datetime.now(timezone.utc),
                error_message,
                json.dumps(error_details),
            )
            logger.error("job_failed_permanent", job_id=job_id, error=error_message)
