"""Test fixtures and configuration for backend tests"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.core.database import get_db, Base
from app.models.user import User
from app.models.podcast import Podcast
from app.models.content_area import ContentArea, PodcastContentArea
from app.core.auth import create_access_token
import os

# Test database URL
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://podforger:podforger123@localhost/podforger_test"
)

# Create test engine
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest.fixture
async def test_db():
    """Provide test database session"""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestSessionLocal() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(test_db: AsyncSession):
    """Provide test HTTP client"""
    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(test_db: AsyncSession) -> User:
    """Create test user"""
    user = User(
        email="test@example.com",
        username="testuser",
        hashed_password="hashed_password_here"
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest.fixture
def test_user_token(test_user: User) -> str:
    """Generate JWT token for test user"""
    return create_access_token({"sub": str(test_user.user_id)})


@pytest.fixture
async def test_podcast(test_db: AsyncSession, test_user: User) -> Podcast:
    """Create test podcast with content areas"""
    podcast = Podcast(
        user_id=test_user.user_id,
        title="Test Podcast",
        description="A test podcast",
        language="en",
        target_duration_minutes=20,
        segment_mix={
            "include_intro": True,
            "include_news": True,
            "include_topics": True,
            "include_outro": True
        },
        episode_frequency="weekly",
        host_caster_id=1,
        guest_caster_ids=[],
        status="active"
    )
    test_db.add(podcast)
    await test_db.flush()

    # Add content areas
    for content_area_id in [1, 2, 3]:
        pca = PodcastContentArea(
            podcast_id=podcast.podcast_id,
            content_area_id=content_area_id
        )
        test_db.add(pca)

    await test_db.commit()
    await test_db.refresh(podcast)
    return podcast
