"""
Unit tests for VibeVoice TTS Provider (F090 Phase 3).

Tests the VibeVoiceProvider stub implementation that delegates to VibeVoiceClient.
"""

import io
import struct
import wave

import pytest
from unittest.mock import AsyncMock, MagicMock, Mock

from app.services.tts_providers.vibevoice_provider import VibeVoiceProvider
from app.services.tts_providers.base import TTSProviderError


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def valid_config():
    """Create valid provider configuration."""
    return {
        "model_version": "7b",
        "poll_interval": 5,
        "job_timeout": 300,
    }


@pytest.fixture
def minimal_config():
    """Create minimal provider configuration."""
    return {}


@pytest.fixture
def provider(valid_config):
    """Create VibeVoiceProvider instance."""
    return VibeVoiceProvider(valid_config)


@pytest.fixture
def mock_db():
    """Create mock database session."""
    return AsyncMock()


@pytest.fixture
def valid_wav_audio():
    """
    Create valid WAV audio data.

    Creates a 1-second WAV file at 44.1kHz, 16-bit, mono.
    """
    sample_rate = 44100
    duration_seconds = 1.0
    num_samples = int(sample_rate * duration_seconds)

    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, "wb") as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)

        for i in range(num_samples):
            value = int(32767 * 0.3 * (i % 100) / 100)
            wav_file.writeframes(struct.pack("<h", value))

    return wav_buffer.getvalue()


@pytest.fixture
def empty_wav_audio():
    """Create WAV file with no audio frames."""
    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(44100)

    return wav_buffer.getvalue()


# ============================================================================
# Test Initialization
# ============================================================================


class TestVibeVoiceProviderInitialization:
    """Test provider initialization with various configurations."""

    def test_init_with_valid_config(self, valid_config):
        """Should initialize provider with valid configuration."""
        provider = VibeVoiceProvider(valid_config)

        assert provider.model_version == "7b"
        assert provider._max_speakers == 4
        assert provider.client is not None
        assert provider.config == valid_config

    def test_init_with_minimal_config(self, minimal_config):
        """Should initialize provider with minimal configuration (defaults)."""
        provider = VibeVoiceProvider(minimal_config)

        assert provider.model_version == "7b"  # Default
        assert provider._max_speakers == 4
        assert provider.client is not None

    def test_init_creates_vibevoice_client(self, valid_config):
        """Should create VibeVoiceClient with config values."""
        from app.services.vibevoice_client import VibeVoiceClient

        provider = VibeVoiceProvider(valid_config)

        assert isinstance(provider.client, VibeVoiceClient)
        assert provider.client.poll_interval == 5
        # job_timeout is now mapped to processing_timeout in the refactored implementation
        assert provider.client._processing_timeout == 300


# ============================================================================
# Test generate_audio (stub - raises NotImplementedError)
# ============================================================================


class TestGenerateAudio:
    """Test audio generation stub behavior."""

    @pytest.mark.asyncio
    async def test_generate_audio_raises_not_implemented(self, provider):
        """
        GIVEN VibeVoiceProvider
        WHEN generate_audio is called
        THEN raises NotImplementedError with guidance
        """
        with pytest.raises(
            NotImplementedError,
            match="Use submit_tts_job.*poll_tts_job.*wait_for_tts_job_completion",
        ):
            await provider.generate_audio(
                text="Hello world",
                voice_files=["/path/to/voice1.wav"],
                language="en",
                num_speakers=1,
            )

    @pytest.mark.asyncio
    async def test_generate_audio_stub_ignores_parameters(self, provider):
        """
        GIVEN VibeVoiceProvider
        WHEN generate_audio called with any params
        THEN still raises NotImplementedError (doesn't validate params)
        """
        with pytest.raises(NotImplementedError):
            await provider.generate_audio(
                text="",  # Empty - would fail validation in old impl
                voice_files=[],  # Empty - would fail validation
                language="xx",
                num_speakers=999,  # Exceeds max
            )


# ============================================================================
# Test submit_tts_job (delegates to client)
# ============================================================================


