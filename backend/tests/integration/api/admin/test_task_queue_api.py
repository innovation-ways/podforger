"""
Integration tests for Admin Task Queue API (DD-F009).

Tests authentication, authorization, task monitoring, cancellation,
retry, and scheduled task management.
"""

import pytest
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.task_queue import TaskQueue
from app.models.scheduled_task import ScheduledTask


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
async def test_tasks(session: AsyncSession):
    """Create test tasks with different statuses."""
    tasks = []
    statuses = ["pending", "running", "completed", "failed", "cancelled"]

    for i, status in enumerate(statuses):
        task = TaskQueue(
            task_type=f"test_task_{i}",
            status=status,
            priority=5,
            task_payload={"test": i},
            retry_count=0 if status != "failed" else 3,
        )
        session.add(task)
        tasks.append(task)

    await session.commit()
    for task in tasks:
        await session.refresh(task)
    return tasks


@pytest.fixture
async def test_scheduled_tasks(session: AsyncSession):
    """Create test scheduled tasks."""
    tasks = []

    for i in range(3):
        task = ScheduledTask(
            task_type=f"scheduled_task_{i}",
            cron_expression="0 0 * * *",
            task_payload={"test": i},
            is_active=i < 2,  # First 2 active, last one inactive
        )
        session.add(task)
        tasks.append(task)

    await session.commit()
    for task in tasks:
        await session.refresh(task)
    return tasks


# ============================================================================
# Authentication & Authorization Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_tasks_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/api/v1/admin/task-queue")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_tasks_requires_admin_role(client_user: AsyncClient):
    """Test non-admin access returns 403."""
    response = await client_user.get("/api/v1/admin/task-queue")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_task_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/api/v1/admin/task-queue/1")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_cancel_task_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.post("/api/v1/admin/task-queue/1/cancel", json={})
    assert response.status_code == 401


# ============================================================================
# List Tasks Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_tasks_success(client_admin: AsyncClient, test_tasks: list):
    """Test listing tasks returns paginated results."""
    response = await client_admin.get("/api/v1/admin/task-queue")
    assert response.status_code == 200

    data = response.json()
    assert "data" in data
    assert "total" in data
    assert "page" in data
    assert "page_size" in data


@pytest.mark.asyncio
async def test_list_tasks_pagination(client_admin: AsyncClient, test_tasks: list):
    """Test task pagination."""
    response = await client_admin.get("/api/v1/admin/task-queue?page=1&page_size=2")
    assert response.status_code == 200

    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert len(data["data"]) <= 2


@pytest.mark.asyncio
async def test_list_tasks_filter_by_status(client_admin: AsyncClient, test_tasks: list):
    """Test filtering tasks by status."""
    response = await client_admin.get("/api/v1/admin/task-queue?status=completed")
    assert response.status_code == 200

    data = response.json()
    for task in data["data"]:
        assert task["status"] == "completed"


@pytest.mark.asyncio
async def test_list_tasks_filter_by_task_type(client_admin: AsyncClient, test_tasks: list):
    """Test filtering tasks by task type."""
    response = await client_admin.get("/api/v1/admin/task-queue?task_type=test_task_0")
    assert response.status_code == 200


# ============================================================================
# Get Task Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_task_success(client_admin: AsyncClient, test_tasks: list):
    """Test getting single task by ID."""
    task = test_tasks[0]

    response = await client_admin.get(f"/api/v1/admin/task-queue/{task.task_id}")
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == task.task_id or data["task_id"] == task.task_id


@pytest.mark.asyncio
async def test_get_task_not_found(client_admin: AsyncClient):
    """Test getting non-existent task returns 404."""
    response = await client_admin.get("/api/v1/admin/task-queue/999999")
    assert response.status_code == 404


# ============================================================================
# Cancel Task Tests
# ============================================================================


@pytest.mark.asyncio
async def test_cancel_task_success(client_admin: AsyncClient, test_tasks: list):
    """Test cancelling a pending/running task."""
    # Find a pending task
    task = next(t for t in test_tasks if t.status in ["pending", "running"])

    response = await client_admin.post(
        f"/api/v1/admin/task-queue/{task.task_id}/cancel", json={"reason": "Test cancellation"}
    )
    assert response.status_code == 200

    data = response.json()
    assert "cancelled" in data or "success" in data


