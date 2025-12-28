"""
Integration test fixtures - Uses Testcontainers from root conftest.

SIMPLIFIED ARCHITECTURE:
- Root conftest.py provides Testcontainers PostgreSQL + session fixtures
- This file only provides integration-specific fixtures and aliases
- No database setup here - that's handled by root conftest
"""

# Files to skip during test collection
collect_ignore = [
    "test_episode_service.py",
    "test_episode_ownership.py",
    "test_audio_pipeline.py",
    "test_audio_generation_service.py",
    "test_episode_service_f056.py",
    "services/test_episode_service.py",
    "services/test_tts_multi_provider.py",
    "services/test_script_generation_service.py",
    "services/test_topic_script_workflow.py",
    "services/test_topic_discovery_service.py",
    "services/test_episode_workflow_service.py",
    "tasks/test_subscription_tasks_integration.py",
    "tasks/test_task_scheduler.py",
    "security/test_dd17_security.py",
    "auth/test_user_manager.py",
    "services/test_article_classification_service.py",
    "services/test_caster_service.py",
    "services/test_classification_job_service.py",
    "auth/test_auth_api.py",
    "core/test_database.py",
]

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from httpx import AsyncClient

# ============================================================================
# Session Fixture Alias
# ============================================================================


@pytest_asyncio.fixture
async def db_session(session: AsyncSession) -> AsyncSession:
    """Alias for session fixture from root conftest."""
    return session


# ============================================================================
# Authentication Fixture Aliases (for backward compatibility)
# ============================================================================


@pytest_asyncio.fixture
async def admin_jwt_token(admin_token: str) -> str:
    """Alias for admin_token fixture."""
    return admin_token


@pytest_asyncio.fixture
async def client_admin(async_client: AsyncClient, admin_token: str) -> AsyncClient:
    """HTTP client with admin JWT authentication."""
    async_client.headers["Authorization"] = f"Bearer {admin_token}"
    return async_client


@pytest.fixture
def admin_headers(admin_token: str) -> dict:
    """Create admin headers dictionary."""
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def auth_headers(user_token: str) -> dict:
    """Create user headers dictionary."""
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture
def user_headers(user_token: str) -> dict:
    """Alias for auth_headers for backward compatibility."""
    return {"Authorization": f"Bearer {user_token}"}


# ============================================================================
# Podcast and Episode Convenience Fixtures
# ============================================================================


@pytest_asyncio.fixture
async def user_podcast_with_episodes(session: AsyncSession, factory):
    """Create podcast with episodes for testing."""
    user = await factory.create_user(session)
    podcast = await factory.create_podcast(session, user=user)
    episode1 = await factory.create_episode(session, podcast=podcast)
    episode2 = await factory.create_episode(session, podcast=podcast)
    return (podcast, [episode1, episode2])


@pytest_asyncio.fixture
async def test_podcast_with_owner(session: AsyncSession, test_user, factory):
    """Create test podcast owned by test_user."""
    return await factory.create_podcast(session, user=test_user, title="Test Podcast")


# ============================================================================
# RSS Source Alias
# ============================================================================


@pytest_asyncio.fixture
async def sample_rss_source(rss_source):
    """Alias for rss_source fixture."""
    return rss_source


# ============================================================================
# JWT Token Alias
# ============================================================================


@pytest_asyncio.fixture
async def jwt_token(test_user_token: str) -> str:
    """Alias for test_user_token fixture."""
    return test_user_token


# ============================================================================
# Pytest Markers
# ============================================================================

pytestmark = pytest.mark.integration
