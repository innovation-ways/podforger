"""
Chatterbox Turbo TTS Provider stub.

This provider is primarily for factory registration and health checks.
Actual audio generation happens in the standalone Chatterbox Turbo worker service.
"""

from collections.abc import Callable
from typing import Any

import structlog

from app.services.tts_providers.base import TTSJobResult, TTSProvider, TTSProviderError

logger = structlog.get_logger(__name__)


class ChatterboxTurboProvider(TTSProvider):
    """
    Chatterbox Turbo TTS provider.

    Note: This is a stub provider. Actual audio generation is handled
    by the standalone tts_chatterbox_turbo Docker service which polls the
    tts_jobs table for jobs with tts_provider='chatterbox_turbo'.

    This provider is used for:
    - Factory registration
    - Capability reporting
    - Health checks (when service URL is configured)

    Key differences from standard Chatterbox:
    - 6x faster inference (single-step distilled decoder)
    - English only
    - No exaggeration/cfg_weight parameters
    - Supports paralinguistic tags: [laugh], [cough], [chuckle]
    """

    # Turbo is English-only
    SUPPORTED_LANGUAGES = ["en"]

    def __init__(self, config: dict[str, Any] | None = None):
        """
        Initialize provider.

        Args:
            config: Optional configuration dict with:
                - service_url: URL for health checks (optional)
        """
        super().__init__(config or {})
        self.service_url = self.config.get("service_url")

    @property
    def provider_name(self) -> str:
        """Return provider identifier."""
        return "chatterbox_turbo"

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
            "ChatterboxTurboProvider does not support direct generation. "
            "Use tts_jobs table with tts_provider='chatterbox_turbo' instead."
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
            "name": "chatterbox_turbo",
            "display_name": "Chatterbox Turbo TTS (6x Faster)",
            "version": "turbo",
            "max_speakers": 4,
            "supported_languages": self.SUPPORTED_LANGUAGES,
            "features": [
                "multi_speaker",
                "voice_cloning",
                "paralinguistic_tags",
                "low_latency",
            ],
            "sample_rate": 24000,
            "generation_mode": "async_job_queue",
            "service_url": self.service_url,
            "notes": "6x faster than standard Chatterbox, English only, supports [laugh]/[cough]/[chuckle] tags",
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
