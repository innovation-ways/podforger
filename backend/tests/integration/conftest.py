"""
Integration test fixtures - WITH DATABASE.

All fixtures here assume database is available.
autouse=True is OK here because all tests in this directory need DB.

## Factory-Based Fixtures

This conftest provides factory-based fixtures that auto-create dependencies:

### Basic Entity Fixtures
- `user`: Creates a test user (no dependencies)
- `podcast`: Creates podcast + user
- `episode`: Creates episode + podcast + user
- `caster`: Creates caster + podcast + user
- `segment`: Creates full chain (segment + episode + podcast + user)
- `rss_source`: Creates RSS source (no dependencies)
- `rss_article`: Creates article + RSS source
- `topic`: Creates topic + podcast + user

### Complete Setup Fixture
- `complete_setup`: Creates user + podcast + 2 episodes + 2 casters

### Dependency Order
Fixtures automatically handle dependencies in this order:
1. User (base)
2. Podcast (needs user)
3. Episode/Topic/Caster (need podcast + user)
4. Segment (needs episode + podcast + user)

### When to Use Factory vs Fixtures

**Use fixtures when:**
- Writing simple tests that need standard entities
- Want auto-cleanup (fixtures use session lifecycle)
- Prefer concise test code

**Use factory directly when:**
- Need custom attributes (title, description, etc.)
- Creating multiple entities with different data
- Building complex test scenarios

### Examples

```python
# Using fixtures (simple)
async def test_something(podcast):
    assert podcast.title == "Test Podcast"

# Using factory (custom data)
async def test_custom(session):
    podcast = await TestDataFactory.create_podcast(
        session,
        title="My Custom Podcast",
        description="Custom description"
    )
    assert podcast.title == "My Custom Podcast"

# Complete setup for complex tests
async def test_full_workflow(complete_setup):
    user, podcast, episodes, casters = complete_setup
    assert len(episodes) == 2
    assert len(casters) == 2
```
"""

import os
import pytest
import asyncio
import pytest_asyncio

# CRITICAL: Set test database URL BEFORE importing any app code
# This prevents Settings from loading the main database URL from .env
TEST_DATABASE_URL = "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

# Now safe to import app code
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.core.database import Base
import app.models  # noqa: F401
from tests.utils.factories import TestDataFactory

# ============================================================================
# Integration Test Database Setup
# ============================================================================

@pytest.fixture(scope="session", autouse=True)
def setup_integration_test_db():
    """
    Verify test database is ready with Alembic migrations.

    autouse=True is ACCEPTABLE here because ALL tests in integration/
    directory need database.

    Does NOT seed data - that's done per-test-session to ensure visibility.

    NOTE: The test database should already have migrations applied.
    Run: DATABASE_URL=postgresql+asyncpg://podforger:test@localhost:5433/podforger_test alembic upgrade head
    """
    from sqlalchemy import inspect

    sync_url = TEST_DATABASE_URL.replace("+asyncpg", "")

    try:
        engine = create_engine(sync_url, echo=False, poolclass=NullPool)

        # Verify that tables exist (from Alembic migrations)
        inspector = inspect(engine)
        tables = inspector.get_table_names()

        if not tables:
            pytest.skip(
                f"Test database has no tables! Please run Alembic migrations first:\n"
                f"  cd backend && source .venv/bin/activate\n"
                f"  DATABASE_URL=postgresql+asyncpg://podforger:test@localhost:5433/podforger_test alembic upgrade head"
            )

        print(f"\n[INTEGRATION SETUP] Using test database with {len(tables)} tables (via Alembic migrations)")

        yield

        # No teardown needed - keep migrated schema for next test run
        engine.dispose()
    except Exception as e:
        pytest.skip(f"Test database unavailable for integration tests: {e}")


