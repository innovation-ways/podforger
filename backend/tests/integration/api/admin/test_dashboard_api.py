"""
Integration tests for Admin Dashboard API (DD-F009).

Tests authentication, authorization, dashboard stats, activity feed,
quick actions, and chart data endpoints.
"""

import pytest
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.podcast import Podcast
from app.models.episode import Episode
from app.models.task_queue import TaskQueue
from app.models.audit import AuditLog


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
async def test_podcast(session: AsyncSession, regular_user: User):
    """Create test podcast."""
    podcast = Podcast(
        title="Test Podcast",
        user_id=regular_user.user_id,
        description="Test podcast",
        is_active=True,
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest.fixture
async def test_episodes(session: AsyncSession, test_podcast: Podcast):
    """Create test episodes with different statuses."""
    episodes = []
    statuses = ["completed", "failed", "pending", "generating_content"]

    for i, status in enumerate(statuses):
        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=i + 1,
            title=f"Episode {i+1}",
            description=f"Test episode {i+1}",
            status=status,
        )
        session.add(episode)
        episodes.append(episode)

    await session.commit()
    for ep in episodes:
        await session.refresh(ep)
    return episodes


@pytest.fixture
async def test_tasks(session: AsyncSession):
    """Create test tasks with different statuses."""
    tasks = []
    statuses = ["pending", "running", "completed", "failed"]

    for i, status in enumerate(statuses):
        task = TaskQueue(
            task_type="test_task",
            status=status,
            priority=5,
            task_payload={},
        )
        session.add(task)
        tasks.append(task)

    await session.commit()
    for task in tasks:
        await session.refresh(task)
    return tasks


@pytest.fixture
async def test_audit_logs(session: AsyncSession, admin_user: User):
    """Create test audit log entries."""
    logs = []
    for i in range(5):
        log = AuditLog(
            user_id=admin_user.user_id,
            action_type="test_action",
            resource_type="test_resource",
            resource_id=i,
            action_details={"test": True},
            success=1,
        )
        session.add(log)
        logs.append(log)

    await session.commit()
    for log in logs:
        await session.refresh(log)
    return logs


# ============================================================================
# Authentication & Authorization Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_stats_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/admin/dashboard/stats")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_stats_requires_admin_role(client_user: AsyncClient):
    """Test non-admin access returns 403."""
    response = await client_user.get("/admin/dashboard/stats")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_activity_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/admin/dashboard/activity")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_launch_rss_fetch_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.post("/admin/dashboard/actions/launch-rss-fetch")
    assert response.status_code == 401


# ============================================================================
# Dashboard Stats Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_dashboard_stats_success(
    client_admin: AsyncClient,
    admin_user: User,
    regular_user: User,
    test_podcast: Podcast,
    test_episodes: list,
    test_tasks: list,
):
    """Test getting dashboard stats returns all metrics."""
    response = await client_admin.get("/admin/dashboard/stats")
    assert response.status_code == 200

    data = response.json()

    # Verify response structure
    assert "active_podcasts" in data
    assert "total_users" in data
    assert "active_users" in data
    assert "task_queue_stats" in data
    assert "episode_stats" in data
    assert "recent_activity_count" in data

    # Verify task queue stats structure
    assert "pending" in data["task_queue_stats"]
    assert "running" in data["task_queue_stats"]
    assert "completed" in data["task_queue_stats"]
    assert "failed" in data["task_queue_stats"]

    # Verify episode stats structure
    assert "pending" in data["episode_stats"]
    assert "generating" in data["episode_stats"]
    assert "completed" in data["episode_stats"]
    assert "failed" in data["episode_stats"]

    # Verify counts
    assert data["total_users"] >= 2  # At least admin and regular user


@pytest.mark.asyncio
async def test_get_dashboard_stats_empty_state(client_admin: AsyncClient):
    """Test dashboard stats with no data returns zeros."""
    response = await client_admin.get("/admin/dashboard/stats")
    assert response.status_code == 200

    data = response.json()
    # Should still return valid structure with zeros
    assert isinstance(data["active_podcasts"], int)
    assert isinstance(data["total_users"], int)


# ============================================================================
# Recent Activity Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_recent_activity_success(
    client_admin: AsyncClient, test_audit_logs: list
):
    """Test getting recent activity returns audit logs."""
    response = await client_admin.get("/admin/dashboard/activity")
    assert response.status_code == 200

    data = response.json()
    assert "activities" in data
    assert "total" in data
    assert "limit" in data
    assert "offset" in data
    assert len(data["activities"]) >= 1


@pytest.mark.asyncio
async def test_get_recent_activity_pagination(
    client_admin: AsyncClient, test_audit_logs: list
):
    """Test activity pagination."""
    # Request with limit
    response = await client_admin.get("/admin/dashboard/activity?limit=2&offset=0")
    assert response.status_code == 200

    data = response.json()
    assert len(data["activities"]) <= 2
    assert data["limit"] == 2
    assert data["offset"] == 0

    # Request page 2
    response = await client_admin.get("/admin/dashboard/activity?limit=2&offset=2")
    assert response.status_code == 200
    data = response.json()
    assert data["offset"] == 2


@pytest.mark.asyncio
async def test_get_recent_activity_empty(client_admin: AsyncClient):
    """Test activity with no audit logs."""
    response = await client_admin.get("/admin/dashboard/activity")
    assert response.status_code == 200

    data = response.json()
    assert data["activities"] == []
    assert data["total"] == 0


# ============================================================================
# Quick Actions Tests
# ============================================================================


