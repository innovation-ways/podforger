"""
F5-TTS Provider stub.

This provider is primarily for factory registration and health checks.
Actual audio generation happens in the standalone F5-TTS worker service.
"""

from collections.abc import Callable
from typing import Any

import structlog

from app.services.tts_providers.base import TTSJobResult, TTSProvider, TTSProviderError

logger = structlog.get_logger(__name__)


class F5Provider(TTSProvider):
    """
    F5-TTS provider.

    Note: This is a stub provider. Actual audio generation is handled
    by the standalone tts_f5 Docker service which polls the
    tts_jobs table for jobs with tts_provider='f5'.

    This provider is used for:
    - Factory registration
    - Capability reporting
    - Health checks (when service URL is configured)

    Key characteristics:
    - ~0.15 RTF (3x faster than Chatterbox)
    - Zero-shot voice cloning from 10s samples
    - Multilingual support
    - Flow matching + Diffusion Transformer architecture
    """

    # F5-TTS supports multiple languages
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
    ]

    def __init__(self, config: dict[str, Any] | None = None):
        """
        Initialize provider.

        Args:
            config: Optional configuration dict with:
                - service_url: URL for health checks (optional)
                - nfe_step: Flow evaluation steps (16 or 32)
                - cfg_strength: Classifier-free guidance strength
        """
        super().__init__(config or {})
        self.service_url = self.config.get("service_url")
        self.nfe_step = self.config.get("nfe_step", 32)
        self.cfg_strength = self.config.get("cfg_strength", 2.0)

    @property
    def provider_name(self) -> str:
        """Return provider identifier."""
        return "f5"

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
            "F5Provider does not support direct generation. "
            "Use tts_jobs table with tts_provider='f5' instead."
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
            "name": "f5",
            "display_name": "F5-TTS (Flow Matching)",
            "version": "1.0",
            "max_speakers": 4,
            "supported_languages": self.SUPPORTED_LANGUAGES,
            "features": [
                "multi_speaker",
                "voice_cloning",
                "multilingual",
                "fast_inference",
                "flow_matching",
            ],
            "sample_rate": 24000,
            "generation_mode": "async_job_queue",
            "service_url": self.service_url,
            "configuration": {
                "nfe_step": self.nfe_step,
                "cfg_strength": self.cfg_strength,
            },
            "performance": {
                "rtf": 0.15,
                "speed_vs_realtime": "6.7x",
                "speed_vs_chatterbox": "3x faster",
            },
            "notes": "Flow matching + DiT architecture, zero-shot voice cloning from 10s samples",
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
