"""
Pytest configuration and shared fixtures for PodForger tests.

This file provides test fixtures for database sessions, test data,
and mocked dependencies used across unit and integration tests.
"""

import asyncio
import os
import base64
from datetime import datetime, timezone
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from sqlalchemy import create_engine, event
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from passlib.context import CryptContext
from fastapi import FastAPI
from httpx import AsyncClient, ASGITransport

from backend.app.core.database import Base
from backend.app.models.tts_job import TTSJob


# ============================================================================
# Test Database Configuration
# ============================================================================

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://podforger:dev_password@localhost:5432/podforger_test",
)

# Synchronous engine for schema creation/deletion
TEST_SYNC_DATABASE_URL = TEST_DATABASE_URL.replace("+asyncpg", "")


# ============================================================================
# Event Loop Fixture (Session Scope)
# ============================================================================


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """
    Create event loop for session scope.

    This allows async fixtures to be session-scoped instead of function-scoped,
    improving test performance.
    """
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============================================================================
# Database Fixtures
# ============================================================================


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """
    Create test database engine (session scope).

    Creates tables once at session start and drops them at session end.
    """
    # Create async engine
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        poolclass=StaticPool,  # Use static pool for testing
    )

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    # Drop all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture
async def test_db(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """
    Provide test database session with automatic rollback.

    Each test gets a fresh transaction that is rolled back after the test,
    ensuring test isolation without dropping/recreating tables.

    Usage:
        async def test_something(test_db: AsyncSession):
            # Use test_db for database operations
            pass
    """
    # Create session factory
    async_session_maker = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session_maker() as session:
        async with session.begin():
            yield session
            # Automatic rollback on exit


@pytest.fixture
def sync_test_engine():
    """
    Synchronous test database engine for sync operations.

    Some tests may need synchronous database access (e.g., for setup/teardown).
    """
    engine = create_engine(
        TEST_SYNC_DATABASE_URL,
        echo=False,
        poolclass=StaticPool,
    )
    yield engine
    engine.dispose()


@pytest.fixture
def sync_test_db(sync_test_engine) -> Generator[Session, None, None]:
    """
    Synchronous database session with automatic rollback.
    """
    SessionLocal = sessionmaker(bind=sync_test_engine)
    session = SessionLocal()

    yield session

    session.rollback()
    session.close()


# ============================================================================
# User Fixtures
# ============================================================================


@pytest_asyncio.fixture
async def admin_user(test_db: AsyncSession):
    """
    Create an admin user for testing admin endpoints.

    Returns:
        User: Admin user with is_admin=True
    """
    from backend.app.models.user import User

    user = User(
        email="admin@test.com",
        hashed_password="$2b$12$test_hash",  # Dummy hash
        first_name="Admin",
        last_name="User",
        role="admin",
        is_active=True,
        is_verified=True,
        is_superuser=True,  # Admin flag
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest_asyncio.fixture
async def regular_user(test_db: AsyncSession):
    """
    Create a regular user for testing.

    Returns:
        User: Regular user with is_admin=False
    """
    from backend.app.models.user import User

    user = User(
        email="user@test.com",
        hashed_password="$2b$12$test_hash",  # Dummy hash
        first_name="Regular",
        last_name="User",
        role="user",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


# ============================================================================
# Podcast Fixtures
# ============================================================================


@pytest_asyncio.fixture
async def sample_podcast(test_db: AsyncSession, regular_user):
    """
    Create a sample podcast for testing.

    Returns:
        Podcast: Sample podcast with basic configuration
    """
    from backend.app.models.podcast import Podcast
    from backend.app.models.content_area import PodcastContentArea

    podcast = Podcast(
        user_id=regular_user.user_id,
        title="Sample Podcast",
        description="Test podcast description",
        language_code="en",
        target_duration_minutes=15,
        status="active",
        episode_frequency="daily",
        eligible_host_casters=[1],
        eligible_guest_casters=[2],
    )
    test_db.add(podcast)
    await test_db.flush()

    # Add content areas
    ca1 = PodcastContentArea(podcast_id=podcast.podcast_id, content_area_id=1)
    ca2 = PodcastContentArea(podcast_id=podcast.podcast_id, content_area_id=2)
    test_db.add_all([ca1, ca2])

    await test_db.commit()
    await test_db.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def sample_podcast_2(test_db: AsyncSession, regular_user):
    """
    Create a second sample podcast for testing bulk operations.

    Returns:
        Podcast: Second sample podcast
    """
    from backend.app.models.podcast import Podcast

    podcast = Podcast(
        user_id=regular_user.user_id,
        title="Another Podcast",
        description="Second test podcast",
        language_code="en",
        target_duration_minutes=20,
        status="active",
        episode_frequency="weekly",
    )
    test_db.add(podcast)
    await test_db.commit()
    await test_db.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def sample_podcast_3(test_db: AsyncSession, regular_user):
    """
    Create a third sample podcast for testing pagination.

    Returns:
        Podcast: Third sample podcast
    """
    from backend.app.models.podcast import Podcast

    podcast = Podcast(
        user_id=regular_user.user_id,
        title="Third Podcast",
        description="Third test podcast",
        language_code="es",
        target_duration_minutes=30,
        status="active",
        episode_frequency="monthly",
    )
    test_db.add(podcast)
    await test_db.commit()
    await test_db.refresh(podcast)
    return podcast


# ============================================================================
# TTS Job Fixtures
# ============================================================================


@pytest.fixture
def sample_tts_job_data() -> dict:
    """
    Sample TTS job data for testing.

    Returns dict with valid TTS job fields for creating test jobs.
    """
    return {
        "segment_id": 123,
        "script_text": "Hello, this is a test podcast segment.",
        "voice_files": ["voice_alex.wav", "voice_sam.wav"],
        "num_speakers": 2,
        "language_code": "en",
        "status": "pending",
        "retry_count": 0,
        "max_retries": 3,
        "submitted_at": datetime.now(timezone.utc),
    }


@pytest_asyncio.fixture
async def pending_tts_job(test_db: AsyncSession, sample_tts_job_data: dict) -> TTSJob:
    """
    Create a pending TTS job in the database.

    Returns:
        TTSJob: Pending job ready for processing
    """
    job = TTSJob(**sample_tts_job_data)
    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)
    return job


@pytest_asyncio.fixture
async def processing_tts_job(test_db: AsyncSession, sample_tts_job_data: dict) -> TTSJob:
    """
    Create a processing TTS job in the database.

    Returns:
        TTSJob: Job in processing state
    """
    job_data = sample_tts_job_data.copy()
    job_data["status"] = "processing"
    job_data["started_at"] = datetime.now(timezone.utc)

    job = TTSJob(**job_data)
    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)
    return job


@pytest_asyncio.fixture
async def completed_tts_job(test_db: AsyncSession, sample_tts_job_data: dict) -> TTSJob:
    """
    Create a completed TTS job in the database.

    Returns:
        TTSJob: Completed job with audio file path
    """
    job_data = sample_tts_job_data.copy()
    job_data["status"] = "completed"
    job_data["started_at"] = datetime.now(timezone.utc)
    job_data["completed_at"] = datetime.now(timezone.utc)
    job_data["audio_file_path"] = "/output/segment_123.wav"
    job_data["audio_duration_seconds"] = 45.5
    job_data["audio_file_size_bytes"] = 2048000
    job_data["processing_time_seconds"] = 75.2

    job = TTSJob(**job_data)
    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)
    return job


