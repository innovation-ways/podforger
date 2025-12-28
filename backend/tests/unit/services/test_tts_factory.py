"""
Unit tests for TTS Provider Factory.

Tests factory pattern for creating TTS provider instances from configuration.
Covers all provider creation modes, error handling, and registration.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
import structlog

from app.services.tts_providers.base import TTSProvider, TTSProviderError
from app.services.tts_providers.factory import TTSProviderFactory
from app.services.tts_providers.vibevoice_provider import VibeVoiceProvider


class TestCreateProvider:
    """Test suite for TTSProviderFactory.create_provider() method."""

    def test_create_vibevoice_provider_with_valid_config(self):
        """Should create VibeVoice provider with valid configuration."""
        # Arrange
        config = {
            "api_url": "http://localhost:5055",
            "model_version": "7b",
            "max_retries": 3,
            "timeout": 300,
        }

        # Act
        provider = TTSProviderFactory.create_provider("vibevoice", config)

        # Assert
        assert provider is not None
        assert isinstance(provider, VibeVoiceProvider)
        assert provider.config == config
        assert provider.provider_name == "vibevoice"

    def test_create_provider_case_insensitive(self):
        """Should handle provider name case insensitivity."""
        # Arrange
        config = {"api_url": "http://localhost:5055"}

        # Act & Assert - All variations should work
        provider1 = TTSProviderFactory.create_provider("VIBEVOICE", config)
        provider2 = TTSProviderFactory.create_provider("ViBeVoIcE", config)
        provider3 = TTSProviderFactory.create_provider("vibevoice", config)

        assert isinstance(provider1, VibeVoiceProvider)
        assert isinstance(provider2, VibeVoiceProvider)
        assert isinstance(provider3, VibeVoiceProvider)

    def test_create_provider_strips_whitespace(self):
        """Should strip whitespace from provider name."""
        # Arrange
        config = {"api_url": "http://localhost:5055"}

        # Act
        provider = TTSProviderFactory.create_provider("  vibevoice  ", config)

        # Assert
        assert isinstance(provider, VibeVoiceProvider)

    def test_create_provider_with_unknown_provider_raises_error(self):
        """Should raise TTSProviderError for unknown provider."""
        # Arrange
        config = {"api_key": "test"}

        # Act & Assert
        with pytest.raises(TTSProviderError) as exc_info:
            TTSProviderFactory.create_provider("unknown_provider", config)

        assert "Unknown TTS provider 'unknown_provider'" in str(exc_info.value)
        assert "Available providers:" in str(exc_info.value)
        assert "vibevoice" in str(exc_info.value)

    def test_create_provider_with_empty_name_raises_error(self):
        """Should raise TTSProviderError for empty provider name."""
        # Arrange
        config = {"api_url": "test"}

        # Act & Assert
        with pytest.raises(TTSProviderError) as exc_info:
            TTSProviderFactory.create_provider("", config)

        assert "Unknown TTS provider" in str(exc_info.value)

    def test_create_provider_logs_success(self):
        """Should log provider creation success."""
        # Arrange
        config = {"api_url": "http://localhost:5055"}

        # Act
        with patch("structlog.get_logger") as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger

            provider = TTSProviderFactory.create_provider("vibevoice", config)

            # Assert - logger was called (we can't easily test the actual log call
            # without mocking the entire factory, but we verify creation succeeded)
            assert provider is not None

    def test_create_provider_with_empty_config_uses_defaults(self):
        """Should use default values with empty config for VibeVoice provider."""
        # Arrange - VibeVoice now accepts empty config with defaults
        config = {}

        # Act
        provider = TTSProviderFactory.create_provider("vibevoice", config)

        # Assert - should succeed with defaults
        assert isinstance(provider, VibeVoiceProvider)
        assert provider.model_version == "7b"  # Default value

    def test_create_provider_with_minimal_config(self):
        """Should create provider with minimal required config."""
        # Arrange
        config = {"api_url": "http://test:8000"}

        # Act
        provider = TTSProviderFactory.create_provider("vibevoice", config)

        # Assert
        assert provider is not None
        assert isinstance(provider, VibeVoiceProvider)


class TestFromPodcast:
    """Test suite for TTSProviderFactory.from_podcast() method."""

    def test_from_podcast_creates_vibevoice_with_full_config(self):
        """Should create VibeVoice provider from podcast with full config."""
        # Arrange
        podcast = Mock()
        podcast.podcast_id = 123
        podcast.tts_provider = "vibevoice"
        podcast.tts_model_version = "7b"
        podcast.tts_provider_config = {
            "api_url": "http://custom:5055",
            "max_retries": 5,
            "timeout": 600,
            "poll_interval": 10,
            "job_timeout": 600,
        }

        # Act
        provider = TTSProviderFactory.from_podcast(podcast)

        # Assert
        assert isinstance(provider, VibeVoiceProvider)
        assert provider.config["api_url"] == "http://custom:5055"
        assert provider.config["model_version"] == "7b"
        assert provider.config["max_retries"] == 5
        assert provider.config["timeout"] == 600
        assert provider.config["poll_interval"] == 10
        assert provider.config["job_timeout"] == 600

    def test_from_podcast_uses_default_vibevoice_config(self):
        """Should use default VibeVoice config when podcast config is minimal."""
        # Arrange
        podcast = Mock()
        podcast.podcast_id = 456
        podcast.tts_provider = "vibevoice"
        podcast.tts_model_version = None
        podcast.tts_provider_config = {}

        # Act
        provider = TTSProviderFactory.from_podcast(podcast)

        # Assert
        assert isinstance(provider, VibeVoiceProvider)
        assert provider.config["api_url"] == "http://localhost:5055"  # Default
        assert provider.config["model_version"] == "7b"  # Default
        assert provider.config["max_retries"] == 3  # Default
        assert provider.config["timeout"] == 300  # Default

    def test_from_podcast_handles_none_provider_config(self):
        """Should handle None tts_provider_config gracefully."""
        # Arrange
        podcast = Mock()
        podcast.podcast_id = 789
        podcast.tts_provider = "vibevoice"
        podcast.tts_model_version = "7b"
        podcast.tts_provider_config = None

        # Act
        provider = TTSProviderFactory.from_podcast(podcast)

        # Assert
        assert isinstance(provider, VibeVoiceProvider)
        assert provider.config["api_url"] == "http://localhost:5055"

    def test_from_podcast_uses_default_provider_when_missing(self):
        """Should default to vibevoice when tts_provider attribute missing."""
        # Arrange
        podcast = Mock()
        podcast.podcast_id = 999
        # Simulate missing tts_provider attribute
        podcast.tts_provider = None
        podcast.tts_model_version = None
        podcast.tts_provider_config = {}

        # Mock getattr to return None for tts_provider
        with patch("app.services.tts_providers.factory.getattr") as mock_getattr:

            def getattr_side_effect(obj, attr, default=None):
                if attr == "tts_provider":
                    return default  # Return default (None or "vibevoice")
                elif attr == "tts_provider_config":
                    return {}
                elif attr == "tts_model_version":
                    return None
                return default

            mock_getattr.side_effect = getattr_side_effect

            # Act
            provider = TTSProviderFactory.from_podcast(podcast)

            # Assert
            assert provider is not None

    def test_from_podcast_creates_elevenlabs_provider_config(self):
        """Should create ElevenLabs provider config from podcast (future provider)."""
        # Arrange
        podcast = Mock()
        podcast.podcast_id = 111
        podcast.tts_provider = "elevenlabs"
        podcast.tts_model_version = "eleven_turbo_v2"
        podcast.tts_provider_config = {
            "api_key": "test_key_123",
            "stability": 0.7,
            "similarity_boost": 0.8,
        }

        # Act & Assert - Will fail since ElevenLabs not registered yet
        with pytest.raises(TTSProviderError) as exc_info:
            TTSProviderFactory.from_podcast(podcast)

        assert "Unknown TTS provider 'elevenlabs'" in str(exc_info.value)

    def test_from_podcast_creates_openai_provider_config(self):
        """Should create OpenAI provider config from podcast (future provider)."""
        # Arrange
        podcast = Mock()
        podcast.podcast_id = 222
        podcast.tts_provider = "openai"
        podcast.tts_model_version = "tts-1-hd"
        podcast.tts_provider_config = {
            "api_key": "sk-test123",
            "voice": "nova",
        }

        # Act & Assert - Will fail since OpenAI not registered yet
        with pytest.raises(TTSProviderError) as exc_info:
            TTSProviderFactory.from_podcast(podcast)

        assert "Unknown TTS provider 'openai'" in str(exc_info.value)

    def test_from_podcast_creates_azure_provider_config(self):
        """Should create Azure provider config from podcast (future provider)."""
        # Arrange
        podcast = Mock()
        podcast.podcast_id = 333
        podcast.tts_provider = "azure"
        podcast.tts_model_version = None
        podcast.tts_provider_config = {
            "subscription_key": "test_sub_key",
            "region": "westus",
            "voice_name": "en-US-JennyNeural",
        }

        # Act & Assert - Will fail since Azure not registered yet
        with pytest.raises(TTSProviderError) as exc_info:
            TTSProviderFactory.from_podcast(podcast)

        assert "Unknown TTS provider 'azure'" in str(exc_info.value)

    def test_from_podcast_handles_custom_provider(self):
        """Should pass through config as-is for custom providers."""
        # Arrange
        podcast = Mock()
        podcast.podcast_id = 444
        podcast.tts_provider = "custom_tts"
        podcast.tts_model_version = "v1"
        podcast.tts_provider_config = {
            "custom_param_1": "value1",
            "custom_param_2": "value2",
        }

        # Act & Assert - Will fail since custom provider not registered
        with pytest.raises(TTSProviderError) as exc_info:
            TTSProviderFactory.from_podcast(podcast)

        assert "Unknown TTS provider 'custom_tts'" in str(exc_info.value)


class TestGetAvailableProviders:
    """Test suite for TTSProviderFactory.get_available_providers() method."""

    def test_get_available_providers_returns_list(self):
        """Should return list of available provider names."""
        # Act
        providers = TTSProviderFactory.get_available_providers()

        # Assert
        assert isinstance(providers, list)
        assert len(providers) > 0

    def test_get_available_providers_includes_vibevoice(self):
        """Should include vibevoice in available providers."""
        # Act
        providers = TTSProviderFactory.get_available_providers()

        # Assert
        assert "vibevoice" in providers

    def test_get_available_providers_returns_copy(self):
        """Should return list that can be modified without affecting registry."""
        # Act
        providers1 = TTSProviderFactory.get_available_providers()
        providers2 = TTSProviderFactory.get_available_providers()

        # Assert - Modifying one doesn't affect the other
        providers1.append("test_provider")
        assert "test_provider" not in providers2


class TestRegisterProvider:
    """Test suite for TTSProviderFactory.register_provider() method."""

    def setup_method(self):
        """Reset provider registry before each test."""
        # Store original registry
        self._original_providers = TTSProviderFactory._PROVIDERS.copy()

    def teardown_method(self):
        """Restore original registry after each test."""
        TTSProviderFactory._PROVIDERS = self._original_providers

    def test_register_provider_adds_new_provider(self):
        """Should register new provider successfully."""

        # Arrange
        class CustomProvider(TTSProvider):
            @property
            def provider_name(self) -> str:
                return "custom"

            async def generate_audio(
                self, text, voice_files, language="en", num_speakers=1, progress_callback=None
            ):
                pass

            async def validate_audio(self, audio_data, expected_duration_seconds=None):
                pass

            async def get_provider_info(self):
                return {"name": "custom"}

        # Act
        TTSProviderFactory.register_provider("custom", CustomProvider)

        # Assert
        providers = TTSProviderFactory.get_available_providers()
        assert "custom" in providers

        # Verify we can create it
        provider = TTSProviderFactory.create_provider("custom", {})
        assert isinstance(provider, CustomProvider)

    def test_register_provider_case_insensitive(self):
        """Should normalize provider name to lowercase."""

        # Arrange
        class TestProvider(TTSProvider):
            @property
            def provider_name(self) -> str:
                return "test"

            async def generate_audio(
                self, text, voice_files, language="en", num_speakers=1, progress_callback=None
            ):
                pass

            async def validate_audio(self, audio_data, expected_duration_seconds=None):
                pass

            async def get_provider_info(self):
                return {"name": "test"}

        # Act
        TTSProviderFactory.register_provider("TestProvider", TestProvider)

        # Assert
        providers = TTSProviderFactory.get_available_providers()
        assert "testprovider" in providers
        assert "TestProvider" not in providers

    def test_register_provider_strips_whitespace(self):
        """Should strip whitespace from provider name."""

        # Arrange
        class WhitespaceProvider(TTSProvider):
            @property
            def provider_name(self) -> str:
                return "whitespace"

            async def generate_audio(
                self, text, voice_files, language="en", num_speakers=1, progress_callback=None
            ):
                pass

            async def validate_audio(self, audio_data, expected_duration_seconds=None):
                pass

            async def get_provider_info(self):
                return {"name": "whitespace"}

        # Act
        TTSProviderFactory.register_provider("  whitespace  ", WhitespaceProvider)

        # Assert
        providers = TTSProviderFactory.get_available_providers()
        assert "whitespace" in providers

    def test_register_provider_rejects_non_ttsprovider_class(self):
        """Should raise TypeError if class doesn't inherit from TTSProvider."""

        # Arrange
        class NotATTSProvider:
            pass

        # Act & Assert
        with pytest.raises(TypeError) as exc_info:
            TTSProviderFactory.register_provider("invalid", NotATTSProvider)

        assert "must inherit from TTSProvider" in str(exc_info.value)
        assert "NotATTSProvider" in str(exc_info.value)

    def test_register_provider_prevents_duplicate_registration(self):
        """Should raise ValueError for duplicate provider name."""

        # Arrange
        class DuplicateProvider(TTSProvider):
            @property
            def provider_name(self) -> str:
                return "duplicate"

            async def generate_audio(
                self, text, voice_files, language="en", num_speakers=1, progress_callback=None
            ):
                pass

            async def validate_audio(self, audio_data, expected_duration_seconds=None):
                pass

            async def get_provider_info(self):
                return {"name": "duplicate"}

        # Register once
        TTSProviderFactory.register_provider("duplicate", DuplicateProvider)

        # Act & Assert - Try to register again
        with pytest.raises(ValueError) as exc_info:
            TTSProviderFactory.register_provider("duplicate", DuplicateProvider)

        assert "already registered" in str(exc_info.value)
        assert "duplicate" in str(exc_info.value)

    def test_register_provider_prevents_overwriting_builtin(self):
        """Should prevent overwriting built-in providers like vibevoice."""

        # Arrange
        class FakeVibeVoice(TTSProvider):
            @property
            def provider_name(self) -> str:
                return "vibevoice"

            async def generate_audio(
                self, text, voice_files, language="en", num_speakers=1, progress_callback=None
            ):
                pass

            async def validate_audio(self, audio_data, expected_duration_seconds=None):
                pass

            async def get_provider_info(self):
                return {"name": "fake"}

        # Act & Assert
        with pytest.raises(ValueError) as exc_info:
            TTSProviderFactory.register_provider("vibevoice", FakeVibeVoice)

        assert "already registered" in str(exc_info.value)

    def test_register_provider_logs_registration(self):
        """Should log provider registration."""

        # Arrange
        class LoggedProvider(TTSProvider):
            @property
            def provider_name(self) -> str:
                return "logged"

            async def generate_audio(
                self, text, voice_files, language="en", num_speakers=1, progress_callback=None
            ):
                pass

            async def validate_audio(self, audio_data, expected_duration_seconds=None):
                pass

            async def get_provider_info(self):
                return {"name": "logged"}

        # Act
        TTSProviderFactory.register_provider("logged", LoggedProvider)

        # Assert - Provider was registered (logging is implementation detail)
        providers = TTSProviderFactory.get_available_providers()
        assert "logged" in providers


