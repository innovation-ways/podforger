"""
Unit test fixtures - NO FILE I/O.

All unit tests should use mocked data and avoid real file system operations.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from tests.utils.mocks import (
    create_mock_audio_segment,
    create_mock_vibevoice_client,
    create_mock_audio_processor,
    create_mock_file_system,
    create_mock_audio_file_data,
    create_mock_subprocess_result,
    create_mock_vibevoice_model,
    create_mock_vibevoice_processor,
)


@pytest.fixture
def mock_audio_segment():
    """Mock AudioSegment for unit tests."""
    return create_mock_audio_segment()


@pytest.fixture
def mock_vibevoice_unit():
    """Mock VibeVoice client for unit tests."""
    return create_mock_vibevoice_client()


@pytest.fixture
def mock_audio_processor_unit():
    """Mock audio processor for unit tests."""
    return create_mock_audio_processor()


@pytest.fixture
def mock_file_system():
    """Mock file system operations."""
    return create_mock_file_system()


@pytest.fixture
def mock_audio_data():
    """Mock audio file data."""
    return create_mock_audio_file_data(size_bytes=2048)


@pytest.fixture
def mock_subprocess():
    """Mock subprocess for FFmpeg operations."""
    return create_mock_subprocess_result(returncode=0, stdout="", stderr="")


@pytest.fixture
def mock_vibevoice_model():
    """Mock VibeVoice model for unit tests."""
    return create_mock_vibevoice_model()


@pytest.fixture
def mock_vibevoice_processor():
    """Mock VibeVoice processor for unit tests."""
    return create_mock_vibevoice_processor()


# Mark all tests in unit/ as unit tests
pytestmark = pytest.mark.unit
