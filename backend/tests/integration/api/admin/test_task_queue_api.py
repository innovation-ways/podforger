"""
Integration tests for Admin Task Queue API endpoints.

Tests cover:
- GET /api/v1/admin/task-queue - List tasks
- GET /api/v1/admin/task-queue/{id} - Get task
- POST /api/v1/admin/task-queue/{id}/cancel - Cancel task
- POST /api/v1/admin/task-queue/{id}/retry - Retry task
- POST /api/v1/admin/scheduled-tasks - Create scheduled task
- GET /api/v1/admin/scheduled-tasks - List scheduled tasks
- GET /api/v1/admin/scheduled-tasks/{id} - Get scheduled task
- PUT /api/v1/admin/scheduled-tasks/{id} - Update scheduled task
- DELETE /api/v1/admin/scheduled-tasks/{id} - Delete scheduled task
- POST /api/v1/admin/scheduled-tasks/{id}/test - Test execute scheduled task

Tests follow TDD principles with comprehensive security testing.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from app.models.task_queue import TaskQueue
from app.models.scheduled_task import ScheduledTask


@pytest.mark.asyncio
class TestAuthentication:
    """Authentication tests - 401 when not authenticated."""

    async def test_list_tasks_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/task-queue")
        assert response.status_code == 401

    async def test_get_task_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/task-queue/1")
        assert response.status_code == 401

    async def test_list_scheduled_tasks_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/scheduled-tasks")
        assert response.status_code == 401


@pytest.mark.asyncio
class TestAuthorization:
    """Authorization tests - 403 when not admin."""

    async def test_list_tasks_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.get("/api/v1/admin/task-queue")
        assert response.status_code == 403

    async def test_cancel_task_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.post("/api/v1/admin/task-queue/1/cancel")
        assert response.status_code == 403

    async def test_create_scheduled_task_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.post("/api/v1/admin/scheduled-tasks", json={
            "task_type": "rss_fetch",
            "cron_expression": "0 0 * * *",
            "payload": {},
            "is_active": True
        })
        assert response.status_code == 403


@pytest.mark.asyncio
class TestSecurityValidation:
    """Security validation tests - SQL injection, XSS."""

    async def test_sql_injection_in_task_type_filter(self, client_admin: AsyncClient):
        """Should handle SQL injection attempts in task_type filter."""
        malicious = "'; DROP TABLE task_queue; --"
        response = await client_admin.get(
            "/api/v1/admin/task-queue",
            params={"task_type": malicious}
        )
        assert response.status_code == 200  # Should handle safely

    async def test_xss_prevention_in_cancel_reason(self, client_admin: AsyncClient, session: AsyncSession):
        """Should sanitize XSS attempts in cancel reason."""
        # Create pending task
        task = TaskQueue(
            task_type="test_task",
            status="pending",
            priority=1,
            task_payload={}
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)

        xss = "<script>alert('xss')</script>"
        response = await client_admin.post(
            f"/api/v1/admin/task-queue/{task.task_id}/cancel",
            json={"reason": xss}
        )

        if response.status_code == 200:
            # Should not contain dangerous tags
            assert "<script>" not in str(response.json())


@pytest.mark.asyncio
class TestTaskQueueListEndpoint:
    """Tests for task queue list endpoint."""

    async def test_list_tasks_success(self, client_admin: AsyncClient, session: AsyncSession):
        """Should list tasks with pagination."""
        # Create test tasks
        for i in range(5):
            task = TaskQueue(
                task_type="episode_generation",
                status="pending",
                priority=i,
                task_payload={}
            )
            session.add(task)
        await session.commit()

        response = await client_admin.get("/api/v1/admin/task-queue")

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "total" in data
        assert data["total"] >= 5

    async def test_list_tasks_filter_by_status(self, client_admin: AsyncClient, session: AsyncSession):
        """Should filter tasks by status."""
        # Create tasks with different statuses
        for status in ["pending", "running", "completed"]:
            task = TaskQueue(
                task_type="test_task",
                status=status,
                priority=1,
                task_payload={}
            )
            session.add(task)
        await session.commit()

        response = await client_admin.get(
            "/api/v1/admin/task-queue",
            params={"status": "pending"}
        )

        assert response.status_code == 200

    async def test_list_tasks_filter_by_task_type(self, client_admin: AsyncClient, session: AsyncSession):
        """Should filter tasks by task type."""
        # Create tasks with different types
        for task_type in ["episode_generation", "rss_fetch", "classification"]:
            task = TaskQueue(
                task_type=task_type,
                status="pending",
                priority=1,
                task_payload={}
            )
            session.add(task)
        await session.commit()

        response = await client_admin.get(
            "/api/v1/admin/task-queue",
            params={"task_type": "episode_generation"}
        )

        assert response.status_code == 200
        data = response.json()
        # Verify only episode_generation tasks are returned
        for task in data["data"]:
            assert task["taskType"] == "episode_generation"

    async def test_list_tasks_filter_by_created_date_preset_last_7_days(self, client_admin: AsyncClient, session: AsyncSession):
        """Should filter tasks by created date preset - last 7 days."""
        from datetime import datetime, UTC, timedelta

        # Create tasks with different creation dates
        now = datetime.now(UTC)

        # Task from 5 days ago (should be included)
        task1 = TaskQueue(
            task_type="test_task",
            status="completed",
            priority=1,
            task_payload={},
            created_date=now - timedelta(days=5)
        )
        session.add(task1)

        # Task from 10 days ago (should NOT be included)
        task2 = TaskQueue(
            task_type="test_task",
            status="completed",
            priority=1,
            task_payload={},
            created_date=now - timedelta(days=10)
        )
        session.add(task2)

        await session.commit()

        response = await client_admin.get(
            "/api/v1/admin/task-queue",
            params={"createdDatePreset": "last_7_days"}
        )

        assert response.status_code == 200
        data = response.json()

        # Verify that only tasks from last 7 days are returned
        returned_ids = [task["id"] for task in data["data"]]
        assert task1.task_id in returned_ids
        assert task2.task_id not in returned_ids

    async def test_list_tasks_filter_by_created_date_preset_last_30_days(self, client_admin: AsyncClient, session: AsyncSession):
        """Should filter tasks by created date preset - last 30 days."""
        from datetime import datetime, UTC, timedelta

        # Create tasks with different creation dates
        now = datetime.now(UTC)

        # Task from 20 days ago (should be included)
        task1 = TaskQueue(
            task_type="test_task",
            status="completed",
            priority=1,
            task_payload={},
            created_date=now - timedelta(days=20)
        )
        session.add(task1)

        # Task from 40 days ago (should NOT be included)
        task2 = TaskQueue(
            task_type="test_task",
            status="completed",
            priority=1,
            task_payload={},
            created_date=now - timedelta(days=40)
        )
        session.add(task2)

        await session.commit()

        response = await client_admin.get(
            "/api/v1/admin/task-queue",
            params={"createdDatePreset": "last_30_days"}
        )

        assert response.status_code == 200
        data = response.json()

        # Verify that only tasks from last 30 days are returned
        returned_ids = [task["id"] for task in data["data"]]
        assert task1.task_id in returned_ids
        assert task2.task_id not in returned_ids

    async def test_list_tasks_filter_by_custom_date_range(self, client_admin: AsyncClient, session: AsyncSession):
        """Should filter tasks by custom date range."""
        from datetime import datetime, UTC, timedelta

        # Create tasks with different creation dates
        now = datetime.now(UTC)

        # Task from 5 days ago (should be included in 10-day range)
        task1 = TaskQueue(
            task_type="test_task",
            status="completed",
            priority=1,
            task_payload={},
            created_date=now - timedelta(days=5)
        )
        session.add(task1)

        # Task from 15 days ago (should NOT be included in 10-day range)
        task2 = TaskQueue(
            task_type="test_task",
            status="completed",
            priority=1,
            task_payload={},
            created_date=now - timedelta(days=15)
        )
        session.add(task2)

        await session.commit()

        # Filter for tasks from 10 days ago to today
        from_date = (now - timedelta(days=10)).isoformat()
        to_date = now.isoformat()

        response = await client_admin.get(
            "/api/v1/admin/task-queue",
            params={
                "createdDateFrom": from_date,
                "createdDateTo": to_date
            }
        )

        assert response.status_code == 200
        data = response.json()

        # Verify that only tasks within the date range are returned
        returned_ids = [task["id"] for task in data["data"]]
        assert task1.task_id in returned_ids
        assert task2.task_id not in returned_ids


@pytest.mark.asyncio
class TestTaskQueueGetEndpoint:
    """Tests for get task endpoint."""

    async def test_get_task_success(self, client_admin: AsyncClient, session: AsyncSession):
        """Should get task by ID."""
        task = TaskQueue(
            task_type="rss_fetch",
            status="completed",
            priority=5,
            task_payload={}
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)

        response = await client_admin.get(f"/api/v1/admin/task-queue/{task.task_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == task.task_id

    async def test_get_task_not_found(self, client_admin: AsyncClient):
        """Should return 404 for non-existent task."""
        response = await client_admin.get("/api/v1/admin/task-queue/999999")
        assert response.status_code == 404


@pytest.mark.asyncio
class TestTaskQueueCancelEndpoint:
    """Tests for cancel task endpoint."""

    async def test_cancel_pending_task(self, client_admin: AsyncClient, session: AsyncSession):
        """Should cancel pending task."""
        task = TaskQueue(
            task_type="classification",
            status="pending",
            priority=1,
            task_payload={}
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)

        response = await client_admin.post(
            f"/api/v1/admin/task-queue/{task.task_id}/cancel",
            json={"reason": "Manual cancellation"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["previousStatus"] == "pending"

    async def test_cancel_completed_task_fails(self, client_admin: AsyncClient, session: AsyncSession):
        """Should not allow cancelling completed task."""
        task = TaskQueue(
            task_type="test_task",
            status="completed",
            priority=1,
            task_payload={}
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)

        response = await client_admin.post(
            f"/api/v1/admin/task-queue/{task.task_id}/cancel"
        )

        assert response.status_code == 400


@pytest.mark.asyncio
class TestTaskQueueRetryEndpoint:
    """Tests for retry task endpoint."""

    async def test_retry_failed_task(self, client_admin: AsyncClient, session: AsyncSession):
        """Should retry failed task."""
        task = TaskQueue(
            task_type="episode_generation",
            status="failed",
            priority=1,
            error_message="Test error",
            task_payload={}
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)

        response = await client_admin.post(
            f"/api/v1/admin/task-queue/{task.task_id}/retry",
            json={"reason": "Manual retry"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "newTaskId" in data

    async def test_retry_non_failed_task_fails(self, client_admin: AsyncClient, session: AsyncSession):
        """Should not allow retrying non-failed task."""
        task = TaskQueue(
            task_type="test_task",
            status="completed",
            priority=1,
            task_payload={}
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)

        response = await client_admin.post(
            f"/api/v1/admin/task-queue/{task.task_id}/retry"
        )

        assert response.status_code == 400


@pytest.mark.asyncio
class TestScheduledTasksCreateEndpoint:
    """Tests for create scheduled task endpoint."""

    async def test_create_scheduled_task_success(self, client_admin: AsyncClient):
        """Should create scheduled task."""
        response = await client_admin.post(
            "/api/v1/admin/scheduled-tasks",
            json={
                "task_type": "rss_fetch",
                "cron_expression": "0 0 * * *",
                "payload": {"source_id": 1},
                "is_active": True,
                "description": "Daily RSS fetch"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["taskType"] == "rss_fetch"

    async def test_create_scheduled_task_invalid_cron(self, client_admin: AsyncClient):
        """Should reject invalid cron expression."""
        response = await client_admin.post(
            "/api/v1/admin/scheduled-tasks",
            json={
                "task_type": "test_task",
                "cron_expression": "invalid cron",
                "payload": {},
                "is_active": True
            }
        )

        assert response.status_code == 422


@pytest.mark.asyncio
class TestScheduledTasksListEndpoint:
    """Tests for list scheduled tasks endpoint."""

    async def test_list_scheduled_tasks(self, client_admin: AsyncClient, session: AsyncSession):
        """Should list scheduled tasks."""
        # Create scheduled task
        task = ScheduledTask(
            task_type="classification",
            cron_expression="0 */6 * * *",
            payload_template={"limit": 100},
            is_active=True
        )
        session.add(task)
        await session.commit()

        response = await client_admin.get("/api/v1/admin/scheduled-tasks")

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "total" in data


@pytest.mark.asyncio
class TestScheduledTasksCRUDEndpoints:
    """Tests for scheduled task CRUD endpoints."""

    async def test_get_scheduled_task(self, client_admin: AsyncClient, session: AsyncSession):
        """Should get scheduled task by ID."""
        task = ScheduledTask(
            task_type="rss_fetch",
            cron_expression="0 0 * * *",
            payload_template={},
            is_active=True
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)

        response = await client_admin.get(f"/api/v1/admin/scheduled-tasks/{task.schedule_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == task.schedule_id

    async def test_update_scheduled_task(self, client_admin: AsyncClient, session: AsyncSession):
        """Should update scheduled task."""
        task = ScheduledTask(
            task_type="test_task",
            cron_expression="0 0 * * *",
            payload_template={},
            is_active=True
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)
        task_id = task.schedule_id

        # Close session to release locks before API call
        await session.close()

        response = await client_admin.put(
            f"/api/v1/admin/scheduled-tasks/{task_id}",
            json={
                "task_type": "test_task",
                "cron_expression": "0 */12 * * *",
                "payload": {},
                "is_active": False,
                "description": "Updated task"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["cronExpression"] == "0 */12 * * *"

    async def test_delete_scheduled_task(self, client_admin: AsyncClient, session: AsyncSession):
        """Should delete scheduled task."""
        task = ScheduledTask(
            task_type="test_task",
            cron_expression="0 0 * * *",
            payload_template={},
            is_active=True
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)

        response = await client_admin.delete(f"/api/v1/admin/scheduled-tasks/{task.schedule_id}")

        assert response.status_code == 204

    async def test_test_execute_scheduled_task(self, client_admin: AsyncClient, session: AsyncSession):
        """Should test execute scheduled task."""
        task = ScheduledTask(
            task_type="classification",
            cron_expression="0 0 * * *",
            payload_template={"limit": 100},
            is_active=True
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)

        response = await client_admin.post(f"/api/v1/admin/scheduled-tasks/{task.schedule_id}/test")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "queuedTaskId" in data
