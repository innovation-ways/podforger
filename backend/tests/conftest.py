"""
Pytest configuration and shared fixtures.

Provides database setup/teardown and common test fixtures.
"""

import os
import sys
import asyncio
from collections.abc import AsyncGenerator
from pathlib import Path
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.pool import NullPool

# Get test database URL BEFORE importing any app code
# SAFETY: ONLY read TEST_DATABASE_URL - NEVER read DATABASE_URL from environment
# This prevents accidental operations on the main/production database
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"
)

# CRITICAL: Set DATABASE_URL for app code that reads it (e.g., alembic, Settings)
# We write TEST_DATABASE_URL value TO DATABASE_URL, never the reverse
# MUST happen BEFORE importing any app code that uses settings
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

# Now we can import app code after DATABASE_URL is set
from app.core.database import Base

# Register universal reporting hooks plugin (timestamped reports + auto-dashboard generation)
pytest_plugins = ["tests.conftest_reporting"]

# CRITICAL FIX 1: Force Settings to reload with test DATABASE_URL
# Must happen BEFORE importing any app code that uses settings
# TEMPORARILY COMMENTED OUT TO TEST TIMEOUT ISSUE
# from app.core import config as config_module
# config_module.settings = config_module.Settings()

# CRITICAL FIX 2: Reinitialize database engine with test database URL
# Must happen BEFORE importing Base or any models
# TEMPORARILY COMMENTED OUT TO TEST TIMEOUT ISSUE
# from app.core import database as database_module
# from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
# from sqlalchemy.pool import NullPool

# test_db_url = TEST_DATABASE_URL
# if test_db_url.startswith("postgresql://"):
#     test_db_url = test_db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

# database_module.engine = create_async_engine(
#     test_db_url,
#     echo=False,  # Disable SQL logging in tests
#     pool_pre_ping=True,
#     poolclass=NullPool,  # Use NullPool for tests to avoid connection leaks
# )

# # Recreate session maker with new engine
# try:
#     from sqlalchemy.ext.asyncio import async_sessionmaker
# except ImportError:
#     from sqlalchemy.orm import sessionmaker as async_sessionmaker

# database_module.async_session_maker = async_sessionmaker(
#     database_module.engine,
#     class_=AsyncSession,
#     expire_on_commit=False,
#     autocommit=False,
#     autoflush=False,
# )

# Now safe to import Base and models (after Settings and engine are configured)
# TEMPORARILY COMMENTED OUT TO TEST TIMEOUT ISSUE
# from app.core.database import Base

# Import all models to register them with Base.metadata
# TEMPORARILY COMMENTED OUT TO TEST TIMEOUT ISSUE
# import app.models  # noqa: F401


# Let pytest-asyncio manage the event loop automatically


