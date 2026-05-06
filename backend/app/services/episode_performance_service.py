"""
Episode Performance Service (F114).

Collects and assembles episode generation performance data from existing tables:
- task_queue: Pipeline task timing
- episode_segments: Segment breakdown
- episode_sub_segments: F111 sub-segment details
- tts_jobs: TTS provider timing

No database schema changes required.
"""

from datetime import UTC, datetime
from typing import Any

import structlog
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.episode import Episode, EpisodeSegment
from app.models.episode_sub_segment import EpisodeSubSegment
from app.models.task_queue import TaskQueue
from app.schemas.admin.episode_performance import (
    EpisodePerformanceResponse,
    SegmentTimingResponse,
    SubSegmentTimingResponse,
    TaskTimingResponse,
    TtsJobTimingResponse,
)

logger = structlog.get_logger(__name__)


class EpisodePerformanceService:
    """Service for collecting episode generation performance data."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_episode_performance(self, episode_id: int) -> EpisodePerformanceResponse:
        """
        Collect and assemble performance data for an episode.

        Queries:
        1. Episode + podcast (for metadata)
        2. task_queue (for pipeline timing)
        3. episode_segments + tts_jobs + sub_segments (for audio breakdown)

        Returns assembled EpisodePerformanceResponse.

        Raises:
            HTTPException(404) if episode not found.
        """
        episode = await self._get_episode(episode_id)
        tasks = await self._get_tasks(episode_id)
        segments = await self._get_segments(episode_id)

        wall_clock = self._compute_wall_clock(episode)
        total_duration = sum(t.duration_secs or 0 for t in tasks)
        longest_type, longest_duration = self._find_longest_task(tasks)

        return EpisodePerformanceResponse(
            episode_id=episode.episode_id,
            episode_number=episode.episode_number,
            podcast_id=episode.podcast_id,
            podcast_title=episode.podcast.title,
            title=episode.title,
            status=episode.status,
            created_at=episode.created_date,
            completed_at=episode.completed_date,
            wall_clock_secs=wall_clock,
            total_task_duration_secs=total_duration,
            longest_task_type=longest_type,
            longest_task_duration_secs=longest_duration,
            tasks=tasks,
            segments=segments,
        )

    async def _get_episode(self, episode_id: int) -> Episode:
        """Fetch episode with podcast relationship."""
        result = await self.session.execute(
            select(Episode)
            .options(selectinload(Episode.podcast))
            .where(Episode.episode_id == episode_id)
        )
        episode = result.scalar_one_or_none()
        if not episode:
            raise HTTPException(status_code=404, detail=f"Episode {episode_id} not found")
        return episode

    async def _get_tasks(self, episode_id: int) -> list[TaskTimingResponse]:
        """Query task_queue by episode_id in JSONB payload."""
        result = await self.session.execute(
            select(TaskQueue)
            .where(TaskQueue.task_payload["episode_id"].as_string() == str(episode_id))
            .order_by(TaskQueue.task_id)
        )
        tasks = result.scalars().all()
        return [
            TaskTimingResponse(
                task_id=t.task_id,
                task_type=t.task_type,
                status=t.status,
                started_at=t.started_at,
                completed_at=t.completed_at,
                duration_secs=t.duration_seconds,
                progress_percent=t.progress_percentage,
                error_message=t.error_message,
            )
            for t in tasks
        ]

    async def _get_segments(self, episode_id: int) -> list[SegmentTimingResponse]:
        """Query episode_segments with eager-loaded tts_jobs and sub_segments."""
        result = await self.session.execute(
            select(EpisodeSegment)
            .where(EpisodeSegment.episode_id == episode_id)
            .options(
                selectinload(EpisodeSegment.tts_jobs),
                selectinload(EpisodeSegment.sub_segments).selectinload(EpisodeSubSegment.tts_jobs),
            )
            .order_by(EpisodeSegment.segment_order)
        )
        segments = result.scalars().all()
        return [self._map_segment(seg) for seg in segments]

    def _map_tts_job(self, job: Any) -> TtsJobTimingResponse:
        """Map a TTSJob model to TtsJobTimingResponse."""
        return TtsJobTimingResponse(
            job_id=job.job_id,
            provider=job.tts_provider,
            status=job.status,
            started_at=job.started_at,
            completed_at=job.completed_at,
            duration_secs=job.processing_time_seconds,
            error_message=job.error_message,
        )

    def _map_sub_segment(self, sub_seg: Any) -> SubSegmentTimingResponse:
        """Map an EpisodeSubSegment model to SubSegmentTimingResponse."""
        return SubSegmentTimingResponse(
            sub_segment_id=sub_seg.sub_segment_id,
            sub_segment_order=sub_seg.sub_segment_order,
            sub_segment_type=sub_seg.sub_segment_type,
            status=sub_seg.status,
            audio_duration_seconds=sub_seg.audio_duration_seconds,
            tts_jobs=[self._map_tts_job(j) for j in sub_seg.tts_jobs],
        )

    def _map_segment(self, seg: EpisodeSegment) -> SegmentTimingResponse:
        """Map an EpisodeSegment model to SegmentTimingResponse."""
        return SegmentTimingResponse(
            segment_id=seg.segment_id,
            segment_order=seg.segment_order,
            segment_type=seg.segment_type,
            status=seg.status,
            script_length=len(seg.script_text) if seg.script_text else None,
            audio_duration_seconds=seg.audio_duration_seconds,
            created_at=seg.created_date,
            tts_jobs=[self._map_tts_job(j) for j in seg.tts_jobs],
            sub_segments=[self._map_sub_segment(ss) for ss in seg.sub_segments],
        )

    @staticmethod
    def _compute_wall_clock(episode: Episode) -> float | None:
        """Compute wall clock time in seconds from episode timestamps."""
        if episode.created_date and episode.completed_date:
            delta = episode.completed_date - episode.created_date
            return delta.total_seconds()
        if episode.created_date and episode.status not in ("completed", "failed"):
            delta = datetime.now(UTC) - episode.created_date
            return delta.total_seconds()
        return None

    @staticmethod
    def _find_longest_task(
        tasks: list[TaskTimingResponse],
    ) -> tuple[str | None, float | None]:
        """Find the task with the longest duration."""
        if not tasks:
            return None, None

        longest = max(
            tasks,
            key=lambda t: t.duration_secs if t.duration_secs is not None else 0,
        )
        if longest.duration_secs is None or longest.duration_secs == 0:
            return None, None
        return longest.task_type, longest.duration_secs
