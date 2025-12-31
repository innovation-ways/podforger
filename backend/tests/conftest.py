"""
Pytest configuration with Testcontainers for isolated database testing.

This configuration uses:
- Testcontainers: Fresh PostgreSQL container per test session
- Transaction Rollback: Each test runs in a transaction that rolls back
- Allure: Rich test reporting with attachments

Benefits:
- No deadlocks: Fresh container = fresh database
- No data contamination: Transaction rollback isolates tests
- Fast: No cleanup between tests, just rollback
- Parallel-safe: Each worker can have its own container
"""

# CRITICAL: Disable slowapi rate limiting BEFORE any app imports
# This must be at module level, before pytest fixtures run
import os

os.environ["RATE_LIMIT_ENABLED"] = "false"
import sys
import asyncio
import tempfile
from pathlib import Path
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
import allure
from testcontainers.postgres import PostgresContainer
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import NullPool

# Add project paths
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "tests"))

# Register reporting hooks plugin
# DISABLED FOR DEBUGGING
# pytest_plugins = ["tests.conftest_reporting"]


# =============================================================================
# Environment Configuration (Session Scope, Runs First)
# =============================================================================


@pytest.fixture(scope="session", autouse=True)
def configure_environment():
    """Configure app environment before any imports."""
    # Set up test storage
    test_storage = tempfile.mkdtemp(prefix="podforger_test_")
    os.environ["STORAGE_MODE"] = "local"
    os.environ["LOCAL_STORAGE_PATH"] = test_storage

    # Disable external services in tests
    os.environ.setdefault("STRIPE_SECRET_KEY", "sk_test_fake")
    os.environ.setdefault("STRIPE_WEBHOOK_SECRET", "whsec_test_fake")

    # Note: RATE_LIMIT_ENABLED=false is already set at module level (line 20)
    # This is kept for documentation and as a safety measure

    yield

    # Cleanup temp storage
    import shutil

    shutil.rmtree(test_storage, ignore_errors=True)


# =============================================================================
# Testcontainers PostgreSQL Fixtures
# =============================================================================


@pytest.fixture(scope="session")
def postgres_container(configure_environment):
    """
    Spin up a fresh PostgreSQL container for this test session.

    - Container starts before any tests run
    - Container is destroyed after all tests complete
    - Each test session gets a completely fresh database
    """
    with allure.step("Starting PostgreSQL container"):
        postgres = PostgresContainer(
            image="postgres:15",
            username="podforger_test",
            password="test",
            dbname="podforger_test",
        )
        postgres.start()

        # Log container info for debugging
        allure.attach(
            f"Host: {postgres.get_container_host_ip()}\n"
            f"Port: {postgres.get_exposed_port(5432)}\n"
            f"Database: podforger_test\n"
            f"User: podforger_test",
            name="PostgreSQL Container Info",
            attachment_type=allure.attachment_type.TEXT,
        )

        yield postgres

    with allure.step("Stopping PostgreSQL container"):
        postgres.stop()


@pytest.fixture(scope="session")
def database_url(postgres_container):
    """Get the async database URL for the container."""
    # Get sync URL and convert to async
    sync_url = postgres_container.get_connection_url()
    # Convert: postgresql://... -> postgresql+asyncpg://...
    async_url = sync_url.replace("postgresql://", "postgresql+asyncpg://")
    # Also handle psycopg2 driver if present
    async_url = async_url.replace("psycopg2", "asyncpg")

    # Set for app code that reads DATABASE_URL
    os.environ["DATABASE_URL"] = async_url
    os.environ["TEST_DATABASE_URL"] = async_url

    allure.attach(async_url, name="Database URL", attachment_type=allure.attachment_type.TEXT)
    return async_url


@pytest.fixture(scope="session")
def sync_database_url(postgres_container):
    """Get the sync database URL for migrations."""
    return postgres_container.get_connection_url()


# =============================================================================
# Database Engine & Session Fixtures
# =============================================================================


@pytest.fixture(scope="session")
def async_engine(database_url):
    """Create async SQLAlchemy engine."""
    engine = create_async_engine(
        database_url,
        echo=False,
        pool_pre_ping=True,
        poolclass=NullPool,
    )
    return engine


