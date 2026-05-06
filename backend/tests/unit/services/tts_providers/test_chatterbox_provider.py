"""
Unit tests for ChatterboxProvider.

TDD: Write tests FIRST, then implement to make them pass.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.tts_providers.base import TTSProviderError
from app.services.tts_providers.chatterbox_provider import ChatterboxProvider


class TestChatterboxProvider:
    """Tests for ChatterboxProvider class."""

    def test_init_default_config(self):
        """Test initialization with default config."""
        provider = ChatterboxProvider()

        assert provider.service_url is None
        assert provider.provider_name == "chatterbox"

    def test_init_with_service_url(self):
        """Test initialization with service URL."""
        config = {"service_url": "http://localhost:8001"}
        provider = ChatterboxProvider(config)

        assert provider.service_url == "http://localhost:8001"

    def test_provider_name(self):
        """Test provider_name property."""
        provider = ChatterboxProvider()

        assert provider.provider_name == "chatterbox"

    @pytest.mark.asyncio
    async def test_generate_audio_raises_error(self):
        """Test that generate_audio raises TTSProviderError."""
        provider = ChatterboxProvider()

        with pytest.raises(TTSProviderError, match="does not support direct generation"):
            await provider.generate_audio(
                text="Hello world",
                voice_files=["voice.wav"],
                language="en",
            )

    @pytest.mark.asyncio
    async def test_validate_audio_valid_wav(self):
        """Test validate_audio with valid WAV header."""
        provider = ChatterboxProvider()

        # Create minimal valid WAV-like data (RIFF header)
        audio_data = b"RIFF" + b"\x00" * 40

        result = await provider.validate_audio(audio_data)

        assert result is True

    @pytest.mark.asyncio
    async def test_validate_audio_invalid(self):
        """Test validate_audio with invalid data."""
        provider = ChatterboxProvider()

        # Invalid data (no RIFF header)
        audio_data = b"invalid audio data"

        result = await provider.validate_audio(audio_data)

        assert result is False

    @pytest.mark.asyncio
    async def test_validate_audio_too_short(self):
        """Test validate_audio with data too short for WAV."""
        provider = ChatterboxProvider()

        # Too short (less than 44 bytes for WAV header)
        audio_data = b"short"

        result = await provider.validate_audio(audio_data)

        assert result is False

    @pytest.mark.asyncio
    async def test_get_provider_info(self):
        """Test get_provider_info returns expected data."""
        provider = ChatterboxProvider({"service_url": "http://localhost:8001"})

        info = await provider.get_provider_info()

        assert info["name"] == "chatterbox"
        assert info["display_name"] == "Chatterbox Multilingual TTS"
        assert info["max_speakers"] == 4
        assert "en" in info["supported_languages"]
        assert "multi_speaker" in info["features"]
        assert info["sample_rate"] == 24000
        assert info["generation_mode"] == "async_job_queue"
        assert info["service_url"] == "http://localhost:8001"

    @pytest.mark.asyncio
    async def test_health_check_no_url(self):
        """Test health_check without service URL."""
        provider = ChatterboxProvider()

        result = await provider.health_check()

        assert result["healthy"] is None
        assert "No service URL" in result["message"]

    @pytest.mark.asyncio
    async def test_health_check_success(self):
        """Test health_check with successful response."""
        provider = ChatterboxProvider({"service_url": "http://localhost:8001"})

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"status": "healthy"}
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=None)
            mock_client_class.return_value = mock_client

            result = await provider.health_check()

            assert result["healthy"] is True
            assert result["details"]["status"] == "healthy"

    @pytest.mark.asyncio
    async def test_health_check_failure(self):
        """Test health_check with failed response."""
        provider = ChatterboxProvider({"service_url": "http://localhost:8001"})

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_response = MagicMock()
            mock_response.status_code = 503
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=None)
            mock_client_class.return_value = mock_client

            result = await provider.health_check()

            assert result["healthy"] is False
            assert "503" in result["message"]

    @pytest.mark.asyncio
    async def test_health_check_connection_error(self):
        """Test health_check with connection error."""
        provider = ChatterboxProvider({"service_url": "http://localhost:8001"})

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(side_effect=ConnectionError("Connection refused"))
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=None)
            mock_client_class.return_value = mock_client

            result = await provider.health_check()

            assert result["healthy"] is False
            assert "Connection refused" in result["message"]

    def test_supported_languages(self):
        """Test SUPPORTED_LANGUAGES constant."""
        assert "en" in ChatterboxProvider.SUPPORTED_LANGUAGES
        assert "es" in ChatterboxProvider.SUPPORTED_LANGUAGES
        assert "fr" in ChatterboxProvider.SUPPORTED_LANGUAGES
        assert "de" in ChatterboxProvider.SUPPORTED_LANGUAGES
        assert "zh" in ChatterboxProvider.SUPPORTED_LANGUAGES
        assert "ja" in ChatterboxProvider.SUPPORTED_LANGUAGES
        assert len(ChatterboxProvider.SUPPORTED_LANGUAGES) > 20
