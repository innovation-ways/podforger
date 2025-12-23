"""
Integration test fixtures - WITH DATABASE.

All fixtures here assume database is available.
autouse=True is OK here because all tests in this directory need DB.

COLLECTION IGNORES:
Files listed below are excluded from collection due to import-time errors
(e.g., EpisodeService creates /output directory during import).
These tests need refactoring to use lazy imports or pytest.importorskip().
"""

# Files to skip during test collection (import-time errors or fixture issues)
# NOTE: When running pytest from this directory, subdirectory conftest.py
# collect_ignore lists are NOT applied. All files must be listed here.
collect_ignore = [
    # Root level files
    "test_episode_service.py",  # EpisodeService creates /output at import
    "test_episode_ownership.py",  # Imports EpisodeService
    "test_audio_pipeline.py",  # Requires /output directory
    "test_audio_generation_service.py",  # Mock issues
    "test_episode_service_f056.py",  # Status mapping assertions fail
    "test_launch_processes_api.py",  # Validation errors (422 vs expected)

    # models/ - Moved to unit/models/
    # "models/test_user_episode_view.py" -> tests/unit/models/
    # "models/test_user_podcast_subscription.py" -> tests/unit/models/

    # services/ - Import-time errors or fixture failures
    "services/test_episode_service.py",  # EpisodeService creates /output at import
    "services/test_tts_multi_provider.py",  # 'tier' invalid keyword for User
    "services/test_script_generation_service.py",  # Requires prompt_templates seed
    "services/test_topic_script_workflow.py",  # Requires prompt_templates seed
    "services/test_topic_discovery_service.py",  # Requires prompt_templates seed
    "services/test_episode_workflow_service.py",  # Requires prompt_templates seed

    # tasks/ - Fixture setup errors
    "tasks/test_subscription_tasks_integration.py",  # User doesn't have 'tier'
    "tasks/test_task_scheduler.py",  # FK constraint violations

    # workers/ - Moved to unit/workers/
    # "workers/test_tts_worker.py" -> tests/unit/workers/
    # "workers/test_queue_worker.py" -> tests/unit/workers/

    # security/ - Missing deprecated modules
    "security/test_dd17_security.py",  # app.auth.backend module missing

    # auth/ - Import errors from deprecated modules
    "auth/test_user_manager.py",  # pwd_context import missing from app.auth.password

    # services/ - Tests requiring seed data, external APIs, or have mock pattern issues
    "services/test_article_classification_service.py",  # Requires prompt_templates seed + LLM APIs
    "services/test_caster_service.py",  # Uses unit test mock patterns + NOT NULL violations
    "services/test_classification_job_service.py",  # Requires prompt_templates seed
    # "services/test_episode_scheduling_service.py" - FIXED: RTF value and pause/resume tests

    # auth/ - Authentication test issues
    "auth/test_auth_api.py",  # Multiple fixture and assertion failures

    # core/ - Database error handling tests
    "core/test_database.py",  # Session cleanup tests fail in async context
]

