"""
TTS Provider Abstraction Layer (DD-F007 Phase 3)

Provides pluggable TTS providers for multi-vendor support.
"""

from .tts_provider import (
    TTSProvider,
    TTSGenerationRequest,
    TTSGenerationResult,
    TTSCapability,
    VoiceMetadata,
    ProviderError
)

from .vibevoice_provider import VibeVoiceProvider
from .provider_factory import ProviderFactory

__all__ = [
    "TTSProvider",
    "TTSGenerationRequest",
    "TTSGenerationResult",
    "TTSCapability",
    "VoiceMetadata",
    "ProviderError",
    "VibeVoiceProvider",
    "ProviderFactory",
]