@pytest.fixture(scope="session")  # ← autouse=True removed
def setup_test_db():
    """
    Ensure test database schema is ready.

    Tests that need database must explicitly request 'session' or 'db_session'.
    This fixture is triggered indirectly when a test uses 'session' fixture.

    For unit tests, tables are created directly from SQLAlchemy models.
    For integration tests, tables should be created via Alembic migrations.
    """
    from sqlalchemy import create_engine, inspect

    # Use sync engine for setup
    sync_url = TEST_DATABASE_URL.replace("+asyncpg", "")
    engine = create_engine(sync_url, echo=False, poolclass=NullPool)

    # Check if tables exist (from Alembic migrations for integration tests)
    inspector = inspect(engine)
    tables = inspector.get_table_names()

    if not tables:
        # No tables found - create them from SQLAlchemy models for unit tests
        # NOTE: Integration tests should NEVER hit this path - they require Alembic migrations
        # The validate_integration_database fixture will fail if migrations aren't applied
        print(f"\n[SETUP] No tables found, creating from SQLAlchemy models for unit tests...")
        print(f"[SETUP] ⚠️  WARNING: Integration tests require Alembic migrations!")
        print(f"[SETUP] ⚠️  Run: podtest db migrate OR alembic upgrade head")
        Base.metadata.create_all(engine)

        # CRITICAL: Manually create alembic_version table
        # SQLAlchemy's create_all() doesn't create Alembic's system table
        # Without this, integration tests fail with "relation alembic_version does not exist"
        from sqlalchemy import text
        with engine.begin() as conn:
            # Check if alembic_version exists (in case partial creation occurred)
            result = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables
                    WHERE table_name = 'alembic_version'
                )
            """)).scalar()

            if not result:
                print(f"[SETUP] Creating alembic_version table (Alembic system table)...")
                conn.execute(text("""
                    CREATE TABLE alembic_version (
                        version_num VARCHAR(32) NOT NULL,
                        CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
                    )
                """))
                print(f"[SETUP] ✅ alembic_version table created")

        # Verify tables were created
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        print(f"[SETUP] Created {len(tables)} tables from SQLAlchemy models")
        print(f"[SETUP] Sample tables: {sorted(tables)[:10]}...")
    else:
        print(f"\n[SETUP] Using test database with {len(tables)} tables (via Alembic migrations)")
        print(f"[SETUP] Sample tables: {sorted(tables)[:10]}...")

        # CRITICAL: Ensure alembic_version table exists and is populated
        # This handles the case where tables were created via SQLAlchemy (not Alembic)
        # but alembic_version was never created (e.g., after container restart with tmpfs)
        from sqlalchemy import text
        with engine.begin() as conn:
            # First check if alembic_version table exists
            table_exists = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables
                    WHERE table_name = 'alembic_version'
                )
            """)).scalar()

            if not table_exists:
                print(f"[SETUP] ⚠️  alembic_version table missing - creating it...")
                conn.execute(text("""
                    CREATE TABLE alembic_version (
                        version_num VARCHAR(32) NOT NULL,
                        CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
                    )
                """))
                print(f"[SETUP] ✅ alembic_version table created")
                result = 0  # Empty table
            else:
                result = conn.execute(text("SELECT COUNT(*) FROM alembic_version")).scalar()
            if result == 0:
                print(f"[SETUP] ⚠️  WARNING: Tables exist but alembic_version is empty!")
                print(f"[SETUP] Auto-stamping database with placeholder version...")

                # Instead of running alembic subprocess (which can timeout),
                # directly insert a placeholder version into alembic_version.
                # This allows tests to run even when tables were created via SQLAlchemy.
                # For unit tests, the exact version doesn't matter.
                # For integration tests, they should use properly migrated database.
                placeholder_version = "test_placeholder"
                conn.execute(text(
                    "INSERT INTO alembic_version (version_num) VALUES (:version)"
                ), {"version": placeholder_version})
                print(f"[SETUP] ✅ Inserted placeholder version: {placeholder_version}")
                print(f"[SETUP] ⚠️  Note: For proper integration tests, run 'alembic upgrade head' first")

    yield

    # Teardown: Clear table data while preserving schema AND migration tracking
    print(f"\n[TEARDOWN] Clearing table data for clean state...")
    try:
        from sqlalchemy import text
        with engine.begin() as conn:
            # Tables to preserve (schema + migration state)
            # CRITICAL: alembic_version must be preserved for integration tests
            tables_to_skip = {'alembic_version', 'prompt_templates'}

            # Disable foreign key checks temporarily
            conn.execute(text("SET session_replication_role = 'replica'"))

            # Get all table names
            inspector = inspect(engine)
            tables = inspector.get_table_names()

            # Truncate all tables EXCEPT system tables
            truncated_count = 0
            for table_name in tables:
                if table_name in tables_to_skip:
                    continue
                try:
                    conn.execute(text(f'TRUNCATE TABLE "{table_name}" CASCADE'))
                    truncated_count += 1
                except Exception as e:
                    print(f"[WARNING] Could not truncate table {table_name}: {e}")

            # Re-enable foreign key checks
            conn.execute(text("SET session_replication_role = 'origin'"))

        print(f"[TEARDOWN] Successfully cleared data from {truncated_count} tables (preserved {len(tables_to_skip)} system tables)")
    except Exception as e:
        print(f"[ERROR] Failed to clear table data: {e}")
    finally:
        engine.dispose()