@pytest.fixture(scope="session")
def async_session_factory(async_engine):
    """Create async session factory."""
    return async_sessionmaker(
        async_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )


# =============================================================================
# Schema Setup (Create Tables)
# =============================================================================


@pytest.fixture(scope="session")
def setup_database_schema(database_url, async_engine, configure_environment):
    """
    Create database schema using SQLAlchemy metadata.

    This is faster than Alembic for testing and avoids driver conflicts.
    For production, Alembic migrations are still used.

    NOTE: Not autouse - only triggered when tests request database fixtures.
    This prevents unnecessary container startup for unit tests.
    """
    with allure.step("Creating database schema"):

        async def create_schema():
            # Import after DATABASE_URL is set
            from app.core.database import Base
            import app.models  # noqa: F401 - triggers model registration

            async with async_engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)

        asyncio.run(create_schema())

        allure.attach(
            "Schema created successfully using SQLAlchemy metadata",
            name="Schema Creation",
            attachment_type=allure.attachment_type.TEXT,
        )

    # Seed prompt templates (required by many tests)
    with allure.step("Seeding prompt templates"):

        async def seed():
            from app.seeds.prompt_templates_seed import seed_prompts

            session_maker = async_sessionmaker(
                async_engine, class_=AsyncSession, expire_on_commit=False
            )
            async with session_maker() as session:
                try:
                    await seed_prompts(session)
                except Exception as e:
                    print(f"[INFO] Prompt templates may already exist: {e}")
                    await session.rollback()

        asyncio.run(seed())

    # Seed notification config (required by notification tests)
    with allure.step("Seeding notification config"):

        async def seed_notifications():
            from app.seeds.notification_config_seed import seed_notification_config

            session_maker = async_sessionmaker(
                async_engine, class_=AsyncSession, expire_on_commit=False
            )
            async with session_maker() as session:
                try:
                    await seed_notification_config(session)
                except Exception as e:
                    print(f"[INFO] Notification config may already exist: {e}")
                    await session.rollback()

        asyncio.run(seed_notifications())

    # Seed tier configurations (required by pricing tests)
    with allure.step("Seeding tier configurations"):

        async def seed_tiers():
            from app.seeds.tier_config_seed import seed_tier_configurations

            session_maker = async_sessionmaker(
                async_engine, class_=AsyncSession, expire_on_commit=False
            )
            async with session_maker() as session:
                try:
                    await seed_tier_configurations(session)
                except Exception as e:
                    print(f"[INFO] Tier configurations may already exist: {e}")
                    await session.rollback()

        asyncio.run(seed_tiers())

    # Seed caster references (required by podcast caster tests)
    with allure.step("Seeding caster references"):

        async def seed_casters():
            from app.seeds.caster_ref_seed import seed_caster_refs

            session_maker = async_sessionmaker(
                async_engine, class_=AsyncSession, expire_on_commit=False
            )
            async with session_maker() as session:
                try:
                    await seed_caster_refs(session)
                except Exception as e:
                    print(f"[INFO] Caster references may already exist: {e}")
                    await session.rollback()

        asyncio.run(seed_casters())

    # Seed email verification config (required by email verification tests)
    with allure.step("Seeding email verification config"):

        async def seed_email_verification_config():
            """Seed email verification configuration values."""
            from app.models.podforger_config import PodforgerConfig

            session_maker = async_sessionmaker(
                async_engine, class_=AsyncSession, expire_on_commit=False
            )
            async with session_maker() as session:
                try:
                    configs = [
                        PodforgerConfig(
                            module="email_verification",
                            config_key="email_verification_rate_limit_per_day",
                            config_value="5",
                            value_type="integer",
                            description="Maximum verification emails per user per day",
                            is_editable=True,
                        ),
                        PodforgerConfig(
                            module="email_verification",
                            config_key="email_change_rate_limit_per_week",
                            config_value="3",
                            value_type="integer",
                            description="Maximum email change requests per user per week",
                            is_editable=True,
                        ),
                    ]
                    for config in configs:
                        session.add(config)
                    await session.commit()
                except Exception as e:
                    print(f"[INFO] Email verification config may already exist: {e}")
                    await session.rollback()

        asyncio.run(seed_email_verification_config())

    yield


# =============================================================================
# Per-Test Session Fixture (Transaction Rollback Pattern)
# =============================================================================


