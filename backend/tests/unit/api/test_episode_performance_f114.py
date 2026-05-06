"""
Unit tests for F114 Episode Performance API endpoint.

Tests use mocked service and auth dependencies to verify endpoint behavior.
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from fastapi import HTTPException

from app.schemas.admin.episode_performance import (
    EpisodePerformanceResponse,
    TaskTimingResponse,
)


def _sample_performance_response(
    episode_id=751,
    tasks=None,
    segments=None,
    status="completed",
    wall_clock_secs=754.2,
    total_task_duration_secs=689.5,
    longest_task_type="audio_generation",
    longest_task_duration_secs=372.1,
):
    """Create a sample EpisodePerformanceResponse for tests."""
    return EpisodePerformanceResponse(
        episode_id=episode_id,
        episode_number=42,
        podcast_id=13,
        podcast_title="AI Weekly Digest",
        title="Episode 42",
        status=status,
        created_at=datetime(2026, 2, 3, 10, 0, 0, tzinfo=timezone.utc),
        completed_at=datetime(2026, 2, 3, 10, 12, 34, tzinfo=timezone.utc)
        if status == "completed"
        else None,
        wall_clock_secs=wall_clock_secs,
        total_task_duration_secs=total_task_duration_secs,
        longest_task_type=longest_task_type,
        longest_task_duration_secs=longest_task_duration_secs,
        tasks=tasks or [],
        segments=segments or [],
    )


def _make_mock_admin_user():
    """Create a mock admin user."""
    user = MagicMock()
    user.id = 1
    user.user_id = 1
    user.email = "admin@example.com"
    user.is_active = True
    user.is_superuser = True
    user.is_verified = True
    return user


def _make_mock_regular_user():
    """Create a mock regular user."""
    user = MagicMock()
    user.id = 2
    user.user_id = 2
    user.email = "user@example.com"
    user.is_active = True
    user.is_superuser = False
    user.is_verified = True
    return user


@pytest_asyncio.fixture
async def admin_client():
    """HTTP client with admin auth for admin endpoint testing."""
    from app.main import app
    from app.core.database import get_db
    from app.auth.permissions import require_admin

    mock_session = AsyncMock()
    mock_session.execute = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()
    mock_session.refresh = AsyncMock()
    mock_session.close = AsyncMock()
    mock_session.add = MagicMock()

    async def mock_get_db():
        yield mock_session

    mock_admin = _make_mock_admin_user()

    async def mock_require_admin():
        return mock_admin

    app.dependency_overrides[get_db] = mock_get_db
    app.dependency_overrides[require_admin] = mock_require_admin

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
    finally:
        app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def noauth_client():
    """HTTP client without any auth overrides."""
    from app.main import app

    # Clear any existing overrides
    app.dependency_overrides.clear()

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
    finally:
        app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def user_client():
    """HTTP client with non-admin user for permission testing."""
    from app.main import app
    from app.core.database import get_db
    from app.auth.permissions import require_admin

    mock_session = AsyncMock()

    async def mock_get_db():
        yield mock_session

    async def mock_require_admin():
        raise HTTPException(status_code=403, detail="Admin access required")

    app.dependency_overrides[get_db] = mock_get_db
    app.dependency_overrides[require_admin] = mock_require_admin

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
class TestEpisodePerformanceEndpoint:
    """Tests for GET /api/v1/admin/episodes/{episode_id}/performance."""

    @patch("app.api.v1.admin.episodes.EpisodePerformanceService")
    async def test_performance_endpoint_success(self, mock_service_cls, admin_client):
        """Returns 200 with correct data for existing episode."""
        mock_service = AsyncMock()
        mock_service.get_episode_performance.return_value = _sample_performance_response()
        mock_service_cls.return_value = mock_service

        response = await admin_client.get("/api/v1/admin/episodes/751/performance")

        assert response.status_code == 200
        data = response.json()
        assert data["episodeId"] == 751
        assert data["podcastTitle"] == "AI Weekly Digest"
        assert data["wallClockSecs"] == 754.2

    @patch("app.api.v1.admin.episodes.EpisodePerformanceService")
    async def test_performance_endpoint_not_found(self, mock_service_cls, admin_client):
        """Returns 404 for non-existent episode."""
        mock_service = AsyncMock()
        mock_service.get_episode_performance.side_effect = HTTPException(
            status_code=404, detail="Episode 999 not found"
        )
        mock_service_cls.return_value = mock_service

        response = await admin_client.get("/api/v1/admin/episodes/999/performance")

        assert response.status_code == 404

    async def test_performance_endpoint_requires_admin(self, user_client):
        """Returns 403 for non-admin users."""
        response = await user_client.get("/api/v1/admin/episodes/751/performance")
        assert response.status_code == 403

    @patch("app.api.v1.admin.episodes.EpisodePerformanceService")
    async def test_performance_endpoint_empty_tasks(self, mock_service_cls, admin_client):
        """Returns valid response with empty tasks list for pending episode."""
        mock_service = AsyncMock()
        mock_service.get_episode_performance.return_value = _sample_performance_response(
            status="pending",
            wall_clock_secs=None,
            total_task_duration_secs=0,
            longest_task_type=None,
            longest_task_duration_secs=None,
        )
        mock_service_cls.return_value = mock_service

        response = await admin_client.get("/api/v1/admin/episodes/751/performance")

        assert response.status_code == 200
        data = response.json()
        assert data["tasks"] == []
        assert data["totalTaskDurationSecs"] == 0
        assert data["longestTaskType"] is None

    @patch("app.api.v1.admin.episodes.EpisodePerformanceService")
    async def test_performance_endpoint_failed_episode(self, mock_service_cls, admin_client):
        """Includes error messages for failed episodes."""
        mock_service = AsyncMock()
        mock_service.get_episode_performance.return_value = _sample_performance_response(
            status="failed",
            tasks=[
                TaskTimingResponse(
                    task_id=1,
                    task_type="audio_generation",
                    status="failed",
                    duration_secs=120.0,
                    progress_percent=50,
                    error_message="TTS service unavailable",
                )
            ],
        )
        mock_service_cls.return_value = mock_service

        response = await admin_client.get("/api/v1/admin/episodes/751/performance")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "failed"
        assert data["tasks"][0]["errorMessage"] == "TTS service unavailable"

    @patch("app.api.v1.admin.episodes.EpisodePerformanceService")
    async def test_performance_endpoint_response_structure(self, mock_service_cls, admin_client):
        """Verify response contains all expected top-level keys."""
        mock_service = AsyncMock()
        mock_service.get_episode_performance.return_value = _sample_performance_response()
        mock_service_cls.return_value = mock_service

        response = await admin_client.get("/api/v1/admin/episodes/751/performance")

        assert response.status_code == 200
        data = response.json()

        expected_keys = {
            "episodeId",
            "episodeNumber",
            "podcastId",
            "podcastTitle",
            "title",
            "status",
            "createdAt",
            "completedAt",
            "wallClockSecs",
            "totalTaskDurationSecs",
            "longestTaskType",
            "longestTaskDurationSecs",
            "tasks",
            "segments",
        }
        assert set(data.keys()) == expected_keys
