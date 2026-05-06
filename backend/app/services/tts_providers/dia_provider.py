"""
Dia TTS Provider (F108 - Dia 1.6B Integration)

Provider stub for Dia 1.6B TTS service.
Dia is a native multi-speaker dialogue TTS with [S1]/[S2] speaker tags.
The actual TTS processing is done by the standalone tts_dia service.

Features:
- Native multi-speaker dialogue support
- Zero-shot voice cloning from 5-10s samples
- Non-verbal expressions: (laughs), (sighs), (coughs), etc.
- ~0.4-0.5 RTF (similar to Chatterbox)
- ~10GB VRAM, 44100 Hz output
"""

from collections.abc import Callable
from typing import Any

import structlog

from app.services.tts_providers.base import (
    TTSJobResult,
    TTSProvider,
    TTSProviderCapabilities,
    TTSProviderError,
)

logger = structlog.get_logger(__name__)


class DiaProvider(TTSProvider):
    """
    Dia 1.6B TTS Provider

    This is a stub provider for the async job-based architecture.
    Audio generation is handled by the standalone tts_dia service
    which monitors the tts_jobs table for jobs with tts_provider='dia'.

    Configuration:
        service_url: Optional URL for health checks (default: http://dia-tts:8000)
        temperature: Generation temperature (default: 1.8)
        top_p: Nucleus sampling parameter (default: 0.90)
        top_k: Top-k sampling parameter (default: 45)
        guidance_scale: Classifier-free guidance scale (default: 3.0)
    """

    # Supported languages (Dia is primarily English but supports some others)
    SUPPORTED_LANGUAGES = ["en"]

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        """
        Initialize Dia provider

        Args:
            config: Provider configuration dictionary
        """
        super().__init__(config or {})
        self.service_url = self.config.get("service_url", "http://dia-tts:8000")
        self.temperature = self.config.get("temperature", 1.8)
        self.top_p = self.config.get("top_p", 0.90)
        self.top_k = self.config.get("top_k", 45)
        self.guidance_scale = self.config.get("guidance_scale", 3.0)

        logger.info(
            "dia_provider_initialized",
            service_url=self.service_url,
            temperature=self.temperature,
            top_p=self.top_p,
            top_k=self.top_k,
            guidance_scale=self.guidance_scale,
        )

    @property
    def provider_name(self) -> str:
        """Provider name identifier"""
        return "dia"

    @property
    def capabilities(self) -> TTSProviderCapabilities:
        """
        Dia capabilities

        Dia is unique in its native multi-speaker dialogue support.
        Uses [S1] and [S2] tags for speaker identification.
        Supports non-verbal expressions in parentheses.
        """
        return TTSProviderCapabilities(
            supports_streaming=False,
            supports_ssml=False,  # Uses [S1]/[S2] tags instead
            supports_voice_cloning=True,  # Zero-shot from audio samples
            supports_emotions=True,  # Non-verbal: (laughs), (sighs), etc.
            max_text_length=8192,
            supported_audio_formats=["wav", "mp3"],
            sample_rate=44100,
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
        Generate audio from text

        NOTE: This is a stub. In the async job architecture, audio generation
        is handled by the tts_dia service polling the tts_jobs table.
        This method should not be called directly.

        Args:
            text: Text to convert to speech
            voice_files: List of voice sample paths for cloning
            language: Language code
            num_speakers: Number of speakers
            progress_callback: Optional progress callback

        Returns:
            TTSJobResult (not implemented - uses job queue)

        Raises:
            TTSProviderError: Always, as this uses async job queue
        """
        raise TTSProviderError(
            "DiaProvider does not support direct generation. "
            "Use tts_jobs table with tts_provider='dia' instead."
        )

    async def validate_audio(
        self,
        audio_data: bytes,
        expected_duration_seconds: float | None = None,
    ) -> bool:
        """
        Validate audio data.

        Args:
            audio_data: Raw audio bytes
            expected_duration_seconds: Expected duration (optional)

        Returns:
            True if audio appears valid
        """
        # Basic validation: check for minimum length and WAV header
        if len(audio_data) < 44:
            return False

        # Check RIFF header (WAV format)
        if audio_data[:4] != b"RIFF":
            return False

        return True

    async def get_provider_info(self) -> dict[str, Any]:
        """
        Get provider capabilities.

        Returns:
            Dict with provider information
        """
        return {
            "name": "dia",
            "display_name": "Dia 1.6B",
            "version": "1.6B",
            "max_speakers": 2,  # Native [S1]/[S2] support
            "supported_languages": self.SUPPORTED_LANGUAGES,
            "features": [
                "multi_speaker",
                "voice_cloning",
                "emotions",
                "native_dialogue",
                "nonverbal_expressions",
            ],
            "sample_rate": 44100,
            "generation_mode": "async_job_queue",
            "service_url": self.service_url,
            "configuration": {
                "temperature": self.temperature,
                "top_p": self.top_p,
                "top_k": self.top_k,
                "guidance_scale": self.guidance_scale,
            },
            "performance": {
                "rtf": "0.4-0.5",
                "vram_requirement": "~10GB",
            },
            "notes": "Native multi-speaker dialogue with [S1]/[S2] tags, supports (laughs), (sighs), etc.",
        }

    async def health_check(self) -> bool:
        """
        Check if Dia service is healthy

        Returns:
            True if service is responsive, False otherwise
        """
        import aiohttp

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.service_url}/health",
                    timeout=aiohttp.ClientTimeout(total=5),
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        is_healthy = data.get("status") == "healthy"
                        logger.info(
                            "dia_health_check_success",
                            status=data.get("status"),
                            model_loaded=data.get("model_loaded"),
                        )
                        return bool(is_healthy)
                    return False
        except Exception as e:
            logger.warning(
                "dia_health_check_failed",
                error=str(e),
                service_url=self.service_url,
            )
            return False
