"""
Unit tests for EpisodeSchedulingService (DD-F004 Phase 4, DD-F060 Enhanced).

Tests cron expression generation, RTF-based timing, and schedule lifecycle management.
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.episode_scheduling_service import (
    EpisodeSchedulingService,
    SCHEDULED_TASK_TYPE,
)


class TestEpisodeSchedulingService:
    """Test suite for episode scheduling service"""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session"""
        return AsyncMock(spec=AsyncSession)

    @pytest.fixture
    def service(self, mock_db):
        """Create service instance with mocked dependencies"""
        with patch("app.services.episode_scheduling_service.TaskScheduler"):
            service = EpisodeSchedulingService(mock_db)
            service.task_scheduler = AsyncMock()
            return service

    # ==================== Daily Schedule Tests ====================

    @pytest.mark.asyncio
    async def test_create_daily_schedule(self, service, mock_db):
        """Should create daily cron schedule with RTF-based pre-launch offset (DD-F060)"""
        # Arrange
        podcast_id = 123
        episode_frequency = "daily"
        publication_schedule = {"timeOfDay": "09:00"}
        target_duration_minutes = 15
        user_timezone = "America/New_York"

        # RTF 1.0: 15min * 1.0 = 15min offset
        # 09:00 - 15min = 08:45
        with patch("app.services.episode_scheduling_service.get_config_value", return_value=1.0):
            service.task_scheduler.create_scheduled_task = AsyncMock(return_value=456)

            # Act
            schedule_ids = await service.create_episode_schedules(
                podcast_id,
                episode_frequency,
                publication_schedule,
                target_duration_minutes,
                user_timezone,
            )

            # Assert
            assert len(schedule_ids) == 1
            assert schedule_ids[0] == 456

            # Verify cron expression: 09:00 - 15min (RTF*duration) = 08:45
            call_args = service.task_scheduler.create_scheduled_task.call_args
            assert call_args.kwargs["cron_expression"] == "45 8 * * *"
            assert call_args.kwargs["task_type"] == SCHEDULED_TASK_TYPE
            assert call_args.kwargs["payload_template"]["podcast_id"] == 123
            assert call_args.kwargs["payload_template"]["scheduled_time"] == "09:00"
            assert call_args.kwargs["user_timezone"] == "America/New_York"

    @pytest.mark.asyncio
    async def test_daily_schedule_with_wrap_around_time(self, service):
        """Should handle time wrap-around when offset crosses midnight (DD-F060)"""
        # Arrange: 00:15, duration 20, RTF 1.5 = 30min offset
        # 00:15 - 30min = 23:45 (previous day)
        publication_schedule = {"timeOfDay": "00:15"}

        with patch("app.services.episode_scheduling_service.get_config_value", return_value=1.5):
            service.task_scheduler.create_scheduled_task = AsyncMock(return_value=1)

            # Act - 20 * 1.5 = 30min offset
            await service.create_episode_schedules(
                1, "daily", publication_schedule, target_duration_minutes=20, user_timezone="UTC"
            )

            # Assert - should wrap to 23:45
            call_args = service.task_scheduler.create_scheduled_task.call_args
            assert call_args.kwargs["cron_expression"] == "45 23 * * *"

    @pytest.mark.asyncio
    async def test_rtf_based_offset_calculation(self, service):
        """Should use RTF formula: offset = target_duration * rtf_schedule_value (DD-F060)"""
        publication_schedule = {"timeOfDay": "12:00"}

        # RTF 2.0: 30min * 2.0 = 60min offset
        # 12:00 - 60min = 11:00
        with patch("app.services.episode_scheduling_service.get_config_value", return_value=2.0):
            service.task_scheduler.create_scheduled_task = AsyncMock(return_value=1)

            await service.create_episode_schedules(
                1, "daily", publication_schedule, target_duration_minutes=30, user_timezone="UTC"
            )

            call_args = service.task_scheduler.create_scheduled_task.call_args
            assert call_args.kwargs["cron_expression"] == "0 11 * * *"

    # ==================== Weekly Schedule Tests ====================

    @pytest.mark.asyncio
    async def test_create_weekly_schedule_monday(self, service):
        """Should create weekly schedule with ISO 8601 to APScheduler cron conversion (Monday)"""
        # Arrange: ISO 8601 Monday = 1, APScheduler cron Monday = 0
        publication_schedule = {"dayOfWeek": 1, "timeOfDay": "09:00"}

        # RTF 2.0: 15min (default) * 2.0 = 30min offset
        # 09:00 - 30min = 08:30
        with patch("app.services.episode_scheduling_service.get_config_value", return_value=2.0):
            service.task_scheduler.create_scheduled_task = AsyncMock(return_value=1)

            # Act
            await service.create_episode_schedules(1, "weekly", publication_schedule)

            # Assert
            call_args = service.task_scheduler.create_scheduled_task.call_args
            # ISO 1 - 1 = 0 (APScheduler: 0=Monday)
            assert call_args.kwargs["cron_expression"] == "30 8 * * 0"

    @pytest.mark.asyncio
    async def test_create_weekly_schedule_sunday(self, service):
        """Should convert ISO 8601 Sunday (7) to APScheduler cron Sunday (6)"""
        # Arrange: ISO 8601 Sunday = 7, APScheduler cron Sunday = 6
        publication_schedule = {"dayOfWeek": 7, "timeOfDay": "10:00"}

        # RTF 2.0: 15min (default) * 2.0 = 30min offset
        # 10:00 - 30min = 09:30
        with patch("app.services.episode_scheduling_service.get_config_value", return_value=2.0):
            service.task_scheduler.create_scheduled_task = AsyncMock(return_value=1)

            # Act
            await service.create_episode_schedules(1, "weekly", publication_schedule)

            # Assert
            call_args = service.task_scheduler.create_scheduled_task.call_args
            # ISO 7 - 1 = 6 (APScheduler: 6=Sunday)
            assert call_args.kwargs["cron_expression"] == "30 9 * * 6"

    @pytest.mark.asyncio
    async def test_weekly_schedule_missing_day_of_week(self, service):
        """Should raise ValueError if dayOfWeek missing for weekly frequency"""
        # Arrange
        publication_schedule = {"timeOfDay": "09:00"}  # Missing dayOfWeek

        # Act & Assert
        with pytest.raises(ValueError, match="dayOfWeek required"):
            await service.create_episode_schedules(1, "weekly", publication_schedule)

    # ==================== Weekly Custom Schedule Tests ====================

    @pytest.mark.asyncio
    async def test_create_weekly_custom_schedule(self, service):
        """Should create multiple schedules for weekly_custom (one per day)"""
        # Arrange: Monday, Wednesday, Friday (ISO: 1, 3, 5)
        publication_schedule = {"days": [1, 3, 5], "timeOfDay": "09:00"}

        # RTF 2.0: 15min (default) * 2.0 = 30min offset
        # 09:00 - 30min = 08:30
        with patch("app.services.episode_scheduling_service.get_config_value", return_value=2.0):
            service.task_scheduler.create_scheduled_task = AsyncMock(side_effect=[10, 11, 12])

            # Act
            schedule_ids = await service.create_episode_schedules(
                1, "weekly_custom", publication_schedule
            )

            # Assert
            assert len(schedule_ids) == 3
            assert schedule_ids == [10, 11, 12]

            # Verify 3 tasks created with correct cron days
            assert service.task_scheduler.create_scheduled_task.call_count == 3

            calls = service.task_scheduler.create_scheduled_task.call_args_list
            # APScheduler: Days 1-1=0, 3-1=2, 5-1=4
            assert calls[0].kwargs["cron_expression"] == "30 8 * * 0"  # Monday (APScheduler: 0)
            assert calls[1].kwargs["cron_expression"] == "30 8 * * 2"  # Wednesday (APScheduler: 2)
            assert calls[2].kwargs["cron_expression"] == "30 8 * * 4"  # Friday (APScheduler: 4)

    @pytest.mark.asyncio
    async def test_weekly_custom_missing_days(self, service):
        """Should raise ValueError if days array missing for weekly_custom"""
        # Arrange
        publication_schedule = {"timeOfDay": "09:00"}

        # Act & Assert
        with pytest.raises(ValueError, match="days array required"):
            await service.create_episode_schedules(1, "weekly_custom", publication_schedule)

    # ==================== Monthly Schedule Tests ====================

    @pytest.mark.asyncio
    async def test_create_monthly_schedule(self, service):
        """Should create monthly schedule on specified day of month"""
        # Arrange: 1st of month
        publication_schedule = {"dayOfMonth": 1, "timeOfDay": "09:00"}

        # RTF 2.0: 15min (default) * 2.0 = 30min offset
        # 09:00 - 30min = 08:30
        with patch("app.services.episode_scheduling_service.get_config_value", return_value=2.0):
            service.task_scheduler.create_scheduled_task = AsyncMock(return_value=1)

            # Act
            await service.create_episode_schedules(1, "monthly", publication_schedule)

            # Assert
            call_args = service.task_scheduler.create_scheduled_task.call_args
            assert call_args.kwargs["cron_expression"] == "30 8 1 * *"

    @pytest.mark.asyncio
    async def test_monthly_schedule_day_31(self, service):
        """Should create schedule for day 31 (cron skips months without day 31)"""
        # Arrange
        publication_schedule = {"dayOfMonth": 31, "timeOfDay": "12:00"}

        # RTF 2.0: 15min (default) * 2.0 = 30min offset
        # 12:00 - 30min = 11:30
        with patch("app.services.episode_scheduling_service.get_config_value", return_value=2.0):
            service.task_scheduler.create_scheduled_task = AsyncMock(return_value=1)

            # Act
            await service.create_episode_schedules(1, "monthly", publication_schedule)

            # Assert
            call_args = service.task_scheduler.create_scheduled_task.call_args
            # Cron will automatically skip February, April, etc.
            assert call_args.kwargs["cron_expression"] == "30 11 31 * *"

    @pytest.mark.asyncio
    async def test_monthly_missing_day_of_month(self, service):
        """Should raise ValueError if dayOfMonth missing for monthly frequency"""
        # Arrange
        publication_schedule = {"timeOfDay": "09:00"}

        # Act & Assert
        with pytest.raises(ValueError, match="dayOfMonth required"):
            await service.create_episode_schedules(1, "monthly", publication_schedule)

    # ==================== Manual Schedule Tests ====================

    @pytest.mark.asyncio
    async def test_manual_frequency_no_schedules(self, service):
        """Should not create schedules for manual frequency"""
        # Act
        schedule_ids = await service.create_episode_schedules(
            podcast_id=1, episode_frequency="manual", publication_schedule=None
        )

        # Assert
        assert schedule_ids == []
        service.task_scheduler.create_scheduled_task.assert_not_called()

    # ==================== Validation Tests ====================

    @pytest.mark.asyncio
    async def test_missing_publication_schedule(self, service):
        """Should raise ValueError if publication_schedule missing for non-manual"""
        # Act & Assert
        with pytest.raises(ValueError, match="publication_schedule required"):
            await service.create_episode_schedules(1, "daily", None)

    @pytest.mark.asyncio
    async def test_missing_time_of_day(self, service):
        """Should raise ValueError if timeOfDay missing"""
        # Arrange
        publication_schedule = {}  # Missing timeOfDay

        # Act & Assert
        with pytest.raises(ValueError, match="timeOfDay required"):
            await service.create_episode_schedules(1, "daily", publication_schedule)

    @pytest.mark.asyncio
    async def test_invalid_frequency(self, service):
        """Should raise ValueError for invalid episode_frequency"""
        # Arrange
        publication_schedule = {"timeOfDay": "09:00"}

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid episode_frequency"):
            await service.create_episode_schedules(1, "invalid_freq", publication_schedule)

    # ==================== Update Schedule Tests ====================

    @pytest.mark.asyncio
    async def test_update_episode_schedules(self, service):
        """Should delete old schedules and create new ones with RTF (DD-F060)"""
        # Arrange
        service.delete_episode_schedules = AsyncMock(return_value=2)
        service.create_episode_schedules = AsyncMock(return_value=[10, 11])

        publication_schedule = {"days": [1, 3], "timeOfDay": "10:00"}

        # Act
        new_schedule_ids = await service.update_episode_schedules(
            podcast_id=123,
            episode_frequency="weekly_custom",
            publication_schedule=publication_schedule,
            target_duration_minutes=20,
            user_timezone="America/Los_Angeles",
        )

        # Assert
        service.delete_episode_schedules.assert_called_once_with(123)
        service.create_episode_schedules.assert_called_once_with(
            123, "weekly_custom", publication_schedule, 20, "America/Los_Angeles"
        )
        assert new_schedule_ids == [10, 11]

    @pytest.mark.asyncio
    async def test_update_to_manual_deletes_schedules(self, service):
        """Should delete schedules when changing to manual frequency"""
        # Arrange
        service.delete_episode_schedules = AsyncMock(return_value=1)

        # Act
        new_schedule_ids = await service.update_episode_schedules(
            podcast_id=123, episode_frequency="manual", publication_schedule=None
        )

        # Assert
        service.delete_episode_schedules.assert_called_once_with(123)
        assert new_schedule_ids == []

    # ==================== Delete Schedule Tests ====================

    @pytest.mark.asyncio
    async def test_delete_episode_schedules(self, service, mock_db):
        """Should delete all scheduled tasks for podcast"""
        # Arrange
        mock_task1 = Mock(schedule_id=10)
        mock_task2 = Mock(schedule_id=11)

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = [mock_task1, mock_task2]
        mock_db.execute = AsyncMock(return_value=mock_result)

        service.task_scheduler.delete_scheduled_task = AsyncMock()

        # Act
        count = await service.delete_episode_schedules(podcast_id=123)

        # Assert
        assert count == 2
        assert service.task_scheduler.delete_scheduled_task.call_count == 2
        service.task_scheduler.delete_scheduled_task.assert_any_call(10)
        service.task_scheduler.delete_scheduled_task.assert_any_call(11)

    # ==================== Pause/Resume Schedule Tests ====================

    @pytest.mark.asyncio
    async def test_pause_episode_schedules(self, service, mock_db):
        """Should deactivate all active schedules for podcast"""
        # Arrange - mock tasks with pause() method
        mock_task1 = Mock(schedule_id=10)
        mock_task1.pause = Mock()
        mock_task2 = Mock(schedule_id=11)
        mock_task2.pause = Mock()

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = [mock_task1, mock_task2]
        mock_db.execute = AsyncMock(return_value=mock_result)
        mock_db.commit = AsyncMock()  # For db.commit() call

        # Act
        count = await service.pause_episode_schedules(podcast_id=123)

        # Assert
        assert count == 2
        # Service uses task.pause(reason) on each task, not task_scheduler
        mock_task1.pause.assert_called_once()
        mock_task2.pause.assert_called_once()
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_resume_episode_schedules(self, service, mock_db):
        """Should activate all paused schedules for podcast"""
        # Arrange - mock task with resume() method
        mock_task1 = Mock(schedule_id=10)
        mock_task1.resume = Mock()

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = [mock_task1]
        mock_db.execute = AsyncMock(return_value=mock_result)
        mock_db.commit = AsyncMock()  # For db.commit() call

        # Act
        count = await service.resume_episode_schedules(podcast_id=123)

        # Assert
        assert count == 1
        # Service uses task.resume() on each task, not task_scheduler
        mock_task1.resume.assert_called_once()
        mock_db.commit.assert_called_once()

    # ==================== Launch Time Calculation Tests (DD-F060 RTF) ====================

    @pytest.mark.asyncio
    async def test_calculate_launch_time_rtf_standard(self, service):
        """Should use RTF formula: offset = duration * rtf (DD-F060)"""
        # Arrange: RTF 1.0, 15min duration = 15min offset
        # 09:00 - 15min = 08:45
        with patch("app.services.episode_scheduling_service.get_config_value", return_value=1.0):
            # Act
            hour, minute = await service._calculate_launch_time("09:00", 15)

            # Assert
            assert hour == 8
            assert minute == 45

    @pytest.mark.asyncio
    async def test_calculate_launch_time_rtf_multiplier(self, service):
        """Should apply RTF multiplier to duration (DD-F060)"""
        # Arrange: RTF 1.5, 20min duration = 30min offset
        # 10:00 - 30min = 09:30
        with patch("app.services.episode_scheduling_service.get_config_value", return_value=1.5):
            # Act
            hour, minute = await service._calculate_launch_time("10:00", 20)

            # Assert
            assert hour == 9
            assert minute == 30

    @pytest.mark.asyncio
    async def test_calculate_launch_time_midnight_wrap(self, service):
        """Should wrap around midnight correctly with RTF (DD-F060)"""
        # Arrange: RTF 1.0, 30min duration = 30min offset
        # 00:15 - 30min = 23:45
        with patch("app.services.episode_scheduling_service.get_config_value", return_value=1.0):
            # Act
            hour, minute = await service._calculate_launch_time("00:15", 30)

            # Assert
            assert hour == 23
            assert minute == 45

    @pytest.mark.asyncio
    async def test_calculate_launch_time_exact_midnight(self, service):
        """Should handle exact midnight correctly with RTF (DD-F060)"""
        # Arrange: RTF 1.0, 30min duration = 30min offset
        # 00:00 - 30min = 23:30
        with patch("app.services.episode_scheduling_service.get_config_value", return_value=1.0):
            # Act
            hour, minute = await service._calculate_launch_time("00:00", 30)

            # Assert
            assert hour == 23
            assert minute == 30

    @pytest.mark.asyncio
    async def test_calculate_launch_time_high_rtf(self, service):
        """Should handle high RTF values (DD-F060)"""
        # Arrange: RTF 2.0, 45min duration = 90min offset
        # 10:00 - 90min = 08:30
        with patch("app.services.episode_scheduling_service.get_config_value", return_value=2.0):
            # Act
            hour, minute = await service._calculate_launch_time("10:00", 45)

            # Assert
            assert hour == 8
            assert minute == 30
