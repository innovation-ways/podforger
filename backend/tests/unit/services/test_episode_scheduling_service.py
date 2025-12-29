"""
Unit tests for EpisodeSchedulingService (DD-F004 Phase 4, DD-F060 Enhancement).

Tests schedule creation, update, deletion, pause/resume operations.
Target: 80%+ coverage.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

from app.services.episode_scheduling_service import (
    EpisodeSchedulingService,
    SCHEDULED_TASK_TYPE,
)
from app.models.scheduled_task import ScheduledTask


class TestEpisodeSchedulingServiceInit:
    """Tests for EpisodeSchedulingService initialization."""

    def test_init_creates_task_scheduler(self):
        """Test service initialization creates TaskScheduler."""
        mock_session = AsyncMock()

        with patch("app.services.episode_scheduling_service.TaskScheduler") as MockScheduler:
            service = EpisodeSchedulingService(mock_session)

            assert service.db == mock_session
            MockScheduler.assert_called_once_with(mock_session)
            assert service.task_scheduler == MockScheduler.return_value


class TestCreateEpisodeSchedules:
    """Tests for create_episode_schedules method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mocked dependencies."""
        with patch("app.services.episode_scheduling_service.TaskScheduler"):
            return EpisodeSchedulingService(mock_session)

    @pytest.mark.asyncio
    async def test_manual_frequency_returns_empty_list(self, service):
        """Test manual frequency skips scheduling and returns empty list."""
        result = await service.create_episode_schedules(
            podcast_id=123,
            episode_frequency="manual",
            publication_schedule=None,
        )

        assert result == []

    @pytest.mark.asyncio
    async def test_none_publication_schedule_raises_value_error(self, service):
        """Test ValueError raised when publication_schedule is None for non-manual."""
        with pytest.raises(ValueError) as exc_info:
            await service.create_episode_schedules(
                podcast_id=123,
                episode_frequency="daily",
                publication_schedule=None,
            )

        assert "publication_schedule required" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_missing_time_of_day_raises_value_error(self, service):
        """Test ValueError raised when timeOfDay is missing."""
        with pytest.raises(ValueError) as exc_info:
            await service.create_episode_schedules(
                podcast_id=123,
                episode_frequency="daily",
                publication_schedule={},
            )

        assert "timeOfDay required" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_invalid_frequency_raises_value_error(self, service):
        """Test ValueError raised for invalid frequency."""
        with pytest.raises(ValueError) as exc_info:
            await service.create_episode_schedules(
                podcast_id=123,
                episode_frequency="hourly",
                publication_schedule={"timeOfDay": "09:00"},
            )

        assert "Invalid episode_frequency" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_weekly_missing_day_of_week_raises_value_error(self, service):
        """Test ValueError raised when dayOfWeek missing for weekly."""
        with pytest.raises(ValueError) as exc_info:
            await service.create_episode_schedules(
                podcast_id=123,
                episode_frequency="weekly",
                publication_schedule={"timeOfDay": "09:00"},
            )

        assert "dayOfWeek required" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_weekly_custom_missing_days_raises_value_error(self, service):
        """Test ValueError raised when days array missing for weekly_custom."""
        with pytest.raises(ValueError) as exc_info:
            await service.create_episode_schedules(
                podcast_id=123,
                episode_frequency="weekly_custom",
                publication_schedule={"timeOfDay": "09:00"},
            )

        assert "days array required" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_monthly_missing_day_of_month_raises_value_error(self, service):
        """Test ValueError raised when dayOfMonth missing for monthly."""
        with pytest.raises(ValueError) as exc_info:
            await service.create_episode_schedules(
                podcast_id=123,
                episode_frequency="monthly",
                publication_schedule={"timeOfDay": "09:00"},
            )

        assert "dayOfMonth required" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_daily_schedule_creation(self, service, mock_session):
        """Test daily schedule creation."""
        # Mock config value for RTF
        with patch(
            "app.services.episode_scheduling_service.get_config_value",
            new_callable=AsyncMock,
            return_value=1.0,
        ):
            service.task_scheduler.create_scheduled_task = AsyncMock(return_value=100)

            result = await service.create_episode_schedules(
                podcast_id=123,
                episode_frequency="daily",
                publication_schedule={"timeOfDay": "09:00"},
                target_duration_minutes=15,
                user_timezone="America/New_York",
            )

            assert result == [100]
            service.task_scheduler.create_scheduled_task.assert_called_once()
            call_kwargs = service.task_scheduler.create_scheduled_task.call_args.kwargs
            assert call_kwargs["task_type"] == SCHEDULED_TASK_TYPE
            assert call_kwargs["is_active"] is True
            assert call_kwargs["user_timezone"] == "America/New_York"
            # Check cron expression: minute hour * * *
            assert "* * *" in call_kwargs["cron_expression"]

    @pytest.mark.asyncio
    async def test_weekly_schedule_creation(self, service, mock_session):
        """Test weekly schedule creation."""
        with patch(
            "app.services.episode_scheduling_service.get_config_value",
            new_callable=AsyncMock,
            return_value=1.0,
        ):
            service.task_scheduler.create_scheduled_task = AsyncMock(return_value=200)

            result = await service.create_episode_schedules(
                podcast_id=123,
                episode_frequency="weekly",
                publication_schedule={"timeOfDay": "10:00", "dayOfWeek": 1},
                target_duration_minutes=15,
            )

            assert result == [200]
            call_kwargs = service.task_scheduler.create_scheduled_task.call_args.kwargs
            assert "Monday" in call_kwargs["description"]

    @pytest.mark.asyncio
    async def test_weekly_custom_schedule_creates_multiple(self, service, mock_session):
        """Test weekly_custom creates one schedule per day."""
        with patch(
            "app.services.episode_scheduling_service.get_config_value",
            new_callable=AsyncMock,
            return_value=1.0,
        ):
            service.task_scheduler.create_scheduled_task = AsyncMock(side_effect=[10, 11, 12])

            result = await service.create_episode_schedules(
                podcast_id=123,
                episode_frequency="weekly_custom",
                publication_schedule={"timeOfDay": "10:00", "days": [1, 3, 5]},
                target_duration_minutes=15,
            )

            assert result == [10, 11, 12]
            assert service.task_scheduler.create_scheduled_task.call_count == 3

    @pytest.mark.asyncio
    async def test_monthly_schedule_creation(self, service, mock_session):
        """Test monthly schedule creation."""
        with patch(
            "app.services.episode_scheduling_service.get_config_value",
            new_callable=AsyncMock,
            return_value=1.0,
        ):
            service.task_scheduler.create_scheduled_task = AsyncMock(return_value=300)

            result = await service.create_episode_schedules(
                podcast_id=123,
                episode_frequency="monthly",
                publication_schedule={"timeOfDay": "09:00", "dayOfMonth": 15},
                target_duration_minutes=15,
            )

            assert result == [300]
            call_kwargs = service.task_scheduler.create_scheduled_task.call_args.kwargs
            assert "day 15" in call_kwargs["description"]


class TestCalculateLaunchTime:
    """Tests for _calculate_launch_time method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with patch("app.services.episode_scheduling_service.TaskScheduler"):
            return EpisodeSchedulingService(mock_session)

    @pytest.mark.asyncio
    async def test_launch_time_with_rtf_1_0(self, service):
        """Test launch time calculation with RTF 1.0."""
        with patch(
            "app.services.episode_scheduling_service.get_config_value",
            new_callable=AsyncMock,
            return_value=1.0,
        ):
            # 09:00 - 15 minutes = 08:45
            hour, minute = await service._calculate_launch_time("09:00", 15)

            assert hour == 8
            assert minute == 45

    @pytest.mark.asyncio
    async def test_launch_time_with_rtf_1_5(self, service):
        """Test launch time calculation with RTF 1.5."""
        with patch(
            "app.services.episode_scheduling_service.get_config_value",
            new_callable=AsyncMock,
            return_value=1.5,
        ):
            # 09:00 - (20 * 1.5 = 30 minutes) = 08:30
            hour, minute = await service._calculate_launch_time("09:00", 20)

            assert hour == 8
            assert minute == 30

    @pytest.mark.asyncio
    async def test_launch_time_wraps_to_previous_day(self, service):
        """Test launch time wraps to previous day when needed."""
        with patch(
            "app.services.episode_scheduling_service.get_config_value",
            new_callable=AsyncMock,
            return_value=1.0,
        ):
            # 00:30 - 60 minutes = 23:30 (previous day)
            hour, minute = await service._calculate_launch_time("00:30", 60)

            assert hour == 23
            assert minute == 30

    @pytest.mark.asyncio
    async def test_launch_time_exactly_midnight(self, service):
        """Test launch time calculation for midnight publication."""
        with patch(
            "app.services.episode_scheduling_service.get_config_value",
            new_callable=AsyncMock,
            return_value=1.0,
        ):
            # 00:00 - 15 minutes = 23:45 (previous day)
            hour, minute = await service._calculate_launch_time("00:00", 15)

            assert hour == 23
            assert minute == 45


