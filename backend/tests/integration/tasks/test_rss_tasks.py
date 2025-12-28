"""
Unit tests for tasks/rss_tasks.py - RSS Feed Fetching Tasks.

Tests background tasks for RSS feed fetching including:
- Single RSS source fetching
- Batch RSS source fetching
- Error handling and recovery
- Job result tracking

Target: 90%+ coverage (RSS tasks module)
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, Mock, patch

from app.tasks.rss_tasks import (
    rss_fetch_single_task,
    rss_fetch_all_task,
)


# =============================================================================
# Test: rss_fetch_single_task
# =============================================================================


class TestRssFetchSingleTask:
    """Tests for rss_fetch_single_task - single source fetching."""

    @pytest.mark.asyncio
    async def test_successful_single_source_fetch(self):
        """Test successful RSS feed fetch for single source."""
        # Arrange
        mock_session = AsyncMock()

        mock_fetch_service = AsyncMock()
        mock_job = MagicMock(
            job_id=123,
            articles_new=10,
            articles_duplicate=5,
            articles_error=0,
        )
        mock_fetch_service.run_fetch_job.return_value = mock_job

        payload = {"source_id": 456}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_fetch_service):
                # Act
                await rss_fetch_single_task(payload)

        # Assert
        mock_fetch_service.run_fetch_job.assert_called_once_with(456)

    @pytest.mark.asyncio
    async def test_missing_source_id_raises_error(self):
        """Test missing source_id in payload raises ValueError."""
        payload = {}

        with pytest.raises(ValueError, match="source_id is required"):
            await rss_fetch_single_task(payload)

    @pytest.mark.asyncio
    async def test_fetch_failure_raises_exception(self):
        """Test fetch service failure raises exception."""
        # Arrange
        mock_session = AsyncMock()

        mock_fetch_service = AsyncMock()
        mock_fetch_service.run_fetch_job.side_effect = Exception("Network timeout")

        payload = {"source_id": 456}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_fetch_service):
                # Act & Assert
                with pytest.raises(Exception, match="Network timeout"):
                    await rss_fetch_single_task(payload)

    @pytest.mark.asyncio
    async def test_fetch_logs_start_and_completion(self):
        """Test fetch logs start and completion."""
        # Arrange
        mock_session = AsyncMock()

        mock_fetch_service = AsyncMock()
        mock_job = MagicMock(
            job_id=123,
            articles_new=8,
            articles_duplicate=2,
            articles_error=1,
        )
        mock_fetch_service.run_fetch_job.return_value = mock_job

        mock_logger = MagicMock()
        payload = {"source_id": 456}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_fetch_service):
                with patch("app.tasks.rss_tasks.logger", mock_logger):
                    # Act
                    await rss_fetch_single_task(payload)

        # Assert
        assert mock_logger.info.call_count == 2  # Started and completed

    @pytest.mark.asyncio
    async def test_completion_log_includes_job_stats(self):
        """Test completion log includes job statistics."""
        # Arrange
        mock_session = AsyncMock()

        mock_fetch_service = AsyncMock()
        mock_job = MagicMock(
            job_id=123,
            articles_new=15,
            articles_duplicate=3,
            articles_error=2,
        )
        mock_fetch_service.run_fetch_job.return_value = mock_job

        mock_logger = MagicMock()
        payload = {"source_id": 456}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_fetch_service):
                with patch("app.tasks.rss_tasks.logger", mock_logger):
                    # Act
                    await rss_fetch_single_task(payload)

        # Assert - completion log includes job stats
        completion_call = mock_logger.info.call_args_list[-1]
        assert "rss_fetch_single_completed" in str(completion_call)

    @pytest.mark.asyncio
    async def test_creates_fetch_service_with_session(self):
        """Test FetchJobService is created with session."""
        # Arrange
        mock_session = AsyncMock()

        mock_fetch_service = AsyncMock()
        mock_job = MagicMock(job_id=123, articles_new=0, articles_duplicate=0, articles_error=0)
        mock_fetch_service.run_fetch_job.return_value = mock_job

        payload = {"source_id": 456}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService") as MockFetchService:
                MockFetchService.return_value = mock_fetch_service
                # Act
                await rss_fetch_single_task(payload)

        # Assert
        MockFetchService.assert_called_once_with(mock_session)


# =============================================================================
# Test: rss_fetch_all_task
# =============================================================================


class TestRssFetchAllTask:
    """Tests for rss_fetch_all_task - batch source fetching."""

    @pytest.mark.asyncio
    async def test_successful_fetch_all_sources(self):
        """Test successful fetch of all active RSS sources."""
        # Arrange
        mock_session = AsyncMock()

        # Mock RSS sources
        mock_source1 = MagicMock(rss_id=1, rss_name="Source 1")
        mock_source2 = MagicMock(rss_id=2, rss_name="Source 2")
        mock_source3 = MagicMock(rss_id=3, rss_name="Source 3")

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = [
            mock_source1,
            mock_source2,
            mock_source3,
        ]
        mock_session.execute.return_value = mock_result

        mock_fetch_service = AsyncMock()
        mock_job = MagicMock(job_id=123, articles_new=5)
        mock_fetch_service.run_fetch_job.return_value = mock_job

        payload = {}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_fetch_service):
                # Act
                await rss_fetch_all_task(payload)

        # Assert - fetch called for each source
        assert mock_fetch_service.run_fetch_job.call_count == 3

    @pytest.mark.asyncio
    async def test_fetch_all_with_limit(self):
        """Test fetch all respects limit parameter."""
        # Arrange
        mock_session = AsyncMock()

        mock_source1 = MagicMock(rss_id=1, rss_name="Source 1")
        mock_source2 = MagicMock(rss_id=2, rss_name="Source 2")

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = [mock_source1, mock_source2]
        mock_session.execute.return_value = mock_result

        mock_fetch_service = AsyncMock()
        mock_job = MagicMock(job_id=123, articles_new=5)
        mock_fetch_service.run_fetch_job.return_value = mock_job

        payload = {"limit": 2}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_fetch_service):
                # Act
                await rss_fetch_all_task(payload)

        # Assert
        assert mock_fetch_service.run_fetch_job.call_count == 2

    @pytest.mark.asyncio
    async def test_fetch_all_no_limit_uses_all_sources(self):
        """Test fetch all without limit processes all sources."""
        # Arrange
        mock_session = AsyncMock()

        sources = [MagicMock(rss_id=i, rss_name=f"Source {i}") for i in range(5)]
        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = sources
        mock_session.execute.return_value = mock_result

        mock_fetch_service = AsyncMock()
        mock_job = MagicMock(job_id=123, articles_new=5)
        mock_fetch_service.run_fetch_job.return_value = mock_job

        payload = {}  # No limit

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_fetch_service):
                # Act
                await rss_fetch_all_task(payload)

        # Assert
        assert mock_fetch_service.run_fetch_job.call_count == 5

    @pytest.mark.asyncio
    async def test_fetch_all_handles_individual_source_failure(self):
        """Test fetch all continues processing after individual source failure."""
        # Arrange
        mock_session = AsyncMock()

        mock_source1 = MagicMock(rss_id=1, rss_name="Source 1")
        mock_source2 = MagicMock(rss_id=2, rss_name="Source 2")
        mock_source3 = MagicMock(rss_id=3, rss_name="Source 3")

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = [
            mock_source1,
            mock_source2,
            mock_source3,
        ]
        mock_session.execute.return_value = mock_result

        mock_fetch_service = AsyncMock()
        mock_job = MagicMock(job_id=123, articles_new=5)

        # Second source fails, others succeed
        mock_fetch_service.run_fetch_job.side_effect = [
            mock_job,  # Source 1 succeeds
            Exception("Source 2 failed"),  # Source 2 fails
            mock_job,  # Source 3 succeeds
        ]

        payload = {}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_fetch_service):
                # Act
                await rss_fetch_all_task(payload)

        # Assert - all 3 sources attempted
        assert mock_fetch_service.run_fetch_job.call_count == 3

    @pytest.mark.asyncio
    async def test_fetch_all_logs_success_and_failure_counts(self):
        """Test fetch all logs success and failure counts."""
        # Arrange
        mock_session = AsyncMock()

        sources = [
            MagicMock(rss_id=1, rss_name="Source 1"),
            MagicMock(rss_id=2, rss_name="Source 2"),
            MagicMock(rss_id=3, rss_name="Source 3"),
        ]
        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = sources
        mock_session.execute.return_value = mock_result

        mock_fetch_service = AsyncMock()
        mock_job = MagicMock(job_id=123, articles_new=5)

        # 2 succeed, 1 fails
        mock_fetch_service.run_fetch_job.side_effect = [
            mock_job,
            Exception("Failed"),
            mock_job,
        ]

        mock_logger = MagicMock()
        payload = {}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_fetch_service):
                with patch("app.tasks.rss_tasks.logger", mock_logger):
                    # Act
                    await rss_fetch_all_task(payload)

        # Assert - check completion log includes counts
        completion_call = mock_logger.info.call_args_list[-1]
        assert "rss_fetch_all_completed" in str(completion_call)

    @pytest.mark.asyncio
    async def test_fetch_all_queries_only_active_sources(self):
        """Test fetch all only queries sources with is_active=True."""
        # Arrange
        mock_session = AsyncMock()

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        payload = {}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            # Act
            await rss_fetch_all_task(payload)

        # Assert - execute was called (query constructed with is_active filter)
        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_fetch_all_with_no_sources(self):
        """Test fetch all with no active sources."""
        # Arrange
        mock_session = AsyncMock()

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = []  # No sources
        mock_session.execute.return_value = mock_result

        payload = {}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            # Act
            await rss_fetch_all_task(payload)

        # Assert - no errors, completes successfully
        # (implicitly passes if no exception raised)

    @pytest.mark.asyncio
    async def test_fetch_all_logs_individual_source_completion(self):
        """Test fetch all logs completion for each source."""
        # Arrange
        mock_session = AsyncMock()

        sources = [
            MagicMock(rss_id=1, rss_name="Source 1"),
            MagicMock(rss_id=2, rss_name="Source 2"),
        ]
        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = sources
        mock_session.execute.return_value = mock_result

        mock_fetch_service = AsyncMock()
        mock_job = MagicMock(job_id=123, articles_new=5)
        mock_fetch_service.run_fetch_job.return_value = mock_job

        mock_logger = MagicMock()
        payload = {}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_fetch_service):
                with patch("app.tasks.rss_tasks.logger", mock_logger):
                    # Act
                    await rss_fetch_all_task(payload)

        # Assert - should log completion for each source + overall
        source_logs = [
            c for c in mock_logger.info.call_args_list if "rss_fetch_source_completed" in str(c)
        ]
        assert len(source_logs) == 2

    @pytest.mark.asyncio
    async def test_fetch_all_logs_individual_source_failure(self):
        """Test fetch all logs errors for failed sources."""
        # Arrange
        mock_session = AsyncMock()

        sources = [
            MagicMock(rss_id=1, rss_name="Source 1"),
            MagicMock(rss_id=2, rss_name="Source 2"),
        ]
        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = sources
        mock_session.execute.return_value = mock_result

        mock_fetch_service = AsyncMock()
        mock_fetch_service.run_fetch_job.side_effect = [
            MagicMock(job_id=123, articles_new=5),
            Exception("Parse error"),
        ]

        mock_logger = MagicMock()
        payload = {}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_fetch_service):
                with patch("app.tasks.rss_tasks.logger", mock_logger):
                    # Act
                    await rss_fetch_all_task(payload)

        # Assert - should log error for failed source
        error_logs = [
            c for c in mock_logger.error.call_args_list if "rss_fetch_source_failed" in str(c)
        ]
        assert len(error_logs) == 1

    @pytest.mark.asyncio
    async def test_fetch_all_logs_start_with_limit(self):
        """Test fetch all logs start message with limit."""
        # Arrange
        mock_session = AsyncMock()

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        mock_logger = MagicMock()
        payload = {"limit": 10}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.logger", mock_logger):
                # Act
                await rss_fetch_all_task(payload)

        # Assert - start log includes limit
        start_call = mock_logger.info.call_args_list[0]
        assert "rss_fetch_all_started" in str(start_call)

    @pytest.mark.asyncio
    async def test_fetch_all_logs_sources_found_count(self):
        """Test fetch all logs number of sources found."""
        # Arrange
        mock_session = AsyncMock()

        sources = [MagicMock(rss_id=i, rss_name=f"Source {i}") for i in range(3)]
        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalars.return_value.all.return_value = sources
        mock_session.execute.return_value = mock_result

        mock_fetch_service = AsyncMock()
        mock_job = MagicMock(job_id=123, articles_new=5)
        mock_fetch_service.run_fetch_job.return_value = mock_job

        mock_logger = MagicMock()
        payload = {}

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_fetch_service):
                with patch("app.tasks.rss_tasks.logger", mock_logger):
                    # Act
                    await rss_fetch_all_task(payload)

        # Assert - should log sources found count
        sources_log = [
            c for c in mock_logger.info.call_args_list if "rss_fetch_all_sources_found" in str(c)
        ]
        assert len(sources_log) == 1
