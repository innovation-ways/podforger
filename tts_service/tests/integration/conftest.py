"""
Integration test fixtures - WITH FILE I/O.

Integration tests use real file system operations and audio file generation.
"""

import pytest
from pathlib import Path
from tests.utils.fixtures import (
    create_test_voice_file,
    create_test_audio_file,
    create_minimal_wav_file,
    SAMPLE_SCRIPTS,
    SAMPLE_SEGMENTS,
)


@pytest.fixture
def test_voice_file(tmp_path):
    """Create test voice file for integration tests."""
    return create_test_voice_file(tmp_path, name="test_voice.wav", duration_seconds=2.0)


@pytest.fixture
def test_audio_file(tmp_path):
    """Create test audio file for integration tests."""
    return create_test_audio_file(tmp_path, name="test_audio.wav", duration_seconds=5.0)


@pytest.fixture
def minimal_wav_file(tmp_path):
    """Create minimal WAV file for integration tests."""
    return create_minimal_wav_file(tmp_path, name="minimal.wav")


@pytest.fixture
def audio_output_dir(tmp_path):
    """Provide temporary directory for audio outputs."""
    output_dir = tmp_path / "audio_output"
    output_dir.mkdir()
    return output_dir


@pytest.fixture
def voices_dir(tmp_path):
    """Create voices directory with test voice files."""
    voices_dir = tmp_path / "voices"
    voices_dir.mkdir()

    # Create multiple test voices
    create_test_voice_file(voices_dir, name="alice.wav", duration_seconds=1.5)
    create_test_voice_file(voices_dir, name="bob.wav", duration_seconds=1.5)
    create_test_voice_file(voices_dir, name="carol.wav", duration_seconds=1.5)

    return voices_dir


@pytest.fixture
def models_dir(tmp_path):
    """Create models directory for integration tests."""
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    return models_dir


@pytest.fixture
def sample_scripts():
    """Provide sample scripts for integration tests."""
    return SAMPLE_SCRIPTS


@pytest.fixture
def sample_segments():
    """Provide sample segments for integration tests."""
    return SAMPLE_SEGMENTS


# Mark all tests in integration/ as integration tests
pytestmark = pytest.mark.integration
