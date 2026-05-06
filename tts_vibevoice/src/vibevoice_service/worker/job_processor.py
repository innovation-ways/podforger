"""
Job Processor for VibeVoice TTS.

Extends BaseJobProcessor from tts_common to process VibeVoice TTS jobs.
"""

import os
import traceback
from datetime import datetime, timezone
from pathlib import Path

import structlog

from tts_common import BaseJobProcessor, Database, TTSJob
from vibevoice_service.core.vibevoice_client import VibeVoiceClient

logger = structlog.get_logger(__name__)


class VibeVoiceJobProcessor(BaseJobProcessor):
    """
    VibeVoice TTS job processor.

    Extends BaseJobProcessor to process TTS jobs using the VibeVoice model.
    Polls for jobs with tts_provider='vibevoice' and generates audio.

    Attributes:
        PROVIDER_NAME: Always "vibevoice" for this processor
        client: VibeVoiceClient instance for audio generation
    """

    PROVIDER_NAME = "vibevoice"

    def __init__(
        self,
        db: Database,
        client: VibeVoiceClient,
        output_dir: Path,
        poll_interval: float = 5.0,
    ) -> None:
        """
        Initialize VibeVoice job processor.

        Args:
            db: Database connection
            client: VibeVoice TTS client
            output_dir: Directory for output audio files
            poll_interval: Seconds between poll attempts
        """
        super().__init__(db=db, output_dir=output_dir, poll_interval=poll_interval)
        self.client = client

    async def process_job(self, job: TTSJob) -> None:
        """
        Process a single TTS job using VibeVoice.

        Args:
            job: Job to process
        """
        logger.info(
            "processing_job",
            job_id=job.job_id,
            segment_id=job.segment_id,
            num_speakers=job.num_speakers,
            provider=self.PROVIDER_NAME,
        )

        start_time = datetime.now(timezone.utc)

        try:
            # Generate audio using VibeVoice client
            result = await self.client.generate(
                script=job.script_text,
                voice_files=job.voice_files,
                num_speakers=job.num_speakers,
                output_dir=str(self.output_dir),
            )

            # Get file size
            audio_file = Path(result.audio_path)
            file_size_bytes = audio_file.stat().st_size if audio_file.exists() else 0

            # Calculate processing time
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()

            # Mark job completed
            await self.mark_completed(
                job_id=job.job_id,
                audio_file_path=result.audio_path,
                audio_duration_seconds=result.duration_seconds,
                audio_file_size_bytes=file_size_bytes,
                processing_time_seconds=processing_time,
            )

            logger.info(
                "job_processing_completed",
                job_id=job.job_id,
                duration_seconds=result.duration_seconds,
                processing_time_seconds=processing_time,
                generation_time_seconds=result.generation_time_seconds,
            )

        except ValueError as e:
            # Validation errors are permanent failures (bad input)
            logger.error(
                "job_validation_error",
                job_id=job.job_id,
                error=str(e),
            )
            await self.mark_failed(
                job_id=job.job_id,
                error_message=str(e),
                error_details={"type": "ValueError", "permanent": True},
                retry=False,
            )

        except FileNotFoundError as e:
            # Missing files are permanent failures
            logger.error(
                "job_file_not_found",
                job_id=job.job_id,
                error=str(e),
            )
            await self.mark_failed(
                job_id=job.job_id,
                error_message=str(e),
                error_details={"type": "FileNotFoundError", "permanent": True},
                retry=False,
            )

        except Exception as e:
            # Unknown errors may be transient, allow retry
            logger.exception(
                "job_processing_error",
                job_id=job.job_id,
                error=str(e),
            )

            should_retry = job.retry_count < job.max_retries
            await self.mark_failed(
                job_id=job.job_id,
                error_message=str(e),
                error_details={
                    "type": type(e).__name__,
                    "traceback": traceback.format_exc(),
                },
                retry=should_retry,
            )
