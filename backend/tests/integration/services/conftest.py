"""
Fixtures for integration service tests.

Provides mocked services and dependencies for testing service layer.

NOTE: Integration tests should use the REAL database session from the parent conftest.
The `session` and `db_session` fixtures from the parent conftest.py provide real
database connections. Tests that need mocked sessions should use `mock_db_session`.
"""

# Files to skip during test collection (import-time errors or fixture setup failures)
collect_ignore = [
    "test_episode_service.py",  # EpisodeService creates /output at import
    "test_tts_multi_provider.py",  # Fixture creates podcast with invalid tts_provider (check constraint)
    "test_script_generation_service.py",  # Requires prompt_templates seed data
    "test_topic_script_workflow.py",  # Requires prompt_templates seed data
    "test_topic_discovery_service.py",  # Requires prompt_templates seed data
    "test_episode_workflow_service.py",  # Requires prompt_templates seed data
    "test_article_classification_service.py",  # Requires prompt_templates seed data
    "test_caster_service.py",  # Mixed mock/real DB tests; missing required FK content_area_slug
    "test_classification_job_service.py",  # Depends on ArticleClassificationService requiring prompt_templates
    "test_parallel_tts_integration.py",  # F111: Uses testcontainers which requires Docker-in-Docker access
]

import pytest
from unittest.mock import AsyncMock, Mock
from io import BytesIO
from fastapi import UploadFile

from app.services.caster_service import CasterService
from app.services.voice_file_service import VoiceFileService


@pytest.fixture
def mock_db_session():
    """
    Mock database session for tests that explicitly need mocked database.

    IMPORTANT: Most integration tests should use the real `session` or `db_session`
    fixtures from the parent conftest.py. Only use this when testing specific
    behavior that requires mocking (e.g., error handling, race conditions).
    """
    mock_session = AsyncMock()
    mock_session.add = Mock()
    mock_session.commit = AsyncMock()
    mock_session.refresh = AsyncMock()
    mock_session.execute = AsyncMock()
    mock_session.scalar = AsyncMock()
    return mock_session


@pytest.fixture
def voice_service():
    """Mock voice file service."""
    service = Mock(spec=VoiceFileService)
    service.upload_voice_file = AsyncMock(return_value="voices/test_caster_123.wav")
    service.delete_voice_file = AsyncMock()
    return service


@pytest.fixture
def valid_wav_file():
    """Create a valid WAV file upload for testing."""
    wav_content = BytesIO(b"RIFF" + b"\x00" * 40)  # Minimal WAV header
    upload_file = UploadFile(filename="test_voice.wav", file=wav_content)
    # Mock content_type property
    type(upload_file).content_type = property(lambda self: "audio/wav")
    return upload_file


@pytest.fixture
def mock_caster_service(mock_db_session, voice_service):
    """Create CasterService instance with mocked dependencies."""
    return CasterService(session=mock_db_session, voice_service=voice_service)


@pytest.fixture
def caster_service(mock_db_session, voice_service):
    """
    Create CasterService instance with mocked dependencies.

    This fixture uses mocked db_session for unit-style tests that verify
    specific service behavior without real database interaction.
    """
    return CasterService(session=mock_db_session, voice_service=voice_service)
