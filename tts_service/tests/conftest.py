"""
Pytest configuration and shared fixtures for TTS service tests.
"""

import asyncio
from pathlib import Path
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, Mock

import pytest
import pytest_asyncio


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def tmp_audio_dir(tmp_path: Path) -> Path:
    """Create a temporary directory for audio files."""
    audio_dir = tmp_path / "audio"
    audio_dir.mkdir()
    return audio_dir


@pytest.fixture
def tmp_models_dir(tmp_path: Path) -> Path:
    """Create a temporary directory for model files."""
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    return models_dir


@pytest.fixture
def tmp_voices_dir(tmp_path: Path) -> Path:
    """Create a temporary directory for voice files."""
    voices_dir = tmp_path / "voices"
    voices_dir.mkdir()
    return voices_dir


@pytest.fixture
def tmp_output_dir(tmp_path: Path) -> Path:
    """Create a temporary directory for output files."""
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    return output_dir


@pytest.fixture
def mock_database() -> AsyncMock:
    """Create a mock database instance."""
    db = AsyncMock()
    db.fetch_one = AsyncMock(return_value=None)
    db.fetch_all = AsyncMock(return_value=[])
    db.execute = AsyncMock()
    db.transaction = AsyncMock()
    return db


@pytest.fixture
def mock_vibevoice_client() -> AsyncMock:
    """Create a mock VibeVoice client."""
    client = AsyncMock()
    client.initialize = AsyncMock()
    client.generate = AsyncMock(return_value=("/tmp/audio.wav", {"duration": 10.0, "num_speakers": 2}))
    client.cleanup = AsyncMock()
    return client


@pytest.fixture
def mock_audio_processor() -> Mock:
    """Create a mock audio processor."""
    processor = Mock()
    processor.normalize_audio = Mock(return_value="/tmp/audio_normalized.wav")
    processor.convert_to_mp3 = Mock(return_value="/tmp/audio.mp3")
    processor.get_metadata = Mock(return_value={"duration": 10.0, "sample_rate": 44100})
    processor.process = Mock(return_value="/tmp/audio_processed.mp3")
    return processor


@pytest.fixture
def mock_episode_concatenator() -> Mock:
    """Create a mock episode concatenator."""
    concatenator = Mock()
    concatenator.concatenate = Mock(return_value=("/tmp/final.mp3", 30.0))
    return concatenator


@pytest.fixture
def mock_storage() -> Mock:
    """Create a mock storage instance."""
    storage = Mock()
    storage.save = Mock(return_value="/output/podcast_1/episode_1/segment_1.mp3")
    storage.get_url = Mock(return_value="http://localhost:8000/audio/podcast_1/episode_1/segment_1.mp3")
    return storage


def create_test_audio_file(path: Path, duration_sec: float = 5.0) -> Path:
    """
    Create a test audio file (empty file for testing).

    In actual implementation, this would create a real audio file using pydub.

    Args:
        path: Path to create the audio file
        duration_sec: Duration in seconds (not used in mock)

    Returns:
        Path to created file
    """
    path.touch()
    return path


@pytest.fixture
def sample_script() -> str:
    """Sample multi-speaker script for testing."""
    return """Speaker 0: Welcome to today's podcast episode!
Speaker 1: Thanks for having me, it's great to be here!
Speaker 0: Let's dive right into our main topic today.
Speaker 1: Absolutely, I'm excited to discuss this with you."""


@pytest.fixture
def sample_segment() -> dict:
    """Sample segment data for testing."""
    return {
        "id": 1,
        "episode_id": 1,
        "segment_type": "intro",
        "script_content": "Speaker 0: Welcome to the show!",
        "sequence_number": 1,
        "participating_casters": {"CASTER_1": 1, "CASTER_2": 2},
        "status": "pending",
        "processing_stage": "queued",
        "progress_percent": 0,
        "retry_count": 0,
        "crossfade_duration_ms": 500,
        "podcast_id": 1,
    }


def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests (fast, no I/O)")
    config.addinivalue_line("markers", "integration: Integration tests (requires file I/O)")
    config.addinivalue_line("markers", "slow: Slow tests (>5 seconds)")
