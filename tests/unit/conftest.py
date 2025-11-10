"""
Unit test fixtures - NO DATABASE.

All fixtures here provide mocks and test data builders.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta


# ============================================================================
# Mock Database Session
# ============================================================================

@pytest.fixture
def mock_db_session():
    """Mock database session for unit tests."""
    session = AsyncMock()
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.refresh = AsyncMock()
    session.execute = AsyncMock()
    session.close = AsyncMock()
    session.flush = AsyncMock()
    return session


# ============================================================================
# Mock LLM Clients
# ============================================================================

@pytest.fixture
def mock_ollama_client():
    """Mock Ollama LLM client."""
    client = AsyncMock()
    client.generate = AsyncMock(return_value={
        "response": "Test response from Ollama",
        "prompt_eval_count": 100,
        "eval_count": 50,
    })
    return client


@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client."""
    client = AsyncMock()
    client.chat.completions.create = AsyncMock(return_value=MagicMock(
        choices=[MagicMock(message=MagicMock(content="Test response from OpenAI"))],
        usage=MagicMock(prompt_tokens=100, completion_tokens=50)
    ))
    return client


@pytest.fixture
def mock_anthropic_client():
    """Mock Anthropic client."""
    client = AsyncMock()
    client.messages.create = AsyncMock(return_value=MagicMock(
        content=[MagicMock(text="Test response from Claude")],
        usage=MagicMock(input_tokens=100, output_tokens=50)
    ))
    return client


# ============================================================================
# Mock HTTP Client
# ============================================================================

@pytest.fixture
def mock_http_client():
    """Mock httpx AsyncClient."""
    client = AsyncMock()
    client.get = AsyncMock()
    client.post = AsyncMock()
    client.put = AsyncMock()
    client.delete = AsyncMock()
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock()
    return client


# ============================================================================
# Mock TTS Client
# ============================================================================

@pytest.fixture
def mock_vibevoice_client():
    """Mock VibeVoice TTS client."""
    client = AsyncMock()
    client.generate_audio = AsyncMock(return_value=b"WAV audio data")
    client.check_health = AsyncMock(return_value=True)
    return client


# ============================================================================
# Mock S3/Storage
# ============================================================================

@pytest.fixture
def mock_s3_client():
    """Mock boto3 S3 client."""
    client = MagicMock()
    client.upload_fileobj = MagicMock()
    client.download_fileobj = MagicMock()
    client.generate_presigned_url = MagicMock(return_value="https://example.com/file.mp3")
    return client


# ============================================================================
# Test Data Factories
# ============================================================================

@pytest.fixture
def podcast_factory():
    """Factory for creating test podcast data."""
    def _create_podcast(**kwargs):
        defaults = {
            "podcast_id": 1,
            "user_id": 1,
            "title": "Test Podcast",
            "description": "Test Description",
            "language_code": "en",
            "target_duration_minutes": 15,
            "is_active": True,
            "created_date": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults
    return _create_podcast


@pytest.fixture
def episode_factory():
    """Factory for creating test episode data."""
    def _create_episode(**kwargs):
        defaults = {
            "episode_id": 1,
            "podcast_id": 1,
            "episode_number": 1,
            "title": "Test Episode",
            "description": "Test episode description",
            "status": "pending",
            "created_date": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults
    return _create_episode


@pytest.fixture
def article_factory():
    """Factory for creating test article data."""
    def _create_article(**kwargs):
        defaults = {
            "article_id": 1,
            "source_id": 1,
            "title": "Test Article",
            "url": "https://example.com/article",
            "content": "Test article content",
            "published_date": datetime.now(),
        }
        defaults.update(kwargs)
        return defaults
    return _create_article


@pytest.fixture
def user_factory():
    """Factory for creating test user data."""
    def _create_user(**kwargs):
        defaults = {
            "id": 1,
            "email": "test@example.com",
            "first_name": "Test",
            "last_name": "User",
            "is_active": True,
            "is_verified": True,
            "is_superuser": False,
        }
        defaults.update(kwargs)
        return defaults
    return _create_user


@pytest.fixture
def caster_factory():
    """Factory for creating test caster data."""
    def _create_caster(**kwargs):
        defaults = {
            "caster_id": 1,
            "podcast_id": 1,
            "caster_name": "Test Host",
            "caster_bio": "Test bio",
            "role": "host",
            "voice_provider": "VibeVoice",
            "voice_filename": "voice_test.wav",
            "language_code": "en",
            "is_active": True,
        }
        defaults.update(kwargs)
        return defaults
    return _create_caster


@pytest.fixture
def topic_factory():
    """Factory for creating test topic data."""
    def _create_topic(**kwargs):
        defaults = {
            "topic_id": 1,
            "podcast_id": 1,
            "topic_title": "Test Topic",
            "topic_description": "Test topic description",
            "topic_source": "llm",
            "status": "active",
            "is_used": False,
        }
        defaults.update(kwargs)
        return defaults
    return _create_topic


# ============================================================================
# Pytest Markers
# ============================================================================

pytestmark = pytest.mark.unit
