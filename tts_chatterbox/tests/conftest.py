"""
Test fixtures for Chatterbox TTS service.
"""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import numpy as np
import pytest

# Add src paths for imports
chatterbox_src = Path(__file__).parent.parent / "src"
tts_common_src = Path(__file__).parent.parent.parent / "tts_common" / "src"

sys.path.insert(0, str(chatterbox_src))
sys.path.insert(0, str(tts_common_src))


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
def mock_chatterbox_model():
    """Mock Chatterbox TTS model."""
    model = MagicMock()
    model.conds = MagicMock()

    def mock_generate(text, audio_prompt_path=None, exaggeration=0.5, cfg_weight=0.3, temperature=0.8):
        # Return mock tensor
        import torch
        duration = len(text) * 0.05  # ~50ms per character
        sample_rate = 24000
        samples = int(sample_rate * duration)
        return torch.randn(1, samples)

    model.generate = mock_generate
    model.prepare_conditionals = MagicMock()
    return model


@pytest.fixture
def mock_database():
    """Mock database connection."""
    db = MagicMock()
    db.connect = AsyncMock()
    db.close = AsyncMock()
    db.execute = AsyncMock(return_value="UPDATE 1")
    db.fetchrow = AsyncMock(return_value=None)
    db.fetchval = AsyncMock(return_value=1)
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