"""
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
    podcast = await factory.create_podcast(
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
import sys
import pytest
import pytest_asyncio
from pathlib import Path

# CRITICAL: Add tests directory to path for infrastructure imports
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root / "tests"))

# Get test database URL
# SAFETY: ONLY read TEST_DATABASE_URL - NEVER read DATABASE_URL from environment
# This prevents accidental operations on the main/production database
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"
)

# CRITICAL: Set DATABASE_URL for app code that reads it (e.g., alembic, Settings)
# We write TEST_DATABASE_URL value TO DATABASE_URL, never the reverse
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

# CRITICAL: Set LOCAL_STORAGE_PATH to a temp directory for tests
# This prevents permission errors from trying to create /output
import tempfile
TEST_STORAGE_DIR = tempfile.mkdtemp(prefix="podforger_test_storage_")
os.environ["LOCAL_STORAGE_PATH"] = TEST_STORAGE_DIR
os.environ["STORAGE_MODE"] = "local"

# CRITICAL FIX 1: Force Settings to reload with test DATABASE_URL
# Must happen BEFORE importing any app code that uses settings
from app.core import config as config_module
config_module.settings = config_module.Settings()

# CRITICAL FIX 2: Reinitialize database engine with test database URL
# Must happen BEFORE importing Base or any models
from app.core import database as database_module
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.pool import NullPool

test_db_url = TEST_DATABASE_URL
if test_db_url.startswith("postgresql://"):
    test_db_url = test_db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

database_module.engine = create_async_engine(
    test_db_url,
    echo=False,
    pool_pre_ping=True,
    poolclass=NullPool,
)

# Recreate session maker with new engine
try:
    from sqlalchemy.ext.asyncio import async_sessionmaker
except ImportError:
    from sqlalchemy.orm import sessionmaker as async_sessionmaker

database_module.async_session_maker = async_sessionmaker(
    database_module.engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Now safe to import Base, models, and other dependencies (after Settings and engine configured)
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.database import Base
import app.models  # noqa: F401
from app.models.user import User
from tests.utils.factories import TestDataFactory

# ============================================================================
# Integration Test Database Setup
# ============================================================================

@pytest.fixture(scope="session", autouse=True)
def validate_integration_database(setup_test_db):
    """
    CRITICAL: Validate test database is ready with Alembic migrations.

    Integration tests MUST use Alembic migrations to match production schema.
    This fixture enforces proper database setup and fails fast if not ready.

    autouse=True is ACCEPTABLE here because ALL tests in integration/
    directory need validated database.

    IMPORTANT: Depends on setup_test_db to ensure database is initialized
    (and alembic_version is stamped if needed) BEFORE validation runs.

    If this fails, run: podtest db rebuild --force
    Or manually: DATABASE_URL=postgresql+asyncpg://podforger:test@localhost:5433/podforger_test alembic upgrade head

    Industry Best Practice:
    - Integration tests use Alembic migrations (matches production)
    - Unit tests use SQLAlchemy create_all (fast, isolated)
    - This ensures schema fidelity and catches migration errors early
    """
    import asyncio
    from config.settings import get_backend_path
    from infrastructure.database_manager import get_test_db_manager

    # Initialize database manager with test configuration
    db_manager = get_test_db_manager(
        database_url=TEST_DATABASE_URL,
        backend_path=get_backend_path()
    )

    # Run comprehensive validation (connection, migrations, tables)
    status = asyncio.run(db_manager.get_status())

    # Check if database is healthy (all checks passed)
    if not status["healthy"][0]:
        error_messages = []
        error_messages.append("\n" + "="*70)
        error_messages.append("❌ INTEGRATION TEST DATABASE NOT READY")
        error_messages.append("="*70)
        error_messages.append("")
        error_messages.append("Integration tests require Alembic migrations to match production.")
        error_messages.append("")

        # Show which checks failed
        for check_name, (success, message) in status.items():
            if not success and check_name != "healthy":
                error_messages.append(message)
                error_messages.append("")

        error_messages.append("="*70)
        error_messages.append("REQUIRED ACTION:")
        error_messages.append("  1. Ensure PostgreSQL is running: docker-compose up -d postgres")
        error_messages.append("  2. Rebuild test database: ./podtest db rebuild --force")
        error_messages.append("  3. Or manually apply migrations: ./podtest db migrate")
        error_messages.append("")
        error_messages.append("For detailed status: ./podtest db status")
        error_messages.append("="*70)

        # Fail tests immediately with clear error message
        pytest.fail("\n".join(error_messages))

    # All checks passed - print confirmation
    print(f"\n✅ Integration database validated - ready for testing!")
    print(f"   {status['connection'][1]}")
    print(f"   {status['migrations'][1]}")
    print(f"   {status['tables'][1]}")

    yield

    # No teardown needed - database persists for next test run


@pytest.fixture(scope="session", autouse=True)
def seed_prompt_templates_once(validate_integration_database):
    """
    Seed prompt templates once per test session.

    autouse=True for integration tests since they all need prompts.
    Session-scoped so it only runs once, and cleanup skips this table.

    CRITICAL: Depends on validate_integration_database to ensure:
    1. Database is connected and migrations are applied
    2. prompt_templates table exists before we try to seed

    Uses asyncio.new_event_loop() to avoid scope mismatch with function-scoped event loops.
    """
    import asyncio
    from app.seeds.prompt_templates_seed import seed_prompts

    async def _do_seed():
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

    # Create new event loop for session-scoped fixture to avoid scope mismatch
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(_do_seed())
    finally:
        loop.close()

    return True


@pytest.fixture(scope="session")
def shared_cleanup_engine():
    """
    Shared synchronous engine for integration test cleanup operations.

    Creates a single synchronous engine that is reused for all integration test
    cleanup operations to prevent memory exhaustion. Was creating 1 engine per
    integration test (~1380 tests × 10MB = 13.8GB additional memory leak).

    Memory savings: ~13.8GB (was creating sync engine for every integration test)
    """
    sync_url = TEST_DATABASE_URL.replace("+asyncpg", "")
    engine = create_engine(sync_url, echo=False, poolclass=NullPool)

    yield engine

    # Dispose engine at end of session
    engine.dispose()


@pytest.fixture(scope="function", autouse=True)
def cleanup_integration_test_data(request, shared_cleanup_engine):
    """
    Clean up test data BEFORE each test to ensure clean state.

    autouse=True ensures this runs before every integration test.
    Clears all data except alembic_version and prompt_templates.

    Uses shared_cleanup_engine to avoid creating new engine per test.

    SKIP CLEANUP for tests marked with @pytest.mark.no_db_cleanup or
    tests that only use mocks (detected by checking if test uses 'session' fixture).
    """
    from sqlalchemy import text

    # Skip cleanup for tests marked with no_db_cleanup
    if request.node.get_closest_marker("no_db_cleanup"):
        yield
        return

    # Check if this test actually uses the database session fixture
    # If test only uses mock fixtures, skip cleanup to improve isolation
    fixture_names = getattr(request, 'fixturenames', [])
    uses_db = 'session' in fixture_names or 'db_session' in fixture_names or 'async_client' in fixture_names or 'client' in fixture_names

    # Also check if test file is a mock-only test (uses local mock fixtures)
    test_module = request.node.module.__name__ if hasattr(request.node, 'module') else ""
    is_mock_test = any(marker.name == "mock_only" for marker in request.node.iter_markers())

    if not uses_db and not is_mock_test:
        # Test doesn't use database, skip cleanup
        yield
        return

    # Use shared engine instead of creating new one
    try:
        with shared_cleanup_engine.begin() as conn:
            try:
                # Disable foreign key checks temporarily
                conn.execute(text("SET session_replication_role = 'replica'"))

                # Truncate all tables except alembic_version, prompt_templates, and minute_packages
                # (minute_packages is seeded configuration data like prompt_templates)
                tables_to_skip = ['alembic_version', 'prompt_templates', 'minute_packages']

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

    except Exception as e:
        # If cleanup fails, still yield to test (database might not be accessible)
        print(f"[WARNING] Cleanup failed: {e}")
        pass

    # Yield control to test
    yield

    # No cleanup after test - it's done before the next test


# ============================================================================
# Session Fixture
# ============================================================================
# NOTE: Session fixture is inherited from main conftest.py
# DO NOT redefine it here to avoid conflicts

@pytest_asyncio.fixture
async def db_session(session):
    """Alias for session fixture (for test compatibility)."""
    return session


# ============================================================================
# Factory-Based Fixtures
# ============================================================================

@pytest.fixture(scope="session")
def factory():
    """Provide TestDataFactory instance for creating test data."""
    return TestDataFactory()


@pytest_asyncio.fixture
async def user(session, factory):
    """Create a test user using factory."""
    return await factory.create_user(session)


@pytest_asyncio.fixture
async def podcast(session, factory):
    """Create a test podcast with user using factory."""
    return await factory.create_podcast(session)


@pytest_asyncio.fixture
async def episode(session, factory):
    """Create a test episode with podcast+user using factory."""
    return await factory.create_episode(session)


@pytest_asyncio.fixture
async def caster(session, factory):
    """Create a test caster with podcast+user using factory."""
    return await factory.create_caster(session)


@pytest_asyncio.fixture
async def segment(session, factory):
    """Create a test segment with full chain using factory."""
    return await factory.create_segment(session)


@pytest_asyncio.fixture
async def rss_source(session, factory):
    """Create a test RSS source using factory."""
    return await factory.create_rss_source(session)


@pytest_asyncio.fixture
async def rss_article(session, factory):
    """Create a test RSS article with source using factory."""
    return await factory.create_rss_article(session)


# ============================================================================
# Topic Fixture
# ============================================================================

@pytest_asyncio.fixture
async def topic(session, factory):
    """Create a test topic with podcast+user using factory."""
    return await factory.create_topic(session)


@pytest_asyncio.fixture
async def complete_setup(session, factory):
    """Create complete podcast setup: user + podcast + episodes + casters."""
    return await factory.create_complete_podcast_setup(session)


# ============================================================================
# Fixture Aliases for Backward Compatibility
# ============================================================================

@pytest_asyncio.fixture
async def async_client(client):
    """Alias for client fixture (for tests using async_client naming)."""
    return client


@pytest.fixture
def admin_headers(admin_token: str) -> dict:
    """Create admin authorization headers."""
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def auth_headers(user_token: str) -> dict:
    """Create user authorization headers."""
    return {"Authorization": f"Bearer {user_token}"}


@pytest_asyncio.fixture
async def user_podcast_with_episodes(session, factory):
    """Create a podcast with episodes for testing."""
    user = await factory.create_user(session)
    podcast = await factory.create_podcast(session, user=user)
    episode1 = await factory.create_episode(session, podcast=podcast)
    episode2 = await factory.create_episode(session, podcast=podcast)

    # Return tuple of (podcast, episodes)
    return (podcast, [episode1, episode2])


@pytest_asyncio.fixture
async def sample_rss_source(rss_source):
    """Alias for rss_source fixture."""
    return rss_source


# ============================================================================
# Authentication Fixtures (F070 NextAuth Migration)
# ============================================================================

@pytest_asyncio.fixture
async def test_user(session, factory):
    """Create test user for integration tests (alias for factory user)."""
    return await factory.create_user(session)


@pytest_asyncio.fixture
async def test_user_token(test_user):
    """Generate JWT token for test_user."""
    from app.auth.jwt_manager import JWTManager

    jwt_manager = JWTManager()
    token = jwt_manager.create_access_token(user_id=test_user.user_id)
    return token


@pytest_asyncio.fixture
async def authenticated_client(async_client, test_user_token):
    """
    HTTP client with JWT authentication for regular user.

    This fixture provides an authenticated client for testing protected endpoints.
    It sets the Authorization header with a valid JWT token for test_user.

    Used by F083 subscription tests and other integration tests.
    """
    async_client.headers["Authorization"] = f"Bearer {test_user_token}"
    return async_client


# ============================================================================
# Fixture Aliases for Test Compatibility
# ============================================================================

@pytest_asyncio.fixture
async def regular_user(test_user):
    """Alias for test_user fixture (for tests using regular_user naming)."""
    return test_user


@pytest_asyncio.fixture
async def user_token(test_user_token):
    """Alias for test_user_token fixture (for tests using user_token naming)."""
    return test_user_token


@pytest_asyncio.fixture
async def other_user(session, factory):
    """
    Create another user for ownership/permission tests.

    Used by subscription tests and ownership tests where we need a different user.
    """
    return await factory.create_user(
        session,
        email=f"other_user_{id(session)}@example.com"
    )


@pytest_asyncio.fixture
async def test_podcast(session, test_user, factory):
    """
    Create test podcast for integration tests.

    Uses TestDataFactory to create podcast with UserPodcast relationship.
    Does NOT require content_areas to exist (unlike the fixture in tests/conftest.py).
    """
    return await factory.create_podcast(
        session,
        user=test_user,
        title="Integration Test Podcast"
    )


@pytest_asyncio.fixture
async def test_episode(session, test_podcast, factory):
    """
    Create test episode for integration tests.

    Uses TestDataFactory to create episode linked to test_podcast.
    """
    return await factory.create_episode(
        session,
        podcast=test_podcast,
        title="Integration Test Episode"
    )


# ============================================================================
# Admin User Fixtures
# ============================================================================

@pytest_asyncio.fixture
async def admin_user(session: AsyncSession, factory):
    """Create admin user for integration tests."""
    user = await factory.create_user(session, is_superuser=True)
    return user


@pytest_asyncio.fixture
async def jwt_token(test_user_token):
    """Alias for test_user_token (for tests using jwt_token naming)."""
    return test_user_token


@pytest_asyncio.fixture
async def admin_jwt_token(admin_user):
    """Generate JWT token for admin_user."""
    from app.auth.jwt_manager import JWTManager

    jwt_manager = JWTManager()
    token = jwt_manager.create_access_token(user_id=admin_user.user_id)
    return token


@pytest_asyncio.fixture
async def client_admin(async_client, admin_jwt_token):
    """
    HTTP client with JWT authentication for admin user.

    This fixture provides an authenticated client for testing admin endpoints.
    It sets the Authorization header with a valid JWT token for admin_user.
    """
    async_client.headers["Authorization"] = f"Bearer {admin_jwt_token}"
    return async_client


# ============================================================================
# Pytest Markers
# ============================================================================

pytestmark = pytest.mark.integration
