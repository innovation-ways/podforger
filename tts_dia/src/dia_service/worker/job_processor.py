"""
Dia Job Processor.

Processes TTS jobs from the tts_jobs table using Dia 1.6B model.
Uses chunked segment generation due to Dia's ~30s per-generation limit.
"""

import time
import traceback
from pathlib import Path

import numpy as np
import structlog

from tts_common.db.database import Database
from tts_common.models.job import TTSJob
from tts_common.worker.base_processor import BaseJobProcessor

from dia_service.core.dia_client import DiaClient
from dia_service.core.audio_processor import AudioProcessor
from dia_service.core.script_parser import ScriptParser, ScriptParserError

logger = structlog.get_logger(__name__)

# Dia model limit: audio_length=3072 tokens ≈ 30-35s audio max per generation
# We use 400 chars per chunk to stay within limits (~25s audio)
MAX_CHUNK_CHARS = 400


class DiaJobProcessor(BaseJobProcessor):
    """
    Dia job processor with chunked segment generation.

    Processes jobs from tts_jobs table where tts_provider='dia'.
    Due to Dia's architectural limit of ~30s audio per generation,
    we generate audio for each segment separately and concatenate.
    """

    PROVIDER_NAME = "dia"

    def __init__(
        self,
        db: Database,
        output_dir: Path,
        dia_client: DiaClient,
        poll_interval: float = 5.0,
        target_loudness_lufs: float = -16.0,
        target_sample_rate: int = 44100,
    ) -> None:
        """
        Initialize processor.

        Args:
            db: Database connection
            output_dir: Directory for output audio files
            dia_client: Initialized Dia TTS client
            poll_interval: Seconds between poll attempts
            target_loudness_lufs: Target loudness for audio normalization
            target_sample_rate: Target sample rate for output
        """
        super().__init__(db, output_dir, poll_interval)
        self.dia_client = dia_client
        self.audio_processor = AudioProcessor(
            target_sample_rate=target_sample_rate,
            target_loudness_lufs=target_loudness_lufs,
        )
        self.script_parser = ScriptParser(max_chunk_chars=MAX_CHUNK_CHARS)

    async def process_job(self, job: TTSJob) -> None:
        """
        Process a single TTS job using chunked segment generation.

        Workflow:
        1. Parse script into segments with speaker assignments
        2. Split long segments into chunks (max 400 chars)
        3. Generate audio for each chunk separately
        4. Concatenate all audio chunks
        5. Post-process and save output

        Args:
            job: Job to process
        """
        start_time = time.perf_counter()

        try:
            logger.info(
                "dia_processing_job",
                job_id=job.job_id,
                segment_id=job.segment_id,
                text_length=len(job.script_text),
                voice_files=job.voice_files,
                num_speakers=job.num_speakers,
            )

            # 1. Parse script into speaker segments
            segments = self.script_parser.parse_speaker_script(
                job.script_text,
                job.voice_files,
            )

            logger.info(
                "dia_script_parsed",
                job_id=job.job_id,
                segment_count=len(segments),
                speakers_used=len(set(s.speaker_id for s in segments)),
            )

            # 2. Convert segments to Dia format chunks with proper tags
            chunks = self.script_parser.chunk_segments(segments)

            logger.info(
                "dia_chunks_created",
                job_id=job.job_id,
                chunk_count=len(chunks),
                total_chars=sum(len(c.text) for c in chunks),
            )

            # 3. Generate audio for each chunk
            audio_segments = []
            total_audio_duration = 0.0
            tts_start = time.perf_counter()

            for i, chunk in enumerate(chunks):
                chunk_start = time.perf_counter()

                logger.debug(
                    "dia_generating_chunk",
                    job_id=job.job_id,
                    chunk_index=i,
                    chunk_text_length=len(chunk.text),
                    voice_id=chunk.voice_id,
                )

                # Generate audio for this chunk
                result = await self.dia_client.generate(
                    text=chunk.text,
                    voice_id=chunk.voice_id,
                    speaker_tag=self._get_speaker_tag(chunk.text),
                )

                audio_segments.append(result.audio)
                total_audio_duration += result.duration_seconds

                chunk_time = time.perf_counter() - chunk_start
                logger.debug(
                    "dia_chunk_generated",
                    job_id=job.job_id,
                    chunk_index=i,
                    audio_duration=round(result.duration_seconds, 2),
                    generation_time=round(chunk_time, 2),
                    rtf=round(chunk_time / result.duration_seconds, 3) if result.duration_seconds > 0 else 0,
                )

            tts_elapsed = time.perf_counter() - tts_start
            tts_rtf = tts_elapsed / total_audio_duration if total_audio_duration > 0 else 0

            logger.info(
                "dia_all_chunks_generated",
                job_id=job.job_id,
                chunk_count=len(chunks),
                total_audio_duration=round(total_audio_duration, 2),
                tts_time=round(tts_elapsed, 2),
                tts_rtf=round(tts_rtf, 3),
            )

            # 4. Concatenate all audio segments
            if len(audio_segments) == 1:
                final_audio = audio_segments[0]
            else:
                final_audio = np.concatenate(audio_segments)

            sample_rate = self.dia_client.SAMPLE_RATE

            # 5. Post-process audio (normalize loudness)
            final_audio, sample_rate = self.audio_processor.process(
                final_audio,
                sample_rate,
                normalize=True,
            )

            # Validate audio
            if not self.audio_processor.validate_audio(final_audio, sample_rate):
                raise RuntimeError("Generated audio failed validation")

            # Save to file
            output_path = self.output_dir / f"segment_{job.segment_id}.wav"
            self.audio_processor.save_wav(final_audio, sample_rate, output_path)

            # Calculate stats
            processing_time = time.perf_counter() - start_time
            audio_duration = len(final_audio) / sample_rate
            file_size = output_path.stat().st_size

            # Mark completed
            await self.mark_completed(
                job_id=job.job_id,
                audio_file_path=str(output_path),
                audio_duration_seconds=audio_duration,
                audio_file_size_bytes=file_size,
                processing_time_seconds=processing_time,
            )

            rtf = processing_time / audio_duration if audio_duration > 0 else 0
            logger.info(
                "dia_job_completed",
                job_id=job.job_id,
                audio_duration=round(audio_duration, 2),
                processing_time=round(processing_time, 2),
                rtf=round(rtf, 3),
                chunks_processed=len(chunks),
            )

        except ScriptParserError as e:
            # Script parsing errors are permanent failures (bad input)
            logger.error(
                "dia_script_parse_error",
                job_id=job.job_id,
                error=str(e),
            )
            await self.mark_failed(
                job_id=job.job_id,
                error_message=str(e),
                error_details={
                    "type": "ScriptParserError",
                    "permanent": True,
                    "provider": self.PROVIDER_NAME,
                },
                retry=False,
            )

        except Exception as e:
            logger.exception(
                "dia_job_failed",
                job_id=job.job_id,
                error=str(e),
            )

            # Determine if retry is appropriate
            retry = job.retry_count < job.max_retries

            await self.mark_failed(
                job_id=job.job_id,
                error_message=str(e),
                error_details={
                    "traceback": traceback.format_exc(),
                    "provider": self.PROVIDER_NAME,
                },
                retry=retry,
            )

    def _get_speaker_tag(self, text: str) -> str:
        """Extract speaker tag from chunk text."""
        if text.startswith("[S2]"):
            return "[S2]"
        return "[S1]"