@pytest.fixture(scope="session")
def seed_prompt_templates_for_unit_tests(setup_test_db):
    """
    Seed prompt templates once per test session after tables are created.

    This ensures prompt templates are available for all unit tests that need them.

    Uses asyncio.new_event_loop() to avoid scope mismatch with function-scoped event loops.
    """
    import asyncio
    from app.seeds.prompt_templates_seed import seed_prompts
    from sqlalchemy.orm import sessionmaker

    async def _do_seed():
        async_engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
        async_session_maker = sessionmaker(
            async_engine, class_=AsyncSession, expire_on_commit=False
        )

        async with async_session_maker() as session:
            try:
                print(f"\n[TEST SETUP] Seeding prompt templates for unit tests...")
                await seed_prompts(session)
                print(f"[TEST SETUP] Prompt templates seeded successfully")
            except Exception as e:
                print(f"[WARNING] Failed to seed prompt templates (may already exist): {e}")
                await session.rollback()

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
def shared_test_engine():
    """
    Shared async engine for all tests in session.

    Creates a single engine that is reused across all tests to prevent
    memory exhaustion. Each test gets its own connection/session from
    this shared engine.

    Memory savings: ~30GB (was creating 2 engines per test × 1507 tests)
    """
    import asyncio

    # Create engine once for entire test session
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        poolclass=NullPool,
        pool_pre_ping=True  # Verify connections before use
    )

    yield engine

    # Dispose engine at end of session
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(engine.dispose())
    finally:
        loop.close()


@pytest_asyncio.fixture(scope="function")
async def session(setup_test_db, seed_prompt_templates_for_unit_tests, shared_test_engine) -> AsyncGenerator[AsyncSession, None]:
    """
    Create clean database session for each test using shared engine.

    Uses the shared_test_engine fixture to avoid creating a new engine
    for every test. This reduces memory from 30GB to <500MB.
    """
    # Use shared engine instead of creating new one
    async with shared_test_engine.connect() as conn:
        sess = AsyncSession(bind=conn, expire_on_commit=False)

        yield sess

        # Close session
        await sess.close()

        # Clean up data from all tables after test using DELETE
        # Note: We use DELETE instead of TRUNCATE to avoid lock issues
        async with shared_test_engine.begin() as cleanup_conn:
            try:
                # Delete from all tables in reverse order (respects foreign keys)
                # EXCEPT prompt_templates which are seeded once per session
                for table in reversed(Base.metadata.sorted_tables):
                    if table.name == "prompt_templates":
                        continue
                    try:
                        await cleanup_conn.execute(table.delete())
                    except Exception as e:
                        # Table might not exist or other error - log but continue
                        print(f"Warning: Could not delete from {table.name}: {e}")
            except Exception as e:
                print(f"Error during cleanup: {e}")

    # NO engine.dispose() here - shared engine is disposed at session end


# Authentication test fixtures
from httpx import AsyncClient
from app.core.database import get_db


@pytest_asyncio.fixture
async def client(session: AsyncSession, shared_test_engine) -> AsyncGenerator[AsyncClient, None]:
    """
    HTTP client for API testing using shared engine.

    Uses the shared_test_engine to create database sessions for FastAPI
    dependency injection. This avoids creating a second engine per test.
    """
    from app.main import app  # Import only when fixture is used
    from sqlalchemy.ext.asyncio import AsyncSession as AS

    # Override get_db dependency to use shared engine
    async def override_get_db():
        async with AS(shared_test_engine, expire_on_commit=False) as test_session:
            try:
                yield test_session
                await test_session.commit()
            except Exception:
                await test_session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

    # Clean up override (engine is disposed at session end)
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def db_session(session: AsyncSession):
    """Alias for session fixture for auth tests."""
    return session


@pytest_asyncio.fixture
async def admin_user(session: AsyncSession):
    """Create admin user for testing."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    # Use unique email per test to avoid duplicate key violations
    unique_email = f"admin_{uuid.uuid4().hex[:8]}@example.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("AdminPass123!"),
        first_name="Admin",
        last_name="User",
        is_active=True,
        is_verified=True,
        is_superuser=True
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def regular_user(session: AsyncSession):
    """Create regular user for testing."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    # Use unique email per test to avoid duplicate key violations
    unique_email = f"user_{uuid.uuid4().hex[:8]}@example.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("UserPass123!"),
        first_name="Regular",
        last_name="User",
        is_active=True,
        is_verified=True,
        is_superuser=False
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def verified_user(regular_user):
    """Alias for verified regular user."""
    return regular_user


