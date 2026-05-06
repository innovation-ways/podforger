"""
Unit tests for F114 EpisodePerformanceService.

Tests use mocked AsyncSession to verify business logic without database.
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from app.schemas.admin.episode_performance import TaskTimingResponse
from app.services.episode_performance_service import EpisodePerformanceService


def _make_mock_episode(
    episode_id=751,
    episode_number=42,
    podcast_id=13,
    podcast_title="AI Weekly Digest",
    title="Episode 42",
    status="completed",
    created_date=None,
    completed_date=None,
):
    """Create a mock Episode with podcast relationship."""
    if created_date is None:
        created_date = datetime(2026, 2, 3, 10, 0, 0, tzinfo=timezone.utc)

    episode = MagicMock()
    episode.episode_id = episode_id
    episode.episode_number = episode_number
    episode.podcast_id = podcast_id
    episode.title = title
    episode.status = status
    episode.created_date = created_date
    episode.completed_date = completed_date

    podcast = MagicMock()
    podcast.title = podcast_title
    episode.podcast = podcast

    return episode


def _make_mock_task(
    task_id=1,
    task_type="episode_generation",
    status="completed",
    started_at=None,
    completed_at=None,
    progress_percentage=100,
    error_message=None,
):
    """Create a mock TaskQueue entry."""
    if started_at is None:
        started_at = datetime(2026, 2, 3, 10, 0, 5, tzinfo=timezone.utc)
    if completed_at is None:
        completed_at = datetime(2026, 2, 3, 10, 12, 30, tzinfo=timezone.utc)

    task = MagicMock()
    task.task_id = task_id
    task.task_type = task_type
    task.status = status
    task.started_at = started_at
    task.completed_at = completed_at
    task.duration_seconds = (completed_at - started_at).total_seconds()
    task.progress_percentage = progress_percentage
    task.error_message = error_message
    return task


def _make_mock_segment(
    segment_id=501,
    segment_order=1,
    segment_type="intro",
    status="completed",
    script_text="Hello, welcome to the show!",
    audio_duration_seconds=12,
    created_date=None,
    tts_jobs=None,
    sub_segments=None,
):
    """Create a mock EpisodeSegment."""
    if created_date is None:
        created_date = datetime(2026, 2, 3, 10, 2, 0, tzinfo=timezone.utc)

    seg = MagicMock()
    seg.segment_id = segment_id
    seg.segment_order = segment_order
    seg.segment_type = segment_type
    seg.status = status
    seg.script_text = script_text
    seg.audio_duration_seconds = audio_duration_seconds
    seg.created_date = created_date
    seg.tts_jobs = tts_jobs or []
    seg.sub_segments = sub_segments or []
    return seg


def _make_mock_tts_job(
    job_id=1,
    tts_provider="chatterbox",
    status="completed",
    started_at=None,
    completed_at=None,
    processing_time_seconds=4.2,
    error_message=None,
):
    """Create a mock TTSJob."""
    job = MagicMock()
    job.job_id = job_id
    job.tts_provider = tts_provider
    job.status = status
    job.started_at = started_at
    job.completed_at = completed_at
    job.processing_time_seconds = processing_time_seconds
    job.error_message = error_message
    return job


def _make_mock_sub_segment(
    sub_segment_id=201,
    sub_segment_order=1,
    sub_segment_type="article",
    status="audio_generated",
    audio_duration_seconds=8.2,
    tts_jobs=None,
):
    """Create a mock EpisodeSubSegment."""
    sub = MagicMock()
    sub.sub_segment_id = sub_segment_id
    sub.sub_segment_order = sub_segment_order
    sub.sub_segment_type = sub_segment_type
    sub.status = status
    sub.audio_duration_seconds = audio_duration_seconds
    sub.tts_jobs = tts_jobs or []
    return sub


class TestComputeWallClock:
    """Tests for wall clock time computation."""

    def test_completed_episode(self):
        """Verify wall clock for completed episode."""
        episode = _make_mock_episode(
            created_date=datetime(2026, 2, 3, 10, 0, 0, tzinfo=timezone.utc),
            completed_date=datetime(2026, 2, 3, 10, 12, 34, tzinfo=timezone.utc),
        )
        result = EpisodePerformanceService._compute_wall_clock(episode)
        assert result == 754.0

    def test_in_progress_episode(self):
        """Verify wall clock for in-progress episode uses current time."""
        created = datetime.now(timezone.utc) - timedelta(minutes=5)
        episode = _make_mock_episode(
            status="generating_audio",
            created_date=created,
            completed_date=None,
        )
        result = EpisodePerformanceService._compute_wall_clock(episode)
        assert result is not None
        assert result >= 300  # At least 5 minutes

    def test_no_completion_completed_status(self):
        """Verify None returned for completed status with no completed_date."""
        episode = _make_mock_episode(
            status="completed",
            created_date=datetime(2026, 2, 3, 10, 0, 0, tzinfo=timezone.utc),
            completed_date=None,
        )
        result = EpisodePerformanceService._compute_wall_clock(episode)
        # completed/failed status with no completed_date returns None
        assert result is None

    def test_failed_episode_no_completion(self):
        """Verify None for failed episode without completed_date."""
        episode = _make_mock_episode(
            status="failed",
            created_date=datetime(2026, 2, 3, 10, 0, 0, tzinfo=timezone.utc),
            completed_date=None,
        )
        result = EpisodePerformanceService._compute_wall_clock(episode)
        assert result is None

    def test_no_created_date(self):
        """Verify None when no created_date."""
        episode = _make_mock_episode(
            created_date=None,
            completed_date=None,
        )
        result = EpisodePerformanceService._compute_wall_clock(episode)
        assert result is None


class TestFindLongestTask:
    """Tests for longest task identification."""

    def test_finds_longest_task(self):
        """Verify correct identification of longest task."""
        tasks = [
            TaskTimingResponse(
                task_id=1,
                task_type="content_fetch",
                status="completed",
                duration_secs=50.0,
                progress_percent=100,
            ),
            TaskTimingResponse(
                task_id=2,
                task_type="audio_generation",
                status="completed",
                duration_secs=372.1,
                progress_percent=100,
            ),
            TaskTimingResponse(
                task_id=3,
                task_type="script_writing",
                status="completed",
                duration_secs=120.0,
                progress_percent=100,
            ),
        ]
        task_type, duration = EpisodePerformanceService._find_longest_task(tasks)
        assert task_type == "audio_generation"
        assert duration == 372.1

    def test_empty_task_list(self):
        """Verify empty task list returns None."""
        task_type, duration = EpisodePerformanceService._find_longest_task([])
        assert task_type is None
        assert duration is None

    def test_all_none_durations(self):
        """Verify None durations handled gracefully."""
        tasks = [
            TaskTimingResponse(
                task_id=1,
                task_type="pending_task",
                status="pending",
                duration_secs=None,
                progress_percent=0,
            ),
        ]
        task_type, duration = EpisodePerformanceService._find_longest_task(tasks)
        assert task_type is None
        assert duration is None


class TestGetEpisodePerformance:
    """Tests for the main get_episode_performance method."""

    @pytest.mark.asyncio
    async def test_episode_not_found_raises_404(self):
        """Verify HTTPException(404) when episode not found."""
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        service = EpisodePerformanceService(mock_session)

        with pytest.raises(HTTPException) as exc_info:
            await service._get_episode(999)

        assert exc_info.value.status_code == 404
        assert "999" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_collect_task_timing_data(self):
        """Verify task_queue query returns correct TaskTimingResponse list."""
        mock_session = AsyncMock()

        task1 = _make_mock_task(
            task_id=1,
            task_type="content_fetch",
            started_at=datetime(2026, 2, 3, 10, 0, 0, tzinfo=timezone.utc),
            completed_at=datetime(2026, 2, 3, 10, 1, 0, tzinfo=timezone.utc),
        )
        task2 = _make_mock_task(
            task_id=2,
            task_type="audio_generation",
            started_at=datetime(2026, 2, 3, 10, 1, 0, tzinfo=timezone.utc),
            completed_at=datetime(2026, 2, 3, 10, 7, 0, tzinfo=timezone.utc),
        )

        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [task1, task2]
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        service = EpisodePerformanceService(mock_session)
        tasks = await service._get_tasks(751)

        assert len(tasks) == 2
        assert tasks[0].task_type == "content_fetch"
        assert tasks[0].duration_secs == 60.0
        assert tasks[1].task_type == "audio_generation"
        assert tasks[1].duration_secs == 360.0

    @pytest.mark.asyncio
    async def test_collect_segment_timing_data(self):
        """Verify segment data aggregation with TTS jobs."""
        mock_session = AsyncMock()

        tts_job = _make_mock_tts_job(job_id=10, processing_time_seconds=4.2)
        segment = _make_mock_segment(
            segment_id=501,
            tts_jobs=[tts_job],
            sub_segments=[],
        )

        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [segment]
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        service = EpisodePerformanceService(mock_session)
        segments = await service._get_segments(751)

        assert len(segments) == 1
        assert segments[0].segment_id == 501
        assert segments[0].script_length == len("Hello, welcome to the show!")
        assert len(segments[0].tts_jobs) == 1
        assert segments[0].tts_jobs[0].duration_secs == 4.2

    @pytest.mark.asyncio
    async def test_handle_no_tasks_gracefully(self):
        """Verify empty task list returns zero totals."""
        mock_session = AsyncMock()

        # Mock episode fetch
        episode = _make_mock_episode(status="pending", completed_date=None)
        mock_episode_result = MagicMock()
        mock_episode_result.scalar_one_or_none.return_value = episode

        # Mock task fetch (empty)
        mock_task_result = MagicMock()
        mock_task_scalars = MagicMock()
        mock_task_scalars.all.return_value = []
        mock_task_result.scalars.return_value = mock_task_scalars

        # Mock segment fetch (empty)
        mock_seg_result = MagicMock()
        mock_seg_scalars = MagicMock()
        mock_seg_scalars.all.return_value = []
        mock_seg_result.scalars.return_value = mock_seg_scalars

        mock_session.execute.side_effect = [
            mock_episode_result,
            mock_task_result,
            mock_seg_result,
        ]

        service = EpisodePerformanceService(mock_session)
        result = await service.get_episode_performance(751)

        assert result.total_task_duration_secs == 0
        assert result.longest_task_type is None
        assert result.longest_task_duration_secs is None
        assert result.tasks == []
        assert result.segments == []


class TestMapTtsJob:
    """Tests for TTS job mapping."""

    def test_maps_tts_job_correctly(self):
        """Verify TTSJob model maps to TtsJobTimingResponse."""
        mock_session = AsyncMock()
        service = EpisodePerformanceService(mock_session)

        job = _make_mock_tts_job(
            job_id=42,
            tts_provider="f5",
            status="completed",
            processing_time_seconds=5.5,
        )
        result = service._map_tts_job(job)

        assert result.job_id == 42
        assert result.provider == "f5"
        assert result.status == "completed"
        assert result.duration_secs == 5.5


class TestMapSubSegment:
    """Tests for sub-segment mapping."""

    def test_maps_sub_segment_with_tts_jobs(self):
        """Verify EpisodeSubSegment maps to SubSegmentTimingResponse."""
        mock_session = AsyncMock()
        service = EpisodePerformanceService(mock_session)

        tts_job = _make_mock_tts_job(job_id=20)
        sub = _make_mock_sub_segment(
            sub_segment_id=301,
            tts_jobs=[tts_job],
        )
        result = service._map_sub_segment(sub)

        assert result.sub_segment_id == 301
        assert result.sub_segment_type == "article"
        assert len(result.tts_jobs) == 1


class TestMapSegment:
    """Tests for segment mapping."""

    def test_maps_segment_with_sub_segments(self):
        """Verify EpisodeSegment maps with sub-segments and TTS jobs."""
        mock_session = AsyncMock()
        service = EpisodePerformanceService(mock_session)

        tts_job = _make_mock_tts_job(job_id=30)
        sub_seg = _make_mock_sub_segment(sub_segment_id=401, tts_jobs=[tts_job])
        segment = _make_mock_segment(
            segment_id=601,
            segment_type="news",
            script_text="Breaking news today.",
            tts_jobs=[],
            sub_segments=[sub_seg],
        )
        result = service._map_segment(segment)

        assert result.segment_id == 601
        assert result.segment_type == "news"
        assert result.script_length == len("Breaking news today.")
        assert len(result.sub_segments) == 1
        assert len(result.sub_segments[0].tts_jobs) == 1

    def test_maps_segment_null_script(self):
        """Verify segment with None script_text returns None script_length."""
        mock_session = AsyncMock()
        service = EpisodePerformanceService(mock_session)

        segment = _make_mock_segment(script_text=None)
        result = service._map_segment(segment)

        assert result.script_length is None
