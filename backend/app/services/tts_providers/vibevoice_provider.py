"""
VibeVoice TTS Provider Implementation (DD-F007 Phase 3)

Wraps the VibeVoice client with the standard TTS provider interface.
"""

import wave
import io
import struct
from typing import Optional, Callable
import structlog

from app.services.tts_providers.base import TTSProvider, TTSProviderError, TTSJobResult
from app.services.vibevoice_client import VibeVoiceClient, APIError

logger = structlog.get_logger(__name__)


class VibeVoiceProvider(TTSProvider):
    """
    VibeVoice TTS provider implementation

    Uses the self-hosted VibeVoice 7B model for high-quality voice cloning
    with multi-speaker support.

    Configuration format:
        {
            "api_url": "http://localhost:5055",
            "model_version": "7b",
            "max_retries": 3,
            "timeout": 300,
            "poll_interval": 5,
            "job_timeout": 300
        }
    """

    def __init__(self, config: dict):
        """
        Initialize VibeVoice provider

        Args:
            config: Provider configuration with keys:
                - api_url (str): VibeVoice API endpoint
                - model_version (str, optional): Model version (default: "7b")
                - max_retries (int, optional): Max retry attempts (default: 3)
                - timeout (int, optional): Request timeout seconds (default: 300)
                - poll_interval (int, optional): Job polling interval (default: 5)
                - job_timeout (int, optional): Total job timeout (default: 300)
        """
        super().__init__(config)

        # Extract config
        api_url = config.get("api_url")
        if not api_url:
            raise ValueError("VibeVoice config missing 'api_url'")

        self.model_version = config.get("model_version", "7b")
        self._max_speakers = 4  # VibeVoice 7B supports up to 4 speakers

        # Initialize VibeVoice client
        self.client = VibeVoiceClient(
            api_url=api_url,
            max_retries=config.get("max_retries", 3),
            timeout=config.get("timeout", 300),
            poll_interval=config.get("poll_interval", 5),
            job_timeout=config.get("job_timeout", 300),
        )

        logger.info(
            "vibevoice_provider_initialized",
            api_url=api_url,
            model_version=self.model_version,
        )

    async def generate_audio(
        self,
        text: str,
        voice_files: list[str],
        language: str = "en",
        num_speakers: int = 1,
        progress_callback: Optional[Callable[[int], None]] = None,
    ) -> TTSJobResult:
        """
        Generate audio using VibeVoice TTS

        Args:
            text: Text to convert to speech
            voice_files: List of voice sample file paths (ordered by speaker)
            language: Language code (ISO 639-1)
            num_speakers: Number of speakers (1-4)
            progress_callback: Optional callback for progress updates (0-100)

        Returns:
            TTSJobResult with audio data and metadata

        Raises:
            TTSProviderError: If generation fails
            ValueError: If parameters are invalid
        """
        # Validate inputs
        self._validate_inputs(text, voice_files, num_speakers)

        try:
            # Generate audio based on number of speakers
            if num_speakers == 1:
                # Single speaker - use simple generation
                audio_bytes = await self.client.generate_audio(
                    text=text,
                    voice_file=voice_files[0],
                    language=language,
                    progress_callback=progress_callback,
                )
            else:
                # Multi-speaker - use multi-speaker generation
                audio_bytes = await self.client.generate_audio_multi_speaker(
                    text=text,
                    voice_files=voice_files[:num_speakers],  # Use only needed voices
                    language=language,
                    progress_callback=progress_callback,
                )

            # Get audio metadata
            duration_seconds, file_size_bytes = self._get_audio_metadata(audio_bytes)

            logger.info(
                "vibevoice_generation_success",
                num_speakers=num_speakers,
                language=language,
                duration_seconds=duration_seconds,
                file_size_mb=round(file_size_bytes / 1024 / 1024, 2),
            )

            return TTSJobResult(
                audio_data=audio_bytes,
                duration_seconds=duration_seconds,
                file_size_bytes=file_size_bytes,
                provider_metadata={
                    "provider": "vibevoice",
                    "model_version": self.model_version,
                    "num_speakers": num_speakers,
                    "language": language,
                },
            )

        except APIError as e:
            logger.error(
                "vibevoice_generation_failed",
                error=str(e),
                num_speakers=num_speakers,
            )
            raise TTSProviderError(f"VibeVoice generation failed: {str(e)}") from e

        except Exception as e:
            logger.error(
                "vibevoice_unexpected_error",
                error=str(e),
                error_type=type(e).__name__,
            )
            raise TTSProviderError(f"Unexpected error: {str(e)}") from e

    async def validate_audio(
        self,
        audio_data: bytes,
        expected_duration_seconds: Optional[float] = None,
    ) -> bool:
        """
        Validate generated audio quality

        Checks:
        1. Audio is valid WAV format
        2. Audio has content (not empty/silent)
        3. Duration matches expected (if provided, within 10% tolerance)

        Args:
            audio_data: WAV audio bytes to validate
            expected_duration_seconds: Expected duration for verification

        Returns:
            True if audio passes all checks, False otherwise
        """
        try:
            # Check 1: Valid WAV format
            if not audio_data or len(audio_data) < 44:  # WAV header is 44 bytes
                logger.warning("vibevoice_validation_failed", reason="audio_too_short")
                return False

            # Parse WAV header
            try:
                with wave.open(io.BytesIO(audio_data), 'rb') as wav_file:
                    # Check 2: Has audio frames
                    num_frames = wav_file.getnframes()
                    if num_frames == 0:
                        logger.warning("vibevoice_validation_failed", reason="no_audio_frames")
                        return False

                    # Check 3: Duration validation (if expected provided)
                    if expected_duration_seconds is not None:
                        frame_rate = wav_file.getframerate()
                        actual_duration = num_frames / frame_rate

                        # Allow 10% tolerance
                        tolerance = 0.10
                        min_duration = expected_duration_seconds * (1 - tolerance)
                        max_duration = expected_duration_seconds * (1 + tolerance)

                        if not (min_duration <= actual_duration <= max_duration):
                            logger.warning(
                                "vibevoice_validation_failed",
                                reason="duration_mismatch",
                                expected=expected_duration_seconds,
                                actual=actual_duration,
                                tolerance_percent=tolerance * 100,
                            )
                            return False

            except wave.Error as e:
                logger.warning(
                    "vibevoice_validation_failed",
                    reason="invalid_wav_format",
                    error=str(e),
                )
                return False

            # All checks passed
            logger.debug("vibevoice_validation_success")
            return True

        except Exception as e:
            logger.error(
                "vibevoice_validation_error",
                error=str(e),
                error_type=type(e).__name__,
            )
            # Validation failed due to error
            return False

    async def get_provider_info(self) -> dict:
        """
        Get VibeVoice provider information

        Returns:
            Provider metadata dictionary
        """
        return {
            "name": "vibevoice",
            "version": self.model_version,
            "max_speakers": self._max_speakers,
            "supported_languages": ["en", "es", "fr", "de", "it", "pt", "zh", "ja", "ko"],
            "features": [
                "multi_speaker",
                "voice_cloning",
                "low_latency",
                "self_hosted",
            ],
            "model_size": "7B parameters",
            "vram_required_gb": 7,
        }

    @property
    def provider_name(self) -> str:
        """Get provider identifier"""
        return "vibevoice"

    @property
    def max_speakers_supported(self) -> int:
        """Get maximum speakers supported"""
        return self._max_speakers

    def _get_audio_metadata(self, audio_bytes: bytes) -> tuple[float, int]:
        """
        Extract duration and file size from audio bytes

        Args:
            audio_bytes: WAV audio data

        Returns:
            Tuple of (duration_seconds, file_size_bytes)
        """
        file_size_bytes = len(audio_bytes)

        try:
            with wave.open(io.BytesIO(audio_bytes), 'rb') as wav_file:
                num_frames = wav_file.getnframes()
                frame_rate = wav_file.getframerate()
                duration_seconds = num_frames / frame_rate if frame_rate > 0 else 0.0
        except Exception as e:
            logger.warning(
                "failed_to_parse_audio_metadata",
                error=str(e),
                using_defaults=True,
            )
            # Fallback: estimate based on file size
            # Typical WAV: 44.1kHz, 16-bit, mono ≈ 88.2 KB/s
            duration_seconds = file_size_bytes / (88200.0)

        return duration_seconds, file_size_bytes
