"""
VibeVoice TTS Provider (F090 Phase 3)

Stub provider that delegates to VibeVoiceClient for async job pattern.
The generate_audio method raises NotImplementedError - use async job methods instead.
"""

import io
import wave
from collections.abc import Callable
from typing import Optional

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.tts_providers.base import TTSJobResult, TTSProvider
from app.services.vibevoice_client import VibeVoiceClient

logger = structlog.get_logger(__name__)


class VibeVoiceProvider(TTSProvider):
    """
    VibeVoice TTS provider using async database job pattern.

    This provider delegates to VibeVoiceClient which submits jobs to tts_jobs
    table. The actual TTS generation is performed by tts_vibevoice worker.

    NOTE: The generate_audio() method is a stub that raises NotImplementedError.
    Use submit_tts_job(), poll_tts_job(), and wait_for_tts_job_completion() instead.
    """

    def __init__(self, config: dict):
        """
        Initialize VibeVoice provider.

        Args:
            config: Provider configuration:
                - model_version: Model version (default: "7b")
                - poll_interval: Job poll interval seconds (default: 5)
                - queue_timeout: Max seconds job can wait in queue (default: None = load from config)
                - processing_timeout: Max seconds for processing (default: None = load from config)
                - job_timeout: DEPRECATED - use processing_timeout instead
        """
        super().__init__(config)

        self.model_version = config.get("model_version", "7b")
        self._max_speakers = 4

        # Handle legacy job_timeout parameter for backward compatibility
        queue_timeout = config.get("queue_timeout")
        processing_timeout = config.get("processing_timeout")

        # If job_timeout is provided but processing_timeout isn't, use job_timeout for processing
        if "job_timeout" in config and processing_timeout is None:
            processing_timeout = config.get("job_timeout")

        # Create client with config values
        self.client = VibeVoiceClient(
            poll_interval=config.get("poll_interval", 5),
            queue_timeout=queue_timeout,
            processing_timeout=processing_timeout,
        )

        logger.info(
            "vibevoice_provider_initialized",
            model_version=self.model_version,
            max_speakers=self._max_speakers,
        )

    async def generate_audio(
        self,
        text: str,
        voice_files: list[str],
        language: str = "en",
        num_speakers: int = 1,
        progress_callback: Callable[[int], None] | None = None,
    ) -> TTSJobResult:
        """
        STUB - Not implemented.

        Use async job pattern methods instead:
        - submit_tts_job(db, segment_id, script_text, voice_files, num_speakers)
        - poll_tts_job(db, job_id)
        - wait_for_tts_job_completion(db, job_id, progress_callback)

        Raises:
            NotImplementedError: Always - this is a stub
        """
        raise NotImplementedError(
            "VibeVoice uses async job pattern. "
            "Use submit_tts_job(), poll_tts_job(), or wait_for_tts_job_completion() instead."
        )

    async def submit_tts_job(
        self,
        db: AsyncSession,
        segment_id: int,
        script_text: str,
        voice_files: list[str],
        num_speakers: int,
        language: str = "en",
    ) -> int:
        """
        Submit TTS job to database queue.

        Args:
            db: Database session
            segment_id: Episode segment ID
            script_text: Script text to synthesize
            voice_files: List of voice file names (ordered by speaker)
            num_speakers: Number of speakers (1-4)
            language: Language code

        Returns:
            job_id: Job ID for polling
        """
        return await self.client.submit_tts_job(
            db=db,
            segment_id=segment_id,
            script_text=script_text,
            voice_files=voice_files,
            num_speakers=num_speakers,
            language=language,
        )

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
            Job status dictionary
        """
        return await self.client.poll_tts_job(db, job_id)

    async def wait_for_tts_job_completion(
        self,
        db: AsyncSession,
        job_id: int,
        progress_callback: Callable[[int], None] | None = None,
    ) -> str:
        """
        Wait for TTS job completion by polling database.

        Args:
            db: Database session
            job_id: Job ID from submit_tts_job()
            progress_callback: Optional progress callback

        Returns:
            audio_file_path: Path to generated audio
        """
        return await self.client.wait_for_tts_job_completion(
            db, job_id, progress_callback=progress_callback
        )

    async def validate_audio(
        self,
        audio_data: bytes,
        expected_duration_seconds: float | None = None,
    ) -> bool:
        """
        Validate generated audio quality.

        Args:
            audio_data: WAV audio bytes to validate
            expected_duration_seconds: Expected duration (for verification)

        Returns:
            True if audio passes quality checks
        """
        try:
            if audio_data is None or len(audio_data) < 44:
                logger.warning("audio_validation_failed", reason="too_short")
                return False

            # Parse WAV and check for frames
            wav_buffer = io.BytesIO(audio_data)
            with wave.open(wav_buffer, "rb") as wav_file:
                num_frames = wav_file.getnframes()
                frame_rate = wav_file.getframerate()

                if num_frames == 0:
                    logger.warning("audio_validation_failed", reason="no_frames")
                    return False

                if frame_rate == 0:
                    logger.warning("audio_validation_failed", reason="zero_frame_rate")
                    return False

                actual_duration = num_frames / frame_rate

                if expected_duration_seconds is not None:
                    tolerance = 0.1
                    diff_ratio = abs(actual_duration - expected_duration_seconds) / max(
                        expected_duration_seconds, 0.001
                    )
                    if diff_ratio > tolerance:
                        logger.warning(
                            "audio_validation_failed",
                            reason="duration_mismatch",
                            actual=actual_duration,
                            expected=expected_duration_seconds,
                        )
                        return False

            logger.debug(
                "audio_validation_passed",
                duration=actual_duration,
                file_size=len(audio_data),
            )
            return True

        except Exception as e:
            logger.warning(
                "audio_validation_failed",
                reason="exception",
                error=str(e),
            )
            return False

    async def get_provider_info(self) -> dict:
        """
        Get provider information and capabilities.

        Returns:
            Provider metadata dictionary
        """
        return {
            "name": "vibevoice",
            "version": self.model_version,
            "max_speakers": self._max_speakers,
            "supported_languages": [
                "en",
                "es",
                "fr",
                "de",
                "it",
                "pt",
                "zh",
                "ja",
                "ko",
            ],
            "features": [
                "multi_speaker",
                "voice_cloning",
                "low_latency",
                "self_hosted",
                "async_job",
            ],
            "model_size": "7B parameters",
            "vram_required_gb": 7,
        }

    @property
    def provider_name(self) -> str:
        """Get provider identifier."""
        return "vibevoice"

    @property
    def max_speakers_supported(self) -> int:
        """Get maximum concurrent speakers supported."""
        return self._max_speakers

    def _get_audio_metadata(self, audio_data: bytes) -> tuple[float, int]:
        """
        Extract duration and file size from audio data.

        Args:
            audio_data: WAV audio bytes

        Returns:
            Tuple of (duration_seconds, file_size_bytes)
        """
        file_size = len(audio_data)

        try:
            wav_buffer = io.BytesIO(audio_data)
            with wave.open(wav_buffer, "rb") as wav_file:
                num_frames = wav_file.getnframes()
                frame_rate = wav_file.getframerate()

                if frame_rate > 0:
                    duration = num_frames / frame_rate
                else:
                    duration = 0.0

                return duration, file_size
        except Exception:
            # Fallback estimation: assume 44.1kHz, 16-bit, stereo
            duration = file_size / 88200.0
            return duration, file_size