class TestSubmitTTSJob:
    """Test TTS job submission via database."""

    @pytest.mark.asyncio
    async def test_submit_job_delegates_to_client(self, provider, mock_db):
        """
        GIVEN VibeVoiceProvider with mocked client
        WHEN submit_tts_job is called
        THEN delegates to client.submit_tts_job
        """
        provider.client = AsyncMock()
        provider.client.submit_tts_job.return_value = 123

        job_id = await provider.submit_tts_job(
            db=mock_db,
            segment_id=1,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language="en",
        )

        assert job_id == 123
        provider.client.submit_tts_job.assert_called_once_with(
            db=mock_db,
            segment_id=1,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language="en",
        )

    @pytest.mark.asyncio
    async def test_submit_job_passes_all_params(self, provider, mock_db):
        """
        GIVEN VibeVoiceProvider
        WHEN submit_tts_job called with multi-speaker params
        THEN all params passed to client
        """
        provider.client = AsyncMock()
        provider.client.submit_tts_job.return_value = 456

        await provider.submit_tts_job(
            db=mock_db,
            segment_id=100,
            script_text="Speaker 0: Hi\nSpeaker 1: Hello",
            voice_files=["voice1.wav", "voice2.wav"],
            num_speakers=2,
            language="es",
        )

        call_kwargs = provider.client.submit_tts_job.call_args[1]
        assert call_kwargs["segment_id"] == 100
        assert call_kwargs["num_speakers"] == 2
        assert call_kwargs["language"] == "es"


# ============================================================================
# Test poll_tts_job (delegates to client)
# ============================================================================


class TestPollTTSJob:
    """Test TTS job polling via database."""

    @pytest.mark.asyncio
    async def test_poll_job_delegates_to_client(self, provider, mock_db):
        """
        GIVEN VibeVoiceProvider
        WHEN poll_tts_job is called
        THEN delegates to client.poll_tts_job
        """
        provider.client = AsyncMock()
        provider.client.poll_tts_job.return_value = {
            "job_id": 123,
            "status": "pending",
        }

        result = await provider.poll_tts_job(mock_db, 123)

        assert result["job_id"] == 123
        assert result["status"] == "pending"
        provider.client.poll_tts_job.assert_called_once_with(mock_db, 123)


# ============================================================================
# Test wait_for_tts_job_completion (delegates to client)
# ============================================================================


class TestWaitForTTSJobCompletion:
    """Test waiting for TTS job completion."""

    @pytest.mark.asyncio
    async def test_wait_delegates_to_client(self, provider, mock_db):
        """
        GIVEN VibeVoiceProvider
        WHEN wait_for_tts_job_completion is called
        THEN delegates to client and returns audio path
        """
        provider.client = AsyncMock()
        provider.client.wait_for_tts_job_completion.return_value = "/output/job_123.mp3"

        path = await provider.wait_for_tts_job_completion(mock_db, 123)

        assert path == "/output/job_123.mp3"
        provider.client.wait_for_tts_job_completion.assert_called_once_with(
            mock_db, 123, progress_callback=None
        )

    @pytest.mark.asyncio
    async def test_wait_passes_progress_callback(self, provider, mock_db):
        """
        GIVEN VibeVoiceProvider
        WHEN wait_for_tts_job_completion called with callback
        THEN callback passed to client
        """
        provider.client = AsyncMock()
        provider.client.wait_for_tts_job_completion.return_value = "/output/job_123.mp3"

        callback = Mock()
        await provider.wait_for_tts_job_completion(mock_db, 123, progress_callback=callback)

        call_kwargs = provider.client.wait_for_tts_job_completion.call_args[1]
        assert call_kwargs["progress_callback"] == callback


# ============================================================================
# Test validate_audio
# ============================================================================


