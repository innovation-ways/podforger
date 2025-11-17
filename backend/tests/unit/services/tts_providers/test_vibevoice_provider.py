"""
Unit tests for VibeVoice TTS Provider.

Tests the VibeVoiceProvider implementation including audio generation,
validation, and error handling.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
import io
import wave
import struct

from app.services.tts_providers.vibevoice_provider import VibeVoiceProvider
from app.services.tts_providers.base import TTSProviderError, TTSJobResult
from app.services.vibevoice_client import APIError


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def valid_config():
    """Create valid provider configuration."""
    return {
        "api_url": "http://localhost:5055",
        "model_version": "7b",
        "max_retries": 3,
        "timeout": 300,
        "poll_interval": 5,
        "job_timeout": 300,
    }


@pytest.fixture
def minimal_config():
    """Create minimal provider configuration (only api_url)."""
    return {
        "api_url": "http://localhost:5055",
    }


@pytest.fixture
def provider(valid_config):
    """Create VibeVoiceProvider instance with mocked client."""
    provider = VibeVoiceProvider(valid_config)
    # Mock the client to avoid real API calls
    provider.client = AsyncMock()
    return provider


@pytest.fixture
def valid_wav_audio():
    """
    Create valid WAV audio data.

    Creates a 1-second WAV file at 44.1kHz, 16-bit, mono.
    """
    sample_rate = 44100
    duration_seconds = 1.0
    num_samples = int(sample_rate * duration_seconds)

    # Create WAV file in memory
    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, 'wb') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)

        # Generate simple sine wave audio data
        for i in range(num_samples):
            # Simple sine wave at 440 Hz (A4 note)
            value = int(32767 * 0.3 * (i % 100) / 100)  # Simple sawtooth wave
            wav_file.writeframes(struct.pack('<h', value))

    return wav_buffer.getvalue()


@pytest.fixture
def empty_wav_audio():
    """Create WAV file with no audio frames."""
    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, 'wb') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(44100)
        # Don't write any frames

    return wav_buffer.getvalue()


# ============================================================================
# Test Initialization
# ============================================================================

class TestVibeVoiceProviderInitialization:
    """Test provider initialization with various configurations."""

    def test_init_with_valid_config(self, valid_config):
        """Should initialize provider with valid configuration."""
        # Act
        provider = VibeVoiceProvider(valid_config)

        # Assert
        assert provider.model_version == "7b"
        assert provider._max_speakers == 4
        assert provider.client is not None
        assert provider.config == valid_config

    def test_init_with_minimal_config(self, minimal_config):
        """Should initialize provider with minimal configuration (defaults)."""
        # Act
        provider = VibeVoiceProvider(minimal_config)

        # Assert
        assert provider.model_version == "7b"  # Default
        assert provider._max_speakers == 4
        assert provider.client is not None

    def test_init_missing_api_url(self):
        """Should raise ValueError when api_url is missing."""
        # Arrange
        config = {"model_version": "7b"}

        # Act & Assert
        with pytest.raises(ValueError, match="VibeVoice config missing 'api_url'"):
            VibeVoiceProvider(config)

    def test_init_with_custom_model_version(self):
        """Should set custom model version from config."""
        # Arrange
        config = {
            "api_url": "http://localhost:5055",
            "model_version": "14b",
        }

        # Act
        provider = VibeVoiceProvider(config)

        # Assert
        assert provider.model_version == "14b"


# ============================================================================
# Test generate_audio
# ============================================================================

class TestGenerateAudio:
    """Test audio generation functionality."""

    @pytest.mark.asyncio
    async def test_generate_audio_single_speaker_success(
        self, provider, valid_wav_audio
    ):
        """Should generate audio for single speaker successfully."""
        # Arrange
        provider.client.generate_audio = AsyncMock(return_value=valid_wav_audio)
        text = "Hello world, this is a test."
        voice_files = ["/path/to/voice1.wav"]

        # Act
        result = await provider.generate_audio(
            text=text,
            voice_files=voice_files,
            language="en",
            num_speakers=1,
        )

        # Assert
        assert isinstance(result, TTSJobResult)
        assert result.audio_data == valid_wav_audio
        assert result.duration_seconds > 0
        assert result.file_size_bytes == len(valid_wav_audio)
        assert result.provider_metadata["provider"] == "vibevoice"
        assert result.provider_metadata["model_version"] == "7b"
        assert result.provider_metadata["num_speakers"] == 1
        assert result.provider_metadata["language"] == "en"

        # Verify correct client method called
        provider.client.generate_audio.assert_called_once_with(
            text=text,
            voice_file=voice_files[0],
            language="en",
            progress_callback=None,
        )

    @pytest.mark.asyncio
    async def test_generate_audio_multi_speaker_success(
        self, provider, valid_wav_audio
    ):
        """Should generate audio for multiple speakers successfully."""
        # Arrange
        provider.client.generate_audio_multi_speaker = AsyncMock(
            return_value=valid_wav_audio
        )
        text = "Speaker 0: Hello. Speaker 1: Hi there!"
        voice_files = ["/path/to/voice1.wav", "/path/to/voice2.wav"]

        # Act
        result = await provider.generate_audio(
            text=text,
            voice_files=voice_files,
            language="en",
            num_speakers=2,
        )

        # Assert
        assert isinstance(result, TTSJobResult)
        assert result.audio_data == valid_wav_audio
        assert result.provider_metadata["num_speakers"] == 2

        # Verify correct client method called
        provider.client.generate_audio_multi_speaker.assert_called_once_with(
            text=text,
            voice_files=voice_files[:2],  # Only use needed voices
            language="en",
            progress_callback=None,
        )

    @pytest.mark.asyncio
    async def test_generate_audio_with_progress_callback(
        self, provider, valid_wav_audio
    ):
        """Should call progress callback during generation."""
        # Arrange
        provider.client.generate_audio = AsyncMock(return_value=valid_wav_audio)
        progress_callback = Mock()

        # Act
        await provider.generate_audio(
            text="Test text",
            voice_files=["/path/to/voice1.wav"],
            num_speakers=1,
            progress_callback=progress_callback,
        )

        # Assert
        provider.client.generate_audio.assert_called_once()
        call_kwargs = provider.client.generate_audio.call_args[1]
        assert call_kwargs["progress_callback"] == progress_callback

    @pytest.mark.asyncio
    async def test_generate_audio_empty_text(self, provider):
        """Should raise ValueError for empty text."""
        # Act & Assert
        with pytest.raises(ValueError, match="Text cannot be empty"):
            await provider.generate_audio(
                text="",
                voice_files=["/path/to/voice1.wav"],
                num_speakers=1,
            )

    @pytest.mark.asyncio
    async def test_generate_audio_whitespace_only_text(self, provider):
        """Should raise ValueError for whitespace-only text."""
        # Act & Assert
        with pytest.raises(ValueError, match="Text cannot be empty"):
            await provider.generate_audio(
                text="   \n\t  ",
                voice_files=["/path/to/voice1.wav"],
                num_speakers=1,
            )

    @pytest.mark.asyncio
    async def test_generate_audio_no_voice_files(self, provider):
        """Should raise ValueError when no voice files provided."""
        # Act & Assert
        with pytest.raises(ValueError, match="At least one voice file required"):
            await provider.generate_audio(
                text="Hello world",
                voice_files=[],
                num_speakers=1,
            )

    @pytest.mark.asyncio
    async def test_generate_audio_num_speakers_zero(self, provider):
        """Should raise ValueError for num_speakers < 1."""
        # Act & Assert
        with pytest.raises(ValueError, match="num_speakers must be >= 1"):
            await provider.generate_audio(
                text="Hello world",
                voice_files=["/path/to/voice1.wav"],
                num_speakers=0,
            )

    @pytest.mark.asyncio
    async def test_generate_audio_exceeds_max_speakers(self, provider):
        """Should raise ValueError when num_speakers exceeds max supported."""
        # Act & Assert
        with pytest.raises(
            ValueError,
            match=r"num_speakers \(5\) exceeds max supported \(4\)"
        ):
            await provider.generate_audio(
                text="Hello world",
                voice_files=["/path/to/voice1.wav"] * 5,
                num_speakers=5,
            )

    @pytest.mark.asyncio
    async def test_generate_audio_insufficient_voice_files(self, provider):
        """Should raise ValueError when not enough voice files for speakers."""
        # Act & Assert
        with pytest.raises(
            ValueError,
            match=r"Need at least 3 voice files for 3 speakers, got 2"
        ):
            await provider.generate_audio(
                text="Hello world",
                voice_files=["/path/to/voice1.wav", "/path/to/voice2.wav"],
                num_speakers=3,
            )

    @pytest.mark.asyncio
    async def test_generate_audio_api_error(self, provider):
        """Should raise TTSProviderError when VibeVoice API fails."""
        # Arrange
        provider.client.generate_audio = AsyncMock(
            side_effect=APIError("TTS generation failed")
        )

        # Act & Assert
        with pytest.raises(
            TTSProviderError,
            match="VibeVoice generation failed: TTS generation failed"
        ):
            await provider.generate_audio(
                text="Hello world",
                voice_files=["/path/to/voice1.wav"],
                num_speakers=1,
            )

    @pytest.mark.asyncio
    async def test_generate_audio_unexpected_error(self, provider):
        """Should raise TTSProviderError for unexpected exceptions."""
        # Arrange
        provider.client.generate_audio = AsyncMock(
            side_effect=RuntimeError("Unexpected error")
        )

        # Act & Assert
        with pytest.raises(
            TTSProviderError,
            match="Unexpected error: Unexpected error"
        ):
            await provider.generate_audio(
                text="Hello world",
                voice_files=["/path/to/voice1.wav"],
                num_speakers=1,
            )

    @pytest.mark.asyncio
    async def test_generate_audio_uses_correct_language(
        self, provider, valid_wav_audio
    ):
        """Should pass language parameter to client correctly."""
        # Arrange
        provider.client.generate_audio = AsyncMock(return_value=valid_wav_audio)

        # Act
        await provider.generate_audio(
            text="Hola mundo",
            voice_files=["/path/to/voice1.wav"],
            language="es",
            num_speakers=1,
        )

        # Assert
        call_kwargs = provider.client.generate_audio.call_args[1]
        assert call_kwargs["language"] == "es"


# ============================================================================
# Test validate_audio
# ============================================================================

class TestValidateAudio:
    """Test audio validation functionality."""

    @pytest.mark.asyncio
    async def test_validate_audio_valid_wav(self, provider, valid_wav_audio):
        """Should return True for valid WAV audio."""
        # Act
        is_valid = await provider.validate_audio(valid_wav_audio)

        # Assert
        assert is_valid is True

    @pytest.mark.asyncio
    async def test_validate_audio_empty_bytes(self, provider):
        """Should return False for empty audio data."""
        # Act
        is_valid = await provider.validate_audio(b"")

        # Assert
        assert is_valid is False

    @pytest.mark.asyncio
    async def test_validate_audio_too_short(self, provider):
        """Should return False for audio shorter than WAV header (44 bytes)."""
        # Act
        is_valid = await provider.validate_audio(b"RIFF" + b"0" * 30)

        # Assert
        assert is_valid is False

    @pytest.mark.asyncio
    async def test_validate_audio_no_frames(self, provider, empty_wav_audio):
        """Should return False for WAV with no audio frames."""
        # Act
        is_valid = await provider.validate_audio(empty_wav_audio)

        # Assert
        assert is_valid is False

    @pytest.mark.asyncio
    async def test_validate_audio_invalid_wav_format(self, provider):
        """Should return False for invalid WAV format."""
        # Arrange
        invalid_wav = b"NOT A WAV FILE" + b"0" * 100

        # Act
        is_valid = await provider.validate_audio(invalid_wav)

        # Assert
        assert is_valid is False

    @pytest.mark.asyncio
    async def test_validate_audio_duration_match_within_tolerance(
        self, provider, valid_wav_audio
    ):
        """Should return True when duration matches expected within 10% tolerance."""
        # Arrange
        # valid_wav_audio is 1.0 second
        expected_duration = 1.0

        # Act
        is_valid = await provider.validate_audio(
            valid_wav_audio,
            expected_duration_seconds=expected_duration
        )

        # Assert
        assert is_valid is True

    @pytest.mark.asyncio
    async def test_validate_audio_duration_mismatch_above_tolerance(
        self, provider, valid_wav_audio
    ):
        """Should return False when duration exceeds tolerance."""
        # Arrange
        # valid_wav_audio is 1.0 second, set expected to 2.0 (>10% tolerance)
        expected_duration = 2.0

        # Act
        is_valid = await provider.validate_audio(
            valid_wav_audio,
            expected_duration_seconds=expected_duration
        )

        # Assert
        assert is_valid is False

    @pytest.mark.asyncio
    async def test_validate_audio_duration_mismatch_below_tolerance(
        self, provider, valid_wav_audio
    ):
        """Should return False when duration is too short (below tolerance)."""
        # Arrange
        # valid_wav_audio is 1.0 second, set expected to 0.5 (>10% tolerance)
        expected_duration = 0.5

        # Act
        is_valid = await provider.validate_audio(
            valid_wav_audio,
            expected_duration_seconds=expected_duration
        )

        # Assert
        assert is_valid is False

    @pytest.mark.asyncio
    async def test_validate_audio_duration_at_upper_tolerance(
        self, provider, valid_wav_audio
    ):
        """Should return True when duration is at upper tolerance boundary (10%)."""
        # Arrange
        # valid_wav_audio is 1.0 second, set expected to 0.91 (within 10%)
        expected_duration = 0.91

        # Act
        is_valid = await provider.validate_audio(
            valid_wav_audio,
            expected_duration_seconds=expected_duration
        )

        # Assert
        assert is_valid is True

    @pytest.mark.asyncio
    async def test_validate_audio_handles_exception(self, provider):
        """Should return False when validation raises unexpected exception."""
        # Arrange
        # Use None to trigger TypeError in wave parsing
        invalid_audio = None

        # Act
        is_valid = await provider.validate_audio(invalid_audio)

        # Assert
        assert is_valid is False


# ============================================================================
# Test get_provider_info
# ============================================================================

class TestGetProviderInfo:
    """Test provider information retrieval."""

    @pytest.mark.asyncio
    async def test_get_provider_info_returns_correct_metadata(self, provider):
        """Should return correct provider metadata."""
        # Act
        info = await provider.get_provider_info()

        # Assert
        assert info["name"] == "vibevoice"
        assert info["version"] == "7b"
        assert info["max_speakers"] == 4
        assert "en" in info["supported_languages"]
        assert "multi_speaker" in info["features"]
        assert "voice_cloning" in info["features"]
        assert "low_latency" in info["features"]
        assert "self_hosted" in info["features"]
        assert info["model_size"] == "7B parameters"
        assert info["vram_required_gb"] == 7

    @pytest.mark.asyncio
    async def test_get_provider_info_includes_all_supported_languages(
        self, provider
    ):
        """Should include all supported languages."""
        # Act
        info = await provider.get_provider_info()

        # Assert
        expected_languages = ["en", "es", "fr", "de", "it", "pt", "zh", "ja", "ko"]
        for lang in expected_languages:
            assert lang in info["supported_languages"]


# ============================================================================
# Test Properties
# ============================================================================

class TestProviderProperties:
    """Test provider properties."""

    def test_provider_name_property(self, provider):
        """Should return correct provider name."""
        # Act & Assert
        assert provider.provider_name == "vibevoice"

    def test_max_speakers_supported_property(self, provider):
        """Should return max speakers supported."""
        # Act & Assert
        assert provider.max_speakers_supported == 4


# ============================================================================
# Test _get_audio_metadata (private method)
# ============================================================================

class TestGetAudioMetadata:
    """Test audio metadata extraction."""

    def test_get_audio_metadata_valid_wav(self, provider, valid_wav_audio):
        """Should extract duration and file size from valid WAV."""
        # Act
        duration, file_size = provider._get_audio_metadata(valid_wav_audio)

        # Assert
        assert duration > 0
        assert duration == pytest.approx(1.0, abs=0.1)  # ~1 second
        assert file_size == len(valid_wav_audio)

    def test_get_audio_metadata_fallback_on_parse_error(self, provider):
        """Should use fallback estimation when WAV parsing fails."""
        # Arrange
        invalid_wav = b"NOT A WAV" + b"0" * 1000
        file_size = len(invalid_wav)

        # Act
        duration, returned_size = provider._get_audio_metadata(invalid_wav)

        # Assert
        assert returned_size == file_size
        # Fallback estimation: file_size / 88200.0
        expected_duration = file_size / 88200.0
        assert duration == pytest.approx(expected_duration, abs=0.001)

    def test_get_audio_metadata_zero_frame_rate(self, provider):
        """Should handle zero frame rate gracefully."""
        # Arrange - Create WAV with modified frame rate to 0 (mock scenario)
        # This is edge case protection
        with patch('wave.open') as mock_wave_open:
            mock_wav = Mock()
            mock_wav.getnframes.return_value = 1000
            mock_wav.getframerate.return_value = 0  # Zero frame rate
            mock_wave_open.return_value.__enter__.return_value = mock_wav

            # Act
            duration, file_size = provider._get_audio_metadata(b"fake_audio_data")

            # Assert
            assert duration == 0.0  # Should handle zero frame rate


# ============================================================================
# Test Edge Cases
# ============================================================================

class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    @pytest.mark.asyncio
    async def test_generate_audio_with_max_speakers(
        self, provider, valid_wav_audio
    ):
        """Should handle maximum number of speakers (4)."""
        # Arrange
        provider.client.generate_audio_multi_speaker = AsyncMock(
            return_value=valid_wav_audio
        )
        voice_files = [f"/path/to/voice{i}.wav" for i in range(4)]

        # Act
        result = await provider.generate_audio(
            text="Speaker 0: A. Speaker 1: B. Speaker 2: C. Speaker 3: D.",
            voice_files=voice_files,
            num_speakers=4,
        )

        # Assert
        assert result.provider_metadata["num_speakers"] == 4

    @pytest.mark.asyncio
    async def test_generate_audio_with_extra_voice_files(
        self, provider, valid_wav_audio
    ):
        """Should use only needed voice files when extras provided."""
        # Arrange
        provider.client.generate_audio_multi_speaker = AsyncMock(
            return_value=valid_wav_audio
        )
        # Provide 5 voice files but only need 2
        voice_files = [f"/path/to/voice{i}.wav" for i in range(5)]

        # Act
        await provider.generate_audio(
            text="Speaker 0: Hello. Speaker 1: Hi.",
            voice_files=voice_files,
            num_speakers=2,
        )

        # Assert
        call_kwargs = provider.client.generate_audio_multi_speaker.call_args[1]
        assert len(call_kwargs["voice_files"]) == 2
        assert call_kwargs["voice_files"] == voice_files[:2]

    @pytest.mark.asyncio
    async def test_validate_audio_exact_44_bytes(self, provider):
        """Should handle audio data that is exactly 44 bytes (WAV header size)."""
        # Arrange - 44 bytes is minimum valid WAV
        header_only = b"RIFF" + b"0" * 40

        # Act
        is_valid = await provider.validate_audio(header_only)

        # Assert
        # Should fail because no actual audio frames
        assert is_valid is False
