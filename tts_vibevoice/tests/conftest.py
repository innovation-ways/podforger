"""
Test fixtures for VibeVoice TTS service.

Provides common fixtures for unit and integration tests.
"""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pytest

# Add src to path for imports
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))


@pytest.fixture
def sample_script():
    """Sample multi-speaker script."""
    return """Speaker 0: Hello and welcome to our podcast.
Speaker 1: Thanks for having me, it's great to be here.
Speaker 0: Let's talk about the latest developments in AI.
Speaker 1: That sounds fascinating. Where should we start?"""


@pytest.fixture
def single_speaker_script():
    """Single speaker script."""
    return """Speaker 0: This is a single speaker monologue about technology."""


@pytest.fixture
def voice_files():
    """Sample voice file paths."""
    return ["voice0.wav", "voice1.wav"]


@pytest.fixture
def single_voice_file():
    """Single voice file."""
    return ["voice0.wav"]


@pytest.fixture
def sample_audio():
    """Generate sample audio array (1 second of sine wave)."""
    sample_rate = 24000
    duration = 1.0
    t = np.linspace(0, duration, int(sample_rate * duration))
    audio = (np.sin(2 * np.pi * 440 * t) * 0.5).astype(np.float32)
    return audio


@pytest.fixture
def multiple_audio_segments():
    """Generate multiple audio segments."""
    sample_rate = 24000
    segments = []
    for i in range(3):
        duration = 0.5 + i * 0.2  # 0.5, 0.7, 0.9 seconds
        t = np.linspace(0, duration, int(sample_rate * duration))
        # Different frequencies for each segment
        freq = 440 * (i + 1)
        audio = (np.sin(2 * np.pi * freq * t) * 0.5).astype(np.float32)
        segments.append(audio)
    return segments


@pytest.fixture
def mock_torch():
    """Mock torch module."""
    with patch("vibevoice_service.core.vibevoice_client.TORCH_AVAILABLE", True):
        mock = MagicMock()
        mock.cuda.is_available.return_value = True
        mock.cuda.memory_allocated.return_value = 1024 * 1024 * 1024  # 1GB
        mock.cuda.empty_cache = MagicMock()
        mock.bfloat16 = "bfloat16"
        mock.float32 = "float32"
        mock.is_tensor.return_value = False
        yield mock


@pytest.fixture
def mock_vibevoice_model():
    """Mock VibeVoice model."""
    model = MagicMock()
    model.model.noise_scheduler = MagicMock()
    model.model.noise_scheduler.from_config.return_value = MagicMock()
    model.eval = MagicMock()
    model.set_ddpm_inference_steps = MagicMock()

    # Mock generate output
    outputs = MagicMock()
    outputs.speech_outputs = [np.sin(np.linspace(0, 10, 24000)).astype(np.float32)]
    model.generate.return_value = outputs

    return model


@pytest.fixture
def mock_vibevoice_processor():
    """Mock VibeVoice processor."""
    processor = MagicMock()
    processor.tokenizer = MagicMock()

    # Mock processor output
    mock_inputs = {
        "input_ids": MagicMock(),
        "attention_mask": MagicMock(),
    }
    processor.return_value = mock_inputs

    return processor


@pytest.fixture
def mock_database():
    """Mock database connection."""
    db = MagicMock()
    db.connect = AsyncMock()
    db.close = AsyncMock()
    db.execute = AsyncMock(return_value="UPDATE 1")
    db.fetchrow = AsyncMock(return_value=None)
    db.fetchval = AsyncMock(return_value=1)

    # Mock transaction context manager
    db.transaction = MagicMock()
    db.transaction.return_value.__aenter__ = AsyncMock()
    db.transaction.return_value.__aexit__ = AsyncMock()

    return db


@pytest.fixture
def sample_tts_job():
    """Sample TTS job data."""
    return {
        "job_id": 1,
        "segment_id": 100,
        "script_text": "Speaker 0: Hello world. Speaker 1: Hello back.",
        "voice_files": ["voice0.wav", "voice1.wav"],
        "num_speakers": 2,
        "language_code": "en",
        "retry_count": 0,
        "max_retries": 3,
    }


@pytest.fixture
def temp_output_dir(tmp_path):
    """Temporary output directory."""
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    return output_dir


@pytest.fixture
def temp_models_dir(tmp_path):
    """Temporary models directory."""
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    return models_dir


@pytest.fixture
def temp_voices_dir(tmp_path):
    """Temporary voices directory with sample WAV files."""
    import soundfile as sf

    voices_dir = tmp_path / "voices"
    voices_dir.mkdir()

    # Create sample voice WAV files
    sample_rate = 24000
    duration = 1.0
    t = np.linspace(0, duration, int(sample_rate * duration))

    for name in ["voice0", "voice1"]:
        audio = (np.sin(2 * np.pi * 440 * t) * 0.5).astype(np.float32)
        sf.write(str(voices_dir / f"{name}.wav"), audio, sample_rate)

    return voices_dir


@pytest.fixture
def mock_vibevoice_client(temp_voices_dir, temp_models_dir, mock_vibevoice_model, mock_vibevoice_processor):
    """Mock VibeVoiceClient for testing."""
    from vibevoice_service.core.vibevoice_client import VibeVoiceClient

    client = VibeVoiceClient(
        models_dir=temp_models_dir,
        voices_dir=temp_voices_dir,
        inference_steps=8,
        device="cpu",
    )

    # Set mocked components
    client.model = mock_vibevoice_model
    client.processor = mock_vibevoice_processor
    client.is_initialized = True
    client.available_voices = ["voice0", "voice1"]
    client.voice_cache = {
        "voice0": np.zeros(24000, dtype=np.float32),
        "voice1": np.zeros(24000, dtype=np.float32),
    }

    return client