class TestWeekdayConversion:
    """Tests for ISO 8601 to cron weekday conversion."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with patch("app.services.episode_scheduling_service.TaskScheduler"):
            return EpisodeSchedulingService(mock_session)

    @pytest.mark.asyncio
    async def test_monday_converts_to_cron_0(self, service):
        """Test ISO Monday (1) converts to APScheduler cron 0."""
        with patch(
            "app.services.episode_scheduling_service.get_config_value",
            new_callable=AsyncMock,
            return_value=1.0,
        ):
            service.task_scheduler.create_scheduled_task = AsyncMock(return_value=1)

            await service._create_weekly_schedule(
                podcast_id=1,
                day_of_week=1,  # ISO: Monday
                hour=9,
                minute=0,
                scheduled_time="09:00",
                user_timezone="UTC",
            )

            call_kwargs = service.task_scheduler.create_scheduled_task.call_args.kwargs
            # Monday (ISO 1) - 1 = 0 (APScheduler cron: 0=Monday)
            assert call_kwargs["cron_expression"] == "0 9 * * 0"

    @pytest.mark.asyncio
    async def test_sunday_converts_to_cron_6(self, service):
        """Test ISO Sunday (7) converts to APScheduler cron 6."""
        with patch(
            "app.services.episode_scheduling_service.get_config_value",
            new_callable=AsyncMock,
            return_value=1.0,
        ):
            service.task_scheduler.create_scheduled_task = AsyncMock(return_value=1)

            await service._create_weekly_schedule(
                podcast_id=1,
                day_of_week=7,  # ISO: Sunday
                hour=9,
                minute=0,
                scheduled_time="09:00",
                user_timezone="UTC",
            )

            call_kwargs = service.task_scheduler.create_scheduled_task.call_args.kwargs
            # Sunday (ISO 7) - 1 = 6 (APScheduler cron: 6=Sunday)
            assert call_kwargs["cron_expression"] == "0 9 * * 6"

    @pytest.mark.asyncio
    async def test_saturday_converts_to_cron_5(self, service):
        """Test ISO Saturday (6) converts to APScheduler cron 5."""
        with patch(
            "app.services.episode_scheduling_service.get_config_value",
            new_callable=AsyncMock,
            return_value=1.0,
        ):
            service.task_scheduler.create_scheduled_task = AsyncMock(return_value=1)

            await service._create_weekly_schedule(
                podcast_id=1,
                day_of_week=6,  # ISO: Saturday
                hour=9,
                minute=0,
                scheduled_time="09:00",
                user_timezone="UTC",
            )

            call_kwargs = service.task_scheduler.create_scheduled_task.call_args.kwargs
            # Saturday (ISO 6) - 1 = 5 (APScheduler cron: 5=Saturday)
            assert call_kwargs["cron_expression"] == "0 9 * * 5"


class TestUpdateEpisodeSchedules:
    """Tests for update_episode_schedules method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with patch("app.services.episode_scheduling_service.TaskScheduler"):
            return EpisodeSchedulingService(mock_session)

    @pytest.mark.asyncio
    async def test_update_deletes_old_and_creates_new(self, service, mock_session):
        """Test update deletes old schedules and creates new ones."""
        with (
            patch.object(
                service, "delete_episode_schedules", new_callable=AsyncMock, return_value=1
            ) as mock_delete,
            patch.object(
                service, "create_episode_schedules", new_callable=AsyncMock, return_value=[200]
            ) as mock_create,
        ):
            result = await service.update_episode_schedules(
                podcast_id=123,
                episode_frequency="daily",
                publication_schedule={"timeOfDay": "09:00"},
            )

            mock_delete.assert_called_once_with(123)
            mock_create.assert_called_once()
            assert result == [200]

    @pytest.mark.asyncio
    async def test_update_to_manual_returns_empty(self, service, mock_session):
        """Test update to manual deletes schedules and returns empty."""
        with patch.object(
            service, "delete_episode_schedules", new_callable=AsyncMock, return_value=1
        ) as mock_delete:
            result = await service.update_episode_schedules(
                podcast_id=123,
                episode_frequency="manual",
                publication_schedule=None,
            )

            mock_delete.assert_called_once_with(123)
            assert result == []