@pytest_asyncio.fixture
async def inactive_user(session: AsyncSession):
    """Create inactive user for testing."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    # Use unique email per test to avoid duplicate key violations
    unique_email = f"inactive_{uuid.uuid4().hex[:8]}@example.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("InactivePass123!"),
        first_name="Inactive",
        last_name="User",
        is_active=False,
        is_verified=True,
        is_superuser=False
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def user_token(regular_user):
    """Generate JWT token for regular user using JWTManager."""
    from app.auth.jwt_manager import JWTManager

    jwt_manager = JWTManager()
    token = jwt_manager.create_access_token(user_id=regular_user.user_id)
    return token


@pytest_asyncio.fixture
async def test_user_token(user_token):
    """Alias for user_token for DD-F004 tests."""
    return user_token


@pytest_asyncio.fixture
async def other_user(session: AsyncSession):
    """Create another user for ownership tests."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    # Use unique email per test to avoid duplicate key violations
    unique_email = f"other_{uuid.uuid4().hex[:8]}@example.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("OtherPass123!"),
        first_name="Other",
        last_name="User",
        is_active=True,
        is_verified=True,
        is_superuser=False
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def other_user_token(other_user):
    """Generate JWT token for another user for ownership tests."""
    from app.auth.jwt_manager import JWTManager

    jwt_manager = JWTManager()
    token = jwt_manager.create_access_token(user_id=other_user.user_id)
    return token


@pytest_asyncio.fixture
async def admin_token(admin_user):
    """Generate JWT token for admin user using JWTManager."""
    from app.auth.jwt_manager import JWTManager

    jwt_manager = JWTManager()
    token = jwt_manager.create_access_token(user_id=admin_user.user_id)
    return token


