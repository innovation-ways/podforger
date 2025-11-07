"""
Unit tests for Task Queue Admin API endpoints.

This module tests:
- Task queue monitoring (list, get, cancel, retry)
- Scheduled task management (full CRUD + test execute)
- Authorization, validation, and error handling

Following TDD: Tests written FIRST, implementation SECOND.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.task_queue import TaskQueue
from app.models.scheduled_task import ScheduledTask
from app.models.audit import AuditLog
from app.models.user import User


# ============================================================================
# Test Fixtures
# ============================================================================

@pytest.fixture
async def sample_task_pending(test_db: AsyncSession):
    """Create sample pending task"""
    task = TaskQueue(
        task_type="episode_generation",
        status="pending",
        task_payload={"podcast_id": 123, "episode_date": "2025-11-07"},
        progress_percentage=0
    )
    test_db.add(task)
    await test_db.commit()
    await test_db.refresh(task)
    return task


@pytest.fixture
async def sample_task_running(test_db: AsyncSession):
    """Create sample running task"""
    task = TaskQueue(
        task_type="rss_fetch",
        status="running",
        task_payload={"rss_source_id": 456},
        progress_percentage=45,
        started_at=datetime.utcnow()
    )
    test_db.add(task)
    await test_db.commit()
    await test_db.refresh(task)
    return task


@pytest.fixture
async def sample_task_failed(test_db: AsyncSession):
    """Create sample failed task"""
    task = TaskQueue(
        task_type="classification",
        status="failed",
        task_payload={"article_ids": [1, 2, 3]},
        error_message="LLM API timeout",
        started_at=datetime.utcnow() - timedelta(minutes=5),
        completed_at=datetime.utcnow()
    )
    test_db.add(task)
    await test_db.commit()
    await test_db.refresh(task)
    return task


@pytest.fixture
async def sample_task_completed(test_db: AsyncSession):
    """Create sample completed task"""
    task = TaskQueue(
        task_type="rss_fetch",
        status="completed",
        task_payload={"rss_source_id": 789},
        progress_percentage=100,
        started_at=datetime.utcnow() - timedelta(minutes=10),
        completed_at=datetime.utcnow()
    )
    test_db.add(task)
    await test_db.commit()
    await test_db.refresh(task)
    return task


@pytest.fixture
async def sample_scheduled_task(test_db: AsyncSession):
    """Create sample scheduled task"""
    task = ScheduledTask(
        task_type="rss_fetch",
        cron_expression="0 */6 * * *",
        payload_template={"rss_source_id": 789},
        is_active=True,
        next_run=datetime.utcnow() + timedelta(hours=2)
    )
    test_db.add(task)
    await test_db.commit()
    await test_db.refresh(task)
    return task


@pytest.fixture
async def admin_user(test_db: AsyncSession):
    """Create admin user for testing"""
    user = User(
        email="admin@test.com",
        hashed_password="hashed",
        role="admin",
        is_active=True
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest.fixture
async def regular_user(test_db: AsyncSession):
    """Create regular user for testing"""
    user = User(
        email="user@test.com",
        hashed_password="hashed",
        role="user",
        is_active=True
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


# ============================================================================
# Task Queue - List Tests (4 tests)
# ============================================================================

@pytest.mark.asyncio
async def test_list_tasks_all(client, admin_user, sample_task_pending, sample_task_running):
    """Should list all tasks with pagination"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.get(
            "/admin/task-queue",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data
    assert "page" in data
    assert "page_size" in data
    assert data["total"] >= 2
    assert len(data["data"]) >= 2
    assert all("id" in task for task in data["data"])


@pytest.mark.asyncio
async def test_list_tasks_filter_by_status(
    client, admin_user, sample_task_pending, sample_task_running, sample_task_failed
):
    """Should filter tasks by status"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.get(
            "/admin/task-queue?status=failed",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert all(task["status"] == "failed" for task in data["data"])


@pytest.mark.asyncio
async def test_list_tasks_filter_by_type(client, admin_user, sample_task_pending, sample_task_running):
    """Should filter tasks by task_type"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.get(
            "/admin/task-queue?task_type=episode_generation",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert all(task["task_type"] == "episode_generation" for task in data["data"])


