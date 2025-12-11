"""
Job Processor for Chatterbox TTS.

Polls database for pending jobs, processes them, and updates status.
"""

import json
import logging
import traceback
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from chatterbox_service.core.audio_processor import AudioProcessor, AudioProcessorError
from chatterbox_service.core.chatterbox_client import ChatterboxClient
from chatterbox_service.core.script_parser import ScriptParser, ScriptParserError
from chatterbox_service.db.database import Database

logger = logging.getLogger(__name__)


@dataclass
class TTSJob:
    """TTS job from database."""

    job_id: int
    segment_id: int
    script_text: str
    voice_files: list[str]
    num_speakers: int
    language_code: str
    retry_count: int
    max_retries: int


class JobProcessor:
    """
    Process TTS jobs for Chatterbox provider.

    Workflow:
    1. Poll for pending jobs with tts_provider='chatterbox'
    2. Parse script into segments
    3. Generate audio for each segment
    4. Concatenate and normalize
    5. Update job status
    """

    PROVIDER_NAME = "chatterbox"

    def __init__(
        self,
        db: Database,
        client: ChatterboxClient,
        output_dir: Path,
        poll_interval: float = 5.0,
    ):
        """
        Initialize processor.

        Args:
            db: Database connection
            client: Chatterbox TTS client
            output_dir: Directory for output files
            poll_interval: Seconds between poll attempts
        """
        self.db = db
        self.client = client
        self.output_dir = output_dir
        self.poll_interval = poll_interval
        self.parser = ScriptParser()
        self.audio_processor = AudioProcessor(sample_rate=client.SAMPLE_RATE)

    async def poll_for_job(self) -> Optional[TTSJob]:
        """
        Poll for pending Chatterbox jobs.

        Uses FOR UPDATE SKIP LOCKED for safe concurrent access.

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

                # Parse voice_files if it's a string (asyncpg returns JSONB as string)
                voice_files = row["voice_files"]
                if isinstance(voice_files, str):
                    voice_files = json.loads(voice_files)

                return TTSJob(
                    job_id=row["job_id"],
                    segment_id=row["segment_id"],
                    script_text=row["script_text"],
                    voice_files=voice_files,
                    num_speakers=row["num_speakers"],
                    language_code=row["language_code"],
                    retry_count=row["retry_count"],
                    max_retries=row["max_retries"],
                )

        return None

    async def process_job(self, job: TTSJob) -> None:
        """
        Process a single TTS job.

        Args:
            job: Job to process
        """
        logger.info(f"Processing job {job.job_id} for segment {job.segment_id}")
        start_time = datetime.now(timezone.utc)

        try:
            # 1. Parse script into segments
            segments = self.parser.parse(job.script_text, job.voice_files)
            logger.info(f"Parsed {len(segments)} segments from script")

            # 2. Generate audio for each segment
            audio_segments = []
            for seg in segments:
                voice_id = Path(seg.voice_file).stem
                result = await self.client.generate(
                    text=seg.text,
                    voice_id=voice_id,
                    language_code=job.language_code,
                )
                audio_segments.append(result.audio)
                logger.debug(
                    f"Generated segment {seg.order}: {result.duration_seconds:.2f}s "
                    f"in {result.generation_time_seconds:.2f}s"
                )

            # 3. Process audio (concatenate, normalize, convert)
            output_path = self.output_dir / f"job_{job.job_id}"
            final_path, metadata = await self.audio_processor.process(
                audio_segments=audio_segments,
                output_path=output_path,
                normalize=True,
                convert_to_mp3=True,
            )

            # 4. Mark job completed
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            await self._mark_completed(
                job_id=job.job_id,
                audio_file_path=str(final_path),
                audio_duration_seconds=metadata["duration_seconds"],
                audio_file_size_bytes=metadata["file_size_bytes"],
                processing_time_seconds=processing_time,
            )

            logger.info(
                f"Completed job {job.job_id}: {metadata['duration_seconds']:.2f}s audio "
                f"in {processing_time:.2f}s"
            )

        except (ScriptParserError, AudioProcessorError) as e:
            # Known errors - likely permanent failure
            await self._mark_failed(
                job_id=job.job_id,
                error_message=str(e),
                error_details={"type": type(e).__name__},
                retry=False,
            )

        except Exception as e:
            # Unknown errors - may be transient, allow retry
            logger.exception(f"Error processing job {job.job_id}")
            should_retry = job.retry_count < job.max_retries
            await self._mark_failed(
                job_id=job.job_id,
                error_message=str(e),
                error_details={"traceback": traceback.format_exc()},
                retry=should_retry,
            )

    async def _mark_completed(
        self,
        job_id: int,
        audio_file_path: str,
        audio_duration_seconds: float,
        audio_file_size_bytes: int,
        processing_time_seconds: float,
    ) -> None:
        """Mark job as completed."""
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

    async def _mark_failed(
        self,
        job_id: int,
        error_message: str,
        error_details: dict,
        retry: bool,
    ) -> None:
        """Mark job as failed, optionally scheduling retry."""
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
            logger.warning(f"Job {job_id} failed, will retry")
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
            logger.error(f"Job {job_id} permanently failed: {error_message}")
