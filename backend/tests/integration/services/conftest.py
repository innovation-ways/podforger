"""
Fixtures for integration service tests.

Provides mocked services and dependencies for testing service layer.
"""

import pytest
from unittest.mock import AsyncMock, Mock
from io import BytesIO
from fastapi import UploadFile

from app.services.caster_service import CasterService
from app.services.voice_file_service import VoiceFileService


@pytest.fixture
def db_session():
    """Mock database session for service tests."""
    session = AsyncMock()
    session.add = Mock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.execute = AsyncMock()
    session.scalar = AsyncMock()
    return session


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
def caster_service(db_session, voice_service):
    """Create CasterService instance with mocked dependencies."""
    return CasterService(session=db_session, voice_service=voice_service)


@pytest.fixture
async def service(db_session):
    """Create ConfigService instance for config tests."""
    from app.services.config_service import ConfigService
    return ConfigService(db_session)
