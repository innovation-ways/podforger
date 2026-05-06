"""
Fish Speech Job Processor.

Processes TTS jobs from the tts_jobs table using Fish Speech 1.5 model.
"""

import time
import traceback
from pathlib import Path

import numpy as np
import structlog

from tts_common.db.database import Database
from tts_common.models.job import TTSJob
from tts_common.worker.base_processor import BaseJobProcessor

from fish_service.core.fish_client import FishClient
from fish_service.core.audio_processor import AudioProcessor
from fish_service.core.script_parser import ScriptParser, ScriptParserError

logger = structlog.get_logger(__name__)


class FishJobProcessor(BaseJobProcessor):
    """
    Fish Speech job processor.

    Processes jobs from tts_jobs table where tts_provider='fish_speech'.
    """

    PROVIDER_NAME = "fish_speech"

    def __init__(
        self,
        db: Database,
        output_dir: Path,
        fish_client: FishClient,
        poll_interval: float = 5.0,
        target_loudness_lufs: float = -16.0,
        target_sample_rate: int = 44100,
    ) -> None:
        """
        Initialize processor.

        Args:
            db: Database connection
            output_dir: Directory for output audio files
            fish_client: Initialized Fish Speech TTS client
            poll_interval: Seconds between poll attempts
            target_loudness_lufs: Target loudness for audio normalization
            target_sample_rate: Target sample rate for output
        """
        super().__init__(db, output_dir, poll_interval)
        self.fish_client = fish_client
        self.audio_processor = AudioProcessor(
            target_sample_rate=target_sample_rate,
            target_loudness_lufs=target_loudness_lufs,
        )
        self.script_parser = ScriptParser()

    async def process_job(self, job: TTSJob) -> None:
        """
        Process a single TTS job using Fish Speech.

        Workflow:
        1. Parse script into speaker segments (strips "Speaker N:" markers)
        2. Chunk long segments if needed
        3. Generate audio for each chunk with the correct voice
        4. Concatenate and normalize audio
        5. Save output and update job status

        Args:
            job: Job to process
        """
        start_time = time.perf_counter()

        try:
            logger.info(
                "fish_processing_job",
                job_id=job.job_id,
                segment_id=job.segment_id,
                text_length=len(job.script_text),
                voice_files=job.voice_files,
                num_speakers=job.num_speakers,
            )

            # Parse script into speaker segments
            # This strips "Speaker N:" markers and maps each segment to the correct voice
            segments = self.script_parser.parse_speaker_script(
                job.script_text,
                job.voice_files,
            )

            logger.info(
                "fish_script_parsed",
                job_id=job.job_id,
                segment_count=len(segments),
                speakers_used=len(set(s.speaker_id for s in segments)),
            )

            # Convert segments to chunks (splits long segments if needed)
            chunks = self.script_parser.chunk_segments(segments)

            # Generate audio for each chunk
            audio_segments = []
            for chunk in chunks:
                logger.info(
                    "fish_generating_chunk",
                    job_id=job.job_id,
                    chunk_index=chunk.index,
                    chunk_length=len(chunk.text),
                    voice_id=chunk.voice_id,
                )

                result = await self.fish_client.generate(
                    text=chunk.text,
                    voice_id=chunk.voice_id,
                )

                audio_segments.append((result.audio, result.sample_rate))

            # Concatenate audio segments
            if len(audio_segments) == 1:
                final_audio, sample_rate = audio_segments[0]
            else:
                final_audio, sample_rate = self._concatenate_audio(audio_segments)

            # Post-process audio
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
                "fish_job_completed",
                job_id=job.job_id,
                audio_duration=round(audio_duration, 2),
                processing_time=round(processing_time, 2),
                rtf=round(rtf, 3),
                segments_parsed=len(segments),
                chunks_processed=len(chunks),
            )

        except ScriptParserError as e:
            # Script parsing errors are permanent failures (bad input)
            logger.error(
                "fish_script_parse_error",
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
                "fish_job_failed",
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

    def _extract_voice_id(self, voice_files: list[str]) -> str:
        """
        Extract voice ID from voice_files list.

        Args:
            voice_files: List of voice file paths or identifiers

        Returns:
            Voice ID string

        Raises:
            ValueError: If no voice files provided
        """
        if not voice_files:
            raise ValueError("No voice files provided")

        # Use first voice file's stem as ID
        first_voice = voice_files[0]

        # Handle both full paths and just filenames
        if "/" in first_voice or "\\" in first_voice:
            voice_id = Path(first_voice).stem
        else:
            # Remove extension if present
            voice_id = first_voice.rsplit(".", 1)[0] if "." in first_voice else first_voice

        return voice_id

    def _concatenate_audio(
        self,
        segments: list[tuple],
    ) -> tuple:
        """
        Concatenate audio segments.

        Args:
            segments: List of (audio_array, sample_rate) tuples

        Returns:
            Tuple of (concatenated_audio, sample_rate)
        """
        if not segments:
            raise ValueError("No segments to concatenate")

        # Use first segment's sample rate as reference
        target_rate = segments[0][1]

        # Resample any segments with different rates
        processed = []
        for audio, sr in segments:
            if sr != target_rate:
                audio = self.audio_processor.resample(audio, sr, target_rate)
            processed.append(audio)

        # Add small silence between segments (50ms)
        silence = np.zeros(int(target_rate * 0.05), dtype=np.float32)

        # Concatenate with silence
        result_parts = []
        for i, audio in enumerate(processed):
            result_parts.append(audio)
            if i < len(processed) - 1:
                result_parts.append(silence)

        concatenated = np.concatenate(result_parts)

        return concatenated, target_rate
