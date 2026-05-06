"""Core module for VibeVoice TTS service."""

from vibevoice_service.core.vibevoice_client import (
    GenerationResult,
    VibeVoiceClient,
)

__all__ = ["VibeVoiceClient", "GenerationResult"]
