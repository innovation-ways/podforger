"""
Unit tests for ChatterboxClient.

TDD: Write tests FIRST, then implement to make them pass.
"""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pytest

from chatterbox_service.core.chatterbox_client import (
    ChatterboxClient,
    GenerationResult,
)


class TestChatterboxClient:
    """Tests for ChatterboxClient class."""

    def test_init(self, temp_voices_dir):
        """Test initialization with voices directory."""
        client = ChatterboxClient(voices_dir=temp_voices_dir, device="cuda")

        assert client.voices_dir == temp_voices_dir
        assert client.device == "cuda"
        assert client.model is None
        assert client.voice_cache == {}

    def test_sample_rate_constant(self):
        """Test SAMPLE_RATE class constant."""
        assert ChatterboxClient.SAMPLE_RATE == 24000

    @pytest.mark.asyncio
    async def test_initialize_loads_model(self, temp_voices_dir):
        """Test that initialize() loads model and preloads voices."""
        client = ChatterboxClient(voices_dir=temp_voices_dir, device="cpu")

        # Mock the model loading and voice preparation
        with patch.object(client, "_load_model") as mock_load:
            with patch.object(client, "_preload_voices") as mock_preload:
                mock_model = MagicMock()
                mock_load.return_value = mock_model
                mock_preload.return_value = {"voice0": 0.5, "voice1": 0.6}

                preload_times = await client.initialize()

                mock_load.assert_called_once()
                mock_preload.assert_called_once()
                assert client.model == mock_model
                assert preload_times == {"voice0": 0.5, "voice1": 0.6}

    def test_is_ready_property_false_without_model(self, temp_voices_dir):
        """Test is_ready is False without model."""
        client = ChatterboxClient(voices_dir=temp_voices_dir)

        assert client.is_ready is False

    def test_is_ready_property_false_without_voices(self, temp_voices_dir):
        """Test is_ready is False without cached voices."""
        client = ChatterboxClient(voices_dir=temp_voices_dir)
        client.model = MagicMock()

        assert client.is_ready is False

    def test_is_ready_property_true(self, temp_voices_dir):
        """Test is_ready is True with model and voices."""
        client = ChatterboxClient(voices_dir=temp_voices_dir)
        client.model = MagicMock()
        client.voice_cache = {"voice0": MagicMock()}

        assert client.is_ready is True

    def test_cached_voices_property(self, temp_voices_dir):
        """Test cached_voices property."""
        client = ChatterboxClient(voices_dir=temp_voices_dir)
        client.voice_cache = {"voice0": object(), "voice1": object()}

        voices = client.cached_voices

        assert voices == ["voice0", "voice1"]

    @pytest.mark.asyncio
    async def test_generate_with_cached_voice(self, temp_voices_dir, mock_chatterbox_model):
        """Test generating audio with cached voice."""
        client = ChatterboxClient(voices_dir=temp_voices_dir)
        client.model = mock_chatterbox_model
        client.voice_cache = {"voice0": MagicMock()}

        # Mock async generation - create mock tensor-like object with numpy
        mock_audio = MagicMock()
        mock_audio.squeeze.return_value.cpu.return_value.numpy.return_value = np.random.randn(24000)

        with patch("asyncio.to_thread") as mock_to_thread:
            mock_to_thread.return_value = mock_audio

            result = await client.generate(
                text="Hello world",
                voice_id="voice0",
                language_code="en",
            )

            assert isinstance(result, GenerationResult)
            assert result.voice_id == "voice0"
            assert result.sample_rate == 24000
            assert result.duration_seconds > 0
            assert result.generation_time_seconds >= 0

    @pytest.mark.asyncio
    async def test_generate_uncached_voice_raises(self, temp_voices_dir):
        """Test that uncached voice raises ValueError."""
        client = ChatterboxClient(voices_dir=temp_voices_dir)
        client.model = MagicMock()
        client.voice_cache = {"voice0": MagicMock()}

        with pytest.raises(ValueError, match="Voice 'unknown_voice' not preloaded"):
            await client.generate(
                text="Hello",
                voice_id="unknown_voice",
                language_code="en",
            )

    @pytest.mark.asyncio
    async def test_generate_with_parameters(self, temp_voices_dir, mock_chatterbox_model):
        """Test generating audio with custom parameters."""
        client = ChatterboxClient(voices_dir=temp_voices_dir)
        client.model = mock_chatterbox_model
        client.voice_cache = {"voice0": MagicMock()}

        # Mock async generation - create mock tensor-like object with numpy
        mock_audio = MagicMock()
        mock_audio.squeeze.return_value.cpu.return_value.numpy.return_value = np.random.randn(48000)  # 2 seconds

        with patch("asyncio.to_thread") as mock_to_thread:
            mock_to_thread.return_value = mock_audio

            result = await client.generate(
                text="Hello world",
                voice_id="voice0",
                language_code="es",
                exaggeration=0.8,
                cfg_weight=0.5,
                temperature=0.9,
            )

            assert result.duration_seconds == pytest.approx(2.0, rel=0.01)

    def test_generation_result_dataclass(self):
        """Test GenerationResult dataclass creation."""
        audio = np.zeros(24000, dtype=np.float32)
        result = GenerationResult(
            audio=audio,
            sample_rate=24000,
            duration_seconds=1.0,
            generation_time_seconds=0.5,
            voice_id="test_voice",
        )

        assert len(result.audio) == 24000
        assert result.sample_rate == 24000
        assert result.duration_seconds == 1.0
        assert result.generation_time_seconds == 0.5
        assert result.voice_id == "test_voice"

    @pytest.mark.asyncio
    async def test_preload_voices_caches_all(self, temp_voices_dir):
        """Test that _preload_voices caches all voice files."""
        client = ChatterboxClient(voices_dir=temp_voices_dir)
        mock_model = MagicMock()
        mock_model.conds = MagicMock()
        mock_model.prepare_conditionals = MagicMock()
        client.model = mock_model

        # Run preload
        with patch("asyncio.to_thread") as mock_to_thread:
            mock_to_thread.return_value = None

            preload_times = await client._preload_voices()

            # Should have cached both voice files from temp_voices_dir fixture
            assert "voice0" in client.voice_cache
            assert "voice1" in client.voice_cache
            assert len(preload_times) == 2

    @pytest.mark.asyncio
    async def test_generate_sets_cached_conditionals(self, temp_voices_dir, mock_chatterbox_model):
        """Test that generate() sets cached conditionals on model."""
        client = ChatterboxClient(voices_dir=temp_voices_dir)
        client.model = mock_chatterbox_model
        cached_conds = MagicMock()
        client.voice_cache = {"voice0": cached_conds}

        # Mock async generation - create mock tensor-like object with numpy
        mock_audio = MagicMock()
        mock_audio.squeeze.return_value.cpu.return_value.numpy.return_value = np.random.randn(24000)

        with patch("asyncio.to_thread") as mock_to_thread:
            mock_to_thread.return_value = mock_audio

            await client.generate(text="Test", voice_id="voice0")

            # Verify cached conditionals were set
            assert client.model.conds == cached_conds
