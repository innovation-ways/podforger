"""
Integration tests for User Schedules API (/users/me/schedules).

Tests the fix for DD-F060: podcast_cover_url should ALWAYS be returned
for all schedules, not just for podcasts with cover images.

This prevents the UI from showing fallback icons instead of the default
PodForger logo when a podcast has no custom cover image.
"""

import pytest
from datetime import datetime, timezone, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.podcast import Podcast
from app.models.scheduled_task import ScheduledTask
from app.models.associations import UserPodcast


class TestUserSchedulesEndpoint:
    """Test /users/me/schedules endpoint."""

    @pytest.fixture
    async def podcast_with_schedule(self, session: AsyncSession, regular_user: User):
        """Create a podcast with schedule for testing (no cover image)."""
        # Create podcast WITHOUT cover image (to test the fix)
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast Without Cover",
            description="Test description",
            status="active",
            cover_image=None,  # No cover image
            cover_image_content_type=None,
        )
        session.add(podcast)
        await session.flush()

        # Create user-podcast association
        user_podcast = UserPodcast(
            user_id=regular_user.user_id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)

        # Create schedule for this podcast
        schedule = ScheduledTask(
            task_type="scheduled_episode_creation",
            payload_template={"podcast_id": podcast.podcast_id},
            cron_expression="0 9 * * *",
            description="Daily episode",
            is_active=True,
            next_run=datetime.now(timezone.utc) + timedelta(hours=1),
        )
        session.add(schedule)
        await session.commit()
        await session.refresh(podcast)
        await session.refresh(schedule)

        return podcast, schedule

    @pytest.fixture
    async def podcast_with_cover_and_schedule(self, session: AsyncSession, regular_user: User):
        """Create a podcast WITH cover image and schedule for testing."""
        # Create podcast WITH cover image
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast With Cover",
            description="Test description with cover",
            status="active",
            cover_image=b"fake_image_data",  # Has cover image
            cover_image_content_type="image/png",
        )
        session.add(podcast)
        await session.flush()

        # Create user-podcast association
        user_podcast = UserPodcast(
            user_id=regular_user.user_id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)

        # Create schedule for this podcast
        schedule = ScheduledTask(
            task_type="scheduled_episode_creation",
            payload_template={"podcast_id": podcast.podcast_id},
            cron_expression="0 10 * * *",
            description="Daily episode with cover",
            is_active=True,
            next_run=datetime.now(timezone.utc) + timedelta(hours=2),
        )
        session.add(schedule)
        await session.commit()
        await session.refresh(podcast)
        await session.refresh(schedule)

        return podcast, schedule

    @pytest.mark.asyncio
    async def test_get_schedules_returns_cover_url_without_cover_image(
        self,
        client: AsyncClient,
        regular_user: User,
        user_token: str,
        session: AsyncSession,
        podcast_with_schedule,
    ):
        """
        Test that podcast_cover_url is ALWAYS returned even when podcast has no cover.

        This is the core regression test for the DD-F060 logo bug fix.
        The cover URL should point to the endpoint that returns a default logo.
        """
        podcast, schedule = podcast_with_schedule

        response = await client.get(
            "/api/v1/users/me/schedules", headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "schedules" in data
        assert "total" in data
        assert data["total"] >= 1

        # Find our schedule in the response
        found_schedule = None
        for sched in data["schedules"]:
            if sched["schedule_id"] == schedule.schedule_id:
                found_schedule = sched
                break

        assert found_schedule is not None, "Schedule not found in response"

        # CRITICAL: podcast_cover_url should NOT be None
        # This was the bug - it was returning None for podcasts without cover images
        assert found_schedule["podcast_cover_url"] is not None, (
            "podcast_cover_url should never be None - must always return cover endpoint URL"
        )

        # Verify the URL format
        expected_url = f"/api/v1/podcasts/{podcast.podcast_id}/cover"
        assert found_schedule["podcast_cover_url"] == expected_url, (
            f"Cover URL should be {expected_url}, got {found_schedule['podcast_cover_url']}"
        )

    @pytest.mark.asyncio
    async def test_get_schedules_returns_cover_url_with_cover_image(
        self,
        client: AsyncClient,
        regular_user: User,
        user_token: str,
        session: AsyncSession,
        podcast_with_cover_and_schedule,
    ):
        """Test that podcast_cover_url is returned when podcast has cover image."""
        podcast, schedule = podcast_with_cover_and_schedule

        response = await client.get(
            "/api/v1/users/me/schedules", headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1

        # Find our schedule in the response
        found_schedule = None
        for sched in data["schedules"]:
            if sched["schedule_id"] == schedule.schedule_id:
                found_schedule = sched
                break

        assert found_schedule is not None, "Schedule not found in response"
        assert found_schedule["podcast_cover_url"] is not None

        expected_url = f"/api/v1/podcasts/{podcast.podcast_id}/cover"
        assert found_schedule["podcast_cover_url"] == expected_url

    @pytest.mark.asyncio
    async def test_get_schedules_multiple_podcasts_all_have_cover_urls(
        self,
        client: AsyncClient,
        regular_user: User,
        user_token: str,
        session: AsyncSession,
        podcast_with_schedule,
        podcast_with_cover_and_schedule,
    ):
        """
        Test that ALL podcasts return cover URLs regardless of cover image status.

        Regression test: ensures both podcasts (with and without cover) get URLs.
        """
        podcast_no_cover, _ = podcast_with_schedule
        podcast_with_cover, _ = podcast_with_cover_and_schedule

        response = await client.get(
            "/api/v1/users/me/schedules", headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 2  # At least both schedules

        # ALL schedules should have non-null podcast_cover_url
        for sched in data["schedules"]:
            assert sched["podcast_cover_url"] is not None, (
                f"Schedule {sched['schedule_id']} has null podcast_cover_url"
            )

    @pytest.mark.asyncio
    async def test_get_schedules_requires_auth(self, client: AsyncClient):
        """Test schedules endpoint requires authentication."""
        response = await client.get("/api/v1/users/me/schedules")
        assert response.status_code in [401, 403]

    @pytest.mark.asyncio
    async def test_get_schedules_empty_when_no_podcasts(
        self, client: AsyncClient, regular_user: User, user_token: str
    ):
        """Test schedules endpoint returns empty list when user has no podcasts."""
        response = await client.get(
            "/api/v1/users/me/schedules", headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["schedules"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_cover_url_format_consistent(
        self,
        client: AsyncClient,
        regular_user: User,
        user_token: str,
        session: AsyncSession,
        podcast_with_schedule,
    ):
        """
        Test that cover URL format is consistent and does not include query strings.

        Query strings in cover URLs cause Next.js Image component errors.
        """
        podcast, _ = podcast_with_schedule

        response = await client.get(
            "/api/v1/users/me/schedules", headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        for sched in data["schedules"]:
            cover_url = sched["podcast_cover_url"]
            assert cover_url is not None
            # URL should NOT contain query parameters (causes Next.js Image issues)
            assert "?" not in cover_url, f"Cover URL should not have query string: {cover_url}"
            # URL should follow expected pattern
            assert cover_url.startswith("/api/v1/podcasts/"), (
                f"Cover URL should start with /api/v1/podcasts/: {cover_url}"
            )
            assert cover_url.endswith("/cover"), f"Cover URL should end with /cover: {cover_url}"
