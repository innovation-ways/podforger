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

# Add tests directory to Python path for test configuration
tests_dir = Path(__file__).parent.parent.parent / "tests"
if str(tests_dir) not in sys.path:
    sys.path.insert(0, str(tests_dir))

# Import centralized test configuration
from config.settings import get_database_url

# Get test database URL from centralized config
TEST_DATABASE_URL = get_database_url()

# CRITICAL: Set test database URL BEFORE importing any app code
# This prevents Settings from loading the main database URL from .env
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

# Now safe to import app code
from app.core.database import Base

# Import all models to register them with Base.metadata
import app.models  # noqa: F401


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
        print(f"\n[SETUP] No tables found, creating from SQLAlchemy models for unit tests...")
        Base.metadata.create_all(engine)

        # Verify tables were created
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        print(f"[SETUP] Created {len(tables)} tables from SQLAlchemy models")
        print(f"[SETUP] Sample tables: {sorted(tables)[:10]}...")
    else:
        print(f"\n[SETUP] Using test database with {len(tables)} tables (via Alembic migrations)")
        print(f"[SETUP] Sample tables: {sorted(tables)[:10]}...")

    yield

    # Teardown: Clear table data while preserving schema
    print(f"\n[TEARDOWN] Clearing table data for clean state...")
    try:
        from sqlalchemy import text
        with engine.begin() as conn:
            # Disable foreign key checks temporarily
            conn.execute(text("SET session_replication_role = 'replica'"))

            # Get all table names
            inspector = inspect(engine)
            tables = inspector.get_table_names()

            # Truncate all tables (clear data but keep schema)
            for table_name in tables:
                try:
                    conn.execute(text(f'TRUNCATE TABLE "{table_name}" CASCADE'))
                except Exception as e:
                    print(f"[WARNING] Could not truncate table {table_name}: {e}")

            # Re-enable foreign key checks
            conn.execute(text("SET session_replication_role = 'origin'"))

        print(f"[TEARDOWN] Successfully cleared data from {len(tables)} tables")
    except Exception as e:
        print(f"[ERROR] Failed to clear table data: {e}")
    finally:
        engine.dispose()


@pytest.fixture(scope="session")
def seed_prompt_templates_for_unit_tests(setup_test_db):
    """
    Seed prompt templates once per test session after tables are created.

    This ensures prompt templates are available for all unit tests that need them.

    Uses asyncio.run() to execute async seeding in a sync fixture,
    avoiding scope mismatch with function-scoped event_loop.
    """
    async def _do_seed():
        from app.seeds.prompt_templates_seed import seed_prompts
        from sqlalchemy.orm import sessionmaker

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

    # Run async function in sync fixture
    asyncio.run(_do_seed())
    return True


@pytest_asyncio.fixture(scope="function")
async def session(setup_test_db, seed_prompt_templates_for_unit_tests) -> AsyncGenerator[AsyncSession, None]:
    """
    Create clean database session for each test.

    Explicitly depends on setup_test_db and seed_prompt_templates_for_unit_tests,
    so DB setup and seeding only happens when tests actually use this fixture.

    Each test gets its own engine and connection in its event loop.
    This avoids event loop binding issues with asyncpg.
    Data is cleaned up after each test by TRUNCATING all tables.
    """
    # Create engine for this test in the current event loop
    engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)

    # Create connection and session
    async with engine.connect() as conn:
        sess = AsyncSession(bind=conn, expire_on_commit=False)

        yield sess

        # Close session
        await sess.close()

        # Clean up data from all tables after test using DELETE
        # Note: We use DELETE instead of TRUNCATE to avoid lock issues
        async with engine.begin() as cleanup_conn:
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

    # Dispose engine
    await engine.dispose()


# Authentication test fixtures
from httpx import AsyncClient
from app.core.database import get_db


@pytest_asyncio.fixture
async def client(session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """HTTP client for API testing with test database override."""
    from app.main import app  # Import only when fixture is used
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession as AS
    from sqlalchemy.pool import NullPool

    # Create engine for test database
    test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)

    # Override get_db dependency to create new sessions on test database
    async def override_get_db():
        async with AS(test_engine, expire_on_commit=False) as test_session:
            try:
                yield test_session
                await test_session.commit()
            except Exception:
                await test_session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

    # Clean up override and engine
    app.dependency_overrides.clear()
    await test_engine.dispose()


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
    """Generate JWT token for regular user using FastAPI-Users JWT strategy."""
    from app.auth.backend import get_jwt_strategy

    # Use the same JWT strategy that the app uses
    jwt_strategy = get_jwt_strategy()
    token = await jwt_strategy.write_token(regular_user)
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
    from app.auth.backend import get_jwt_strategy

    # Use the same JWT strategy that the app uses
    jwt_strategy = get_jwt_strategy()
    token = await jwt_strategy.write_token(other_user)
    return token


