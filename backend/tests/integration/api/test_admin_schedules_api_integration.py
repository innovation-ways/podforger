"""
Integration tests for Admin Schedules API endpoints.

Tests admin-level system scheduling with RBAC protection.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.scheduled_task import ScheduledTask

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestAdminScheduleCreation:
    """Tests for creating system schedules."""

    async def test_create_schedule_as_admin(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test creating a system schedule as admin."""
        schedule_data = {
            "task_type": "episode_generation",
            "cron_expression": "0 0 * * *",  # Daily at midnight
            "payload_template": {"podcast_id": 1},
            "description": "Daily episode generation",
            "is_active": True,
        }

        response = await async_client.post(
            "/api/v1/admin/schedules/",
            json=schedule_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["task_type"] == "episode_generation"
        assert data["cron_expression"] == "0 0 * * *"
        assert "schedule_id" in data

    async def test_create_schedule_as_regular_user(
        self, async_client: AsyncClient, user_token: str
    ):
        """Test that regular users cannot create system schedules."""
        schedule_data = {
            "task_type": "episode_generation",
            "cron_expression": "0 0 * * *",
        }

        response = await async_client.post(
            "/api/v1/admin/schedules/",
            json=schedule_data,
            headers={"Authorization": f"Bearer {user_token}"},
        )

        # Regular users should be forbidden
        assert response.status_code in [401, 403]

    async def test_create_schedule_unauthenticated(
        self, async_client: AsyncClient
    ):
        """Test that unauthenticated users cannot create schedules."""
        schedule_data = {
            "task_type": "episode_generation",
            "cron_expression": "0 0 * * *",
        }

        response = await async_client.post(
            "/api/v1/admin/schedules/",
            json=schedule_data,
        )

        assert response.status_code == 401

    async def test_create_schedule_rss_fetch_single(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test creating RSS fetch single schedule."""
        schedule_data = {
            "task_type": "rss_fetch_single",
            "cron_expression": "0 */6 * * *",  # Every 6 hours
            "payload_template": {"source_id": 1},
            "description": "Fetch TechCrunch RSS",
            "is_active": True,
        }

        response = await async_client.post(
            "/api/v1/admin/schedules/",
            json=schedule_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["task_type"] == "rss_fetch_single"

    async def test_create_schedule_classify_articles(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test creating article classification schedule."""
        schedule_data = {
            "task_type": "classify_articles",
            "cron_expression": "30 0 * * *",  # Daily at 00:30
            "payload_template": {"podcast_id": 123},
            "description": "Daily article classification",
            "is_active": True,
        }

        response = await async_client.post(
            "/api/v1/admin/schedules/",
            json=schedule_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["task_type"] == "classify_articles"

    async def test_create_schedule_invalid_cron(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test creating schedule with invalid cron expression."""
        schedule_data = {
            "task_type": "episode_generation",
            "cron_expression": "invalid cron",
            "description": "Invalid schedule",
        }

        response = await async_client.post(
            "/api/v1/admin/schedules/",
            json=schedule_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        # Should fail validation
        assert response.status_code in [400, 422]


class TestAdminScheduleListing:
    """Tests for listing system schedules."""

    @pytest_asyncio.fixture
    async def existing_schedules(self, session: AsyncSession):
        """Create existing schedules for tests."""
        schedules = []
        for i, task_type in enumerate(["episode_generation", "rss_fetch_all", "classify_articles"]):
            schedule = ScheduledTask(
                task_type=task_type,
                cron_expression=f"0 {i} * * *",
                payload_template={"test": i},
                description=f"Test schedule {i}",
                is_active=i % 2 == 0,  # Alternate active/inactive
            )
            session.add(schedule)
            schedules.append(schedule)

        await session.commit()
        for s in schedules:
            await session.refresh(s)

        return schedules

    async def test_list_all_schedules(
        self, async_client: AsyncClient, admin_token: str, existing_schedules
    ):
        """Test listing all system schedules."""
        response = await async_client.get(
            "/api/v1/admin/schedules/",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 3

    async def test_list_schedules_filter_by_task_type(
        self, async_client: AsyncClient, admin_token: str, existing_schedules
    ):
        """Test filtering schedules by task type."""
        response = await async_client.get(
            "/api/v1/admin/schedules/?task_type=episode_generation",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert all(s["task_type"] == "episode_generation" for s in data)

    async def test_list_active_only_schedules(
        self, async_client: AsyncClient, admin_token: str, existing_schedules
    ):
        """Test filtering only active schedules."""
        response = await async_client.get(
            "/api/v1/admin/schedules/?active_only=true",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert all(s["is_active"] for s in data)

    async def test_list_schedules_as_regular_user(
        self, async_client: AsyncClient, user_token: str
    ):
        """Test that regular users cannot list system schedules."""
        response = await async_client.get(
            "/api/v1/admin/schedules/",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code in [401, 403]


class TestAdminScheduleRetrieval:
    """Tests for retrieving individual schedules."""

    @pytest_asyncio.fixture
    async def existing_schedule(self, session: AsyncSession):
        """Create an existing schedule for tests."""
        schedule = ScheduledTask(
            task_type="episode_generation",
            cron_expression="0 0 * * *",
            payload_template={"podcast_id": 1},
            description="Test schedule",
            is_active=True,
        )
        session.add(schedule)
        await session.commit()
        await session.refresh(schedule)
        return schedule

    async def test_get_schedule_by_id(
        self, async_client: AsyncClient, admin_token: str, existing_schedule: ScheduledTask
    ):
        """Test getting a schedule by ID."""
        response = await async_client.get(
            f"/api/v1/admin/schedules/{existing_schedule.schedule_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["schedule_id"] == existing_schedule.schedule_id
        assert data["task_type"] == "episode_generation"

    async def test_get_nonexistent_schedule(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test getting a nonexistent schedule."""
        response = await async_client.get(
            "/api/v1/admin/schedules/999999",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 404


class TestAdminScheduleUpdate:
    """Tests for updating system schedules."""

    @pytest_asyncio.fixture
    async def schedule_to_update(self, session: AsyncSession):
        """Create a schedule for update tests."""
        schedule = ScheduledTask(
            task_type="episode_generation",
            cron_expression="0 0 * * *",
            payload_template={"podcast_id": 1},
            description="Original description",
            is_active=True,
        )
        session.add(schedule)
        await session.commit()
        await session.refresh(schedule)
        return schedule

    async def test_update_schedule_cron(
        self, async_client: AsyncClient, admin_token: str, schedule_to_update: ScheduledTask
    ):
        """Test updating schedule cron expression."""
        update_data = {
            "cron_expression": "0 6 * * *",  # Change to 6 AM
        }

        response = await async_client.patch(
            f"/api/v1/admin/schedules/{schedule_to_update.schedule_id}",
            json=update_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["cron_expression"] == "0 6 * * *"

    async def test_update_schedule_description(
        self, async_client: AsyncClient, admin_token: str, schedule_to_update: ScheduledTask
    ):
        """Test updating schedule description."""
        update_data = {
            "description": "Updated description",
        }

        response = await async_client.patch(
            f"/api/v1/admin/schedules/{schedule_to_update.schedule_id}",
            json=update_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["description"] == "Updated description"

    async def test_update_schedule_payload(
        self, async_client: AsyncClient, admin_token: str, schedule_to_update: ScheduledTask
    ):
        """Test updating schedule payload template."""
        update_data = {
            "payload_template": {"podcast_id": 2, "force": True},
        }

        response = await async_client.patch(
            f"/api/v1/admin/schedules/{schedule_to_update.schedule_id}",
            json=update_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["payload_template"]["podcast_id"] == 2

    async def test_update_schedule_as_regular_user(
        self, async_client: AsyncClient, user_token: str, schedule_to_update: ScheduledTask
    ):
        """Test that regular users cannot update schedules."""
        update_data = {"description": "Hacked"}

        response = await async_client.patch(
            f"/api/v1/admin/schedules/{schedule_to_update.schedule_id}",
            json=update_data,
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code in [401, 403]

    async def test_update_nonexistent_schedule(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test updating a nonexistent schedule."""
        update_data = {"description": "Won't work"}

        response = await async_client.patch(
            "/api/v1/admin/schedules/999999",
            json=update_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 404


class TestAdminScheduleDeletion:
    """Tests for deleting system schedules."""

    @pytest_asyncio.fixture
    async def schedule_to_delete(self, session: AsyncSession):
        """Create a schedule for deletion tests."""
        schedule = ScheduledTask(
            task_type="episode_generation",
            cron_expression="0 0 * * *",
            payload_template={},
            description="Delete me",
            is_active=True,
        )
        session.add(schedule)
        await session.commit()
        await session.refresh(schedule)
        return schedule

    async def test_delete_schedule(
        self, async_client: AsyncClient, admin_token: str, schedule_to_delete: ScheduledTask, session: AsyncSession
    ):
        """Test deleting a schedule."""
        schedule_id = schedule_to_delete.schedule_id

        response = await async_client.delete(
            f"/api/v1/admin/schedules/{schedule_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 204

        # Verify deletion
        result = await session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
        )
        deleted = result.scalar_one_or_none()
        assert deleted is None

    async def test_delete_schedule_as_regular_user(
        self, async_client: AsyncClient, user_token: str, schedule_to_delete: ScheduledTask
    ):
        """Test that regular users cannot delete schedules."""
        response = await async_client.delete(
            f"/api/v1/admin/schedules/{schedule_to_delete.schedule_id}",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code in [401, 403]

    async def test_delete_nonexistent_schedule(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test deleting a nonexistent schedule."""
        response = await async_client.delete(
            "/api/v1/admin/schedules/999999",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 404


class TestAdminScheduleActivation:
    """Tests for activating/deactivating schedules."""

    @pytest_asyncio.fixture
    async def inactive_schedule(self, session: AsyncSession):
        """Create an inactive schedule for activation tests."""
        schedule = ScheduledTask(
            task_type="rss_fetch_all",
            cron_expression="0 */6 * * *",
            payload_template={},
            description="Inactive schedule",
            is_active=False,
        )
        session.add(schedule)
        await session.commit()
        await session.refresh(schedule)
        return schedule

    @pytest_asyncio.fixture
    async def active_schedule(self, session: AsyncSession):
        """Create an active schedule for deactivation tests."""
        schedule = ScheduledTask(
            task_type="classify_articles",
            cron_expression="30 0 * * *",
            payload_template={},
            description="Active schedule",
            is_active=True,
        )
        session.add(schedule)
        await session.commit()
        await session.refresh(schedule)
        return schedule

    async def test_activate_schedule(
        self, async_client: AsyncClient, admin_token: str, inactive_schedule: ScheduledTask
    ):
        """Test activating an inactive schedule."""
        response = await async_client.post(
            f"/api/v1/admin/schedules/{inactive_schedule.schedule_id}/activate",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["is_active"] is True
        # Should have next_run calculated
        assert data["next_run"] is not None

    async def test_deactivate_schedule(
        self, async_client: AsyncClient, admin_token: str, active_schedule: ScheduledTask
    ):
        """Test deactivating an active schedule."""
        response = await async_client.post(
            f"/api/v1/admin/schedules/{active_schedule.schedule_id}/deactivate",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["is_active"] is False

    async def test_activate_nonexistent_schedule(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test activating a nonexistent schedule."""
        response = await async_client.post(
            "/api/v1/admin/schedules/999999/activate",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 404

    async def test_deactivate_nonexistent_schedule(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test deactivating a nonexistent schedule."""
        response = await async_client.post(
            "/api/v1/admin/schedules/999999/deactivate",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 404

    async def test_activate_as_regular_user(
        self, async_client: AsyncClient, user_token: str, inactive_schedule: ScheduledTask
    ):
        """Test that regular users cannot activate schedules."""
        response = await async_client.post(
            f"/api/v1/admin/schedules/{inactive_schedule.schedule_id}/activate",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code in [401, 403]

    async def test_deactivate_as_regular_user(
        self, async_client: AsyncClient, user_token: str, active_schedule: ScheduledTask
    ):
        """Test that regular users cannot deactivate schedules."""
        response = await async_client.post(
            f"/api/v1/admin/schedules/{active_schedule.schedule_id}/deactivate",
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code in [401, 403]


class TestAdminScheduleValidation:
    """Tests for schedule validation and edge cases."""

    async def test_create_schedule_with_minimum_data(
        self, async_client: AsyncClient, admin_token: str
    ):
        """Test creating schedule with minimum required data."""
        schedule_data = {
            "task_type": "episode_generation",
            "cron_expression": "0 0 * * *",
        }

        response = await async_client.post(
            "/api/v1/admin/schedules/",
            json=schedule_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 201
        data = response.json()
        # Should have default values
        assert data["is_active"] is True

    async def test_schedule_response_includes_metadata(
        self, async_client: AsyncClient, admin_token: str, session: AsyncSession
    ):
        """Test that schedule response includes all metadata fields."""
        # Create schedule
        schedule = ScheduledTask(
            task_type="rss_fetch_all",
            cron_expression="0 */2 * * *",
            payload_template={"all": True},
            description="Full metadata test",
            is_active=True,
            run_count=5,
        )
        session.add(schedule)
        await session.commit()
        await session.refresh(schedule)

        response = await async_client.get(
            f"/api/v1/admin/schedules/{schedule.schedule_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()

        # Verify all expected fields are present
        assert "schedule_id" in data
        assert "task_type" in data
        assert "cron_expression" in data
        assert "payload_template" in data
        assert "description" in data
        assert "is_active" in data
        assert "next_run" in data
        assert "last_run" in data
        assert "run_count" in data
        assert "created_date" in data
