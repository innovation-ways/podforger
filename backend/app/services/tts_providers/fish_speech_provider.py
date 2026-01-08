"""
Fish Speech 1.5 Provider stub.

This provider is primarily for factory registration and health checks.
Actual audio generation happens in the standalone Fish Speech worker service.
"""

from collections.abc import Callable
from typing import Any

import structlog

from app.services.tts_providers.base import TTSJobResult, TTSProvider, TTSProviderError

logger = structlog.get_logger(__name__)


class FishSpeechProvider(TTSProvider):
    """
    Fish Speech 1.5 provider.

    Note: This is a stub provider. Actual audio generation is handled
    by the standalone tts_fish Docker service which polls the
    tts_jobs table for jobs with tts_provider='fish_speech'.

    This provider is used for:
    - Factory registration
    - Capability reporting
    - Health checks (when service URL is configured)

    Key characteristics:
    - RTF ~0.07-0.14 (4-7x faster than Chatterbox)
    - Zero-shot voice cloning from 10-30s samples
    - 13 language support
    - Dual Autoregressive architecture
    - #1 on TTS Arena (open-source)
    """

    # Fish Speech supports multiple languages
    SUPPORTED_LANGUAGES = [
        "en",  # English
        "zh",  # Chinese
        "ja",  # Japanese
        "ko",  # Korean
        "fr",  # French
        "de",  # German
        "es",  # Spanish
        "it",  # Italian
        "pt",  # Portuguese
        "ru",  # Russian
        "ar",  # Arabic
        "th",  # Thai
        "vi",  # Vietnamese
    ]

    def __init__(self, config: dict[str, Any] | None = None):
        """
        Initialize provider.

        Args:
            config: Optional configuration dict with:
                - service_url: URL for health checks (optional)
                - compile: Enable torch.compile acceleration
                - top_p: Top-p sampling parameter
                - temperature: Temperature for sampling
        """
        super().__init__(config or {})
        self.service_url = self.config.get("service_url")
        self.compile = self.config.get("compile", False)
        self.top_p = self.config.get("top_p", 0.7)
        self.temperature = self.config.get("temperature", 0.7)

    @property
    def provider_name(self) -> str:
        """Return provider identifier."""
        return "fish_speech"

    async def generate_audio(
        self,
        text: str,
        voice_files: list[str],
        language: str = "en",
        num_speakers: int = 1,
        progress_callback: Callable[[int], None] | None = None,
    ) -> TTSJobResult:
        """
        Generate audio - NOT IMPLEMENTED.

        Audio generation is handled by the standalone worker service.
        Jobs are submitted to tts_jobs table and processed asynchronously.

        Raises:
            TTSProviderError: Always, as this provider is a stub
        """
        raise TTSProviderError(
            "FishSpeechProvider does not support direct generation. "
            "Use tts_jobs table with tts_provider='fish_speech' instead."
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
            "name": "fish_speech",
            "display_name": "Fish Speech 1.5",
            "version": "1.5",
            "max_speakers": 4,
            "supported_languages": self.SUPPORTED_LANGUAGES,
            "features": [
                "multi_speaker",
                "voice_cloning",
                "multilingual",
                "fast_inference",
                "torch_compile",
                "dual_autoregressive",
            ],
            "sample_rate": 44100,
            "generation_mode": "async_job_queue",
            "service_url": self.service_url,
            "configuration": {
                "compile": self.compile,
                "top_p": self.top_p,
                "temperature": self.temperature,
            },
            "performance": {
                "standard_rtf": 0.14,
                "accelerated_rtf": 0.07,
                "speed_vs_realtime": "7-14x",
                "speed_vs_chatterbox": "4-7x faster",
            },
            "quality": {
                "cer": "0.4%",
                "wer": "0.8%",
                "ranking": "#1 TTS Arena (open-source)",
            },
            "notes": "Dual-AR architecture, zero-shot voice cloning from 10-30s samples",
        }

    async def health_check(self) -> dict[str, Any]:
        """
        Check service health.

        Returns:
            Health status dict
        """
        if not self.service_url:
            return {
                "healthy": None,
                "message": "No service URL configured",
            }

        try:
            import httpx

            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(f"{self.service_url}/api/health")
                if response.status_code == 200:
                    return {
                        "healthy": True,
                        "details": response.json(),
                    }
                else:
                    return {
                        "healthy": False,
                        "message": f"Service returned {response.status_code}",
                    }
        except Exception as e:
            return {
                "healthy": False,
                "message": str(e),
            }
