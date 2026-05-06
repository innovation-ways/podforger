"""
Unit tests for rss_tasks.py - RSS Feed Task Executors.

Tests the task implementations for RSS feed fetching and processing.

Target: 80%+ coverage
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.tasks.rss_tasks import (
    rss_fetch_single_task,
    rss_fetch_all_task,
)


class TestRssFetchSingleTask:
    """Tests for rss_fetch_single_task."""

    @pytest.mark.asyncio
    async def test_missing_source_id_raises_error(self):
        """Test missing source_id raises ValueError."""
        payload = {}

        with pytest.raises(ValueError, match="source_id is required"):
            await rss_fetch_single_task(payload)

    @pytest.mark.asyncio
    async def test_successful_fetch(self):
        """Test successful RSS feed fetch."""
        payload = {"source_id": 10}
        mock_session = AsyncMock()

        mock_job = MagicMock()
        mock_job.job_id = 100
        mock_job.articles_new = 5
        mock_job.articles_duplicate = 10
        mock_job.articles_error = 0

        mock_service = AsyncMock()
        mock_service.run_fetch_job.return_value = mock_job

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_service):
                await rss_fetch_single_task(payload)

        # Verify fetch was called
        mock_service.run_fetch_job.assert_called_once_with(10)

    @pytest.mark.asyncio
    async def test_fetch_with_different_source_id(self):
        """Test fetch with different source ID."""
        payload = {"source_id": 99}
        mock_session = AsyncMock()

        mock_job = MagicMock()
        mock_job.job_id = 150
        mock_job.articles_new = 0
        mock_job.articles_duplicate = 0
        mock_job.articles_error = 0

        mock_service = AsyncMock()
        mock_service.run_fetch_job.return_value = mock_job

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_service):
                await rss_fetch_single_task(payload)

        # Verify correct source_id passed
        mock_service.run_fetch_job.assert_called_once_with(99)


class TestRssFetchAllTask:
    """Tests for rss_fetch_all_task."""

    @pytest.mark.asyncio
    async def test_fetch_all_with_no_sources(self):
        """Test fetch all when no active sources exist."""
        payload = {}
        mock_session = AsyncMock()

        # Mock empty result
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session

            await rss_fetch_all_task(payload)

        # Verify query was executed
        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_fetch_all_with_sources(self):
        """Test fetch all with multiple active sources."""
        payload = {}
        mock_session = AsyncMock()

        # Create mock sources
        mock_source1 = MagicMock()
        mock_source1.rss_id = 1
        mock_source1.rss_name = "Source 1"

        mock_source2 = MagicMock()
        mock_source2.rss_id = 2
        mock_source2.rss_name = "Source 2"

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_source1, mock_source2]
        mock_session.execute.return_value = mock_result

        # Mock fetch job
        mock_job = MagicMock()
        mock_job.articles_new = 3

        mock_service = AsyncMock()
        mock_service.run_fetch_job.return_value = mock_job

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_service):
                await rss_fetch_all_task(payload)

        # Verify fetch was called for each source
        assert mock_service.run_fetch_job.call_count == 2

    @pytest.mark.asyncio
    async def test_fetch_all_with_limit(self):
        """Test fetch all with limit parameter."""
        payload = {"limit": 5}
        mock_session = AsyncMock()

        mock_source = MagicMock()
        mock_source.rss_id = 1
        mock_source.rss_name = "Source 1"

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_source]
        mock_session.execute.return_value = mock_result

        mock_job = MagicMock()
        mock_job.articles_new = 1

        mock_service = AsyncMock()
        mock_service.run_fetch_job.return_value = mock_job

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_service):
                await rss_fetch_all_task(payload)

        # Task should complete (limit applied in query)
        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_fetch_all_continues_on_source_failure(self):
        """Test fetch all continues if one source fails."""
        payload = {}
        mock_session = AsyncMock()

        # Create mock sources
        mock_source1 = MagicMock()
        mock_source1.rss_id = 1
        mock_source1.rss_name = "Source 1"

        mock_source2 = MagicMock()
        mock_source2.rss_id = 2
        mock_source2.rss_name = "Source 2"

        mock_source3 = MagicMock()
        mock_source3.rss_id = 3
        mock_source3.rss_name = "Source 3"

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [
            mock_source1,
            mock_source2,
            mock_source3,
        ]
        mock_session.execute.return_value = mock_result

        # Mock service that fails on second source
        mock_job = MagicMock()
        mock_job.articles_new = 2

        mock_service = AsyncMock()
        mock_service.run_fetch_job.side_effect = [
            mock_job,  # Source 1 succeeds
            Exception("Network error"),  # Source 2 fails
            mock_job,  # Source 3 succeeds
        ]

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_service):
                # Should not raise despite one failure
                await rss_fetch_all_task(payload)

        # All three sources should have been attempted
        assert mock_service.run_fetch_job.call_count == 3

    @pytest.mark.asyncio
    async def test_fetch_all_handles_all_failures(self):
        """Test fetch all completes even if all sources fail."""
        payload = {}
        mock_session = AsyncMock()

        mock_source = MagicMock()
        mock_source.rss_id = 1
        mock_source.rss_name = "Source 1"

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_source]
        mock_session.execute.return_value = mock_result

        mock_service = AsyncMock()
        mock_service.run_fetch_job.side_effect = Exception("All failed")

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_service):
                # Should not raise
                await rss_fetch_all_task(payload)

        # Source should have been attempted
        mock_service.run_fetch_job.assert_called_once()


class TestRssExtractionHealthAlert:
    """Regression: the 14-day outage where extraction silently failed and nobody paged."""

    @staticmethod
    def _make_session(sources, per_source_job, history_row):
        """Build a mock session whose execute() cycles through the query results.

        - First call returns the list of RSS sources.
        - The N following calls (one per source) are fetch-job inserts/commits.
        - The final call returns the aggregate (new_sum, error_sum, job_count) row
          that the health-check query expects.
        """
        mock_session = AsyncMock()

        # Sources result
        sources_result = MagicMock()
        sources_result.scalars.return_value.all.return_value = sources

        # Aggregate result for the health check
        aggregate_result = MagicMock()
        aggregate_result.one.return_value = history_row

        call_sequence = [sources_result] + [aggregate_result]
        mock_session.execute.side_effect = call_sequence

        return mock_session

    @pytest.mark.asyncio
    async def test_alerts_when_all_recent_jobs_produced_zero_new_with_errors(self):
        """When the last N hours of jobs all produced 0 new + errors, alert fires."""
        mock_source = MagicMock(rss_id=1, rss_name="Source 1")

        # Mock fetch job: succeeded but produced 0 new articles and 10 errors,
        # mirroring the real Apr-7 regression where Playwright stopped working.
        mock_job = MagicMock()
        mock_job.articles_new = 0
        mock_job.articles_error = 10

        mock_service = AsyncMock()
        mock_service.run_fetch_job.return_value = mock_job

        # 5 recent completed jobs, 0 new articles, 50 errors — matches prod signature
        mock_session = self._make_session(
            sources=[mock_source],
            per_source_job=mock_job,
            history_row=(0, 50, 5),
        )

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_service):
                with patch("app.tasks.rss_tasks._email_alerting") as mock_alerting:
                    mock_alerting.send_alert = AsyncMock()
                    await rss_fetch_all_task({})

        mock_alerting.send_alert.assert_called_once()
        call_kwargs = mock_alerting.send_alert.call_args.kwargs
        assert "broken" in call_kwargs["subject"].lower()
        assert call_kwargs["context"].failed_stage == "rss_fetch_all"

    @pytest.mark.asyncio
    async def test_no_alert_when_recent_history_has_new_articles(self):
        """If the last window did produce new articles overall, we don't alert."""
        mock_source = MagicMock(rss_id=1, rss_name="Source 1")

        # This run: 0 new, 10 errors (triggers the first-layer gate)...
        mock_job = MagicMock()
        mock_job.articles_new = 0
        mock_job.articles_error = 10

        mock_service = AsyncMock()
        mock_service.run_fetch_job.return_value = mock_job

        # ...but the multi-hour history shows 200 new articles — extraction is fine,
        # this was just one bad hour.
        mock_session = self._make_session(
            sources=[mock_source],
            per_source_job=mock_job,
            history_row=(200, 50, 5),
        )

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_service):
                with patch("app.tasks.rss_tasks._email_alerting") as mock_alerting:
                    mock_alerting.send_alert = AsyncMock()
                    await rss_fetch_all_task({})

        mock_alerting.send_alert.assert_not_called()

    @pytest.mark.asyncio
    async def test_no_alert_when_too_few_recent_jobs(self):
        """Avoid paging on a single flaky hour — need THRESHOLD jobs to trigger."""
        mock_source = MagicMock(rss_id=1, rss_name="Source 1")

        mock_job = MagicMock()
        mock_job.articles_new = 0
        mock_job.articles_error = 10

        mock_service = AsyncMock()
        mock_service.run_fetch_job.return_value = mock_job

        # Only 1 recent job — below the 3-job threshold, so no alert
        mock_session = self._make_session(
            sources=[mock_source],
            per_source_job=mock_job,
            history_row=(0, 10, 1),
        )

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_service):
                with patch("app.tasks.rss_tasks._email_alerting") as mock_alerting:
                    mock_alerting.send_alert = AsyncMock()
                    await rss_fetch_all_task({})

        mock_alerting.send_alert.assert_not_called()

    @pytest.mark.asyncio
    async def test_no_health_check_query_when_current_run_had_new_articles(self):
        """If this run had any new articles, skip the health check entirely."""
        mock_source = MagicMock(rss_id=1, rss_name="Source 1")

        mock_job = MagicMock()
        mock_job.articles_new = 3  # non-zero
        mock_job.articles_error = 5

        mock_service = AsyncMock()
        mock_service.run_fetch_job.return_value = mock_job

        # Only the sources query — no second query should happen
        sources_result = MagicMock()
        sources_result.scalars.return_value.all.return_value = [mock_source]
        mock_session = AsyncMock()
        mock_session.execute.return_value = sources_result

        with patch("app.tasks.rss_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.rss_tasks.FetchJobService", return_value=mock_service):
                with patch("app.tasks.rss_tasks._email_alerting") as mock_alerting:
                    mock_alerting.send_alert = AsyncMock()
                    await rss_fetch_all_task({})

        mock_alerting.send_alert.assert_not_called()
        # Only one execute call (the sources query) — no health-check aggregate query.
        assert mock_session.execute.call_count == 1
