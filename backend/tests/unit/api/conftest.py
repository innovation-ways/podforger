"""
Unit test fixtures for API tests - NO DATABASE.

Provides mock HTTP client that doesn't require database connections.
Uses FastAPI dependency_overrides for proper dependency injection mocking.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock


def create_mock_result(scalar_value=None, all_value=None, scalars_value=None):
    """Create a mock SQLAlchemy result object with proper method chaining."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = scalar_value
    mock_result.scalar_one.return_value = scalar_value
    mock_result.scalar.return_value = scalar_value
    mock_result.all.return_value = all_value or []
    mock_result.first.return_value = scalar_value

    # For scalars() chain
    mock_scalars = MagicMock()
    mock_scalars.all.return_value = scalars_value or []
    mock_scalars.first.return_value = scalar_value
    mock_result.scalars.return_value = mock_scalars

    return mock_result


def create_mock_tier_service():
    """Create a mock TierService with common methods."""
    mock_service = MagicMock()
    mock_service.get_user_tier = AsyncMock(return_value="free")
    mock_service.check_feature_access = AsyncMock(return_value=True)
    mock_service.get_user_tier_config = AsyncMock(
        return_value=MagicMock(
            tier_name="free",
            can_publish_publicly=True,
            monthly_minutes_quota=60,
            max_podcasts=3,
        )
    )
    return mock_service


@pytest_asyncio.fixture
async def client():
    """
    Mock HTTP client for unit API tests.

    Creates a FastAPI TestClient with mocked database session
    so tests don't require Docker/testcontainers.

    Uses app.dependency_overrides for proper FastAPI dependency mocking.
    """
    # Import app and dependencies
    from app.main import app
    from app.core.database import get_db
    from app.api.dependencies import (
        get_current_user,
        get_optional_current_user,
        get_tier_service,
    )

    # Mock the database session with proper SQLAlchemy result patterns
    mock_session = AsyncMock()

    # execute returns a Result object, not a coroutine
    mock_session.execute = AsyncMock(return_value=create_mock_result(scalar_value=None))
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()
    mock_session.refresh = AsyncMock()
    mock_session.close = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.scalar = AsyncMock(return_value=None)

    async def mock_get_db():
        yield mock_session

    # Mock auth user
    mock_user = MagicMock()
    mock_user.id = 1
    mock_user.user_id = 1  # Some code uses user_id instead of id
    mock_user.email = "test@example.com"
    mock_user.is_active = True
    mock_user.is_admin = False
    mock_user.is_superuser = False
    mock_user.tier_slug = "free"
    mock_user.is_verified = True

    async def mock_get_current_user():
        return mock_user

    async def mock_get_optional_current_user():
        return mock_user

    # Mock tier service
    mock_tier_service = create_mock_tier_service()

    async def mock_get_tier_service():
        return mock_tier_service

    # Override dependencies using FastAPI's official mechanism
    app.dependency_overrides[get_db] = mock_get_db
    app.dependency_overrides[get_current_user] = mock_get_current_user
    app.dependency_overrides[get_optional_current_user] = mock_get_optional_current_user
    app.dependency_overrides[get_tier_service] = mock_get_tier_service

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
    finally:
        # Clean up overrides
        app.dependency_overrides.clear()


@pytest.fixture
def mock_db_session():
    """
    Mock database session for tests that need direct session access.

    Use this when you need to verify specific database operations
    or when the client fixture's session isn't sufficient.
    """
    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(return_value=create_mock_result())
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()
    mock_session.refresh = AsyncMock()
    mock_session.close = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.scalar = AsyncMock(return_value=None)
    return mock_session
