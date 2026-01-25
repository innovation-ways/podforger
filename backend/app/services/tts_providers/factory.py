"""
TTS Provider Factory (DD-F007 Phase 3)

Creates TTS provider instances based on configuration.
Enables runtime provider switching without code changes.
"""

from typing import TYPE_CHECKING, Any, cast

import structlog

from app.services.tts_providers.base import TTSProvider, TTSProviderError

if TYPE_CHECKING:
    from app.models.podcast import Podcast
from app.services.tts_providers.chatterbox_provider import ChatterboxProvider
from app.services.tts_providers.chatterbox_turbo_provider import ChatterboxTurboProvider
from app.services.tts_providers.dia_provider import DiaProvider
from app.services.tts_providers.f5_provider import F5Provider
from app.services.tts_providers.fish_speech_provider import FishSpeechProvider
from app.services.tts_providers.qwen3_provider import Qwen3Provider
from app.services.tts_providers.vibevoice_provider import VibeVoiceProvider

logger = structlog.get_logger(__name__)


class TTSProviderFactory:
    """
    Factory for creating TTS provider instances

    Supports:
    - VibeVoice (self-hosted, 7B model)
    - ElevenLabs (cloud, high quality)
    - OpenAI (cloud, GPT-4 TTS)
    - Azure (cloud, enterprise)

    Example:
        # Create VibeVoice provider
        config = {
            "api_url": "http://localhost:5055",
            "model_version": "7b"
        }
        provider = TTSProviderFactory.create_provider("vibevoice", config)
        result = await provider.generate_audio(text, voice_files)

        # Or from podcast model
        podcast = await session.get(Podcast, podcast_id)
        provider = TTSProviderFactory.from_podcast(podcast)
    """

    # Registry of available providers
    _PROVIDERS = {
        "vibevoice": VibeVoiceProvider,
        "chatterbox": ChatterboxProvider,
        "chatterbox_turbo": ChatterboxTurboProvider,
        "dia": DiaProvider,
        "f5": F5Provider,
        "fish_speech": FishSpeechProvider,
        "qwen3": Qwen3Provider,
        # Future providers (DD-F007 Phase 3):
        # "elevenlabs": ElevenLabsProvider,
        # "openai": OpenAIProvider,
        # "azure": AzureTTSProvider,
        # "custom": CustomTTSProvider,
    }

    @staticmethod
    def create_provider(
        provider_name: str,
        config: dict[str, Any],
    ) -> TTSProvider:
        """
        Create TTS provider instance

        Args:
            provider_name: Provider identifier (e.g., "vibevoice", "elevenlabs")
            config: Provider-specific configuration dictionary

        Returns:
            Configured TTS provider instance

        Raises:
            TTSProviderError: If provider not found or config invalid

        Example:
            config = {"api_url": "http://localhost:5055"}
            provider = TTSProviderFactory.create_provider("vibevoice", config)
        """
        provider_name = provider_name.lower().strip()

        # Check if provider is registered
        if provider_name not in TTSProviderFactory._PROVIDERS:
            available = ", ".join(TTSProviderFactory._PROVIDERS.keys())
            raise TTSProviderError(
                f"Unknown TTS provider '{provider_name}'. Available providers: {available}"
            )

        # Get provider class
        provider_class = TTSProviderFactory._PROVIDERS[provider_name]

        try:
            # Instantiate provider with config
            provider = provider_class(config)

            logger.info(
                "tts_provider_created",
                provider=provider_name,
                config_keys=list(config.keys()),
            )

            return cast(TTSProvider, provider)

        except Exception as e:
            logger.error(
                "tts_provider_creation_failed",
                provider=provider_name,
                error=str(e),
                error_type=type(e).__name__,
            )
            raise TTSProviderError(f"Failed to create {provider_name} provider: {str(e)}") from e

    @staticmethod
    def from_podcast(podcast: "Podcast") -> TTSProvider:
        """
        Create TTS provider from Podcast model instance

        Uses podcast's tts_provider, tts_model_version, and tts_provider_config
        columns (added in DD-F007 Phase 3 migration).

        Args:
            podcast: Podcast model instance with TTS configuration

        Returns:
            Configured TTS provider for this podcast

        Raises:
            TTSProviderError: If provider config is invalid

        Example:
            podcast = await session.get(Podcast, podcast_id)
            provider = TTSProviderFactory.from_podcast(podcast)
            result = await provider.generate_audio(...)
        """
        # Get provider name (default: vibevoice)
        provider_name = getattr(podcast, "tts_provider", "vibevoice")

        # Get provider config (JSONB column)
        provider_config = getattr(podcast, "tts_provider_config", None) or {}

        # Get model version
        model_version = getattr(podcast, "tts_model_version", None)

        # Build provider-specific config
        if provider_name == "vibevoice":
            # VibeVoice requires api_url
            config = {
                "api_url": provider_config.get("api_url", "http://localhost:5055"),
                "model_version": model_version or "7b",
                "max_retries": provider_config.get("max_retries", 3),
                "timeout": provider_config.get("timeout", 300),
                "poll_interval": provider_config.get("poll_interval", 5),
                "job_timeout": provider_config.get("job_timeout", 300),
            }

        elif provider_name == "elevenlabs":
            # ElevenLabs requires API key
            config = {
                "api_key": provider_config.get("api_key", ""),
                "model_id": model_version or "eleven_monolingual_v1",
                "stability": provider_config.get("stability", 0.5),
                "similarity_boost": provider_config.get("similarity_boost", 0.75),
            }

        elif provider_name == "openai":
            # OpenAI requires API key
            config = {
                "api_key": provider_config.get("api_key", ""),
                "model": model_version or "tts-1",
                "voice": provider_config.get("voice", "alloy"),
            }

        elif provider_name == "azure":
            # Azure requires subscription key and region
            config = {
                "subscription_key": provider_config.get("subscription_key", ""),
                "region": provider_config.get("region", "eastus"),
                "voice_name": provider_config.get("voice_name", "en-US-AriaNeural"),
            }

        elif provider_name == "chatterbox":
            # Chatterbox is async job-based, minimal config needed
            config = {
                "service_url": provider_config.get("service_url"),
            }

        elif provider_name == "chatterbox_turbo":
            # Chatterbox Turbo is async job-based, minimal config needed
            # Note: Turbo is 6x faster but English-only
            config = {
                "service_url": provider_config.get("service_url"),
            }

        elif provider_name == "f5":
            # F5-TTS is async job-based with flow matching
            # Note: ~0.15 RTF (3x faster than Chatterbox), multilingual
            config = {
                "service_url": provider_config.get("service_url"),
                "nfe_step": provider_config.get("nfe_step", 32),
                "cfg_strength": provider_config.get("cfg_strength", 2.0),
            }

        elif provider_name == "fish_speech":
            # Fish Speech 1.5 is async job-based with Dual-AR architecture
            # Note: ~0.07-0.14 RTF (4-7x faster than Chatterbox), 13 languages
            # #1 on TTS Arena (open-source)
            config = {
                "service_url": provider_config.get("service_url"),
                "compile": provider_config.get("compile", False),
                "top_p": provider_config.get("top_p", 0.7),
                "temperature": provider_config.get("temperature", 0.7),
            }

        elif provider_name == "dia":
            # Dia 1.6B is async job-based with native multi-speaker dialogue
            # Note: ~0.4-0.5 RTF, native [S1]/[S2] speaker tags
            # Non-verbal expressions: (laughs), (sighs), (coughs), etc.
            config = {
                "service_url": provider_config.get("service_url"),
                "temperature": provider_config.get("temperature", 1.8),
                "top_p": provider_config.get("top_p", 0.90),
                "top_k": provider_config.get("top_k", 45),
                "guidance_scale": provider_config.get("guidance_scale", 3.0),
            }

        elif provider_name == "qwen3":
            # Qwen3-TTS is async job-based with instruction control
            # Note: 10 languages, 9 preset speakers, 97ms latency
            # Natural language instruction control for emotion/tone
            config = {
                "service_url": provider_config.get("service_url"),
                "model_variant": provider_config.get("model_variant", "1.7B-CustomVoice"),
                "default_speaker": provider_config.get("default_speaker", "Ryan"),
            }

        else:
            # Custom provider - use config as-is
            config = provider_config

        logger.info(
            "tts_provider_created_from_podcast",
            podcast_id=podcast.podcast_id,
            provider=provider_name,
            model_version=model_version,
        )

        return TTSProviderFactory.create_provider(provider_name, config)

    @staticmethod
    def get_available_providers() -> list[str]:
        """
        Get list of available TTS provider names

        Returns:
            List of provider identifiers
        """
        return list(TTSProviderFactory._PROVIDERS.keys())

    @staticmethod
    def register_provider(
        name: str,
        provider_class: type[TTSProvider],
    ) -> None:
        """
        Register a custom TTS provider

        Allows plugins/extensions to add new providers at runtime.

        Args:
            name: Provider identifier (lowercase)
            provider_class: Provider class (must inherit from TTSProvider)

        Raises:
            TypeError: If provider_class doesn't inherit from TTSProvider
            ValueError: If name is already registered

        Example:
            class MyCustomProvider(TTSProvider):
                ...

            TTSProviderFactory.register_provider("mycustom", MyCustomProvider)
        """
        name = name.lower().strip()

        # Validate provider class
        if not issubclass(provider_class, TTSProvider):
            raise TypeError(
                f"Provider class must inherit from TTSProvider, got {provider_class.__name__}"
            )

        # Check for name collision
        if name in TTSProviderFactory._PROVIDERS:
            raise ValueError(f"Provider '{name}' is already registered")

        TTSProviderFactory._PROVIDERS[name] = provider_class

        logger.info(
            "tts_provider_registered",
            name=name,
            class_name=provider_class.__name__,
        )