@pytest_asyncio.fixture
async def viewer_user(session: AsyncSession):
    """Create viewer user (no special permissions)."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    # Use unique email per test to avoid duplicate key violations
    unique_email = f"viewer_{uuid.uuid4().hex[:8]}@example.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("ViewerPass123!"),
        first_name="Viewer",
        last_name="User",
        is_active=True,
        is_verified=True,
        is_superuser=False
    )
    session.add(user)
    await session.flush()  # Get the user_id
    await session.commit()  # Commit so it's visible to all sessions
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def viewer_token(viewer_user):
    """Generate JWT token for viewer using JWTManager."""
    from app.auth.jwt_manager import JWTManager

    # Use JWTManager to create access token
    jwt_manager = JWTManager()
    token = jwt_manager.create_access_token(user_id=viewer_user.user_id)
    return token


@pytest_asyncio.fixture
async def user_podcast(session: AsyncSession, regular_user):
    """Create podcast owned by regular user."""
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast

    podcast = Podcast(
        title="User's Podcast",
        user_id=regular_user.id,
        description="Test podcast",
        is_active=True
    )
    session.add(podcast)
    await session.flush()  # Get podcast_id

    # Create UserPodcast relationship
    user_podcast_rel = UserPodcast(
        user_id=regular_user.id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    session.add(user_podcast_rel)

    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def test_podcast(session: AsyncSession, regular_user):
    """Create test podcast with content areas for DD-F004 tests."""
    from app.models.podcast import Podcast
    from app.models.content_area import PodcastContentArea
    from app.models.associations import UserPodcast

    podcast = Podcast(
        title="Test Podcast for DD-F004",
        user_id=regular_user.id,
        description="Test podcast",
        status="active",
        target_duration_minutes=20,
        language_code="en",
        is_active=True
    )
    session.add(podcast)
    await session.flush()

    # Create UserPodcast relationship
    user_podcast_rel = UserPodcast(
        user_id=regular_user.id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    session.add(user_podcast_rel)

    # Add content areas
    for content_area_id in [1, 2]:
        pca = PodcastContentArea(
            podcast_id=podcast.podcast_id,
            content_area_id=content_area_id
        )
        session.add(pca)

    await session.commit()
    await session.refresh(podcast)

    # Return in dict format for tests
    return {
        "podcast_id": podcast.podcast_id,
        "title": podcast.title,
        "user_id": podcast.user_id,
        "status": podcast.status
    }


@pytest_asyncio.fixture
async def other_user_podcast(session: AsyncSession):
    """Create podcast owned by another user."""
    from app.models.user import User
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast
    from app.auth.password import hash_password
    import uuid

    # Use unique email per test to avoid duplicate key violations
    unique_email = f"other_podcast_{uuid.uuid4().hex[:8]}@example.com"

    other_user = User(
        email=unique_email,
        hashed_password=hash_password("OtherPass123!"),
        first_name="Other",
        last_name="User",
        is_active=True,
        is_verified=True
    )
    session.add(other_user)
    await session.flush()

    podcast = Podcast(
        title="Other's Podcast",
        user_id=other_user.id,
        description="Other user's podcast",
        is_active=True
    )
    session.add(podcast)
    await session.flush()  # Get podcast_id

    # Create UserPodcast relationship
    user_podcast_rel = UserPodcast(
        user_id=other_user.id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    session.add(user_podcast_rel)

    await session.commit()
    await session.refresh(podcast)
    return podcast


# Legacy fixtures - keep for compatibility
@pytest.fixture
async def test_user(regular_user):
    """Legacy alias for regular_user."""
    return regular_user


@pytest_asyncio.fixture
async def async_session(session: AsyncSession):
    """Alias for session fixture for DD-05 classification tests."""
    return session


@pytest_asyncio.fixture
async def classified_articles(session: AsyncSession):
    """Create classified articles for testing article selection."""
    from datetime import datetime, timedelta, timezone
    from app.models import Podcast, RSSSource, RSSArticle, RSSArticleClassification
    from app.models.associations import UserPodcast
    import uuid

    # Create user first (required for podcast)
    from app.models.user import User
    from app.auth.password import hash_password

    # Use unique email per test to avoid duplicate key violations
    unique_email = f"test_{uuid.uuid4().hex[:8]}@example.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("TestPass123!"),
        first_name="Test",
        last_name="User",
        is_active=True,
        is_verified=True
    )
    session.add(user)
    await session.flush()

    # Create podcast
    podcast = Podcast(
        user_id=user.id,
        title="Test Podcast",
        description="Test podcast for article selection",
        target_duration_minutes=30,
        language_code="en"
    )
    session.add(podcast)
    await session.flush()

    # Create UserPodcast relationship
    user_podcast_rel = UserPodcast(
        user_id=user.id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    session.add(user_podcast_rel)

    # Create RSS source
    source = RSSSource(
        rss_name="Tech Feed",
        feed_url="https://example.com/feed",
        rss_areas=["technology"],
        is_active=True
    )
    session.add(source)
    await session.flush()

    articles = []
    base_date = datetime.now(timezone.utc)

    # High relevance, recent articles
    for i in range(5):
        article = RSSArticle(
            source_id=source.rss_id,
            title=f"Recent AI Article {i}",
            url=f"https://example.com/recent{i}",
            published_date=base_date - timedelta(hours=i),
            content="Article content about AI and technology. " * 100
        )
        session.add(article)
        await session.flush()

        classification = RSSArticleClassification(
            article_id=article.article_id,
            podcast_id=podcast.podcast_id,
            is_relevant=True,
            confidence_score=90 + i,
            status="completed"
        )
        session.add(classification)
        articles.append((article, classification))

    await session.commit()
    return {
        "podcast": podcast,
        "articles": articles
    }


# DD-07 Topic Selection & Script Generation Fixtures

@pytest_asyncio.fixture
async def sample_podcast(session: AsyncSession, regular_user):
    """Create sample podcast for DD-07 tests."""
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast

    podcast = Podcast(
        user_id=regular_user.id,
        title="Tech News Daily",
        description="Daily technology news podcast",
        language_code="en",
        target_duration_minutes=30,
        topic_focus="technology, AI, software",
        is_active=True,
    )
    session.add(podcast)
    await session.flush()

    # Create UserPodcast relationship
    user_podcast_rel = UserPodcast(
        user_id=regular_user.id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    session.add(user_podcast_rel)

    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def sample_episode(session: AsyncSession, sample_podcast):
    """Create sample episode for DD-07 tests."""
    from datetime import datetime, date
    from app.models.episode import Episode

    episode = Episode(
        podcast_id=sample_podcast.podcast_id,
        episode_number=1,
        title="Tech News - Test Episode",
        description="Test episode description",
        status="pending",
    )
    session.add(episode)
    await session.commit()
    await session.refresh(episode)
    return episode


@pytest_asyncio.fixture
async def sample_episodes(session: AsyncSession, sample_podcast):
    """Create multiple sample episodes for bulk operation tests."""
    from app.models.episode import Episode

    episodes = []
    for i in range(10):
        episode = Episode(
            podcast_id=sample_podcast.podcast_id,
            episode_number=i + 1,
            title=f"Tech News - Episode {i+1}",
            description=f"Test episode {i+1} description",
            status="pending" if i < 5 else "completed",
        )
        session.add(episode)
        episodes.append(episode)

    await session.commit()

    for ep in episodes:
        await session.refresh(ep)

    return episodes


@pytest_asyncio.fixture
async def regular_user_token(user_token):
    """Alias for regular user token for admin tests."""
    return user_token


@pytest_asyncio.fixture
async def test_db(session: AsyncSession):
    """Alias for session fixture for admin tests."""
    return session


@pytest_asyncio.fixture
async def sample_casters(session: AsyncSession, sample_podcast):
    """Create sample casters for DD-07 tests."""
    from app.models.caster import Caster, CasterRole

    casters = [
        Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Alex",
            caster_bio="Enthusiastic host",
            role=CasterRole.HOST.value,
            personality_traits='{"traits": ["enthusiastic", "knowledgeable"]}',
            voice_provider="VibeVoice",
            voice_filename="voice_alex_001.wav",
            language_code="en",
            is_active=True,
        ),
        Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Sam",
            caster_bio="Analytical co-host",
            role=CasterRole.GUEST.value,  # Changed from COHOST to GUEST (valid role)
            personality_traits='{"traits": ["analytical", "humorous"]}',
            voice_provider="VibeVoice",
            voice_filename="voice_sam_002.wav",
            language_code="en",
            is_active=True,
        ),
    ]

    session.add_all(casters)
    await session.commit()

    for caster in casters:
        await session.refresh(caster)

    return casters


@pytest_asyncio.fixture
async def rss_source(session: AsyncSession):
    """Create a basic RSS source for tests."""
    from app.models.rss import RSSSource

    source = RSSSource(
        rss_name="Test RSS Source",
        feed_url="https://example.com/feed",
        rss_areas=["technology"],
        is_active=True,
    )
    session.add(source)
    await session.flush()  # Use flush instead of commit to keep in transaction
    await session.refresh(source)  # Get the auto-generated ID
    return source


@pytest_asyncio.fixture
async def sample_classified_articles(session: AsyncSession, sample_podcast):
    """Create sample classified articles for DD-07 tests."""
    from datetime import datetime, timedelta, timezone
    from app.models.rss import RSSSource, RSSArticle
    from app.models.classification import RSSArticleClassification

    # Create RSS source
    source = RSSSource(
        rss_name="TechCrunch",
        feed_url="https://techcrunch.com/feed/",
        rss_areas=["technology"],
        is_active=True,
    )
    session.add(source)
    await session.flush()

    articles_with_classifications = []
    base_date = datetime.now(timezone.utc)

    article_data = [
        {
            "title": "AI Breakthrough in Healthcare",
            "content": "Major advancement in AI-powered diagnostics. " * 50,
            "score": 95,
        },
        {
            "title": "Quantum Computing Milestone",
            "content": "Google achieves quantum supremacy. " * 50,
            "score": 92,
        },
        {
            "title": "Climate Tech Innovation",
            "content": "New carbon capture technology. " * 50,
            "score": 88,
        },
    ]

    for i, data in enumerate(article_data):
        article = RSSArticle(
            source_id=source.rss_id,
            title=data["title"],
            url=f"https://example.com/article{i}",
            published_date=base_date - timedelta(hours=i),
            content=data["content"],
        )
        session.add(article)
        await session.flush()

        classification = RSSArticleClassification(
            article_id=article.article_id,
            podcast_id=sample_podcast.podcast_id,
            is_relevant=True,
            confidence_score=data["score"],
            status="completed",
        )
        session.add(classification)
        articles_with_classifications.append((article, classification))

    await session.commit()
    return articles_with_classifications


@pytest_asyncio.fixture
async def sample_topic(session: AsyncSession, sample_podcast):
    """Create sample topic for DD-07 tests."""
    from app.models.topic import Topic

    topic = Topic(
        podcast_id=sample_podcast.podcast_id,
        topic_title="AI Healthcare Revolution",
        topic_description="How AI is transforming medical diagnostics",
        topic_source="llm",
        status="active",
        is_used=False,
    )
    session.add(topic)
    await session.commit()
    await session.refresh(topic)
    return topic


# Task Registry Cleanup Fixture
# TEMPORARILY COMMENTED OUT TO TEST TIMEOUT ISSUE
# @pytest.fixture(autouse=True)
# def clear_task_registry():
#     """Clear task registry before each test to avoid registration conflicts."""
#     clear_registry = None
#     try:
#         from app.tasks.registry import clear_registry
#
#         # Clear before test
#         clear_registry()
#
#         yield
#
#         # Clear after test
#         if clear_registry:
#             clear_registry()
#     except ImportError:
#         # Registry module not available, skip clearing
#         yield


# Admin API Testing Fixtures (DD-F009)

@pytest_asyncio.fixture
async def client_admin(client: AsyncClient, admin_token: str):
    """
    Authenticated admin client for admin API testing.

    Returns AsyncClient with admin JWT token in Authorization header.
    Use this for testing admin-only endpoints.
    """
    client.headers["Authorization"] = f"Bearer {admin_token}"
    return client


@pytest_asyncio.fixture
async def client_user(client: AsyncClient, user_token: str):
    """
    Authenticated regular user client for admin API testing.

    Returns AsyncClient with regular user JWT token in Authorization header.
    Use this for testing authorization (403 responses).
    """
    client.headers["Authorization"] = f"Bearer {user_token}"
    return client


# Additional Auth/RBAC Testing Fixtures

@pytest_asyncio.fixture
async def existing_user(session: AsyncSession):
    """Create existing user for duplicate email tests."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    # Use unique email per test to avoid duplicate key violations
    unique_email = f"existing_{uuid.uuid4().hex[:8]}@example.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("ExistingPass123!"),
        first_name="Existing",
        last_name="User",
        is_active=True,
        is_verified=True
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def any_podcast(session: AsyncSession):
    """Create podcast for admin testing (not owned by admin)."""
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    # Use unique email per test to avoid duplicate key violations
    unique_email = f"podcast_owner_{uuid.uuid4().hex[:8]}@example.com"

    # Create owner
    owner = User(
        email=unique_email,
        hashed_password=hash_password("OwnerPass123!"),
        first_name="Podcast",
        last_name="Owner",
        is_active=True,
        is_verified=True
    )
    session.add(owner)
    await session.flush()

    # Create podcast
    podcast = Podcast(
        user_id=owner.id,
        title="Any Podcast",
        description="Test podcast for admin management",
        language_code="en",
        target_duration_minutes=30
    )
    session.add(podcast)
    await session.flush()

    # Create UserPodcast relationship
    user_podcast_rel = UserPodcast(
        user_id=owner.id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    session.add(user_podcast_rel)

    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def new_podcast(session: AsyncSession, regular_user):
    """Create new podcast for role assignment tests."""
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast

    podcast = Podcast(
        user_id=regular_user.id,
        title="New Podcast",
        description="Test podcast for role assignment",
        language_code="en",
        target_duration_minutes=30
    )
    session.add(podcast)
    await session.flush()

    # Create UserPodcast relationship
    user_podcast_rel = UserPodcast(
        user_id=regular_user.id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    session.add(user_podcast_rel)

    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def editor_user(session: AsyncSession):
    """Create editor user for RBAC tests."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    # Use unique email per test to avoid duplicate key violations
    unique_email = f"editor_{uuid.uuid4().hex[:8]}@example.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("EditorPass123!"),
        first_name="Editor",
        last_name="User",
        is_active=True,
        is_verified=True
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def editor_podcast(session: AsyncSession, editor_user):
    """Create podcast for editor testing."""
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast

    podcast = Podcast(
        user_id=editor_user.id,
        title="Editor Podcast",
        description="Test podcast for editor permissions",
        language_code="en",
        target_duration_minutes=30
    )
    session.add(podcast)
    await session.flush()

    # Create UserPodcast relationship
    user_podcast_rel = UserPodcast(
        user_id=editor_user.id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    session.add(user_podcast_rel)

    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def view_only_podcast(session: AsyncSession, viewer_user):
    """Create podcast for viewer testing.

    This podcast is owned by a DIFFERENT user, and viewer_user has only
    "viewer" role (not owner). This allows testing that viewers cannot edit.
    """
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    # Create a separate owner for this podcast
    unique_email = f"view_only_owner_{uuid.uuid4().hex[:8]}@example.com"
    owner = User(
        email=unique_email,
        hashed_password=hash_password("OwnerPass123!"),
        first_name="View Only",
        last_name="Owner",
        is_active=True,
        is_verified=True
    )
    session.add(owner)
    await session.flush()

    # Create podcast owned by the separate owner (NOT viewer_user)
    podcast = Podcast(
        user_id=owner.id,
        title="View Only Podcast",
        description="Test podcast for viewer permissions",
        language_code="en",
        target_duration_minutes=30
    )
    session.add(podcast)
    await session.flush()

    # Create UserPodcast relationship for owner
    owner_rel = UserPodcast(
        user_id=owner.id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    session.add(owner_rel)

    # Create UserPodcast relationship for viewer_user as "viewer" role
    viewer_rel = UserPodcast(
        user_id=viewer_user.id,
        podcast_id=podcast.podcast_id,
        role="viewer"
    )
    session.add(viewer_rel)

    await session.commit()
    await session.refresh(podcast)
    return podcast


# Note: Duplicate fixture definitions removed (lines 999-1127)
# These were duplicates of fixtures already defined above at lines 857-993


# ============================================================================
# F048 Tier Testing Fixtures
# ============================================================================

@pytest_asyncio.fixture
async def free_tier_config(session: AsyncSession):
    """Create Free tier configuration for testing."""
    from app.models.billing import TierConfiguration

    tier = TierConfiguration(
        tier_name="free",
        display_name="Free Tier",
        description="Perfect for trying out PodForger",
        monthly_minutes_quota=30,
        max_podcasts=3,
        max_episode_duration_minutes=15,
        retention_days=60,
        can_publish_publicly=False,
        has_analytics=False,
        has_youtube_integration=False,
        has_rss_feeds=False,
        is_active=True,
        sort_order=1
    )
    session.add(tier)
    await session.commit()
    await session.refresh(tier)
    return tier


@pytest_asyncio.fixture
async def pro_tier_config(session: AsyncSession):
    """Create Pro tier configuration for testing."""
    from app.models.billing import TierConfiguration

    tier = TierConfiguration(
        tier_name="pro",
        display_name="Pro Tier",
        description="Full access with all premium features",
        monthly_minutes_quota=240,
        max_podcasts=None,  # Unlimited
        max_episode_duration_minutes=60,
        retention_days=365,
        can_publish_publicly=True,
        has_analytics=True,
        has_youtube_integration=True,
        has_rss_feeds=True,
        is_active=True,
        sort_order=2
    )
    session.add(tier)
    await session.commit()
    await session.refresh(tier)
    return tier


@pytest.fixture
def mock_notification_service(mocker):
    """Mock notification service for downgrade tests."""
    from unittest.mock import AsyncMock

    mock_service = mocker.MagicMock()
    mock_service.send_downgrade_notification = AsyncMock(return_value=None)
    return mock_service


# ============================================================================
# Pytest Configuration
# ============================================================================

def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests (fast, no DB)")
    config.addinivalue_line("markers", "integration: Integration tests (requires DB)")
    config.addinivalue_line("markers", "e2e: End-to-end tests (requires full system)")
    config.addinivalue_line("markers", "slow: Slow tests (>5 seconds)")
    config.addinivalue_line("markers", "requires_db: Tests that require PostgreSQL database")


# ============================================================================
# F070 NextAuth.js Migration Fixtures
# ============================================================================

@pytest_asyncio.fixture
async def google_user(session: AsyncSession):
    """Create user with Google ID linked for OAuth testing."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    unique_email = f"google_{uuid.uuid4().hex[:8]}@gmail.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("GoogleUserPass123!"),
        first_name="Google",
        last_name="User",
        is_active=True,
        is_verified=True,
        is_superuser=False,
        google_id=f"google-user-id-{uuid.uuid4().hex[:12]}",
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def reset_token(session: AsyncSession, regular_user):
    """Create valid password reset token for testing."""
    from datetime import datetime, timedelta, timezone
    from app.models.password_reset_token import PasswordResetToken
    import secrets

    token = PasswordResetToken(
        user_id=regular_user.id,
        token=secrets.token_urlsafe(32),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        used_at=None,
    )
    session.add(token)
    await session.commit()
    await session.refresh(token)
    return token


@pytest_asyncio.fixture
async def expired_reset_token(session: AsyncSession, regular_user):
    """Create expired password reset token for testing."""
    from datetime import datetime, timedelta, timezone
    from app.models.password_reset_token import PasswordResetToken
    import secrets

    token = PasswordResetToken(
        user_id=regular_user.id,
        token=secrets.token_urlsafe(32),
        expires_at=datetime.now(timezone.utc) - timedelta(hours=1),  # Expired
        used_at=None,
    )
    session.add(token)
    await session.commit()
    await session.refresh(token)
    return token


@pytest_asyncio.fixture
async def used_reset_token(session: AsyncSession, regular_user):
    """Create already-used password reset token for testing."""
    from datetime import datetime, timedelta, timezone
    from app.models.password_reset_token import PasswordResetToken
    import secrets

    token = PasswordResetToken(
        user_id=regular_user.id,
        token=secrets.token_urlsafe(32),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        used_at=datetime.now(timezone.utc) - timedelta(minutes=30),  # Already used
    )
    session.add(token)
    await session.commit()
    await session.refresh(token)
    return token