@pytest.mark.asyncio
async def test_launch_rss_fetch_action_success(client_admin: AsyncClient):
    """Test launching RSS fetch quick action."""
    response = await client_admin.post("/admin/dashboard/actions/launch-rss-fetch")
    assert response.status_code in [200, 404]  # 200 if sources exist, 404 if none

    data = response.json()
    assert "success" in data or "detail" in data


@pytest.mark.asyncio
async def test_launch_rss_fetch_action_duplicate_prevention(client_admin: AsyncClient, session: AsyncSession):
    """Test RSS fetch prevents duplicate running tasks."""
    # Create existing running task
    task = TaskQueue(
        task_type="rss_fetch",
        status="running",
        priority=5,
        task_payload={},
    )
    session.add(task)
    await session.commit()

    response = await client_admin.post("/admin/dashboard/actions/launch-rss-fetch")
    assert response.status_code == 200

    data = response.json()
    assert data["success"] is False
    assert "already running" in data["message"].lower()


@pytest.mark.asyncio
async def test_launch_classification_action_success(client_admin: AsyncClient):
    """Test launching classification quick action."""
    response = await client_admin.post("/admin/dashboard/actions/launch-classification")
    assert response.status_code == 200

    data = response.json()
    assert "success" in data
    assert "task_id" in data
    assert "message" in data


@pytest.mark.asyncio
async def test_launch_classification_action_duplicate_prevention(
    client_admin: AsyncClient, session: AsyncSession
):
    """Test classification prevents duplicate running tasks."""
    # Create existing running task
    task = TaskQueue(
        task_type="classification",
        status="running",
        priority=5,
        task_payload={},
    )
    session.add(task)
    await session.commit()

    response = await client_admin.post("/admin/dashboard/actions/launch-classification")
    assert response.status_code == 200

    data = response.json()
    assert data["success"] is False
    assert "already running" in data["message"].lower()


# ============================================================================
# Episode Trends Chart Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_episode_trends_success(client_admin: AsyncClient, test_episodes: list):
    """Test getting episode trends chart data."""
    response = await client_admin.get("/admin/dashboard/charts/episode-trends?days=7")
    assert response.status_code == 200

    data = response.json()
    assert "data" in data
    assert isinstance(data["data"], list)

    # Should have data points for each day
    assert len(data["data"]) == 7

    # Verify data point structure
    if data["data"]:
        point = data["data"][0]
        assert "date" in point
        assert "completed" in point
        assert "failed" in point
        assert "pending" in point


@pytest.mark.asyncio
async def test_get_episode_trends_various_periods(client_admin: AsyncClient):
    """Test episode trends with different time periods."""
    # Test 30 days
    response = await client_admin.get("/admin/dashboard/charts/episode-trends?days=30")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 30

    # Test 7 days
    response = await client_admin.get("/admin/dashboard/charts/episode-trends?days=7")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 7


# ============================================================================
# Task Breakdown Chart Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_task_breakdown_success(client_admin: AsyncClient, test_tasks: list):
    """Test getting task breakdown chart data."""
    response = await client_admin.get("/admin/dashboard/charts/task-breakdown")
    assert response.status_code == 200

    data = response.json()
    assert "data" in data
    assert isinstance(data["data"], list)

    # Should have breakdown by status
    if data["data"]:
        point = data["data"][0]
        assert "status" in point
        assert "count" in point


@pytest.mark.asyncio
async def test_get_task_breakdown_empty(client_admin: AsyncClient):
    """Test task breakdown with no tasks."""
    response = await client_admin.get("/admin/dashboard/charts/task-breakdown")
    assert response.status_code == 200

    data = response.json()
    assert data["data"] == []


# ============================================================================
# User Growth Chart Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_user_growth_success(client_admin: AsyncClient, regular_user: User):
    """Test getting user growth chart data."""
    response = await client_admin.get("/admin/dashboard/charts/user-growth?days=30")
    assert response.status_code == 200

    data = response.json()
    assert "data" in data
    assert isinstance(data["data"], list)

    # Should have data points for each day
    assert len(data["data"]) == 30

    # Verify data point structure
    if data["data"]:
        point = data["data"][0]
        assert "date" in point
        assert "new_users" in point
        assert "total_users" in point


@pytest.mark.asyncio
async def test_get_user_growth_cumulative(
    client_admin: AsyncClient, admin_user: User, regular_user: User
):
    """Test user growth shows cumulative totals."""
    response = await client_admin.get("/admin/dashboard/charts/user-growth?days=7")
    assert response.status_code == 200

    data = response.json()

    # Verify cumulative totals increase or stay same
    if len(data["data"]) > 1:
        for i in range(1, len(data["data"])):
            assert data["data"][i]["total_users"] >= data["data"][i-1]["total_users"]


# ============================================================================
# Security Tests
# ============================================================================


@pytest.mark.asyncio
async def test_dashboard_prevents_sql_injection(client_admin: AsyncClient):
    """Test SQL injection attempts are handled safely."""
    malicious_params = "?days=7'; DROP TABLE users; --"

    response = await client_admin.get(
        f"/admin/dashboard/charts/episode-trends{malicious_params}"
    )
    # Should either fail validation or handle safely
    assert response.status_code in [200, 422]


@pytest.mark.asyncio
async def test_dashboard_validates_pagination_limits(client_admin: AsyncClient):
    """Test pagination limit validation."""
    # Try excessive limit
    response = await client_admin.get("/admin/dashboard/activity?limit=1000")
    # Should either limit to max or return error
    assert response.status_code in [200, 422]