@pytest_asyncio.fixture
async def session(async_engine, setup_database_schema) -> AsyncGenerator[AsyncSession, None]:
    """
    Provide a database session for each test with transaction isolation.

    Uses connection-level transaction that rolls back after each test.
    This ensures complete isolation between tests without truncation.
    """
    # Get a connection and start a transaction
    async with async_engine.connect() as conn:
        # Start outer transaction that we'll rollback
        trans = await conn.begin()

        # Create session bound to this connection
        async_session = AsyncSession(bind=conn, expire_on_commit=False)

        try:
            yield async_session
        finally:
            await async_session.close()
            # Rollback the transaction - all changes discarded
            await trans.rollback()


@pytest_asyncio.fixture
async def db_session(session: AsyncSession) -> AsyncSession:
    """Alias for session fixture for backward compatibility."""
    return session


# =============================================================================
# HTTP Client Fixtures
# =============================================================================


@pytest_asyncio.fixture
async def client(session: AsyncSession, async_engine) -> AsyncGenerator:
    """
    HTTP client for API testing.

    Overrides FastAPI's get_db dependency to use the test session.
    This ensures the API sees the same data as the test fixtures.
    """
    from httpx import AsyncClient, ASGITransport
    from app.main import app
    from app.core.database import get_db

    # Use the same session as the test so API can see fixture data
    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def async_client(client):
    """Alias for client fixture."""
    return client


# =============================================================================
# Factory Fixtures
# =============================================================================


@pytest.fixture(scope="session")
def factory():
    """Provide TestDataFactory instance."""
    from tests.utils.factories import TestDataFactory

    return TestDataFactory()


# =============================================================================
# User Fixtures
# =============================================================================


