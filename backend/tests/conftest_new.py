"""
Pytest configuration with new test infrastructure integration.

This is the NEW conftest.py that uses the centralized test infrastructure.
To activate, rename conftest.py -> conftest_old.py and this file -> conftest.py
"""
import asyncio
import os
import sys
from pathlib import Path
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "tests"))

from tests.infrastructure.database_manager import get_test_db_manager
from tests.config.settings import get_database_url, get_backend_path

# Set test database URL before importing app code
TEST_DATABASE_URL = get_database_url()
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

# Import app code after setting environment
from app.core.database import Base
import app.models  # noqa: F401


def pytest_configure(config):
    """
    Called before test collection starts.
    CRITICAL: Validate infrastructure before ANY tests run.
    """
    print("\n" + "="*60)
    print("🔍 Validating Test Infrastructure")
    print("="*60 + "\n")

    db_manager = get_test_db_manager(
        database_url=get_database_url(),
        backend_path=get_backend_path()
    )

    # Run validation checks
    loop = asyncio.get_event_loop()
    status = loop.run_until_complete(db_manager.get_status())

    # Print results
    for check_name, (success, message) in status.items():
        if check_name == "healthy":
            continue
        print(f"{message}")

    print()

    # Fail fast if infrastructure not ready
    if not status["healthy"][0]:
        print("="*60)
        print("❌ TEST INFRASTRUCTURE NOT READY")
        print("="*60)
        print("\nPlease fix the issues above before running tests.\n")
        print("Quick fixes:")
        print("  • Database connection failed? Run: make test-db-up")
        print("  • Migrations out of date?    Run: podtest db migrate")
        print("  • Tables missing?            Run: podtest db rebuild")
        print()
        sys.exit(1)

    print("="*60)
    print("✅ Test Infrastructure Ready")
    print("="*60 + "\n")


@pytest.fixture(scope="session", autouse=True)
async def initialize_test_db():
    """
    Initialize database engine once per test session.
    Runs automatically before all tests.
    """
    db_manager = get_test_db_manager(
        database_url=get_database_url(),
        backend_path=get_backend_path()
    )

    await db_manager.initialize_for_tests()

    yield

    await db_manager.cleanup()


@pytest.fixture(scope="session")
def seed_prompt_templates():
    """
    Seed prompt templates once per test session.
    Runs after database is initialized.
    """
    async def _do_seed():
        from app.seeds.prompt_templates_seed import seed_prompts

        db_manager = get_test_db_manager(
            database_url=get_database_url(),
            backend_path=get_backend_path()
        )

        session = await db_manager.get_session()

        try:
            print("\n[TEST SETUP] Seeding prompt templates...")
            await seed_prompts(session)
            await session.commit()
            print("[TEST SETUP] ✓ Prompt templates seeded")
        except Exception as e:
            print(f"[WARNING] Prompt template seeding: {e}")
            await session.rollback()
        finally:
            await session.close()

    asyncio.run(_do_seed())
    return True


@pytest_asyncio.fixture
async def session(seed_prompt_templates) -> AsyncGenerator[AsyncSession, None]:
    """
    Provide database session with transaction rollback.

    Each test gets a fresh transaction that's rolled back after the test,
    ensuring test isolation without rebuilding the entire database.

    Benefits:
    - ✅ Fast (no table truncation)
    - ✅ Perfect isolation
    - ✅ Supports parallel tests
    - ✅ No cleanup code needed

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


@pytest_asyncio.fixture
async def db(session: AsyncSession) -> AsyncSession:
    """
    Alias for session fixture (for convenience).

    Usage:
        async def test_something(db):
            # db is an AsyncSession
            ...
    """
    return session


# ============================================================================
# Additional Fixtures (from original conftest.py)
# ============================================================================

# You can add other fixtures here as needed, such as:
# - Test client fixtures
# - Mock fixtures
# - Data factory fixtures
# etc.
