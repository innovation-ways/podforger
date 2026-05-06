"""
Chatterbox Job Processor.

Extends BaseJobProcessor from tts_common with Chatterbox-specific processing.
"""

import logging
import traceback
from datetime import datetime, timezone
from pathlib import Path

from tts_common.db import Database
from tts_common.models import TTSJob
from tts_common.worker import BaseJobProcessor

from chatterbox_service.core.audio_processor import AudioProcessor, AudioProcessorError
from chatterbox_service.core.chatterbox_client import ChatterboxClient
from chatterbox_service.core.script_parser import ScriptParser, ScriptParserError

logger = logging.getLogger(__name__)


class ChatterboxJobProcessor(BaseJobProcessor):
    """
    Chatterbox-specific job processor.

    Extends BaseJobProcessor with Chatterbox model integration including:
    - Per-job voice loading (load only voices needed for current job)
    - Script parsing for multi-speaker support
    - Audio generation using Chatterbox TTS model
    - Audio concatenation and normalization
    - Voice unloading after job completion (releases GPU memory)

    Attributes:
        client: ChatterboxClient instance for TTS generation
        parser: ScriptParser for parsing multi-speaker scripts
        audio_processor: AudioProcessor for post-processing
    """

    PROVIDER_NAME = "chatterbox"

    def __init__(
        self,
        db: Database,
        client: ChatterboxClient,
        output_dir: Path,
        poll_interval: float = 5.0,
    ) -> None:
        """
        Initialize processor.

        Args:
            db: Database connection from tts_common
            client: ChatterboxClient instance
            output_dir: Directory for generated audio files
            poll_interval: Seconds between job polls
        """
        super().__init__(db, output_dir, poll_interval)
        self.client = client
        self.parser = ScriptParser()
        self.audio_processor = AudioProcessor(sample_rate=client.SAMPLE_RATE)

    async def process_job(self, job: TTSJob) -> None:
        """
        Process a single TTS job using Chatterbox model.

        Workflow:
        1. Load voices for this job (per-job voice loading)
        2. Parse script into segments with speaker assignments
        3. Generate audio for each segment using cached voices
        4. Concatenate and normalize audio
        5. Save output and update job status
        6. Unload voices to release GPU memory

        Args:
            job: Job to process from poll_for_job()
        """
        logger.info(f"Processing job {job.job_id} for segment {job.segment_id}")
        start_time = datetime.now(timezone.utc)

        try:
            # 1. Load voices for this job (per-job voice loading)
            # Only loads voices needed for this specific job, releases GPU memory after
            voice_load_times = await self.client.load_voices(job.voice_files)
            if voice_load_times:
                logger.info(
                    f"Loaded {len(voice_load_times)} voices for job: "
                    f"{list(voice_load_times.keys())}"
                )

            # 2. Parse script into segments
            segments = self.parser.parse(job.script_text, job.voice_files)
            logger.info(f"Parsed {len(segments)} segments from script")

            # 3. Generate audio for each segment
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

            # 4. Process audio (concatenate, normalize, convert)
            output_path = self.output_dir / f"job_{job.job_id}"
            final_path, metadata = await self.audio_processor.process(
                audio_segments=audio_segments,
                output_path=output_path,
                normalize=True,
                convert_to_mp3=True,
            )

            # 5. Mark job completed using base class method
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            await self.mark_completed(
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
            await self.mark_failed(
                job_id=job.job_id,
                error_message=str(e),
                error_details={"type": type(e).__name__},
                retry=False,
            )

        except Exception as e:
            # Unknown errors - may be transient, allow retry
            logger.exception(f"Error processing job {job.job_id}")
            should_retry = job.retry_count < job.max_retries
            await self.mark_failed(
                job_id=job.job_id,
                error_message=str(e),
                error_details={"traceback": traceback.format_exc()},
                retry=should_retry,
            )

        finally:
            # 6. Unload voices to release GPU memory (always, even on error)
            # This ensures bounded GPU memory regardless of job success/failure
            unloaded = await self.client.unload_voices()
            if unloaded > 0:
                logger.info(f"Released GPU memory: unloaded {unloaded} voices")


# Re-export TTSJob for backwards compatibility
__all__ = ["ChatterboxJobProcessor", "TTSJob"]
