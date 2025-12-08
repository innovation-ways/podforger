"""
Integration tests for Schedule Run History API (DD-F060).

Tests complete HTTP workflows for schedule history operations.
All endpoints require authentication.
"""

import pytest
from datetime import datetime, timezone, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.podcast import Podcast
from app.models.scheduled_task import ScheduledTask
from app.models.schedule_run_history import ScheduleRunHistory
from app.models.associations import UserPodcast


class TestScheduleHistoryRecent:
    """Test recent schedule runs endpoint."""

    @pytest.mark.asyncio
    async def test_get_recent_runs_empty(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test getting recent runs when none exist."""
        response = await client.get(
            "/api/v1/schedule-history/recent",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "runs" in data
        assert "total" in data

    @pytest.mark.asyncio
    async def test_get_recent_runs_requires_auth(self, client: AsyncClient):
        """Test recent runs endpoint requires authentication."""
        response = await client.get("/api/v1/schedule-history/recent")
        assert response.status_code in [401, 403]


class TestScheduleHistoryBySchedule:
    """Test history for specific schedule."""

    @pytest.fixture
    async def test_podcast_with_schedule(
        self, session: AsyncSession, regular_user: User
    ):
        """Create a podcast with schedule for testing."""
        # Create podcast with user_id
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast",
            description="Test description",
            status="active"
        )
        session.add(podcast)
        await session.flush()

        # Create user-podcast association
        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)

        # Create schedule
        schedule = ScheduledTask(
            task_type="scheduled_episode_creation",
            payload_template={"podcast_id": podcast.podcast_id},
            cron_expression="0 9 * * *",
            description="Daily episode",
            is_active=True,
            next_run=datetime.now(timezone.utc) + timedelta(hours=1)
        )
        session.add(schedule)
        await session.commit()
        await session.refresh(podcast)
        await session.refresh(schedule)

        return podcast, schedule

    @pytest.mark.asyncio
    async def test_get_schedule_history(
        self, client: AsyncClient, regular_user: User, user_token: str,
        session: AsyncSession, test_podcast_with_schedule
    ):
        """Test getting history for a specific schedule."""
        podcast, schedule = test_podcast_with_schedule

        # Create run history
        run = ScheduleRunHistory(
            schedule_id=schedule.schedule_id,
            podcast_id=podcast.podcast_id,
            run_status="success",
            started_at=datetime.now(timezone.utc) - timedelta(hours=1),
            completed_at=datetime.now(timezone.utc),
            duration_ms=60000
        )
        session.add(run)
        await session.commit()

        response = await client.get(
            f"/api/v1/schedule-history/schedule/{schedule.schedule_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "runs" in data
        assert "total" in data
        assert data["total"] >= 1

    @pytest.mark.asyncio
    async def test_get_schedule_history_with_status_filter(
        self, client: AsyncClient, user_token: str
    ):
        """Test filtering schedule history by status."""
        response = await client.get(
            "/api/v1/schedule-history/schedule/1?status=success",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200


class TestScheduleHistoryByPodcast:
    """Test history for specific podcast."""

    @pytest.fixture
    async def test_podcast_with_history(
        self, session: AsyncSession, regular_user: User
    ):
        """Create a podcast with run history."""
        # Create podcast with user_id
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast with History",
            description="Test description",
            status="active"
        )
        session.add(podcast)
        await session.flush()

        # Create user-podcast association
        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)

        # Create schedule
        schedule = ScheduledTask(
            task_type="scheduled_episode_creation",
            payload_template={"podcast_id": podcast.podcast_id},
            cron_expression="0 9 * * *",
            description="Daily episode",
            is_active=True,
            next_run=datetime.now(timezone.utc) + timedelta(hours=1)
        )
        session.add(schedule)
        await session.flush()

        # Create run history
        run = ScheduleRunHistory(
            schedule_id=schedule.schedule_id,
            podcast_id=podcast.podcast_id,
            run_status="success",
            started_at=datetime.now(timezone.utc) - timedelta(hours=1),
            completed_at=datetime.now(timezone.utc),
            duration_ms=60000
        )
        session.add(run)
        await session.commit()
        await session.refresh(podcast)

        return podcast

    @pytest.mark.asyncio
    async def test_get_podcast_history(
        self, client: AsyncClient, user_token: str,
        test_podcast_with_history
    ):
        """Test getting history for a specific podcast."""
        podcast = test_podcast_with_history

        response = await client.get(
            f"/api/v1/schedule-history/podcast/{podcast.podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "runs" in data
        assert data["total"] >= 1

    @pytest.mark.asyncio
    async def test_get_podcast_history_with_days_filter(
        self, client: AsyncClient, user_token: str,
        test_podcast_with_history
    ):
        """Test filtering podcast history by days."""
        podcast = test_podcast_with_history

        response = await client.get(
            f"/api/v1/schedule-history/podcast/{podcast.podcast_id}?days=7",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200


class TestRunDetails:
    """Test getting specific run details."""

    @pytest.fixture
    async def test_run(self, session: AsyncSession, regular_user: User):
        """Create a run history record."""
        # Create podcast with user_id
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast",
            description="Test",
            status="active"
        )
        session.add(podcast)
        await session.flush()

        # Create schedule
        schedule = ScheduledTask(
            task_type="scheduled_episode_creation",
            payload_template={"podcast_id": podcast.podcast_id},
            cron_expression="0 9 * * *",
            is_active=True,
            next_run=datetime.now(timezone.utc)
        )
        session.add(schedule)
        await session.flush()

        # Create run
        run = ScheduleRunHistory(
            schedule_id=schedule.schedule_id,
            podcast_id=podcast.podcast_id,
            run_status="success",
            started_at=datetime.now(timezone.utc) - timedelta(minutes=5),
            completed_at=datetime.now(timezone.utc),
            duration_ms=300000
        )
        session.add(run)
        await session.commit()
        await session.refresh(run)

        return run

    @pytest.mark.asyncio
    async def test_get_run_details(
        self, client: AsyncClient, user_token: str, test_run
    ):
        """Test getting details of a specific run."""
        response = await client.get(
            f"/api/v1/schedule-history/run/{test_run.run_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["run_id"] == test_run.run_id
        assert data["run_status"] == "success"

    @pytest.mark.asyncio
    async def test_get_run_details_not_found(
        self, client: AsyncClient, user_token: str
    ):
        """Test getting non-existent run."""
        response = await client.get(
            "/api/v1/schedule-history/run/99999",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 404


class TestScheduleStats:
    """Test schedule statistics endpoints."""

    @pytest.fixture
    async def test_schedule_with_runs(self, session: AsyncSession, regular_user: User):
        """Create a schedule with multiple runs."""
        # Create podcast with user_id
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Stats Test Podcast",
            description="Test",
            status="active"
        )
        session.add(podcast)
        await session.flush()

        # Create schedule
        schedule = ScheduledTask(
            task_type="scheduled_episode_creation",
            payload_template={"podcast_id": podcast.podcast_id},
            cron_expression="0 9 * * *",
            is_active=True,
            next_run=datetime.now(timezone.utc)
        )
        session.add(schedule)
        await session.flush()

        # Create multiple runs with different statuses
        statuses = ["success", "success", "success", "failed", "skipped_quota"]
        for status in statuses:
            run = ScheduleRunHistory(
                schedule_id=schedule.schedule_id,
                podcast_id=podcast.podcast_id,
                run_status=status,
                started_at=datetime.now(timezone.utc) - timedelta(hours=1),
                completed_at=datetime.now(timezone.utc),
                duration_ms=60000 if status == "success" else None
            )
            session.add(run)

        await session.commit()
        await session.refresh(schedule)
        await session.refresh(podcast)

        return schedule, podcast

    @pytest.mark.asyncio
    async def test_get_schedule_stats(
        self, client: AsyncClient, user_token: str, test_schedule_with_runs
    ):
        """Test getting schedule statistics."""
        schedule, _ = test_schedule_with_runs

        response = await client.get(
            f"/api/v1/schedule-history/stats/schedule/{schedule.schedule_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["schedule_id"] == schedule.schedule_id
        assert "total_runs" in data
        assert "successful_runs" in data
        assert "failed_runs" in data
        assert "success_rate" in data
        assert "status_breakdown" in data

    @pytest.mark.asyncio
    async def test_get_schedule_stats_with_days(
        self, client: AsyncClient, user_token: str, test_schedule_with_runs
    ):
        """Test getting schedule statistics with days parameter."""
        schedule, _ = test_schedule_with_runs

        response = await client.get(
            f"/api/v1/schedule-history/stats/schedule/{schedule.schedule_id}?days=7",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["period_days"] == 7

    @pytest.mark.asyncio
    async def test_get_podcast_stats(
        self, client: AsyncClient, user_token: str, test_schedule_with_runs
    ):
        """Test getting podcast statistics."""
        _, podcast = test_schedule_with_runs

        response = await client.get(
            f"/api/v1/schedule-history/stats/podcast/{podcast.podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["podcast_id"] == podcast.podcast_id
        assert "total_runs" in data
        assert "successful_runs" in data
        assert "success_rate" in data
