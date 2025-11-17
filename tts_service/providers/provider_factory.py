"""
TTS Provider Factory (DD-F007 Phase 3)

Creates and caches TTS provider instances.
"""

from typing import Dict, Optional
import structlog

from .tts_provider import TTSProvider, ProviderError
from .vibevoice_provider import VibeVoiceProvider

logger = structlog.get_logger()


class ProviderFactory:
    """
    Factory for creating TTS provider instances.

    Supports caching to avoid re-initializing providers.
    """

    _cache: Dict[str, TTSProvider] = {}

    @classmethod
    async def create_provider(
        cls,
        provider_name: str,
        config: Optional[Dict] = None,
        use_cache: bool = True
    ) -> TTSProvider:
        """
        Create TTS provider instance.

        Args:
            provider_name: Provider name ("vibevoice", "elevenlabs", etc.)
            config: Provider-specific configuration
            use_cache: Whether to use cached instance (default: True)

        Returns:
            Initialized TTS provider

        Raises:
            ProviderError: If provider creation fails
        """
        config = config or {}

        # Generate cache key
        import hashlib
        import json
        config_str = json.dumps(config, sort_keys=True)
        cache_key = f"{provider_name}:{hashlib.md5(config_str.encode()).hexdigest()}"

        # Check cache
        if use_cache and cache_key in cls._cache:
            provider = cls._cache[cache_key]
            if provider.is_initialized():
                logger.debug("provider_cache_hit", provider=provider_name)
                return provider

        # Create new provider
        provider = await cls._create_new_provider(provider_name, config)

        # Cache it
        if use_cache:
            cls._cache[cache_key] = provider

        return provider

    @classmethod
    async def _create_new_provider(
        cls,
        provider_name: str,
        config: Dict
    ) -> TTSProvider:
        """Create and initialize new provider instance"""

        logger.info("creating_provider", provider=provider_name, config_keys=list(config.keys()))

        # Map provider names to classes
        providers = {
            "vibevoice": VibeVoiceProvider,
            # Future providers:
            # "elevenlabs": ElevenLabsProvider,
            # "openai": OpenAITTSProvider,
            # "azure": AzureTTSProvider,
        }

        provider_class = providers.get(provider_name)

        if not provider_class:
            raise ProviderError(
                f"Unknown provider: {provider_name}. "
                f"Supported: {', '.join(providers.keys())}"
            )

        # Create instance
        provider = provider_class(config)

        # Initialize
        await provider.initialize()

        logger.info("provider_created", provider=provider_name, class_name=provider.name)

        return provider

    @classmethod
    async def create_provider_for_podcast(
        cls,
        podcast_id: int,
        db,
        use_cache: bool = True
    ) -> TTSProvider:
        """
        Create provider for specific podcast based on its configuration.

        Args:
            podcast_id: Podcast ID
            db: Database connection
            use_cache: Whether to use cached instance

        Returns:
            Initialized TTS provider

        Raises:
            ProviderError: If provider creation fails
        """
        # Fetch podcast configuration
        row = await db.fetchrow("""
            SELECT tts_provider, tts_model_version, tts_provider_config
            FROM podcasts
            WHERE podcast_id = $1
        """, podcast_id)

        if not row:
            raise ProviderError(f"Podcast {podcast_id} not found")

        provider_name = row["tts_provider"] or "vibevoice"
        model_version = row["tts_model_version"]
        provider_config = row["tts_provider_config"] or {}

        # Build config
        config = {
            "model_version": model_version,
            **provider_config
        }

        # Add default paths for VibeVoice
        if provider_name == "vibevoice":
            from tts_service.config.settings import get_settings
            settings = get_settings()

            config.setdefault("models_dir", str(settings.MODELS_DIR))
            config.setdefault("voices_dir", str(settings.VOICES_DIR))
            config.setdefault("inference_steps", settings.INFERENCE_STEPS)

        logger.info(
            "creating_provider_for_podcast",
            podcast_id=podcast_id,
            provider=provider_name,
            model_version=model_version
        )

        return await cls.create_provider(provider_name, config, use_cache)

    @classmethod
    def clear_cache(cls):
        """Clear provider cache (for testing)"""
        cls._cache.clear()
        logger.info("provider_cache_cleared")
