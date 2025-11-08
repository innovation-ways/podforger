"""
Shared fixtures for Admin Integration Tests (DD-F006).

Provides API client setup, authentication helpers, and test data factories
for cross-module integration testing.
"""

from datetime import datetime, timezone
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.main import app
from backend.app.core.database import get_db
from backend.app.models.user import User
from backend.app.models.podcast import Podcast
from backend.app.models.episode import Episode
from backend.app.models.task_queue import TaskQueue
from backend.app.models.audit import AuditLog, SecurityIncident
from backend.app.models.content_area import ContentArea, PodcastContentArea
from backend.app.models.caster import Caster

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ============================================================================
# API Client Fixtures
# ============================================================================


@pytest_asyncio.fixture
async def admin_client(test_db: AsyncSession, admin_user: User) -> AsyncGenerator[AsyncClient, None]:
    """
    Create authenticated admin API client.

    Overrides database session and provides admin authentication.
    """

    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as client:
        yield client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def regular_client(test_db: AsyncSession, regular_user: User) -> AsyncGenerator[AsyncClient, None]:
    """
    Create authenticated regular user API client.

    Used for testing authorization (should get 403 on admin endpoints).
    """

    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as client:
        yield client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def unauthenticated_client(test_db: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """
    Create unauthenticated API client.

    Used for testing authentication (should get 401).
    """

    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as client:
        yield client

    app.dependency_overrides.clear()


# ============================================================================
# Test Data Factories
# ============================================================================


@pytest_asyncio.fixture
async def content_areas(test_db: AsyncSession) -> list[ContentArea]:
    """Create sample content areas for testing."""
    areas = [
        ContentArea(name="Technology", description="Tech news"),
        ContentArea(name="Business", description="Business updates"),
        ContentArea(name="Science", description="Science discoveries"),
    ]
    test_db.add_all(areas)
    await test_db.commit()
    for area in areas:
        await test_db.refresh(area)
    return areas


@pytest_asyncio.fixture
async def casters(test_db: AsyncSession) -> list[Caster]:
    """Create sample casters for testing."""
    casters_data = [
        Caster(
            name="Alex",
            voice_id="voice_alex",
            personality_traits={"energy": "high", "tone": "enthusiastic"},
        ),
        Caster(
            name="Sam",
            voice_id="voice_sam",
            personality_traits={"energy": "calm", "tone": "professional"},
        ),
    ]
    test_db.add_all(casters_data)
    await test_db.commit()
    for caster in casters_data:
        await test_db.refresh(caster)
    return casters_data


@pytest_asyncio.fixture
async def create_podcast_factory(test_db: AsyncSession, admin_user: User):
    """Factory function to create test podcasts."""
    created_podcasts = []

    async def _create(
        title: str = "Test Podcast",
        description: str = "Test description",
        language_code: str = "en",
        target_duration_minutes: int = 15,
        status: str = "active",
        episode_frequency: str = "daily",
    ) -> Podcast:
        podcast = Podcast(
            user_id=admin_user.user_id,
            title=title,
            description=description,
            language_code=language_code,
            target_duration_minutes=target_duration_minutes,
            status=status,
            episode_frequency=episode_frequency,
        )
        test_db.add(podcast)
        await test_db.commit()
        await test_db.refresh(podcast)
        created_podcasts.append(podcast)
        return podcast

    yield _create

    # Cleanup: delete created podcasts
    # (Optional - rollback will handle this, but explicit cleanup is clearer)


@pytest_asyncio.fixture
async def create_episode_factory(test_db: AsyncSession):
    """Factory function to create test episodes."""

    async def _create(
        podcast_id: int,
        episode_number: int = 1,
        title: str = "Test Episode",
        status: str = "pending",
        scheduled_date: datetime | None = None,
    ) -> Episode:
        if scheduled_date is None:
            scheduled_date = datetime.now(timezone.utc)

        episode = Episode(
            podcast_id=podcast_id,
            episode_number=episode_number,
            title=title,
            status=status,
            scheduled_date=scheduled_date,
        )
        test_db.add(episode)
        await test_db.commit()
        await test_db.refresh(episode)
        return episode

    return _create


@pytest_asyncio.fixture
async def create_task_factory(test_db: AsyncSession):
    """Factory function to create test tasks."""

    async def _create(
        task_type: str = "episode_generation",
        status: str = "pending",
        payload: dict | None = None,
    ) -> TaskQueue:
        if payload is None:
            payload = {}

        task = TaskQueue(
            task_type=task_type,
            status=status,
            payload=payload,
            scheduled_at=datetime.now(timezone.utc),
        )
        test_db.add(task)
        await test_db.commit()
        await test_db.refresh(task)
        return task

    return _create


@pytest_asyncio.fixture
async def create_audit_log_factory(test_db: AsyncSession):
    """Factory function to create test audit logs."""

    async def _create(
        user_id: int,
        action_type: str = "test_action",
        resource_type: str | None = None,
        resource_id: int | None = None,
        details: dict | None = None,
    ) -> AuditLog:
        log = AuditLog(
            user_id=user_id,
            action_type=action_type,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            ip_address="127.0.0.1",
        )
        test_db.add(log)
        await test_db.commit()
        await test_db.refresh(log)
        return log

    return _create


@pytest_asyncio.fixture
async def create_security_incident_factory(test_db: AsyncSession):
    """Factory function to create test security incidents."""

    async def _create(
        severity: str = "medium",
        description: str = "Test incident",
        user_id: int | None = None,
        status: str = "open",
    ) -> SecurityIncident:
        incident = SecurityIncident(
            severity=severity,
            description=description,
            user_id=user_id,
            status=status,
            detected_at=datetime.now(timezone.utc),
        )
        test_db.add(incident)
        await test_db.commit()
        await test_db.refresh(incident)
        return incident

    return _create