@pytest.mark.asyncio
async def test_cancel_task_not_found(client_admin: AsyncClient):
    """Test cancelling non-existent task returns 404."""
    response = await client_admin.post(
        "/api/v1/admin/task-queue/999999/cancel", json={"reason": "Test"}
    )
    assert response.status_code == 404


# ============================================================================
# Retry Task Tests
# ============================================================================


@pytest.mark.asyncio
async def test_retry_task_success(client_admin: AsyncClient, test_tasks: list):
    """Test retrying a failed task."""
    # Find a failed task
    task = next(t for t in test_tasks if t.status == "failed")

    response = await client_admin.post(
        f"/api/v1/admin/task-queue/{task.task_id}/retry", json={}
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_retry_task_not_found(client_admin: AsyncClient):
    """Test retrying non-existent task returns 404."""
    response = await client_admin.post("/api/v1/admin/task-queue/999999/retry", json={})
    assert response.status_code == 404


# ============================================================================
# Scheduled Tasks Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_scheduled_tasks_success(client_admin: AsyncClient, test_scheduled_tasks: list):
    """Test listing scheduled tasks."""
    response = await client_admin.get("/api/v1/admin/scheduled-tasks")
    assert response.status_code == 200

    data = response.json()
    assert "data" in data
    assert len(data["data"]) >= 1


@pytest.mark.asyncio
async def test_get_scheduled_task_success(client_admin: AsyncClient, test_scheduled_tasks: list):
    """Test getting single scheduled task."""
    task = test_scheduled_tasks[0]

    response = await client_admin.get(f"/api/v1/admin/scheduled-tasks/{task.schedule_id}")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_scheduled_task_success(client_admin: AsyncClient):
    """Test creating scheduled task."""
    task_data = {
        "task_type": "new_scheduled_task",
        "cron_expression": "0 0 * * *",
        "task_payload": {"test": True},
        "is_active": True,
    }

    response = await client_admin.post("/api/v1/admin/scheduled-tasks", json=task_data)
    assert response.status_code in [200, 201]


@pytest.mark.asyncio
async def test_create_scheduled_task_invalid_cron(client_admin: AsyncClient):
    """Test creating scheduled task with invalid cron expression."""
    task_data = {
        "task_type": "invalid_task",
        "cron_expression": "invalid cron",
        "task_payload": {},
    }

    response = await client_admin.post("/api/v1/admin/scheduled-tasks", json=task_data)
    assert response.status_code in [400, 422]


@pytest.mark.asyncio
async def test_update_scheduled_task_success(client_admin: AsyncClient, test_scheduled_tasks: list):
    """Test updating scheduled task."""
    task = test_scheduled_tasks[0]

    update_data = {
        "is_active": False,
        "cron_expression": "0 1 * * *",
    }

    response = await client_admin.put(f"/api/v1/admin/scheduled-tasks/{task.schedule_id}", json=update_data)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_delete_scheduled_task_success(client_admin: AsyncClient, test_scheduled_tasks: list):
    """Test deleting scheduled task."""
    task = test_scheduled_tasks[0]

    response = await client_admin.delete(f"/api/v1/admin/scheduled-tasks/{task.schedule_id}")
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_test_execute_scheduled_task(client_admin: AsyncClient, test_scheduled_tasks: list):
    """Test executing scheduled task immediately."""
    task = test_scheduled_tasks[0]

    response = await client_admin.post(f"/api/v1/admin/scheduled-tasks/{task.schedule_id}/test-execute")
    assert response.status_code in [200, 202]


# ============================================================================
# Security & Validation Tests
# ============================================================================


@pytest.mark.asyncio
async def test_task_queue_validates_pagination(client_admin: AsyncClient):
    """Test pagination validation."""
    # Invalid page
    response = await client_admin.get("/api/v1/admin/task-queue?page=0")
    assert response.status_code == 422

    # Excessive page size
    response = await client_admin.get("/api/v1/admin/task-queue?page_size=1000")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_task_queue_sql_injection_prevention(client_admin: AsyncClient):
    """Test SQL injection attempts are handled safely."""
    malicious_status = "'; DROP TABLE task_queue; --"

    response = await client_admin.get(f"/api/v1/admin/task-queue?status={malicious_status}")
    # Should handle safely
    assert response.status_code in [200, 422]
