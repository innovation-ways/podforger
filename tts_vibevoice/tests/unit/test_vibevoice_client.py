"""
Unit tests for VibeVoiceClient.

TDD: Write tests FIRST, then implement to make them pass.
"""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pytest


class TestVibeVoiceClient:
    """Tests for VibeVoiceClient class."""

    def test_client_initialization(self, temp_models_dir, temp_voices_dir):
        """Test client initializes with correct attributes."""
        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(
            models_dir=temp_models_dir,
            voices_dir=temp_voices_dir,
            inference_steps=8,
            device="cuda",
        )

        assert client.models_dir == temp_models_dir
        assert client.voices_dir == temp_voices_dir
        assert client.inference_steps == 8
        assert client.device == "cuda"
        assert client.is_initialized is False
        assert client.model is None
        assert client.processor is None

    def test_sample_rate_constant(self, temp_models_dir, temp_voices_dir):
        """Test SAMPLE_RATE is set to VibeVoice native rate."""
        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        assert VibeVoiceClient.SAMPLE_RATE == 24000

    def test_device_fallback_when_cuda_unavailable(self, temp_models_dir, temp_voices_dir):
        """Test device defaults to cuda but can be set to cpu."""
        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(
            models_dir=temp_models_dir,
            voices_dir=temp_voices_dir,
            device="cpu",
        )

        assert client.device == "cpu"

    @pytest.mark.asyncio
    async def test_initialize_fails_when_models_dir_missing(self, temp_voices_dir, tmp_path):
        """Test initialize raises FileNotFoundError for missing models dir."""
        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        nonexistent_dir = tmp_path / "nonexistent"

        client = VibeVoiceClient(
            models_dir=nonexistent_dir,
            voices_dir=temp_voices_dir,
        )

        with pytest.raises(FileNotFoundError, match="Models directory not found"):
            await client.initialize()

    @pytest.mark.asyncio
    async def test_initialize_fails_when_voices_dir_missing(self, temp_models_dir, tmp_path):
        """Test initialize raises FileNotFoundError for missing voices dir."""
        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        nonexistent_dir = tmp_path / "nonexistent"

        client = VibeVoiceClient(
            models_dir=temp_models_dir,
            voices_dir=nonexistent_dir,
        )

        with pytest.raises(FileNotFoundError, match="Voices directory not found"):
            await client.initialize()

    @pytest.mark.asyncio
    async def test_generate_validates_empty_script(self, mock_vibevoice_client):
        """Test generate raises ValueError for empty script."""
        with pytest.raises(ValueError, match="Script cannot be empty"):
            await mock_vibevoice_client.generate(
                script="",
                voice_files=["voice0.wav"],
                num_speakers=1,
            )

    @pytest.mark.asyncio
    async def test_generate_validates_whitespace_script(self, mock_vibevoice_client):
        """Test generate raises ValueError for whitespace-only script."""
        with pytest.raises(ValueError, match="Script cannot be empty"):
            await mock_vibevoice_client.generate(
                script="   \n\t  ",
                voice_files=["voice0.wav"],
                num_speakers=1,
            )

    @pytest.mark.asyncio
    async def test_generate_validates_speaker_mismatch(self, mock_vibevoice_client):
        """Test generate raises ValueError when voice files don't match num_speakers."""
        with pytest.raises(ValueError, match="must match num_speakers"):
            await mock_vibevoice_client.generate(
                script="Speaker 0: Hello\nSpeaker 1: Hi",
                voice_files=["voice0.wav"],  # Only 1 voice for 2 speakers
                num_speakers=2,
            )

    @pytest.mark.asyncio
    async def test_generate_validates_missing_voice(self, mock_vibevoice_client):
        """Test generate raises ValueError for missing voice file."""
        with pytest.raises(ValueError, match="not found"):
            await mock_vibevoice_client.generate(
                script="Speaker 0: Hello",
                voice_files=["nonexistent_voice.wav"],
                num_speakers=1,
            )

    def test_find_voice_file_with_extension(self, temp_voices_dir):
        """Test _find_voice_file finds files by stem."""
        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(
            models_dir=temp_voices_dir.parent,  # Doesn't matter for this test
            voices_dir=temp_voices_dir,
        )

        result = client._find_voice_file("voice0")
        assert result is not None
        assert result.stem == "voice0"
        assert result.suffix == ".wav"

    def test_find_voice_file_returns_none_for_missing(self, temp_voices_dir):
        """Test _find_voice_file returns None for missing files."""
        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(
            models_dir=temp_voices_dir.parent,
            voices_dir=temp_voices_dir,
        )

        result = client._find_voice_file("nonexistent")
        assert result is None

    def test_read_audio_handles_file_not_found(self, temp_voices_dir):
        """Test _read_audio raises ValueError for missing files."""
        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(
            models_dir=temp_voices_dir.parent,
            voices_dir=temp_voices_dir,
        )

        with pytest.raises(ValueError, match="Failed to read audio file"):
            client._read_audio("/nonexistent/path.wav")

    def test_read_audio_returns_numpy_array(self, temp_voices_dir):
        """Test _read_audio returns numpy array with correct format."""
        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(
            models_dir=temp_voices_dir.parent,
            voices_dir=temp_voices_dir,
        )

        voice_file = temp_voices_dir / "voice0.wav"
        result = client._read_audio(str(voice_file))

        assert isinstance(result, np.ndarray)
        assert result.dtype == np.float32
        assert len(result.shape) == 1  # Mono audio

    def test_convert_to_16_bit_wav(self, temp_models_dir, temp_voices_dir):
        """Test _convert_to_16_bit_wav produces correct format."""
        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(
            models_dir=temp_models_dir,
            voices_dir=temp_voices_dir,
        )

        # Create sample float32 audio
        audio = np.sin(np.linspace(0, 10, 24000)).astype(np.float32)
        result = client._convert_to_16_bit_wav(audio)

        assert result.dtype == np.int16
        assert np.max(np.abs(result)) <= 32767

    def test_convert_to_16_bit_wav_normalizes_loud_audio(self, temp_models_dir, temp_voices_dir):
        """Test _convert_to_16_bit_wav normalizes audio exceeding 1.0."""
        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(
            models_dir=temp_models_dir,
            voices_dir=temp_voices_dir,
        )

        # Create audio exceeding normal range
        audio = np.array([2.0, -2.0, 1.5, -1.5], dtype=np.float32)
        result = client._convert_to_16_bit_wav(audio)

        # Should be normalized to fit in int16 range
        assert np.max(np.abs(result)) <= 32767

    def test_cached_voices_property(self, mock_vibevoice_client):
        """Test cached_voices returns list of voice names."""
        result = mock_vibevoice_client.cached_voices

        assert isinstance(result, list)
        assert "voice0" in result
        assert "voice1" in result

    def test_is_ready_when_initialized(self, mock_vibevoice_client):
        """Test is_ready returns True when properly initialized."""
        assert mock_vibevoice_client.is_ready is True

    def test_is_ready_when_not_initialized(self, temp_models_dir, temp_voices_dir):
        """Test is_ready returns False when not initialized."""
        from vibevoice_service.core.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(
            models_dir=temp_models_dir,
            voices_dir=temp_voices_dir,
        )

        assert client.is_ready is False

    @pytest.mark.asyncio
    async def test_cleanup_clears_model(self, mock_vibevoice_client):
        """Test cleanup clears model and cache."""
        await mock_vibevoice_client.cleanup()

        assert mock_vibevoice_client.model is None
        assert mock_vibevoice_client.processor is None
        assert len(mock_vibevoice_client.voice_cache) == 0

    @pytest.mark.asyncio
    async def test_generate_returns_generation_result(self, mock_vibevoice_client, temp_output_dir):
        """Test generate returns GenerationResult with correct attributes."""
        from vibevoice_service.core.vibevoice_client import GenerationResult

        # Mock the _generate_sync method
        mock_path = str(temp_output_dir / "test.wav")
        mock_duration = 2.5

        with patch.object(mock_vibevoice_client, "_generate_sync", return_value=(mock_path, mock_duration)):
            result = await mock_vibevoice_client.generate(
                script="Speaker 0: Hello world",
                voice_files=["voice0.wav"],
                num_speakers=1,
                output_dir=str(temp_output_dir),
            )

        assert isinstance(result, GenerationResult)
        assert result.audio_path == mock_path
        assert result.duration_seconds == mock_duration
        assert result.sample_rate == 24000
        assert result.num_speakers == 1


class TestGenerationResult:
    """Tests for GenerationResult dataclass."""

    def test_generation_result_creation(self):
        """Test GenerationResult can be created with all fields."""
        from vibevoice_service.core.vibevoice_client import GenerationResult

        result = GenerationResult(
            audio_path="/path/to/audio.wav",
            duration_seconds=5.5,
            generation_time_seconds=2.3,
            sample_rate=24000,
            num_speakers=2,
        )

        assert result.audio_path == "/path/to/audio.wav"
        assert result.duration_seconds == 5.5
        assert result.generation_time_seconds == 2.3
        assert result.sample_rate == 24000
        assert result.num_speakers == 2