class TestDeleteEpisodeSchedules:
    """Tests for delete_episode_schedules method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with patch("app.services.episode_scheduling_service.TaskScheduler"):
            return EpisodeSchedulingService(mock_session)

    @pytest.mark.asyncio
    async def test_delete_schedules_removes_all(self, service, mock_session):
        """Test delete removes all schedules for podcast."""
        mock_task1 = MagicMock(spec=ScheduledTask)
        mock_task1.schedule_id = 100
        mock_task2 = MagicMock(spec=ScheduledTask)
        mock_task2.schedule_id = 101

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_task1, mock_task2]
        mock_session.execute.return_value = mock_result

        service.task_scheduler.delete_scheduled_task = AsyncMock()

        count = await service.delete_episode_schedules(podcast_id=123)

        assert count == 2
        assert service.task_scheduler.delete_scheduled_task.call_count == 2

    @pytest.mark.asyncio
    async def test_delete_schedules_returns_zero_when_none(self, service, mock_session):
        """Test delete returns 0 when no schedules found."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        count = await service.delete_episode_schedules(podcast_id=123)

        assert count == 0


class TestPauseEpisodeSchedules:
    """Tests for pause_episode_schedules method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with patch("app.services.episode_scheduling_service.TaskScheduler"):
            return EpisodeSchedulingService(mock_session)

    @pytest.mark.asyncio
    async def test_pause_schedules_pauses_active_tasks(self, service, mock_session):
        """Test pause pauses all active schedules."""
        mock_task1 = MagicMock(spec=ScheduledTask)
        mock_task1.is_active = True
        mock_task2 = MagicMock(spec=ScheduledTask)
        mock_task2.is_active = True

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_task1, mock_task2]
        mock_session.execute.return_value = mock_result

        count = await service.pause_episode_schedules(podcast_id=123)

        assert count == 2
        mock_task1.pause.assert_called_once_with(ScheduledTask.PAUSE_MANUAL)
        mock_task2.pause.assert_called_once_with(ScheduledTask.PAUSE_MANUAL)
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_pause_schedules_with_custom_reason(self, service, mock_session):
        """Test pause with custom reason."""
        mock_task = MagicMock(spec=ScheduledTask)
        mock_task.is_active = True

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_task]
        mock_session.execute.return_value = mock_result

        count = await service.pause_episode_schedules(
            podcast_id=123, reason=ScheduledTask.PAUSE_QUOTA
        )

        assert count == 1
        mock_task.pause.assert_called_once_with(ScheduledTask.PAUSE_QUOTA)

    @pytest.mark.asyncio
    async def test_pause_schedules_returns_zero_when_none_active(self, service, mock_session):
        """Test pause returns 0 when no active schedules."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        count = await service.pause_episode_schedules(podcast_id=123)

        assert count == 0


