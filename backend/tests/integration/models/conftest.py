"""
Conftest for integration/models tests.

Provides fixtures that properly use TestDataFactory without content_areas.
"""

import pytest
import pytest_asyncio

from tests.utils.factories import TestDataFactory


@pytest.fixture(scope="function")
def factory():
    """Provide TestDataFactory instance."""
    return TestDataFactory()


@pytest_asyncio.fixture
async def test_user(session, factory):
    """Create test user for model integration tests."""
    return await factory.create_user(session)


@pytest_asyncio.fixture
async def test_podcast(session, test_user, factory):
    """
    Create test podcast for model integration tests.

    Uses TestDataFactory which does NOT create content_areas,
    avoiding FK constraint errors.
    """
    return await factory.create_podcast(
        session,
        user=test_user,
        title="Model Test Podcast"
    )


@pytest_asyncio.fixture
async def test_episode(session, test_podcast, factory):
    """Create test episode for model integration tests."""
    return await factory.create_episode(
        session,
        podcast=test_podcast,
        title="Model Test Episode"
    )


@pytest_asyncio.fixture
async def db_session(session):
    """Alias for session fixture."""
    return session