class TestValidateAudio:
    """Test audio validation functionality."""

    @pytest.mark.asyncio
    async def test_validate_audio_valid_wav(self, provider, valid_wav_audio):
        """Should return True for valid WAV audio."""
        is_valid = await provider.validate_audio(valid_wav_audio)
        assert is_valid is True

    @pytest.mark.asyncio
    async def test_validate_audio_empty_bytes(self, provider):
        """Should return False for empty audio data."""
        is_valid = await provider.validate_audio(b"")
        assert is_valid is False

    @pytest.mark.asyncio
    async def test_validate_audio_too_short(self, provider):
        """Should return False for audio shorter than WAV header (44 bytes)."""
        is_valid = await provider.validate_audio(b"RIFF" + b"0" * 30)
        assert is_valid is False

    @pytest.mark.asyncio
    async def test_validate_audio_no_frames(self, provider, empty_wav_audio):
        """Should return False for WAV with no audio frames."""
        is_valid = await provider.validate_audio(empty_wav_audio)
        assert is_valid is False

    @pytest.mark.asyncio
    async def test_validate_audio_invalid_wav_format(self, provider):
        """Should return False for invalid WAV format."""
        invalid_wav = b"NOT A WAV FILE" + b"0" * 100
        is_valid = await provider.validate_audio(invalid_wav)
        assert is_valid is False

    @pytest.mark.asyncio
    async def test_validate_audio_duration_match(self, provider, valid_wav_audio):
        """Should return True when duration matches expected within tolerance."""
        is_valid = await provider.validate_audio(
            valid_wav_audio, expected_duration_seconds=1.0
        )
        assert is_valid is True

    @pytest.mark.asyncio
    async def test_validate_audio_duration_mismatch(self, provider, valid_wav_audio):
        """Should return False when duration exceeds 10% tolerance."""
        is_valid = await provider.validate_audio(
            valid_wav_audio, expected_duration_seconds=2.0
        )
        assert is_valid is False

    @pytest.mark.asyncio
    async def test_validate_audio_handles_none(self, provider):
        """Should return False for None input."""
        is_valid = await provider.validate_audio(None)
        assert is_valid is False


# ============================================================================
# Test get_provider_info
# ============================================================================


class TestGetProviderInfo:
    """Test provider information retrieval."""

    @pytest.mark.asyncio
    async def test_get_provider_info_returns_metadata(self, provider):
        """Should return correct provider metadata."""
        info = await provider.get_provider_info()

        assert info["name"] == "vibevoice"
        assert info["version"] == "7b"
        assert info["max_speakers"] == 4
        assert "en" in info["supported_languages"]
        assert "multi_speaker" in info["features"]
        assert "voice_cloning" in info["features"]
        assert "async_job" in info["features"]
        assert info["model_size"] == "7B parameters"

    @pytest.mark.asyncio
    async def test_get_provider_info_supported_languages(self, provider):
        """Should include all supported languages."""
        info = await provider.get_provider_info()

        expected = ["en", "es", "fr", "de", "it", "pt", "zh", "ja", "ko"]
        for lang in expected:
            assert lang in info["supported_languages"]


# ============================================================================
# Test Properties
# ============================================================================


class TestProviderProperties:
    """Test provider properties."""

    def test_provider_name_property(self, provider):
        """Should return correct provider name."""
        assert provider.provider_name == "vibevoice"

    def test_max_speakers_supported_property(self, provider):
        """Should return max speakers supported."""
        assert provider.max_speakers_supported == 4


# ============================================================================
# Test _get_audio_metadata (private method)
# ============================================================================


class TestGetAudioMetadata:
    """Test audio metadata extraction."""

    def test_get_audio_metadata_valid_wav(self, provider, valid_wav_audio):
        """Should extract duration and file size from valid WAV."""
        duration, file_size = provider._get_audio_metadata(valid_wav_audio)

        assert duration > 0
        assert duration == pytest.approx(1.0, abs=0.1)
        assert file_size == len(valid_wav_audio)

    def test_get_audio_metadata_fallback_on_parse_error(self, provider):
        """Should use fallback estimation when WAV parsing fails."""
        invalid_wav = b"NOT A WAV" + b"0" * 1000
        file_size = len(invalid_wav)

        duration, returned_size = provider._get_audio_metadata(invalid_wav)

        assert returned_size == file_size
        expected_duration = file_size / 88200.0
        assert duration == pytest.approx(expected_duration, abs=0.001)
