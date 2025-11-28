"""
Unit tests for ScheduleRunHistoryService (DD-F060).

Tests run history logging, querying, statistics, and cleanup.
Target: 90%+ coverage.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone, timedelta

from app.services.schedule_run_history_service import ScheduleRunHistoryService
from app.models.schedule_run_history import ScheduleRunHistory


class TestScheduleRunHistoryServiceQueries:
    """Tests for run history query methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return ScheduleRunHistoryService(mock_session)

    @pytest.fixture
    def sample_run(self):
        """Create a sample run history mock."""
        run = MagicMock(spec=ScheduleRunHistory)
        run.run_id = 1
        run.schedule_id = 100
        run.podcast_id = 10
        run.episode_id = 500
        run.run_status = "success"
        run.started_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        run.completed_at = datetime.now(timezone.utc)
        run.duration_ms = 300000
        run.error_message = None
        run.quota_info = None
        run.created_date = datetime.now(timezone.utc)
        run.to_dict.return_value = {
            "run_id": 1,
            "schedule_id": 100,
            "podcast_id": 10,
            "episode_id": 500,
            "run_status": "success",
            "started_at": run.started_at.isoformat(),
            "completed_at": run.completed_at.isoformat(),
            "duration_ms": 300000,
            "error_message": None,
            "quota_info": None,
            "created_date": run.created_date.isoformat()
        }
        return run

    @pytest.mark.asyncio
    async def test_get_history_by_schedule(self, service, mock_session, sample_run):
        """Test getting history for a specific schedule."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_run]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.get_history_by_schedule(schedule_id=100)

        # Assert
        assert len(result) == 1
        assert result[0]["schedule_id"] == 100
        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_history_by_schedule_with_status_filter(self, service, mock_session):
        """Test filtering history by status."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        # Act
        await service.get_history_by_schedule(schedule_id=100, status_filter="failed")

        # Assert
        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_history_by_podcast(self, service, mock_session, sample_run):
        """Test getting history for a specific podcast."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_run]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.get_history_by_podcast(podcast_id=10)

        # Assert
        assert len(result) == 1
        assert result[0]["podcast_id"] == 10

    @pytest.mark.asyncio
    async def test_get_run_by_id_found(self, service, mock_session, sample_run):
        """Test getting run by ID when found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_run
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.get_run_by_id(run_id=1)

        # Assert
        assert result is not None
        assert result["run_id"] == 1

    @pytest.mark.asyncio
    async def test_get_run_by_id_not_found(self, service, mock_session):
        """Test getting run by ID when not found."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.get_run_by_id(run_id=999)

        # Assert
        assert result is None


class TestScheduleRunHistoryServiceCreate:
    """Tests for run history creation methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return ScheduleRunHistoryService(mock_session)

    @pytest.mark.asyncio
    async def test_start_run(self, service, mock_session):
        """Test starting a new run record."""
        # Act
        with patch("app.services.schedule_run_history_service.ScheduleRunHistory") as MockRun:
            mock_run = MagicMock()
            mock_run.run_id = 1
            MockRun.return_value = mock_run

            result = await service.start_run(schedule_id=100, podcast_id=10)

        # Assert
        mock_session.add.assert_called_once()
        mock_session.flush.assert_called_once()

    @pytest.mark.asyncio
    async def test_complete_run_success(self, service, mock_session):
        """Test completing a run with success status."""
        # Arrange
        mock_run = MagicMock(spec=ScheduleRunHistory)
        mock_run.run_id = 1
        mock_run.schedule_id = 100
        mock_run.to_dict.return_value = {"run_id": 1, "run_status": "success"}

        # Act
        result = await service.complete_run(
            run=mock_run,
            status="success",
            episode_id=500
        )

        # Assert
        mock_run.complete.assert_called_once_with("success", None, 500)
        mock_session.commit.assert_called_once()
        assert result["run_status"] == "success"

    @pytest.mark.asyncio
    async def test_complete_run_failed(self, service, mock_session):
        """Test completing a run with failed status."""
        # Arrange
        mock_run = MagicMock(spec=ScheduleRunHistory)
        mock_run.run_id = 1
        mock_run.to_dict.return_value = {"run_id": 1, "run_status": "failed"}

        # Act
        result = await service.complete_run(
            run=mock_run,
            status="failed",
            error_message="Database error"
        )

        # Assert
        mock_run.complete.assert_called_once_with("failed", "Database error", None)

    @pytest.mark.asyncio
    async def test_complete_run_with_quota_info(self, service, mock_session):
        """Test completing a run with quota info."""
        # Arrange
        mock_run = MagicMock(spec=ScheduleRunHistory)
        mock_run.run_id = 1
        mock_run.quota_info = None
        mock_run.to_dict.return_value = {"run_id": 1, "run_status": "skipped_quota"}

        quota_info = {"required_minutes": 15, "available_minutes": 5}

        # Act
        result = await service.complete_run(
            run=mock_run,
            status="skipped_quota",
            quota_info=quota_info
        )

        # Assert
        assert mock_run.quota_info == quota_info

    @pytest.mark.asyncio
    async def test_log_run(self, service, mock_session):
        """Test logging a complete run in one call."""
        # Arrange
        start_time = datetime.now(timezone.utc) - timedelta(minutes=5)

        with patch("app.services.schedule_run_history_service.ScheduleRunHistory") as MockRun:
            mock_run = MagicMock()
            mock_run.to_dict.return_value = {"run_id": 1, "run_status": "success"}
            MockRun.return_value = mock_run

            # Act
            result = await service.log_run(
                schedule_id=100,
                podcast_id=10,
                run_status="success",
                started_at=start_time,
                duration_ms=300000,
                episode_id=500
            )

        # Assert
        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()
        assert result["run_status"] == "success"