class TestResumeEpisodeSchedules:
    """Tests for resume_episode_schedules method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with patch("app.services.episode_scheduling_service.TaskScheduler"):
            return EpisodeSchedulingService(mock_session)

    @pytest.mark.asyncio
    async def test_resume_schedules_resumes_paused_tasks(self, service, mock_session):
        """Test resume resumes all paused schedules."""
        mock_task1 = MagicMock(spec=ScheduledTask)
        mock_task1.is_active = False
        mock_task2 = MagicMock(spec=ScheduledTask)
        mock_task2.is_active = False

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_task1, mock_task2]
        mock_session.execute.return_value = mock_result

        count = await service.resume_episode_schedules(podcast_id=123)

        assert count == 2
        mock_task1.resume.assert_called_once()
        mock_task2.resume.assert_called_once()
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_resume_schedules_returns_zero_when_none_paused(self, service, mock_session):
        """Test resume returns 0 when no paused schedules."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        count = await service.resume_episode_schedules(podcast_id=123)

        assert count == 0


class TestPrivateScheduleCreation:
    """Tests for private schedule creation helper methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance."""
        with patch("app.services.episode_scheduling_service.TaskScheduler"):
            return EpisodeSchedulingService(mock_session)

    @pytest.mark.asyncio
    async def test_create_daily_schedule_cron_expression(self, service):
        """Test daily schedule generates correct cron expression."""
        service.task_scheduler.create_scheduled_task = AsyncMock(return_value=1)

        await service._create_daily_schedule(
            podcast_id=123,
            hour=8,
            minute=45,
            scheduled_time="09:00",
            user_timezone="UTC",
        )

        call_kwargs = service.task_scheduler.create_scheduled_task.call_args.kwargs
        assert call_kwargs["cron_expression"] == "45 8 * * *"
        assert "Daily episode generation" in call_kwargs["description"]

    @pytest.mark.asyncio
    async def test_create_monthly_schedule_cron_expression(self, service):
        """Test monthly schedule generates correct cron expression."""
        service.task_scheduler.create_scheduled_task = AsyncMock(return_value=1)

        await service._create_monthly_schedule(
            podcast_id=123,
            day_of_month=15,
            hour=9,
            minute=0,
            scheduled_time="09:00",
            user_timezone="UTC",
        )

        call_kwargs = service.task_scheduler.create_scheduled_task.call_args.kwargs
        assert call_kwargs["cron_expression"] == "0 9 15 * *"
        assert "day 15" in call_kwargs["description"]

    @pytest.mark.asyncio
    async def test_schedule_payload_contains_podcast_id(self, service):
        """Test schedule payload contains podcast_id."""
        service.task_scheduler.create_scheduled_task = AsyncMock(return_value=1)

        await service._create_daily_schedule(
            podcast_id=456,
            hour=8,
            minute=45,
            scheduled_time="09:00",
            user_timezone="UTC",
        )

        call_kwargs = service.task_scheduler.create_scheduled_task.call_args.kwargs
        assert call_kwargs["payload_template"]["podcast_id"] == 456

    @pytest.mark.asyncio
    async def test_weekly_schedule_payload_contains_day_of_week(self, service):
        """Test weekly schedule payload contains day_of_week."""
        service.task_scheduler.create_scheduled_task = AsyncMock(return_value=1)

        await service._create_weekly_schedule(
            podcast_id=123,
            day_of_week=3,  # Wednesday
            hour=9,
            minute=0,
            scheduled_time="09:00",
            user_timezone="UTC",
        )

        call_kwargs = service.task_scheduler.create_scheduled_task.call_args.kwargs
        assert call_kwargs["payload_template"]["day_of_week"] == 3
        assert "Wednesday" in call_kwargs["description"]