@pytest_asyncio.fixture
async def failed_tts_job(test_db: AsyncSession, sample_tts_job_data: dict) -> TTSJob:
    """
    Create a failed TTS job in the database.

    Returns:
        TTSJob: Failed job with error message
    """
    job_data = sample_tts_job_data.copy()
    job_data["status"] = "failed"
    job_data["started_at"] = datetime.now(timezone.utc)
    job_data["completed_at"] = datetime.now(timezone.utc)
    job_data["error_message"] = "GPU out of memory"
    job_data["retry_count"] = 1

    job = TTSJob(**job_data)
    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)
    return job


# ============================================================================
# Mock Fixtures
# ============================================================================


@pytest.fixture
def mock_vibevoice_response() -> bytes:
    """
    Mock VibeVoice API response (WAV audio data).

    Returns 100 bytes of fake audio data for testing.
    """
    # Minimal valid WAV header + some data
    return b"RIFF" + b"\x00" * 96  # 100 bytes total


@pytest.fixture
def mock_tts_api_base_url() -> str:
    """Mock TTS API base URL for testing"""
    return "http://localhost:5000"


# ============================================================================
# Environment Variable Fixtures
# ============================================================================


@pytest.fixture
def test_env_vars(monkeypatch):
    """
    Set test environment variables.

    Usage:
        def test_something(test_env_vars):
            # Environment variables are set for this test
            pass
    """
    monkeypatch.setenv("DATABASE_URL", TEST_DATABASE_URL)
    monkeypatch.setenv("MODELS_DIR", "/models/vibevoice-1.5b")
    monkeypatch.setenv("VOICES_DIR", "/voices")
    monkeypatch.setenv("OUTPUT_DIR", "/output")
    monkeypatch.setenv("POLL_INTERVAL_SECONDS", "5")
    monkeypatch.setenv("MAX_RETRIES", "3")
    monkeypatch.setenv("LOG_LEVEL", "INFO")


# ============================================================================
# Cleanup Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def cleanup_test_files():
    """
    Automatically clean up any test files created during tests.

    This fixture runs after each test to remove temporary files.
    """
    test_files = []

    def register_file(filepath: str):
        """Register a file for cleanup"""
        test_files.append(filepath)

    yield register_file

    # Cleanup
    for filepath in test_files:
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception:
                pass  # Ignore cleanup errors


# ============================================================================
# Pytest Configuration
# ============================================================================