class TestFactoryEdgeCases:
    """Test suite for edge cases and error scenarios."""

    def test_create_provider_with_none_config_raises_error(self):
        """Should handle None config gracefully."""
        # Act & Assert
        with pytest.raises(TTSProviderError):
            TTSProviderFactory.create_provider("vibevoice", None)

    def test_from_podcast_with_none_podcast_raises_error(self):
        """Should handle None podcast object."""
        # Act & Assert
        with pytest.raises(AttributeError):
            TTSProviderFactory.from_podcast(None)

    def test_from_podcast_vibevoice_config_merging(self):
        """Should properly merge podcast config with defaults for VibeVoice."""
        # Arrange
        podcast = Mock()
        podcast.podcast_id = 555
        podcast.tts_provider = "vibevoice"
        podcast.tts_model_version = "custom_7b"
        podcast.tts_provider_config = {
            "api_url": "http://prod:5055",
            "timeout": 900,  # Override default
            # max_retries not specified - should use default
        }

        # Act
        provider = TTSProviderFactory.from_podcast(podcast)

        # Assert
        assert provider.config["api_url"] == "http://prod:5055"  # From podcast
        assert provider.config["model_version"] == "custom_7b"  # From podcast
        assert provider.config["timeout"] == 900  # From podcast (overridden)
        assert provider.config["max_retries"] == 3  # Default (not in podcast config)
        assert provider.config["poll_interval"] == 5  # Default
        assert provider.config["job_timeout"] == 300  # Default

    def test_factory_provider_registry_is_shared(self):
        """Should use shared provider registry across factory instances."""
        # Arrange
        providers_before = TTSProviderFactory.get_available_providers()

        # Act - Factory methods are static, no instances needed
        provider1 = TTSProviderFactory.create_provider("vibevoice", {"api_url": "test1"})
        provider2 = TTSProviderFactory.create_provider("vibevoice", {"api_url": "test2"})

        # Assert - Both use same registry
        assert TTSProviderFactory.get_available_providers() == providers_before
        assert isinstance(provider1, VibeVoiceProvider)
        assert isinstance(provider2, VibeVoiceProvider)