@pytest.fixture(scope="session", autouse=True)
def seed_prompt_templates_once():
    """
    Seed prompt templates once per test session.

    autouse=True for integration tests since they all need prompts.
    Session-scoped so it only runs once, and cleanup skips this table.

    Uses asyncio.run() to execute async seeding in a sync fixture,
    avoiding scope mismatch with function-scoped event_loop.
    """
    async def _do_seed():
        from app.seeds.prompt_templates_seed import seed_prompts

        async_engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
        async_session_maker = sessionmaker(
            async_engine, class_=AsyncSession, expire_on_commit=False
        )

        async with async_session_maker() as session:
            try:
                print(f"\n[TEST SETUP] Seeding prompt templates...")
                await seed_prompts(session)
                print(f"[TEST SETUP] Prompt templates seeded successfully")
            except Exception as e:
                print(f"[ERROR] Failed to seed prompt templates: {e}")
                await session.rollback()
                raise

        await async_engine.dispose()

    # Run async function in sync fixture
    asyncio.run(_do_seed())

    return True


@pytest.fixture(scope="function", autouse=True)
def cleanup_integration_test_data():
    """
    Clean up test data BEFORE each test to ensure clean state.

    autouse=True ensures this runs before every integration test.
    Clears all data except alembic_version and prompt_templates.
    """
    from sqlalchemy import text

    sync_url = TEST_DATABASE_URL.replace("+asyncpg", "")
    engine = create_engine(sync_url, echo=False, poolclass=NullPool)

    try:
        with engine.begin() as conn:
            try:
                # Disable foreign key checks temporarily
                conn.execute(text("SET session_replication_role = 'replica'"))

                # Truncate all tables except alembic_version and prompt_templates
                tables_to_skip = ['alembic_version', 'prompt_templates']

                # Get all table names
                result = conn.execute(text(
                    "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
                ))
                table_names = [row[0] for row in result if row[0] not in tables_to_skip]

                # Truncate each table
                for table_name in table_names:
                    try:
                        conn.execute(text(f'TRUNCATE TABLE "{table_name}" CASCADE'))
                    except Exception:
                        # Some tables might not exist in all test scenarios
                        pass

                # Re-enable foreign key checks
                conn.execute(text("SET session_replication_role = 'origin'"))

            except Exception:
                # Rollback on any error
                conn.execute(text("ROLLBACK"))
                # Re-enable foreign key checks in error case
                try:
                    conn.execute(text("SET session_replication_role = 'origin'"))
                except Exception:
                    pass
                raise

    finally:
        engine.dispose()

    # Yield control to test
    yield

    # No cleanup after test - it's done before the next test


# ============================================================================
# Session Fixture
# ============================================================================

@pytest_asyncio.fixture(scope="function")
async def session():
    """
    Create async database session for integration tests.

    Uses the test database and creates a fresh session for each test.
    Session is scoped to function so each test gets a clean session.
    """
    async_engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
    async_session_maker = sessionmaker(
        async_engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session_maker() as sess:
        yield sess

    await async_engine.dispose()


@pytest_asyncio.fixture
async def db_session(session):
    """Alias for session fixture (for test compatibility)."""
    return session


# ============================================================================
# Factory-Based Fixtures
# ============================================================================

@pytest_asyncio.fixture
async def user(session):
    """Create a test user using factory."""
    return await TestDataFactory.create_user(session)


@pytest_asyncio.fixture
async def podcast(session):
    """Create a test podcast with user using factory."""
    return await TestDataFactory.create_podcast(session)


@pytest_asyncio.fixture
async def episode(session):
    """Create a test episode with podcast+user using factory."""
    return await TestDataFactory.create_episode(session)


@pytest_asyncio.fixture
async def caster(session):
    """Create a test caster with podcast+user using factory."""
    return await TestDataFactory.create_caster(session)


@pytest_asyncio.fixture
async def segment(session):
    """Create a test segment with full chain using factory."""
    return await TestDataFactory.create_segment(session)


@pytest_asyncio.fixture
async def rss_source(session):
    """Create a test RSS source using factory."""
    return await TestDataFactory.create_rss_source(session)


@pytest_asyncio.fixture
async def rss_article(session):
    """Create a test RSS article with source using factory."""
    return await TestDataFactory.create_rss_article(session)


@pytest_asyncio.fixture
async def topic(session):
    """Create a test topic with podcast+user using factory."""
    return await TestDataFactory.create_topic(session)


@pytest_asyncio.fixture
async def complete_setup(session):
    """Create complete podcast setup: user + podcast + episodes + casters."""
    return await TestDataFactory.create_complete_podcast_setup(session)


# ============================================================================
# Pytest Markers
# ============================================================================

pytestmark = pytest.mark.integration
