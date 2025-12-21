"""
Integration tests for F096 Schedule Timezone Conversion & RTF Unification.

Tests that the podcast schedule creation API correctly:
1. Gets user timezone from preferences
2. Applies RTF offset based on podcast duration
3. Converts local time to UTC
4. Stores UTC cron and user_timezone on schedule
"""

import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.podcast import Podcast
from app.models.scheduled_task import ScheduledTask
from app.models.associations import UserPodcast
from app.models.user_preference import UserPreference
from app.models.podforger_config import PodforgerConfig


class TestScheduleTimezoneConversion:
    """Test F096 schedule timezone conversion in API."""

    @pytest.fixture
    async def podcast_with_duration(
        self, session: AsyncSession, regular_user: User
    ):
        """Create a podcast with segment_mix for duration calculation."""
        # Create podcast with 15-minute target duration
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast F096",
            description="Test podcast for timezone conversion",
            status="active",
            target_duration_minutes=15,
            segment_mix=None,  # Will use target_duration_minutes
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
        await session.commit()
        await session.refresh(podcast)

        return podcast

    @pytest.fixture
    async def user_with_timezone(
        self, session: AsyncSession, regular_user: User
    ):
        """Set user's timezone preference."""
        # Create or update user preferences with timezone
        result = await session.execute(
            select(UserPreference).where(UserPreference.user_id == regular_user.user_id)
        )
        prefs = result.scalar_one_or_none()

        if prefs:
            prefs.timezone = "America/New_York"
        else:
            prefs = UserPreference(
                user_id=regular_user.user_id,
                timezone="America/New_York",
                theme="system",
            )
            session.add(prefs)

        await session.commit()
        await session.refresh(prefs)
        return regular_user

    @pytest.fixture
    async def rtf_config(self, session: AsyncSession):
        """Set RTF schedule value in config."""
        # Check if config exists
        result = await session.execute(
            select(PodforgerConfig).where(
                PodforgerConfig.module == "global",
                PodforgerConfig.config_key == "rtf_schedule_value"
            )
        )
        config = result.scalar_one_or_none()

        if config:
            config.config_value = "1.0"
        else:
            config = PodforgerConfig(
                module="global",
                config_key="rtf_schedule_value",
                config_value="1.0",
                value_type="float",
                description="RTF value for schedule timing",
                is_editable=True
            )
            session.add(config)

        await session.commit()
        return config

    @pytest.mark.asyncio
    async def test_create_schedule_applies_timezone_conversion(
        self,
        client: AsyncClient,
        user_token: str,
        session: AsyncSession,
        podcast_with_duration: Podcast,
        user_with_timezone: User,
        rtf_config: PodforgerConfig,
    ):
        """
        Test that schedule creation converts local time to UTC with RTF offset.

        Given:
        - User timezone: America/New_York (UTC-5 or UTC-4 depending on DST)
        - Cron: "0 9 * * *" (9 AM daily in user's local time)
        - Podcast duration: 15 minutes
        - RTF: 1.0 (offset = 15 min)

        Expected:
        - RTF offset applied: 9:00 - 15 min = 8:45 AM local
        - Timezone converted: ~8:45 AM EST = ~13:45 or 12:45 UTC
        - Schedule stored with UTC cron and user_timezone
        """
        podcast = podcast_with_duration

        response = await client.post(
            f"/api/v1/podcasts/{podcast.podcast_id}/schedules",
            json={
                "cron_expression": "0 9 * * *",
                "description": "Daily at 9 AM EST",
                "is_active": True,
            },
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 201, f"Failed: {response.json()}"
        data = response.json()

        # Verify schedule was created
        assert data["schedule_id"] is not None
        assert data["podcast_id"] == podcast.podcast_id

        # Verify user_timezone is stored
        assert data["user_timezone"] == "America/New_York"

        # Verify cron was converted to UTC (not the original local time)
        # The stored cron should have minute=45 (RTF offset) and hour adjusted for timezone
        stored_cron = data["cron_expression"]
        parts = stored_cron.split()

        # Minute should be 45 (9:00 - 15 min = 8:45)
        assert parts[0] == "45", f"Expected minute=45, got {parts[0]}"

        # Hour should be 13 or 12 (8 AM EST + 5 or 4 hours for UTC)
        # Note: 8:45 AM EST (UTC-5) = 13:45 UTC, or 8:45 AM EDT (UTC-4) = 12:45 UTC
        assert parts[1] in ["12", "13"], f"Expected hour=12 or 13, got {parts[1]}"

    @pytest.mark.asyncio
    async def test_create_schedule_utc_user_only_applies_rtf(
        self,
        client: AsyncClient,
        session: AsyncSession,
        podcast_with_duration: Podcast,
        regular_user: User,
        user_token: str,
        rtf_config: PodforgerConfig,
    ):
        """
        Test that UTC users only have RTF offset applied (no timezone conversion).

        Given:
        - User timezone: UTC (default or not set)
        - Cron: "0 9 * * *" (9 AM daily)
        - Podcast duration: 15 minutes
        - RTF: 1.0 (offset = 15 min)

        Expected:
        - RTF offset applied: 9:00 - 15 min = 8:45 AM
        - No timezone conversion (already UTC)
        - Schedule stored with cron "45 8 * * *"
        """
        podcast = podcast_with_duration

        # Ensure user has UTC timezone (or no preference)
        result = await session.execute(
            select(UserPreference).where(UserPreference.user_id == regular_user.user_id)
        )
        prefs = result.scalar_one_or_none()
        if prefs:
            prefs.timezone = "UTC"
            await session.commit()

        response = await client.post(
            f"/api/v1/podcasts/{podcast.podcast_id}/schedules",
            json={
                "cron_expression": "0 9 * * *",
                "description": "Daily at 9 AM UTC",
                "is_active": True,
            },
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 201, f"Failed: {response.json()}"
        data = response.json()

        # Verify cron is "45 8 * * *" (only RTF offset, no TZ conversion)
        assert data["cron_expression"] == "45 8 * * *"

    @pytest.mark.asyncio
    async def test_create_schedule_weekly_preserves_day_of_week(
        self,
        client: AsyncClient,
        session: AsyncSession,
        podcast_with_duration: Podcast,
        regular_user: User,
        user_token: str,
        rtf_config: PodforgerConfig,
    ):
        """
        Test that weekly schedules preserve day_of_week after conversion.

        Given:
        - User timezone: UTC
        - Cron: "0 10 * * 1" (Monday at 10 AM)
        - Podcast duration: 15 minutes
        - RTF: 1.0 (offset = 15 min)

        Expected:
        - Schedule stored with cron "45 9 * * 1" (Monday preserved)
        """
        podcast = podcast_with_duration

        # Ensure user has UTC timezone
        result = await session.execute(
            select(UserPreference).where(UserPreference.user_id == regular_user.user_id)
        )
        prefs = result.scalar_one_or_none()
        if prefs:
            prefs.timezone = "UTC"
            await session.commit()

        response = await client.post(
            f"/api/v1/podcasts/{podcast.podcast_id}/schedules",
            json={
                "cron_expression": "0 10 * * 1",
                "description": "Weekly on Monday at 10 AM",
                "is_active": True,
            },
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 201, f"Failed: {response.json()}"
        data = response.json()

        # Verify day of week is preserved
        stored_cron = data["cron_expression"]
        parts = stored_cron.split()
        assert parts[4] == "1", f"Expected day_of_week=1, got {parts[4]}"

        # Verify RTF was applied
        assert parts[0] == "45", f"Expected minute=45, got {parts[0]}"
        assert parts[1] == "9", f"Expected hour=9, got {parts[1]}"

    @pytest.mark.asyncio
    async def test_create_schedule_monthly_preserves_day_of_month(
        self,
        client: AsyncClient,
        session: AsyncSession,
        podcast_with_duration: Podcast,
        regular_user: User,
        user_token: str,
        rtf_config: PodforgerConfig,
    ):
        """
        Test that monthly schedules preserve day_of_month after conversion.

        Given:
        - User timezone: UTC
        - Cron: "0 14 15 * *" (15th of month at 2 PM)
        - Podcast duration: 15 minutes
        - RTF: 1.0 (offset = 15 min)

        Expected:
        - Schedule stored with cron "45 13 15 * *" (15th preserved)
        """
        podcast = podcast_with_duration

        # Ensure user has UTC timezone
        result = await session.execute(
            select(UserPreference).where(UserPreference.user_id == regular_user.user_id)
        )
        prefs = result.scalar_one_or_none()
        if prefs:
            prefs.timezone = "UTC"
            await session.commit()

        response = await client.post(
            f"/api/v1/podcasts/{podcast.podcast_id}/schedules",
            json={
                "cron_expression": "0 14 15 * *",
                "description": "Monthly on 15th at 2 PM",
                "is_active": True,
            },
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 201, f"Failed: {response.json()}"
        data = response.json()

        # Verify day of month is preserved
        stored_cron = data["cron_expression"]
        parts = stored_cron.split()
        assert parts[2] == "15", f"Expected day_of_month=15, got {parts[2]}"

        # Verify RTF was applied
        assert parts[0] == "45", f"Expected minute=45, got {parts[0]}"
        assert parts[1] == "13", f"Expected hour=13, got {parts[1]}"

    @pytest.mark.asyncio
    async def test_create_schedule_invalid_cron_returns_error(
        self,
        client: AsyncClient,
        user_token: str,
        podcast_with_duration: Podcast,
    ):
        """Test that invalid cron expression returns error.

        Two-field cron fails Pydantic validation (422).
        Five-field cron with invalid content fails our parser (400).
        """
        podcast = podcast_with_duration

        # Test Pydantic validation (must have 5 fields)
        response = await client.post(
            f"/api/v1/podcasts/{podcast.podcast_id}/schedules",
            json={
                "cron_expression": "invalid cron",  # Only 2 fields
                "description": "Invalid schedule",
                "is_active": True,
            },
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 422  # Pydantic validation error

        # Test our parser (5 fields but invalid values)
        response = await client.post(
            f"/api/v1/podcasts/{podcast.podcast_id}/schedules",
            json={
                "cron_expression": "abc 9 * * *",  # Invalid minute
                "description": "Invalid schedule",
                "is_active": True,
            },
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code == 400
        assert "Invalid cron expression" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_create_schedule_with_segment_mix_duration(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user: User,
        user_token: str,
        rtf_config: PodforgerConfig,
    ):
        """
        Test that schedule uses calculated duration from segment_mix.

        Given:
        - Podcast with segment_mix totaling 30 minutes
        - User timezone: UTC
        - Cron: "0 10 * * *" (10 AM daily)
        - RTF: 1.0 (offset = 30 min based on segment_mix)

        Expected:
        - RTF offset applied: 10:00 - 30 min = 9:30 AM
        - Schedule stored with cron "30 9 * * *"
        """
        # Create podcast with 30-minute segment_mix
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Podcast with Segments",
            description="Has segment_mix",
            status="active",
            target_duration_minutes=15,  # Fallback
            segment_mix={
                "segments": {
                    "intro": {"included": True, "targetMinutes": 5},
                    "news": {"included": True, "targetMinutes": 10},
                    "topics": {"included": True, "targetMinutes": 10},
                    "outro": {"included": True, "targetMinutes": 5},
                }
            },
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Ensure user has UTC timezone
        result = await session.execute(
            select(UserPreference).where(UserPreference.user_id == regular_user.user_id)
        )
        prefs = result.scalar_one_or_none()
        if prefs:
            prefs.timezone = "UTC"
        else:
            prefs = UserPreference(
                user_id=regular_user.user_id,
                timezone="UTC",
                theme="system",
            )
            session.add(prefs)
        await session.commit()

        response = await client.post(
            f"/api/v1/podcasts/{podcast.podcast_id}/schedules",
            json={
                "cron_expression": "0 10 * * *",
                "description": "Daily at 10 AM",
                "is_active": True,
            },
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 201, f"Failed: {response.json()}"
        data = response.json()

        # Verify cron reflects 30-minute RTF offset
        stored_cron = data["cron_expression"]
        parts = stored_cron.split()
        assert parts[0] == "30", f"Expected minute=30, got {parts[0]}"
        assert parts[1] == "9", f"Expected hour=9, got {parts[1]}"


class TestScheduleTimezoneEdgeCases:
    """Test edge cases for F096 timezone conversion."""

    @pytest.fixture
    async def podcast_basic(
        self, session: AsyncSession, regular_user: User
    ):
        """Create a basic podcast for testing."""
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Edge Case Podcast",
            description="For edge case tests",
            status="active",
            target_duration_minutes=60,  # 1 hour duration
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()
        await session.refresh(podcast)
        return podcast

    @pytest.fixture
    async def rtf_config(self, session: AsyncSession):
        """Set RTF schedule value in config."""
        result = await session.execute(
            select(PodforgerConfig).where(
                PodforgerConfig.module == "global",
                PodforgerConfig.config_key == "rtf_schedule_value"
            )
        )
        config = result.scalar_one_or_none()

        if config:
            config.config_value = "1.0"
        else:
            config = PodforgerConfig(
                module="global",
                config_key="rtf_schedule_value",
                config_value="1.0",
                value_type="float",
                description="RTF value for schedule timing",
                is_editable=True
            )
            session.add(config)

        await session.commit()
        return config

    @pytest.mark.asyncio
    async def test_rtf_offset_wraps_midnight(
        self,
        client: AsyncClient,
        session: AsyncSession,
        podcast_basic: Podcast,
        regular_user: User,
        user_token: str,
        rtf_config: PodforgerConfig,
    ):
        """
        Test RTF offset that wraps past midnight.

        Given:
        - User timezone: UTC
        - Cron: "0 0 * * *" (midnight daily)
        - Podcast duration: 60 minutes
        - RTF: 1.0 (offset = 60 min)

        Expected:
        - RTF offset: 00:00 - 60 min = 23:00 previous day
        - Schedule stored with cron "0 23 * * *"
        """
        podcast = podcast_basic

        # Ensure user has UTC timezone
        result = await session.execute(
            select(UserPreference).where(UserPreference.user_id == regular_user.user_id)
        )
        prefs = result.scalar_one_or_none()
        if prefs:
            prefs.timezone = "UTC"
        else:
            prefs = UserPreference(
                user_id=regular_user.user_id,
                timezone="UTC",
                theme="system",
            )
            session.add(prefs)
        await session.commit()

        response = await client.post(
            f"/api/v1/podcasts/{podcast.podcast_id}/schedules",
            json={
                "cron_expression": "0 0 * * *",
                "description": "Midnight daily",
                "is_active": True,
            },
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 201, f"Failed: {response.json()}"
        data = response.json()

        # Verify midnight wrap
        stored_cron = data["cron_expression"]
        parts = stored_cron.split()
        assert parts[0] == "0", f"Expected minute=0, got {parts[0]}"
        assert parts[1] == "23", f"Expected hour=23, got {parts[1]}"

    @pytest.mark.asyncio
    async def test_tokyo_timezone_conversion(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user: User,
        user_token: str,
        rtf_config: PodforgerConfig,
    ):
        """
        Test timezone conversion for Tokyo (UTC+9).

        Given:
        - User timezone: Asia/Tokyo (UTC+9)
        - Cron: "0 18 * * *" (6 PM daily in Tokyo)
        - Podcast duration: 15 minutes
        - RTF: 1.0 (offset = 15 min)

        Expected:
        - RTF offset: 18:00 - 15 min = 17:45 Tokyo time
        - Timezone: 17:45 JST = 08:45 UTC
        - Schedule stored with cron "45 8 * * *"
        """
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Tokyo Podcast",
            description="For Tokyo timezone test",
            status="active",
            target_duration_minutes=15,
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)

        # Set user timezone to Tokyo
        result = await session.execute(
            select(UserPreference).where(UserPreference.user_id == regular_user.user_id)
        )
        prefs = result.scalar_one_or_none()
        if prefs:
            prefs.timezone = "Asia/Tokyo"
        else:
            prefs = UserPreference(
                user_id=regular_user.user_id,
                timezone="Asia/Tokyo",
                theme="system",
            )
            session.add(prefs)
        await session.commit()

        response = await client.post(
            f"/api/v1/podcasts/{podcast.podcast_id}/schedules",
            json={
                "cron_expression": "0 18 * * *",
                "description": "6 PM Tokyo time",
                "is_active": True,
            },
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 201, f"Failed: {response.json()}"
        data = response.json()

        # Verify Tokyo -> UTC conversion
        stored_cron = data["cron_expression"]
        parts = stored_cron.split()
        assert parts[0] == "45", f"Expected minute=45, got {parts[0]}"
        assert parts[1] == "8", f"Expected hour=8, got {parts[1]}"

    @pytest.mark.asyncio
    async def test_schedule_stores_user_timezone(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user: User,
        user_token: str,
        rtf_config: PodforgerConfig,
    ):
        """Test that user_timezone is stored on the schedule for display."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Timezone Storage Test",
            description="Test timezone storage",
            status="active",
            target_duration_minutes=15,
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)

        # Set user timezone
        result = await session.execute(
            select(UserPreference).where(UserPreference.user_id == regular_user.user_id)
        )
        prefs = result.scalar_one_or_none()
        if prefs:
            prefs.timezone = "Europe/London"
        else:
            prefs = UserPreference(
                user_id=regular_user.user_id,
                timezone="Europe/London",
                theme="system",
            )
            session.add(prefs)
        await session.commit()

        response = await client.post(
            f"/api/v1/podcasts/{podcast.podcast_id}/schedules",
            json={
                "cron_expression": "0 10 * * *",
                "description": "Test schedule",
                "is_active": True,
            },
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code == 201
        data = response.json()

        # Verify timezone is stored
        assert data["user_timezone"] == "Europe/London"

        # Verify in database
        result = await session.execute(
            select(ScheduledTask).where(ScheduledTask.schedule_id == data["schedule_id"])
        )
        schedule = result.scalar_one()
        assert schedule.user_timezone == "Europe/London"
