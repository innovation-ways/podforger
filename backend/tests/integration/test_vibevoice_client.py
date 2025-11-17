"""
Unit tests for VibeVoice TTS API Client

Tests for TTS audio generation with retry logic, error handling, and progress tracking.
"""

import pytest
import httpx
from unittest.mock import Mock, AsyncMock, MagicMock, patch
import asyncio

from app.services.vibevoice_client import VibeVoiceClient, APIError


class TestVibeVoiceClient:
    """Unit tests for VibeVoice TTS API Client"""

    @pytest.mark.asyncio
    async def test_generate_audio_success(self, tmp_path):
        """Test successful audio generation from text"""
        # Create a temporary voice file
        voice_file = tmp_path / "host_voice.wav"
        voice_file.write_bytes(b"fake voice data")

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_response = AsyncMock()
            mock_response.status_code = 200
            mock_response.content = b"WAV audio data"
            # headers.get() should be synchronous, not async
            mock_response.headers = MagicMock()
            mock_response.headers.get.return_value = "application/octet-stream"
            mock_client.post.return_value = mock_response
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client_class.return_value = mock_client

            audio_data = await client.generate_audio(
                text="Hello, this is a test.",
                voice_file=str(voice_file),
                language="en"
            )

            assert audio_data == b"WAV audio data"
            assert mock_client.post.call_count == 1

    @pytest.mark.asyncio
    async def test_generate_audio_long_script(self, tmp_path):
        """Test audio generation for long script (>5 minutes)"""
        voice_file = tmp_path / "host_voice.wav"
        voice_file.write_bytes(b"fake voice data")

        client = VibeVoiceClient(api_url="http://localhost:5000")
        long_script = "This is a test. " * 1000  # ~10 minutes

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_response = AsyncMock()
            mock_response.status_code = 200
            mock_response.content = b"long_audio_data"
            # headers.get() should be synchronous, not async
            mock_response.headers = MagicMock()
            mock_response.headers.get.return_value = "application/octet-stream"
            mock_client.post.return_value = mock_response
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client_class.return_value = mock_client

            audio_data = await client.generate_audio(
                text=long_script,
                voice_file=str(voice_file)
            )

            assert audio_data is not None
            assert len(audio_data) > 0

    @pytest.mark.asyncio
    async def test_generate_audio_with_retry(self, tmp_path):
        """Test retry logic on transient API failures"""
        voice_file = tmp_path / "voice.wav"
        voice_file.write_bytes(b"fake voice data")

        client = VibeVoiceClient(api_url="http://localhost:5000", max_retries=3)

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            # Fail first 2 attempts, succeed on 3rd
            mock_response_success = AsyncMock()
            mock_response_success.status_code = 200
            mock_response_success.content = b"audio_data"
            # headers.get() should be synchronous, not async
            mock_response_success.headers = MagicMock()
            mock_response_success.headers.get.return_value = "application/octet-stream"

            mock_client.post.side_effect = [
                httpx.TimeoutException("timeout"),
                httpx.TimeoutException("timeout"),
                mock_response_success
            ]
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client_class.return_value = mock_client

            audio_data = await client.generate_audio(
                text="Test retry",
                voice_file=str(voice_file)
            )

            assert audio_data == b"audio_data"
            assert mock_client.post.call_count == 3

    @pytest.mark.asyncio
    async def test_generate_audio_invalid_voice_file(self):
        """Test error handling for invalid voice file"""
        client = VibeVoiceClient(api_url="http://localhost:5000")

        with pytest.raises(ValueError, match="Voice file not found"):
            await client.generate_audio(
                text="Test",
                voice_file="nonexistent.wav"
            )

    @pytest.mark.asyncio
    async def test_generate_audio_empty_text(self, tmp_path):
        """Test error handling for empty text"""
        voice_file = tmp_path / "voice.wav"
        voice_file.write_bytes(b"fake voice data")

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with pytest.raises(ValueError, match="Text cannot be empty"):
            await client.generate_audio(
                text="",
                voice_file=str(voice_file)
            )

    @pytest.mark.asyncio
    async def test_generate_audio_with_language_code(self, tmp_path):
        """Test language code is passed to TTS API"""
        voice_file = tmp_path / "voice.wav"
        voice_file.write_bytes(b"fake voice data")

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_response = AsyncMock()
            mock_response.status_code = 200
            mock_response.content = b"audio"
            # headers.get() should be synchronous, not async
            mock_response.headers = MagicMock()
            mock_response.headers.get.return_value = "application/octet-stream"
            mock_client.post.return_value = mock_response
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client_class.return_value = mock_client

            await client.generate_audio(
                text="Bonjour",
                voice_file=str(voice_file),
                language="fr"
            )

            call_data = mock_client.post.call_args[1]["json"]
            assert call_data["language"] == "fr"

    @pytest.mark.asyncio
    async def test_generate_audio_progress_callback(self, tmp_path):
        """Test progress callback during generation"""
        voice_file = tmp_path / "voice.wav"
        voice_file.write_bytes(b"fake voice data")

        client = VibeVoiceClient(api_url="http://localhost:5000")
        progress_values = []

        def progress_callback(progress: int):
            progress_values.append(progress)

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_response = AsyncMock()
            mock_response.status_code = 200
            mock_response.content = b"audio"
            # headers.get() should be synchronous, not async
            mock_response.headers = MagicMock()
            mock_response.headers.get.return_value = "application/octet-stream"
            mock_client.post.return_value = mock_response
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client_class.return_value = mock_client

            await client.generate_audio(
                text="Test progress",
                voice_file=str(voice_file),
                progress_callback=progress_callback
            )

            assert progress_values[0] == 0
            assert progress_values[-1] == 100
            assert len(progress_values) >= 2  # At least start and end

    @pytest.mark.asyncio
    async def test_generate_audio_timeout_handling(self, tmp_path):
        """Test timeout handling for very long generation"""
        voice_file = tmp_path / "voice.wav"
        voice_file.write_bytes(b"fake voice data")

        client = VibeVoiceClient(api_url="http://localhost:5000", timeout=5, max_retries=1)
        long_script = "Test. " * 10000  # Very long script

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post.side_effect = httpx.TimeoutException("Request timeout")
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client_class.return_value = mock_client

            with pytest.raises(httpx.TimeoutException):
                await client.generate_audio(
                    text=long_script,
                    voice_file=str(voice_file)
                )

    @pytest.mark.asyncio
    async def test_generate_audio_api_error_handling(self, tmp_path):
        """Test API error response handling"""
        voice_file = tmp_path / "voice.wav"
        voice_file.write_bytes(b"fake voice data")

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_response = AsyncMock()
            mock_response.status_code = 500
            mock_response.text = '{"error": "Internal server error"}'
            mock_client.post.return_value = mock_response
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client_class.return_value = mock_client

            with pytest.raises(APIError, match="status 500"):
                await client.generate_audio(
                    text="Test",
                    voice_file=str(voice_file)
                )

    @pytest.mark.asyncio
    async def test_generate_audio_concurrent_requests(self, tmp_path):
        """Test concurrent audio generation requests"""
        voice_file = tmp_path / "voice.wav"
        voice_file.write_bytes(b"fake voice data")

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_response = AsyncMock()
            mock_response.status_code = 200
            mock_response.content = b"audio"
            # headers.get() should be synchronous, not async
            mock_response.headers = MagicMock()
            mock_response.headers.get.return_value = "application/octet-stream"
            mock_client.post.return_value = mock_response
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client_class.return_value = mock_client

            tasks = [
                client.generate_audio(f"Text {i}", str(voice_file))
                for i in range(5)
            ]

            results = await asyncio.gather(*tasks)

            assert len(results) == 5
            assert all(audio is not None for audio in results)
