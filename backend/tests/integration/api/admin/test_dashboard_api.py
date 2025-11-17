"""
Integration tests for Admin Dashboard API endpoints.

Tests cover:
- GET /api/v1/admin/dashboard/stats - Dashboard statistics
- GET /api/v1/admin/dashboard/activity - Recent activity
- POST /api/v1/admin/dashboard/actions/launch-rss-fetch - Launch RSS fetch
- POST /api/v1/admin/dashboard/actions/launch-classification - Launch classification
- GET /api/v1/admin/dashboard/charts/episode-trends - Episode trends chart
- GET /api/v1/admin/dashboard/charts/task-breakdown - Task breakdown chart
- GET /api/v1/admin/dashboard/charts/user-growth - User growth chart

Tests follow TDD principles with comprehensive security testing.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
from app.models.task_queue import TaskQueue


@pytest.mark.asyncio
class TestAuthentication:
    """Authentication tests - 401 when not authenticated."""

    async def test_stats_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 401

    async def test_activity_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/dashboard/activity")
        assert response.status_code == 401

    async def test_launch_rss_fetch_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.post("/api/v1/admin/dashboard/actions/launch-rss-fetch")
        assert response.status_code == 401


@pytest.mark.asyncio
class TestAuthorization:
    """Authorization tests - 403 when not admin."""

    async def test_stats_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 403

    async def test_activity_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.get("/api/v1/admin/dashboard/activity")
        assert response.status_code == 403


@pytest.mark.asyncio
class TestDashboardStatsEndpoint:
    """Tests for dashboard stats endpoint."""

    async def test_get_dashboard_stats_success(self, client_admin: AsyncClient):
        """Should return dashboard statistics."""
        response = await client_admin.get("/api/v1/admin/dashboard/stats")

        assert response.status_code == 200
        data = response.json()
        assert "active_podcasts" in data
        assert "total_users" in data
        assert "active_users" in data
        assert "task_queue_stats" in data
        assert "episode_stats" in data
        assert "recent_activity_count" in data


@pytest.mark.asyncio
class TestRecentActivityEndpoint:
    """Tests for recent activity endpoint."""

    async def test_get_recent_activity_success(self, client_admin: AsyncClient):
        """Should return recent activity."""
        response = await client_admin.get("/api/v1/admin/dashboard/activity")

        assert response.status_code == 200
        data = response.json()
        assert "activities" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data

    async def test_get_recent_activity_pagination(self, client_admin: AsyncClient):
        """Should paginate activity correctly."""
        response = await client_admin.get(
            "/api/v1/admin/dashboard/activity",
            params={"limit": 5, "offset": 0}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 5
        assert data["offset"] == 0


@pytest.mark.asyncio
class TestQuickActionsEndpoints:
    """Tests for quick action endpoints."""

    async def test_launch_rss_fetch_success(self, client_admin: AsyncClient, session: AsyncSession):
        """Should launch RSS fetch task."""
        response = await client_admin.post("/api/v1/admin/dashboard/actions/launch-rss-fetch")

        assert response.status_code == 200
        data = response.json()
        assert "success" in data
        assert "task_id" in data
        assert "message" in data

    async def test_launch_rss_fetch_prevents_duplicate(self, client_admin: AsyncClient, session: AsyncSession):
        """Should prevent duplicate RSS fetch tasks."""
        # Create existing pending task
        task = TaskQueue(
            task_type="rss_fetch",
            task_payload={},
            status="pending",
            priority=5
        )
        session.add(task)
        await session.commit()

        response = await client_admin.post("/api/v1/admin/dashboard/actions/launch-rss-fetch")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert "already running" in data["message"].lower()

    async def test_launch_classification_success(self, client_admin: AsyncClient):
        """Should launch classification task."""
        response = await client_admin.post("/api/v1/admin/dashboard/actions/launch-classification")

        assert response.status_code == 200
        data = response.json()
        assert "success" in data
        assert "task_id" in data


@pytest.mark.asyncio
class TestChartEndpoints:
    """Tests for chart data endpoints."""

    async def test_episode_trends_success(self, client_admin: AsyncClient):
        """Should return episode trends data."""
        response = await client_admin.get("/api/v1/admin/dashboard/charts/episode-trends")

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert isinstance(data["data"], list)

    async def test_episode_trends_custom_days(self, client_admin: AsyncClient):
        """Should return trends for custom day range."""
        response = await client_admin.get(
            "/api/v1/admin/dashboard/charts/episode-trends",
            params={"days": 7}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) <= 7

    async def test_task_breakdown_success(self, client_admin: AsyncClient):
        """Should return task breakdown data."""
        response = await client_admin.get("/api/v1/admin/dashboard/charts/task-breakdown")

        assert response.status_code == 200
        data = response.json()
        assert "data" in data

    async def test_user_growth_success(self, client_admin: AsyncClient):
        """Should return user growth data."""
        response = await client_admin.get("/api/v1/admin/dashboard/charts/user-growth")

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert isinstance(data["data"], list)