@pytest_asyncio.fixture
async def admin_user(session: AsyncSession):
    """Create admin user for testing."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    unique_email = f"admin_{uuid.uuid4().hex[:8]}@example.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("AdminPass123!"),
        first_name="Admin",
        last_name="User",
        is_active=True,
        is_verified=True,
        is_superuser=True,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def regular_user(session: AsyncSession):
    """Create regular user for testing."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    unique_email = f"user_{uuid.uuid4().hex[:8]}@example.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("UserPass123!"),
        first_name="Regular",
        last_name="User",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_user(regular_user):
    """Alias for regular_user."""
    return regular_user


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

    unique_email = f"inactive_{uuid.uuid4().hex[:8]}@example.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("InactivePass123!"),
        first_name="Inactive",
        last_name="User",
        is_active=False,
        is_verified=True,
        is_superuser=False,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def other_user(session: AsyncSession):
    """Create another user for ownership tests."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    unique_email = f"other_{uuid.uuid4().hex[:8]}@example.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("OtherPass123!"),
        first_name="Other",
        last_name="User",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def viewer_user(session: AsyncSession):
    """Create viewer user (no special permissions)."""
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    unique_email = f"viewer_{uuid.uuid4().hex[:8]}@example.com"

    user = User(
        email=unique_email,
        hashed_password=hash_password("ViewerPass123!"),
        first_name="Viewer",
        last_name="User",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)
    return user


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
        is_verified=True,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)
    return user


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
    await session.flush()
    await session.refresh(user)
    return user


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
        is_verified=True,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)
    return user


# =============================================================================
# Token Fixtures
# =============================================================================


@pytest_asyncio.fixture
async def user_token(regular_user):
    """Generate JWT token for regular user."""
    from app.auth.jwt_manager import JWTManager

    jwt_manager = JWTManager()
    return jwt_manager.create_access_token(user_id=regular_user.user_id)


@pytest_asyncio.fixture
async def test_user_token(user_token):
    """Alias for user_token."""
    return user_token


@pytest_asyncio.fixture
async def admin_token(admin_user):
    """Generate JWT token for admin user."""
    from app.auth.jwt_manager import JWTManager

    jwt_manager = JWTManager()
    return jwt_manager.create_access_token(user_id=admin_user.user_id)


@pytest_asyncio.fixture
async def other_user_token(other_user):
    """Generate JWT token for other user."""
    from app.auth.jwt_manager import JWTManager

    jwt_manager = JWTManager()
    return jwt_manager.create_access_token(user_id=other_user.user_id)


@pytest_asyncio.fixture
async def viewer_token(viewer_user):
    """Generate JWT token for viewer user."""
    from app.auth.jwt_manager import JWTManager

    jwt_manager = JWTManager()
    return jwt_manager.create_access_token(user_id=viewer_user.user_id)


@pytest_asyncio.fixture
async def jwt_token(test_user_token):
    """Alias for test_user_token."""
    return test_user_token


@pytest_asyncio.fixture
async def regular_user_token(user_token):
    """Alias for user_token."""
    return user_token


@pytest_asyncio.fixture
async def admin_jwt_token(admin_token):
    """Alias for admin_token."""
    return admin_token


# =============================================================================
# Authenticated Client Fixtures
# =============================================================================


@pytest_asyncio.fixture
async def authenticated_client(client, test_user_token):
    """HTTP client with JWT authentication."""
    client.headers["Authorization"] = f"Bearer {test_user_token}"
    return client


@pytest_asyncio.fixture
async def client_admin(client, admin_token):
    """HTTP client with admin JWT authentication."""
    client.headers["Authorization"] = f"Bearer {admin_token}"
    return client


@pytest_asyncio.fixture
async def client_user(client, user_token):
    """HTTP client with regular user JWT authentication."""
    client.headers["Authorization"] = f"Bearer {user_token}"
    return client


@pytest.fixture
def admin_headers(admin_token: str) -> dict:
    """Create admin headers."""
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def auth_headers(user_token: str) -> dict:
    """Create user headers."""
    return {"Authorization": f"Bearer {user_token}"}


# =============================================================================
# Podcast Fixtures
# =============================================================================


@pytest_asyncio.fixture
async def user_podcast(session: AsyncSession, regular_user):
    """Create podcast owned by regular user."""
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast

    podcast = Podcast(
        title="User's Podcast",
        user_id=regular_user.user_id,
        description="Test podcast",
        is_active=True,
    )
    session.add(podcast)
    await session.flush()

    user_podcast_rel = UserPodcast(
        user_id=regular_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    session.add(user_podcast_rel)
    await session.flush()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def test_podcast(session: AsyncSession, regular_user):
    """Create test podcast with content areas."""
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast

    podcast = Podcast(
        title="Test Podcast",
        user_id=regular_user.user_id,
        description="Test podcast",
        status="active",
        target_duration_minutes=20,
        language_code="en",
        is_active=True,
    )
    session.add(podcast)
    await session.flush()

    user_podcast_rel = UserPodcast(
        user_id=regular_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    session.add(user_podcast_rel)
    await session.flush()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def sample_podcast(session: AsyncSession, regular_user):
    """Create sample podcast for DD-07 tests."""
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast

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
    await session.flush()

    user_podcast_rel = UserPodcast(
        user_id=regular_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    session.add(user_podcast_rel)
    await session.flush()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def other_user_podcast(session: AsyncSession):
    """Create podcast owned by another user."""
    from app.models.user import User
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast
    from app.auth.password import hash_password
    import uuid

    unique_email = f"other_podcast_{uuid.uuid4().hex[:8]}@example.com"

    other_user = User(
        email=unique_email,
        hashed_password=hash_password("OtherPass123!"),
        first_name="Other",
        last_name="User",
        is_active=True,
        is_verified=True,
    )
    session.add(other_user)
    await session.flush()

    podcast = Podcast(
        title="Other's Podcast",
        user_id=other_user.user_id,
        description="Other user's podcast",
        is_active=True,
    )
    session.add(podcast)
    await session.flush()

    user_podcast_rel = UserPodcast(
        user_id=other_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    session.add(user_podcast_rel)
    await session.flush()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def any_podcast(session: AsyncSession):
    """Create podcast for admin testing (not owned by admin)."""
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast
    from app.models.user import User
    from app.auth.password import hash_password
    import uuid

    unique_email = f"podcast_owner_{uuid.uuid4().hex[:8]}@example.com"

    owner = User(
        email=unique_email,
        hashed_password=hash_password("OwnerPass123!"),
        first_name="Podcast",
        last_name="Owner",
        is_active=True,
        is_verified=True,
    )
    session.add(owner)
    await session.flush()

    podcast = Podcast(
        user_id=owner.user_id,
        title="Any Podcast",
        description="Test podcast for admin management",
        language_code="en",
        target_duration_minutes=30,
    )
    session.add(podcast)
    await session.flush()

    user_podcast_rel = UserPodcast(
        user_id=owner.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    session.add(user_podcast_rel)
    await session.flush()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def new_podcast(session: AsyncSession, regular_user):
    """Create new podcast for role assignment tests."""
    from app.models.podcast import Podcast
    from app.models.associations import UserPodcast

    podcast = Podcast(
        user_id=regular_user.user_id,
        title="New Podcast",
        description="Test podcast for role assignment",
        language_code="en",
        target_duration_minutes=30,
    )
    session.add(podcast)
    await session.flush()

    user_podcast_rel = UserPodcast(
        user_id=regular_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    session.add(user_podcast_rel)
    await session.flush()
    await session.refresh(podcast)
    return podcast


# =============================================================================
# Episode Fixtures
# =============================================================================


@pytest_asyncio.fixture
async def sample_episode(session: AsyncSession, sample_podcast):
    """Create sample episode."""
    from app.models.episode import Episode

    episode = Episode(
        podcast_id=sample_podcast.podcast_id,
        episode_number=1,
        title="Tech News - Test Episode",
        description="Test episode description",
        status="pending",
    )
    session.add(episode)
    await session.flush()
    await session.refresh(episode)
    return episode


@pytest_asyncio.fixture
async def sample_episodes(session: AsyncSession, sample_podcast):
    """Create multiple sample episodes."""
    from app.models.episode import Episode

    episodes = []
    for i in range(10):
        episode = Episode(
            podcast_id=sample_podcast.podcast_id,
            episode_number=i + 1,
            title=f"Tech News - Episode {i + 1}",
            description=f"Test episode {i + 1} description",
            status="pending" if i < 5 else "completed",
        )
        session.add(episode)
        episodes.append(episode)

    await session.flush()
    for ep in episodes:
        await session.refresh(ep)

    return episodes


@pytest_asyncio.fixture
async def test_episode(session: AsyncSession, test_podcast):
    """Create test episode for test_podcast."""
    from app.models.episode import Episode

    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        description="Test episode description",
        status="pending",
        audio_duration_seconds=600,  # 10 minutes for playback tests
    )
    session.add(episode)
    await session.flush()
    await session.refresh(episode)
    return episode


# =============================================================================
# RSS Fixtures
# =============================================================================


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
    await session.flush()
    await session.refresh(source)
    return source


@pytest_asyncio.fixture
async def sample_rss_source(rss_source):
    """Alias for rss_source."""
    return rss_source


# =============================================================================
# Caster Fixtures
# =============================================================================


@pytest_asyncio.fixture
async def sample_casters(session: AsyncSession, sample_podcast):
    """Create sample casters."""
    from app.models.caster import Caster, CasterRole

    casters = [
        Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Alex",
            caster_bio="Enthusiastic host",
            role=CasterRole.HOST.value,
            personality_traits={"traits": ["enthusiastic", "knowledgeable"]},
            voice_provider="VibeVoice",
            voice_filename="voice_alex_001.wav",
            language_code="en",
            is_active=True,
        ),
        Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Sam",
            caster_bio="Analytical co-host",
            role=CasterRole.GUEST.value,
            personality_traits={"traits": ["analytical", "humorous"]},
            voice_provider="VibeVoice",
            voice_filename="voice_sam_002.wav",
            language_code="en",
            is_active=True,
        ),
    ]

    session.add_all(casters)
    await session.flush()
    for caster in casters:
        await session.refresh(caster)

    return casters


# =============================================================================
# Topic Fixtures
# =============================================================================


@pytest_asyncio.fixture
async def sample_topic(session: AsyncSession, sample_podcast):
    """Create sample topic."""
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
    await session.flush()
    await session.refresh(topic)
    return topic


# =============================================================================
# Tier Configuration Fixtures
# =============================================================================


@pytest_asyncio.fixture
async def free_tier_config(session: AsyncSession):
    """Get or create Free tier configuration."""
    from app.models.billing import TierConfiguration
    from sqlalchemy import select

    # Try to get existing tier first (from seed data)
    result = await session.execute(
        select(TierConfiguration).where(TierConfiguration.tier_name == "free")
    )
    tier = result.scalar_one_or_none()

    if tier:
        return tier

    # Create if not exists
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
        sort_order=1,
    )
    session.add(tier)
    await session.flush()
    await session.refresh(tier)
    return tier


@pytest_asyncio.fixture
async def pro_tier_config(session: AsyncSession):
    """Get or create Pro tier configuration."""
    from app.models.billing import TierConfiguration
    from sqlalchemy import select

    # Try to get existing tier first (from seed data)
    result = await session.execute(
        select(TierConfiguration).where(TierConfiguration.tier_name == "pro")
    )
    tier = result.scalar_one_or_none()

    if tier:
        return tier

    # Create if not exists
    tier = TierConfiguration(
        tier_name="pro",
        display_name="Pro Tier",
        description="Full access with all premium features",
        monthly_minutes_quota=240,
        max_podcasts=None,
        max_episode_duration_minutes=60,
        retention_days=365,
        can_publish_publicly=True,
        has_analytics=True,
        has_youtube_integration=True,
        has_rss_feeds=True,
        is_active=True,
        sort_order=2,
    )
    session.add(tier)
    await session.flush()
    await session.refresh(tier)
    return tier


# =============================================================================
# Password Reset Token Fixtures
# =============================================================================


@pytest_asyncio.fixture
async def reset_token(session: AsyncSession, regular_user):
    """Create valid password reset token."""
    from datetime import datetime, timedelta, timezone
    from app.models.password_reset_token import PasswordResetToken
    import secrets

    token = PasswordResetToken(
        user_id=regular_user.user_id,
        token=secrets.token_urlsafe(32),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        used_at=None,
    )
    session.add(token)
    await session.flush()
    await session.refresh(token)
    return token


@pytest_asyncio.fixture
async def expired_reset_token(session: AsyncSession, regular_user):
    """Create expired password reset token."""
    from datetime import datetime, timedelta, timezone
    from app.models.password_reset_token import PasswordResetToken
    import secrets

    token = PasswordResetToken(
        user_id=regular_user.user_id,
        token=secrets.token_urlsafe(32),
        expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
        used_at=None,
    )
    session.add(token)
    await session.flush()
    await session.refresh(token)
    return token


@pytest_asyncio.fixture
async def used_reset_token(session: AsyncSession, regular_user):
    """Create already-used password reset token."""
    from datetime import datetime, timedelta, timezone
    from app.models.password_reset_token import PasswordResetToken
    import secrets

    token = PasswordResetToken(
        user_id=regular_user.user_id,
        token=secrets.token_urlsafe(32),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        used_at=datetime.now(timezone.utc) - timedelta(minutes=30),
    )
    session.add(token)
    await session.flush()
    await session.refresh(token)
    return token


# =============================================================================
# Misc Fixtures
# =============================================================================


@pytest_asyncio.fixture
async def async_session(session: AsyncSession):
    """Alias for session fixture."""
    return session


@pytest_asyncio.fixture
async def test_db(session: AsyncSession):
    """Alias for session fixture for admin tests."""
    return session


@pytest.fixture
def mock_notification_service():
    """Mock notification service for downgrade tests."""
    from unittest.mock import AsyncMock, MagicMock

    mock_service = MagicMock()
    mock_service.send_downgrade_notification = AsyncMock(return_value=None)
    return mock_service


# =============================================================================
# Allure Helpers
# =============================================================================


@pytest.fixture(autouse=True)
def allure_test_setup(request):
    """Add useful info to every test in Allure report."""
    # Add test docstring as description
    if hasattr(request.node, "obj") and request.node.obj.__doc__:
        allure.dynamic.description(request.node.obj.__doc__)

    # Add markers as tags
    for marker in request.node.iter_markers():
        allure.dynamic.tag(marker.name)

    yield


# =============================================================================
# Pytest Configuration
# =============================================================================


def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests (fast, no DB)")
    config.addinivalue_line("markers", "integration: Integration tests (requires DB)")
    config.addinivalue_line("markers", "e2e: End-to-end tests (requires full system)")
    config.addinivalue_line("markers", "slow: Slow tests (>5 seconds)")
    config.addinivalue_line("markers", "requires_db: Tests that require PostgreSQL database")
