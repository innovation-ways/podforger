"""
TTS Provider Abstraction Layer (DD-F007 Phase 3)

This package implements the provider abstraction pattern for multi-TTS support.
Enables switching between VibeVoice, Chatterbox, ElevenLabs, OpenAI, and Azure TTS providers.
"""

from app.services.tts_providers.base import (
    TTSJobResult,
    TTSProvider,
    TTSProviderCapabilities,
    TTSProviderError,
)
from app.services.tts_providers.chatterbox_provider import ChatterboxProvider
from app.services.tts_providers.factory import TTSProviderFactory
from app.services.tts_providers.vibevoice_provider import VibeVoiceProvider

__all__ = [
    "TTSJobResult",
    "TTSProvider",
    "TTSProviderCapabilities",
    "TTSProviderError",
    "TTSProviderFactory",
    "ChatterboxProvider",
    "VibeVoiceProvider",
]