@pytest_asyncio.fixture
async def admin_token(admin_user):
    """Generate JWT token for admin user using FastAPI-Users JWT strategy."""
    from app.auth.backend import get_jwt_strategy

    # Use the same JWT strategy that the app uses
    jwt_strategy = get_jwt_strategy()
    token = await jwt_strategy.write_token(admin_user)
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
    """Generate JWT token for viewer using FastAPI-Users JWT strategy."""
    from app.auth.backend import get_jwt_strategy

    # Use the same JWT strategy that the app uses
    jwt_strategy = get_jwt_strategy()
    token = await jwt_strategy.write_token(viewer_user)
    return token


@pytest_asyncio.fixture
async def user_podcast(session: AsyncSession, regular_user):
    """Create podcast owned by regular user."""
    from app.models.podcast import Podcast

    podcast = Podcast(
        title="User's Podcast",
        user_id=regular_user.user_id,
        description="Test podcast",
        is_active=True
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def test_podcast(session: AsyncSession, regular_user):
    """Create test podcast with content areas for DD-F004 tests."""
    from app.models.podcast import Podcast
    from app.models.content_area import PodcastContentArea

    podcast = Podcast(
        title="Test Podcast for DD-F004",
        user_id=regular_user.user_id,
        description="Test podcast",
        status="active",
        target_duration_minutes=20,
        language_code="en",
        is_active=True
    )
    session.add(podcast)
    await session.flush()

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
        user_id=other_user.user_id,
        description="Other user's podcast",
        is_active=True
    )
    session.add(podcast)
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
        user_id=user.user_id,
        title="Test Podcast",
        description="Test podcast for article selection",
        target_duration_minutes=30,
        language_code="en"
    )
    session.add(podcast)
    await session.flush()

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

    podcast = Podcast(
        user_id=regular_user.user_id,
        title="Tech News Daily",
        description="Daily technology news podcast",
        language_code="en",
        target_duration_minutes=30,
        topic_focus="technology, AI, software",
        is_active=True,
    )
    session.add(podcast)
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
@pytest.fixture(autouse=True)
def clear_task_registry():
    """Clear task registry before each test to avoid registration conflicts."""
    clear_registry = None
    try:
        from app.tasks.registry import clear_registry

        # Clear before test
        clear_registry()

        yield

        # Clear after test
        if clear_registry:
            clear_registry()
    except ImportError:
        # Registry module not available, skip clearing
        yield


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
        user_id=owner.user_id,
        title="Any Podcast",
        description="Test podcast for admin management",
        language_code="en",
        target_duration_minutes=30
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def new_podcast(session: AsyncSession, regular_user):
    """Create new podcast for role assignment tests."""
    from app.models.podcast import Podcast

    podcast = Podcast(
        user_id=regular_user.user_id,
        title="New Podcast",
        description="Test podcast for role assignment",
        language_code="en",
        target_duration_minutes=30
    )
    session.add(podcast)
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

    podcast = Podcast(
        user_id=editor_user.user_id,
        title="Editor Podcast",
        description="Test podcast for editor permissions",
        language_code="en",
        target_duration_minutes=30
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def view_only_podcast(session: AsyncSession, viewer_user):
    """Create podcast for viewer testing."""
    from app.models.podcast import Podcast

    podcast = Podcast(
        user_id=viewer_user.user_id,
        title="View Only Podcast",
        description="Test podcast for viewer permissions",
        language_code="en",
        target_duration_minutes=30
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


# ============================================================================
# Additional Test Fixtures for Auth/RBAC Tests
# ============================================================================

@pytest_asyncio.fixture
async def existing_user(session: AsyncSession):
    """Create existing user for duplicate email tests."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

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
    from app.models.user import User
    from app.models.podcast import Podcast
    from app.auth.password import hash_password
    import uuid

    unique_email = f"podcast_owner_{uuid.uuid4().hex[:8]}@example.com"

    owner = User(
        email=unique_email,
        hashed_password=hash_password("OwnerPass123!"),
        first_name="Podcast",
        last_name="Owner",
        is_active=True,
        is_verified=True
    )
    session.add(owner)
    await session.commit()
    await session.refresh(owner)

    podcast = Podcast(
        user_id=owner.id,
        title=f"Any Podcast {uuid.uuid4().hex[:8]}",
        description="Test podcast for admin"
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def new_podcast(session: AsyncSession, regular_user):
    """Create new podcast for role assignment tests."""
    from app.models.podcast import Podcast
    import uuid

    podcast = Podcast(
        user_id=regular_user.id,
        title=f"New Podcast {uuid.uuid4().hex[:8]}",
        description="Test podcast for roles"
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def editor_user(session: AsyncSession):
    """Create editor user for RBAC tests."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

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
    import uuid

    podcast = Podcast(
        user_id=editor_user.id,
        title=f"Editor Podcast {uuid.uuid4().hex[:8]}",
        description="Test podcast owned by editor"
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def view_only_podcast(session: AsyncSession, viewer_user):
    """Create podcast for viewer testing."""
    from app.models.podcast import Podcast
    import uuid

    podcast = Podcast(
        user_id=viewer_user.id,
        title=f"Viewer Podcast {uuid.uuid4().hex[:8]}",
        description="Test podcast for viewer"
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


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