@pytest.mark.asyncio
async def test_list_tasks_pagination(client, admin_user, test_db):
    """Should paginate task list"""
    # Arrange - Create 30 tasks
    for i in range(30):
        task = TaskQueue(
            task_type="rss_fetch",
            status="pending",
            task_payload={"test": i}
        )
        test_db.add(task)
    await test_db.commit()

    admin_token = "mock_admin_token"

    # Act - Get first page
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response1 = await client.get(
            "/admin/task-queue?page=1&page_size=10",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        response2 = await client.get(
            "/admin/task-queue?page=2&page_size=10",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response1.status_code == 200
    assert response2.status_code == 200
    data1 = response1.json()
    data2 = response2.json()
    assert len(data1["data"]) == 10
    assert len(data2["data"]) == 10
    assert data1["page"] == 1
    assert data2["page"] == 2

    # Verify different tasks
    ids1 = {t["id"] for t in data1["data"]}
    ids2 = {t["id"] for t in data2["data"]}
    assert ids1.isdisjoint(ids2)


# ============================================================================
# Task Queue - Get Task Tests (2 tests)
# ============================================================================

@pytest.mark.asyncio
async def test_get_task_success(client, admin_user, sample_task_running):
    """Should get task details by ID"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.get(
            f"/admin/task-queue/{sample_task_running.task_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_task_running.task_id
    assert data["status"] == "running"
    assert data["progress_percent"] == 45


@pytest.mark.asyncio
async def test_get_task_not_found(client, admin_user):
    """Should return 404 for non-existent task"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.get(
            "/admin/task-queue/99999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


# ============================================================================
# Task Queue - Cancel Task Tests (4 tests)
# ============================================================================

@pytest.mark.asyncio
async def test_cancel_pending_task(client, admin_user, sample_task_pending, test_db):
    """Should cancel pending task successfully"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.post(
            f"/admin/task-queue/{sample_task_pending.task_id}/cancel",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["task_id"] == sample_task_pending.task_id
    assert data["previous_status"] == "pending"

    # Verify task status updated
    await test_db.refresh(sample_task_pending)
    assert sample_task_pending.status == "cancelled"
    assert sample_task_pending.completed_at is not None


@pytest.mark.asyncio
async def test_cancel_running_task(client, admin_user, sample_task_running, test_db):
    """Should cancel running task and signal worker"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.post(
            f"/admin/task-queue/{sample_task_running.task_id}/cancel",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "Worker has been signaled" in data["message"] or "cancelled successfully" in data["message"]

    # Verify task status
    await test_db.refresh(sample_task_running)
    assert sample_task_running.status == "cancelled"


@pytest.mark.asyncio
async def test_cancel_completed_task_rejected(client, admin_user, sample_task_completed):
    """Should reject cancellation of completed task"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.post(
            f"/admin/task-queue/{sample_task_completed.task_id}/cancel",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 400
    assert "Cannot cancel" in response.json()["detail"]


@pytest.mark.asyncio
async def test_cancel_task_requires_admin(client, regular_user, sample_task_pending):
    """Should reject cancellation from non-admin user"""
    # Arrange
    user_token = "mock_user_token"

    # Act
    with patch('app.core.auth.require_admin', side_effect=Exception("Admin required")):
        response = await client.post(
            f"/admin/task-queue/{sample_task_pending.task_id}/cancel",
            headers={"Authorization": f"Bearer {user_token}"}
        )

    # Assert
    assert response.status_code in [403, 500]  # Depending on exception handling


# ============================================================================
# Task Queue - Retry Task Tests (3 tests)
# ============================================================================

@pytest.mark.asyncio
async def test_retry_failed_task(client, admin_user, sample_task_failed, test_db):
    """Should retry failed task by creating new task queue entry"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.post(
            f"/admin/task-queue/{sample_task_failed.task_id}/retry",
            json={"reason": "Temporary API error resolved"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["original_task_id"] == sample_task_failed.task_id
    assert data["new_task_id"] != sample_task_failed.task_id

    # Verify new task created
    new_task = await test_db.get(TaskQueue, data["new_task_id"])
    assert new_task is not None
    assert new_task.status == "pending"
    assert new_task.task_type == sample_task_failed.task_type
    assert new_task.task_payload == sample_task_failed.task_payload

    # Verify original task unchanged
    await test_db.refresh(sample_task_failed)
    assert sample_task_failed.status == "failed"


@pytest.mark.asyncio
async def test_retry_non_failed_task_rejected(client, admin_user, sample_task_running):
    """Should reject retry of non-failed task"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.post(
            f"/admin/task-queue/{sample_task_running.task_id}/retry",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 400
    assert "Only failed tasks can be retried" in response.json()["detail"]


@pytest.mark.asyncio
async def test_retry_creates_audit_log(client, admin_user, sample_task_failed, test_db):
    """Should create audit log for retry operation"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.post(
            f"/admin/task-queue/{sample_task_failed.task_id}/retry",
            json={"reason": "Manual retry after investigation"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    new_task_id = response.json()["new_task_id"]

    # Verify audit log
    result = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "task_retried",
            AuditLog.resource_id == new_task_id
        )
    )
    audit_log = result.scalar_one_or_none()
    assert audit_log is not None
    assert audit_log.action_details["original_task_id"] == sample_task_failed.task_id
    assert audit_log.action_details["retry_reason"] == "Manual retry after investigation"


# ============================================================================
# Scheduled Tasks - Create Tests (5 tests)
# ============================================================================

@pytest.mark.asyncio
async def test_create_scheduled_task_success(client, admin_user, test_db):
    """Should create scheduled task with valid cron expression"""
    # Arrange
    admin_token = "mock_admin_token"
    request_data = {
        "task_type": "rss_fetch",
        "cron_expression": "0 */6 * * *",
        "payload": {"rss_source_id": 123},
        "is_active": True
    }

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.post(
            "/admin/scheduled-tasks",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["task_type"] == "rss_fetch"
    assert data["cron_expression"] == "0 */6 * * *"
    assert data["is_active"] is True
    assert data["next_run_at"] is not None


@pytest.mark.asyncio
async def test_create_scheduled_task_invalid_cron(client, admin_user):
    """Should reject invalid cron expression"""
    # Arrange
    admin_token = "mock_admin_token"
    request_data = {
        "task_type": "rss_fetch",
        "cron_expression": "invalid cron",
        "payload": {},
        "is_active": True
    }

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.post(
            "/admin/scheduled-tasks",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 422
    assert "cron_expression" in str(response.json())


@pytest.mark.asyncio
async def test_create_scheduled_task_audit_log(client, admin_user, test_db):
    """Should create audit log for scheduled task creation"""
    # Arrange
    admin_token = "mock_admin_token"
    request_data = {
        "task_type": "classification",
        "cron_expression": "0 0 * * *",
        "payload": {"podcast_id": 456},
        "is_active": True
    }

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.post(
            "/admin/scheduled-tasks",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 201
    scheduled_task_id = response.json()["id"]

    # Verify audit log
    result = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "scheduled_task_created",
            AuditLog.resource_id == scheduled_task_id
        )
    )
    audit_log = result.scalar_one_or_none()
    assert audit_log is not None


@pytest.mark.asyncio
async def test_create_scheduled_task_validate_payload(client, admin_user):
    """Should validate payload is valid JSON"""
    # Arrange
    admin_token = "mock_admin_token"
    request_data = {
        "task_type": "rss_fetch",
        "cron_expression": "0 0 * * *",
        "payload": {"nested": {"valid": "json"}},
        "is_active": True
    }

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.post(
            "/admin/scheduled-tasks",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["payload"] == {"nested": {"valid": "json"}}


@pytest.mark.asyncio
async def test_create_scheduled_task_requires_admin(client, regular_user):
    """Should reject scheduled task creation from non-admin"""
    # Arrange
    user_token = "mock_user_token"
    request_data = {
        "task_type": "rss_fetch",
        "cron_expression": "0 0 * * *",
        "payload": {},
        "is_active": True
    }

    # Act
    with patch('app.core.auth.require_admin', side_effect=Exception("Admin required")):
        response = await client.post(
            "/admin/scheduled-tasks",
            json=request_data,
            headers={"Authorization": f"Bearer {user_token}"}
        )

    # Assert
    assert response.status_code in [403, 500]


# ============================================================================
# Scheduled Tasks - List Tests (2 tests)
# ============================================================================

@pytest.mark.asyncio
async def test_list_scheduled_tasks_all(client, admin_user, sample_scheduled_task):
    """Should list all scheduled tasks"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.get(
            "/admin/scheduled-tasks",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_list_scheduled_tasks_active_only(client, admin_user, test_db, sample_scheduled_task):
    """Should filter by active status"""
    # Arrange - Create inactive task
    inactive_task = ScheduledTask(
        task_type="rss_fetch",
        cron_expression="0 0 * * *",
        payload_template={},
        is_active=False
    )
    test_db.add(inactive_task)
    await test_db.commit()

    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.get(
            "/admin/scheduled-tasks?is_active=true",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert all(task["is_active"] is True for task in data["data"])


# ============================================================================
# Scheduled Tasks - Get/Update/Delete Tests (6 tests)
# ============================================================================

@pytest.mark.asyncio
async def test_get_scheduled_task_success(client, admin_user, sample_scheduled_task):
    """Should get scheduled task by ID"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.get(
            f"/admin/scheduled-tasks/{sample_scheduled_task.schedule_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_scheduled_task.schedule_id


@pytest.mark.asyncio
async def test_update_scheduled_task_cron(client, admin_user, sample_scheduled_task, test_db):
    """Should update cron expression and recalculate next_run_at"""
    # Arrange
    admin_token = "mock_admin_token"
    original_next_run = sample_scheduled_task.next_run

    request_data = {
        "task_type": sample_scheduled_task.task_type,
        "cron_expression": "0 0 * * *",
        "payload": sample_scheduled_task.payload_template,
        "is_active": True
    }

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.put(
            f"/admin/scheduled-tasks/{sample_scheduled_task.schedule_id}",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["cron_expression"] == "0 0 * * *"
    assert data["next_run_at"] != original_next_run.isoformat()


@pytest.mark.asyncio
async def test_update_scheduled_task_payload(client, admin_user, sample_scheduled_task):
    """Should update task payload"""
    # Arrange
    admin_token = "mock_admin_token"
    new_payload = {"rss_source_id": 999, "fetch_limit": 100}

    request_data = {
        "task_type": sample_scheduled_task.task_type,
        "cron_expression": sample_scheduled_task.cron_expression,
        "payload": new_payload,
        "is_active": True
    }

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.put(
            f"/admin/scheduled-tasks/{sample_scheduled_task.schedule_id}",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["payload"] == new_payload


@pytest.mark.asyncio
async def test_deactivate_scheduled_task(client, admin_user, sample_scheduled_task):
    """Should deactivate scheduled task and clear next_run_at"""
    # Arrange
    admin_token = "mock_admin_token"
    request_data = {
        "task_type": sample_scheduled_task.task_type,
        "cron_expression": sample_scheduled_task.cron_expression,
        "payload": sample_scheduled_task.payload_template,
        "is_active": False
    }

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.put(
            f"/admin/scheduled-tasks/{sample_scheduled_task.schedule_id}",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["is_active"] is False
    assert data["next_run_at"] is None


@pytest.mark.asyncio
async def test_delete_scheduled_task(client, admin_user, sample_scheduled_task, test_db):
    """Should delete scheduled task permanently"""
    # Arrange
    admin_token = "mock_admin_token"
    task_id = sample_scheduled_task.schedule_id

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.delete(
            f"/admin/scheduled-tasks/{task_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 204

    # Verify task deleted
    deleted_task = await test_db.get(ScheduledTask, task_id)
    assert deleted_task is None


@pytest.mark.asyncio
async def test_delete_scheduled_task_audit_log(client, admin_user, sample_scheduled_task, test_db):
    """Should create audit log before deletion"""
    # Arrange
    admin_token = "mock_admin_token"
    task_id = sample_scheduled_task.schedule_id

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.delete(
            f"/admin/scheduled-tasks/{task_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 204

    # Verify audit log created (with task details)
    result = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "scheduled_task_deleted",
            AuditLog.resource_id == task_id
        )
    )
    audit_log = result.scalar_one_or_none()
    assert audit_log is not None
    assert "task_type" in audit_log.action_details
    assert "cron_expression" in audit_log.action_details


# ============================================================================
# Scheduled Tasks - Test Execute Tests (2 tests)
# ============================================================================

@pytest.mark.asyncio
async def test_test_execute_enqueues_task(client, admin_user, sample_scheduled_task, test_db):
    """Should enqueue task for immediate execution"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.post(
            f"/admin/scheduled-tasks/{sample_scheduled_task.schedule_id}/test",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "queued_task_id" in data

    # Verify task queue entry created
    task = await test_db.get(TaskQueue, data["queued_task_id"])
    assert task is not None
    assert task.status == "pending"
    assert task.task_type == sample_scheduled_task.task_type


@pytest.mark.asyncio
async def test_test_execute_preserves_payload(client, admin_user, sample_scheduled_task, test_db):
    """Should use same payload as scheduled task"""
    # Arrange
    admin_token = "mock_admin_token"

    # Act
    with patch('app.core.auth.require_admin', return_value=admin_user):
        response = await client.post(
            f"/admin/scheduled-tasks/{sample_scheduled_task.schedule_id}/test",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    # Assert
    queued_task_id = response.json()["queued_task_id"]
    task = await test_db.get(TaskQueue, queued_task_id)

    assert task.task_payload == sample_scheduled_task.payload_template
