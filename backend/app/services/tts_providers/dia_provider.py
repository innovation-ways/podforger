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

from typing import Any

import structlog

from app.services.tts_providers.base import TTSProvider, TTSProviderCapabilities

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

    def __init__(self, config: dict[str, Any]) -> None:
        """
        Initialize Dia provider

        Args:
            config: Provider configuration dictionary
        """
        self.service_url = config.get("service_url", "http://dia-tts:8000")
        self.temperature = config.get("temperature", 1.8)
        self.top_p = config.get("top_p", 0.90)
        self.top_k = config.get("top_k", 45)
        self.guidance_scale = config.get("guidance_scale", 3.0)

        logger.info(
            "dia_provider_initialized",
            service_url=self.service_url,
            temperature=self.temperature,
            top_p=self.top_p,
            top_k=self.top_k,
            guidance_scale=self.guidance_scale,
        )

    @property
    def name(self) -> str:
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
        voice_files: list[str] | None = None,
        output_format: str = "mp3",
        **kwargs: Any,
    ) -> bytes:
        """
        Generate audio from text

        NOTE: This is a stub. In the async job architecture, audio generation
        is handled by the tts_dia service polling the tts_jobs table.
        This method should not be called directly.

        Args:
            text: Text to convert to speech
            voice_files: List of voice sample paths for cloning
            output_format: Output format (wav/mp3)
            **kwargs: Additional provider-specific options

        Returns:
            Audio bytes (not implemented - uses job queue)

        Raises:
            NotImplementedError: Always, as this uses async job queue
        """
        raise NotImplementedError(
            "Dia provider uses async job queue architecture. "
            "Audio generation is handled by the tts_dia service. "
            "Submit a job to tts_jobs table with tts_provider='dia'."
        )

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
                        return is_healthy
                    return False
        except Exception as e:
            logger.warning(
                "dia_health_check_failed",
                error=str(e),
                service_url=self.service_url,
            )
            return False
