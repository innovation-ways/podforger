"""
Pytest configuration and shared fixtures for tts_common tests.
"""

import asyncio
from typing import Any, AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

import pytest


@pytest.fixture
def mock_db() -> AsyncMock:
    """Create a mock Database instance."""
    db = AsyncMock()
    db.pool = MagicMock()
    db.execute = AsyncMock(return_value="UPDATE 1")
    db.fetchrow = AsyncMock(return_value=None)
    db.fetchval = AsyncMock(return_value=None)
    db.fetch = AsyncMock(return_value=[])
    db.check_connection = AsyncMock(return_value=True)
    return db


@pytest.fixture
def mock_processor() -> AsyncMock:
    """Create a mock processor instance."""
    processor = AsyncMock()
    processor.poll_for_job = AsyncMock(return_value=None)
    processor.process_job = AsyncMock()
    processor.poll_interval = 5.0
    return processor


@pytest.fixture
def sample_job_row() -> dict[str, Any]:
    """Sample job row from database."""
    return {
        "job_id": 1,
        "segment_id": 100,
        "script_text": "Hello world. This is a test.",
        "voice_files": '["voice1.wav", "voice2.wav"]',
        "num_speakers": 2,
        "language_code": "en",
        "retry_count": 0,
        "max_retries": 3,
    }


@pytest.fixture
def sample_job_row_parsed() -> dict[str, Any]:
    """Sample job row with parsed voice_files."""
    return {
        "job_id": 1,
        "segment_id": 100,
        "script_text": "Hello world. This is a test.",
        "voice_files": ["voice1.wav", "voice2.wav"],
        "num_speakers": 2,
        "language_code": "en",
        "retry_count": 0,
        "max_retries": 3,
    }
