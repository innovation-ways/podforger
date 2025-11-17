"""
Database Fixtures

Provides database sessions with transaction isolation for tests.
"""
import pytest
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from pathlib import Path
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tests.infrastructure.database_manager import get_test_db_manager
from tests.config.settings import get_database_url, get_backend_path


@pytest.fixture(scope="session", autouse=True)
async def initialize_test_db():
    """
    Initialize database engine once per test session.
    This fixture runs automatically before all tests.
    """
    db_manager = get_test_db_manager(
        database_url=get_database_url(),
        backend_path=get_backend_path()
    )

    await db_manager.initialize_for_tests()

    yield

    await db_manager.cleanup()


@pytest.fixture
async def session() -> AsyncGenerator[AsyncSession, None]:
    """
    Provide database session with transaction rollback.

    Each test gets a fresh transaction that's rolled back after the test,
    ensuring test isolation without rebuilding the entire database.

    Usage:
        async def test_create_podcast(session):
            podcast = Podcast(title="Test")
            session.add(podcast)
            await session.commit()
            assert podcast.id is not None
            # After test: transaction rolled back, podcast deleted
    """
    db_manager = get_test_db_manager(
        database_url=get_database_url(),
        backend_path=get_backend_path()
    )

    async_session = await db_manager.get_session()

    # Start a transaction
    await async_session.begin()

    try:
        yield async_session
    finally:
        # Rollback transaction (undo all test changes)
        await async_session.rollback()
        await async_session.close()


@pytest.fixture
async def db(session: AsyncSession) -> AsyncSession:
    """
    Alias for session fixture (for convenience).

    Usage:
        async def test_something(db):
            # db is an AsyncSession
            ...
    """
    return session