class TestScheduleRunHistoryServiceStats:
    """Tests for statistics methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return ScheduleRunHistoryService(mock_session)

    @pytest.mark.asyncio
    async def test_get_schedule_stats(self, service, mock_session):
        """Test getting schedule statistics."""
        # Arrange - mock count query
        count_result = MagicMock()
        count_result.__iter__ = lambda self: iter([
            ("success", 8),
            ("failed", 2)
        ])

        # Mock avg query
        avg_result = MagicMock()
        avg_result.scalar.return_value = 300000.0

        mock_session.execute.side_effect = [count_result, avg_result]

        # Act
        stats = await service.get_schedule_stats(schedule_id=100, days=30)

        # Assert
        assert stats["schedule_id"] == 100
        assert stats["period_days"] == 30
        assert stats["total_runs"] == 10
        assert stats["successful_runs"] == 8
        assert stats["failed_runs"] == 2
        assert stats["success_rate"] == 80.0

    @pytest.mark.asyncio
    async def test_get_schedule_stats_no_runs(self, service, mock_session):
        """Test getting schedule statistics with no runs."""
        # Arrange
        count_result = MagicMock()
        count_result.__iter__ = lambda self: iter([])

        avg_result = MagicMock()
        avg_result.scalar.return_value = None

        mock_session.execute.side_effect = [count_result, avg_result]

        # Act
        stats = await service.get_schedule_stats(schedule_id=100, days=30)

        # Assert
        assert stats["total_runs"] == 0
        assert stats["success_rate"] == 0
        assert stats["avg_duration_ms"] == 0

    @pytest.mark.asyncio
    async def test_get_podcast_stats(self, service, mock_session):
        """Test getting podcast statistics."""
        # Arrange - mock count query
        count_result = MagicMock()
        count_result.__iter__ = lambda self: iter([
            ("success", 15),
            ("failed", 3),
            ("skipped_quota", 2)
        ])

        # Mock last success query
        last_success_result = MagicMock()
        last_success_result.scalar.return_value = datetime.now(timezone.utc)

        mock_session.execute.side_effect = [count_result, last_success_result]

        # Act
        stats = await service.get_podcast_stats(podcast_id=10, days=30)

        # Assert
        assert stats["podcast_id"] == 10
        assert stats["total_runs"] == 20
        assert stats["successful_runs"] == 15
        assert stats["success_rate"] == 75.0


class TestScheduleRunHistoryServiceCleanup:
    """Tests for cleanup methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return ScheduleRunHistoryService(mock_session)

    @pytest.mark.asyncio
    async def test_cleanup_old_records(self, service, mock_session):
        """Test cleaning up old records."""
        # Arrange - mock count query
        count_result = MagicMock()
        count_result.scalar.return_value = 10
        mock_session.execute.return_value = count_result

        # Act
        deleted = await service.cleanup_old_records(retention_days=30)

        # Assert
        assert deleted == 10
        assert mock_session.execute.call_count == 2  # count + delete
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_cleanup_old_records_none_found(self, service, mock_session):
        """Test cleanup when no old records exist."""
        # Arrange
        count_result = MagicMock()
        count_result.scalar.return_value = 0
        mock_session.execute.return_value = count_result

        # Act
        deleted = await service.cleanup_old_records(retention_days=30)

        # Assert
        assert deleted == 0
        assert mock_session.execute.call_count == 1  # only count, no delete
        mock_session.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_cleanup_uses_default_retention(self, service, mock_session):
        """Test cleanup uses default 30-day retention."""
        # Arrange
        count_result = MagicMock()
        count_result.scalar.return_value = 0
        mock_session.execute.return_value = count_result

        # Act
        await service.cleanup_old_records()

        # Assert
        # Default is 30 days
        assert service.DEFAULT_RETENTION_DAYS == 30