def pytest_configure(config):
    """
    Pytest configuration hook.

    Adds custom markers for test categorization.
    """
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests")
    config.addinivalue_line("markers", "slow: Slow tests that take >5 seconds")
    config.addinivalue_line("markers", "requires_gpu: Tests that require GPU")
    config.addinivalue_line("markers", "requires_db: Tests that require database")


# ============================================================================
# API Integration Test Fixtures
# ============================================================================

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


@pytest_asyncio.fixture
async def second_user(test_db: AsyncSession):
    """
    Create a second regular user for testing authorization/isolation.

    Returns:
        User: Second regular user
    """
    from backend.app.models.user import User

    user = User(
        email="user2@test.com",
        hashed_password=pwd_context.hash("password123"),
        first_name="Second",
        last_name="User",
        role="user",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest_asyncio.fixture
async def content_areas(test_db: AsyncSession):
    """
    Create sample content areas for testing.

    Returns:
        list[ContentArea]: List of content areas
    """
    from backend.app.models.content_area import ContentArea

    areas = [
        ContentArea(
            name="Technology",
            slug="technology",
            description="Tech news and updates",
            display_order=1,
            is_active=True
        ),
        ContentArea(
            name="Business",
            slug="business",
            description="Business and finance news",
            display_order=2,
            is_active=True
        ),
        ContentArea(
            name="Science",
            slug="science",
            description="Science and research",
            display_order=3,
            is_active=True
        ),
    ]

    for area in areas:
        test_db.add(area)

    await test_db.commit()

    for area in areas:
        await test_db.refresh(area)

    return areas


@pytest_asyncio.fixture
async def caster_references(test_db: AsyncSession, content_areas):
    """
    Create sample caster references for testing.

    Returns:
        list[CasterRef]: List of caster references
    """
    from backend.app.models.caster_ref import CasterRef

    # Create a simple test avatar image (1x1 pixel PNG in base64)
    avatar_data = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    )

    casters = [
        CasterRef(
            content_area_slug="technology",  # FIXED: Added required FK field
            caster_name="Alex",
            caster_bio="Tech enthusiast and host",
            personality_traits="Friendly and knowledgeable with expertise in technology",  # FIXED: Changed from list to string
            expertise_areas=["technology", "software"],
            voice_filename="voice_alex.wav",
            voice_sample_content_type="audio/wav",
            language_code="en",
            is_active=True,
            avatar=avatar_data,
            avatar_content_type="image/png"
        ),
        CasterRef(
            content_area_slug="business",  # FIXED: Added required FK field
            caster_name="Sam",
            caster_bio="Business analyst and commentator",
            personality_traits="Professional and analytical with business acumen",  # FIXED: Changed from list to string
            expertise_areas=["business", "finance"],
            voice_filename="voice_sam.wav",
            voice_sample_content_type="audio/wav",
            language_code="en",
            is_active=True,
            avatar=avatar_data,
            avatar_content_type="image/png"
        ),
    ]

    for caster in casters:
        test_db.add(caster)

    await test_db.commit()

    for caster in casters:
        await test_db.refresh(caster)

    return casters


@pytest_asyncio.fixture
async def client(test_db: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """
    Create test HTTP client with database session override.

    This client is not authenticated by default.
    """
    from backend.app.main import app
    from backend.app.core.database import get_db

    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def authenticated_client(
    client: AsyncClient,
    regular_user,
    test_db: AsyncSession
) -> AsyncClient:
    """
    Create authenticated HTTP client with regular user.

    Overrides the current_active_user dependency to return regular_user.
    """
    from backend.app.main import app
    from backend.app.auth import current_active_user

    async def override_current_active_user():
        return regular_user

    app.dependency_overrides[current_active_user] = override_current_active_user

    return client


@pytest_asyncio.fixture
async def authenticated_client_user2(
    client: AsyncClient,
    second_user,
    test_db: AsyncSession
) -> AsyncClient:
    """
    Create authenticated HTTP client with second user for authorization tests.

    Overrides the current_active_user dependency to return second_user.
    """
    from backend.app.main import app
    from backend.app.auth import current_active_user

    async def override_current_active_user():
        return second_user

    app.dependency_overrides[current_active_user] = override_current_active_user

    return client


@pytest_asyncio.fixture
async def admin_client(
    client: AsyncClient,
    admin_user,
    test_db: AsyncSession
) -> AsyncClient:
    """
    Create authenticated HTTP client with admin user.

    Overrides the current_active_user dependency to return admin_user.
    """
    from backend.app.main import app
    from backend.app.auth import current_active_user

    async def override_current_active_user():
        return admin_user

    app.dependency_overrides[current_active_user] = override_current_active_user

    return client


@pytest.fixture
def test_data_dir():
    """
    Return path to test data directory containing test images.

    Returns:
        str: Absolute path to tests/test_data directory
    """
    return os.path.join(os.path.dirname(__file__), "test_data")
