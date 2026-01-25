"""
Qwen3 TTS Provider stub.

This provider is primarily for factory registration and health checks.
Actual audio generation happens in the standalone Qwen3 worker service.
"""

from collections.abc import Callable
from typing import Any

import structlog

from app.services.tts_providers.base import TTSJobResult, TTSProvider, TTSProviderError

logger = structlog.get_logger(__name__)


class Qwen3Provider(TTSProvider):
    """
    Qwen3 TTS provider.

    Note: This is a stub provider. Actual audio generation is handled
    by the standalone tts_qwen3 Docker service which polls the
    tts_jobs table for jobs with tts_provider='qwen3'.

    This provider is used for:
    - Factory registration
    - Capability reporting
    - Health checks (when service URL is configured)

    Key features:
    - 10 languages (Chinese, English, German, Japanese, Korean, etc.)
    - 9 premium preset speakers (CustomVoice variant)
    - Natural language instruction control for emotion/tone
    - Voice cloning from reference audio (Base variant)
    - 97ms first-packet latency (industry-leading)
    """

    # Qwen3 supports 10 languages
    SUPPORTED_LANGUAGES = ["en", "zh", "de", "ja", "ko", "es", "fr", "it", "pt", "ru"]

    # Available preset speakers for CustomVoice variant
    AVAILABLE_SPEAKERS = [
        "Ryan",      # Dynamic English male
        "Aiden",     # Sunny American male
        "Serena",    # Warm Chinese female
        "Vivian",    # Bright Chinese female
        "Uncle_Fu",  # Seasoned Chinese male
        "Dylan",     # Beijing male
        "Eric",      # Sichuan male
        "Ono_Anna",  # Japanese female
        "Sohee",     # Korean female
    ]

    def __init__(self, config: dict[str, Any] | None = None):
        """
        Initialize provider.

        Args:
            config: Optional configuration dict with:
                - service_url: URL for health checks (optional)
                - model_variant: Model variant (default: 1.7B-CustomVoice)
                - default_speaker: Default speaker for CustomVoice (default: Ryan)
        """
        super().__init__(config or {})
        self.service_url = self.config.get("service_url")
        self.model_variant = self.config.get("model_variant", "1.7B-CustomVoice")
        self.default_speaker = self.config.get("default_speaker", "Ryan")

    @property
    def provider_name(self) -> str:
        """Return provider identifier."""
        return "qwen3"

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
            "Qwen3Provider does not support direct generation. "
            "Use tts_jobs table with tts_provider='qwen3' instead."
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
            "name": "qwen3",
            "display_name": "Qwen3 TTS (Multi-language with Instruction Control)",
            "version": self.model_variant,
            "max_speakers": 9,  # 9 preset speakers
            "supported_languages": self.SUPPORTED_LANGUAGES,
            "available_speakers": self.AVAILABLE_SPEAKERS,
            "features": [
                "multi_speaker",
                "multi_language",
                "instruction_control",
                "voice_cloning",  # Base variant
                "voice_design",   # VoiceDesign variant
                "low_latency",
            ],
            "sample_rate": 24000,
            "generation_mode": "async_job_queue",
            "service_url": self.service_url,
            "model_variant": self.model_variant,
            "default_speaker": self.default_speaker,
            "notes": "10 languages, 9 preset speakers, natural language instruction control, 97ms latency",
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
