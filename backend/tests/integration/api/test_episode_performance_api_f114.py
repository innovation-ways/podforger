"""
Integration tests for F114 Episode Performance API endpoint.

Tests use real database via Testcontainers to verify full API flow
including SQLAlchemy queries, JSONB filtering, and eager loading.
"""

from datetime import datetime, timezone

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.episode import Episode, EpisodeSegment
from app.models.episode_sub_segment import EpisodeSubSegment
from app.models.task_queue import TaskQueue
from app.models.tts_job import TTSJob

pytestmark = pytest.mark.integration


@pytest_asyncio.fixture
async def performance_test_data(session: AsyncSession, factory):
    """
    Create a complete episode with task_queue entries, segments, TTS jobs,
    and sub-segments for performance testing.
    """
    # Create podcast and episode
    podcast = await factory.create_podcast(session, title="Perf Test Podcast")
    episode = await factory.create_episode(
        session,
        podcast=podcast,
        episode_number=42,
        title="Perf Test Episode",
        status="completed",
    )
    # Set completed_date
    episode.completed_date = datetime(2026, 2, 3, 10, 12, 34, tzinfo=timezone.utc)
    episode.created_date = datetime(2026, 2, 3, 10, 0, 0, tzinfo=timezone.utc)
    await session.flush()

    # Create task_queue entries with episode_id in JSONB payload
    task1 = TaskQueue(
        task_type="episode_generation",
        task_payload={"episode_id": episode.episode_id, "podcast_id": podcast.podcast_id},
        status="completed",
        progress_percentage=100,
        started_at=datetime(2026, 2, 3, 10, 0, 5, tzinfo=timezone.utc),
        completed_at=datetime(2026, 2, 3, 10, 12, 30, tzinfo=timezone.utc),
    )
    session.add(task1)

    task2 = TaskQueue(
        task_type="audio_concatenation",
        task_payload={"episode_id": episode.episode_id},
        status="completed",
        progress_percentage=100,
        started_at=datetime(2026, 2, 3, 10, 12, 30, tzinfo=timezone.utc),
        completed_at=datetime(2026, 2, 3, 10, 12, 34, tzinfo=timezone.utc),
    )
    session.add(task2)

    # Create segment with TTS job
    segment1 = await factory.create_segment(
        session,
        episode=episode,
        segment_order=1,
        segment_type="intro",
        status="completed",
        audio_duration_seconds=12,
    )

    tts_job1 = TTSJob(
        segment_id=segment1.segment_id,
        script_text="Hello, welcome to the show!",
        voice_files=["voice_001.wav"],
        num_speakers=1,
        tts_provider="chatterbox",
        status="completed",
        started_at=datetime(2026, 2, 3, 10, 5, 0, tzinfo=timezone.utc),
        completed_at=datetime(2026, 2, 3, 10, 5, 4, tzinfo=timezone.utc),
        processing_time_seconds=4.2,
    )
    session.add(tts_job1)

    # Create news segment with sub-segments
    segment2 = await factory.create_segment(
        session,
        episode=episode,
        segment_order=2,
        segment_type="news",
        status="completed",
        audio_duration_seconds=45,
    )

    # Create sub-segment
    sub_seg = EpisodeSubSegment(
        segment_id=segment2.segment_id,
        sub_segment_order=1,
        sub_segment_type="article",
        script_text="Breaking: AI makes headlines today.",
        status="audio_generated",
        audio_duration_seconds=8.2,
    )
    session.add(sub_seg)
    await session.flush()
    await session.refresh(sub_seg)

    # TTS job for sub-segment
    tts_job2 = TTSJob(
        segment_id=segment2.segment_id,
        sub_segment_id=sub_seg.sub_segment_id,
        script_text="Breaking: AI makes headlines today.",
        voice_files=["voice_001.wav"],
        num_speakers=1,
        tts_provider="chatterbox",
        status="completed",
        started_at=datetime(2026, 2, 3, 10, 6, 0, tzinfo=timezone.utc),
        completed_at=datetime(2026, 2, 3, 10, 6, 3, tzinfo=timezone.utc),
        processing_time_seconds=3.1,
    )
    session.add(tts_job2)

    await session.flush()
    await session.refresh(episode)
    await session.refresh(task1)
    await session.refresh(task2)
    await session.refresh(segment1)
    await session.refresh(segment2)

    return {
        "podcast": podcast,
        "episode": episode,
        "tasks": [task1, task2],
        "segments": [segment1, segment2],
        "sub_segment": sub_seg,
        "tts_jobs": [tts_job1, tts_job2],
    }


@pytest.mark.asyncio
class TestEpisodePerformanceAPIIntegration:
    """Integration tests for GET /api/v1/admin/episodes/{episode_id}/performance."""

    async def test_get_episode_performance_authenticated_admin(
        self, async_client: AsyncClient, admin_headers: dict, performance_test_data
    ):
        """Full flow with real DB returns 200 and correct structure."""
        episode_id = performance_test_data["episode"].episode_id

        response = await async_client.get(
            f"/api/v1/admin/episodes/{episode_id}/performance",
            headers=admin_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["episodeId"] == episode_id
        assert data["episodeNumber"] == 42
        assert data["podcastTitle"] == "Perf Test Podcast"
        assert data["status"] == "completed"

    async def test_get_episode_performance_with_tasks(
        self, async_client: AsyncClient, admin_headers: dict, performance_test_data
    ):
        """Verify task data from task_queue is returned."""
        episode_id = performance_test_data["episode"].episode_id

        response = await async_client.get(
            f"/api/v1/admin/episodes/{episode_id}/performance",
            headers=admin_headers,
        )

        assert response.status_code == 200
        data = response.json()

        assert len(data["tasks"]) == 2
        task_types = [t["taskType"] for t in data["tasks"]]
        assert "episode_generation" in task_types
        assert "audio_concatenation" in task_types

        # Verify wall clock and duration sums
        assert data["wallClockSecs"] is not None
        assert data["wallClockSecs"] > 0
        assert data["totalTaskDurationSecs"] > 0

    async def test_get_episode_performance_with_segments_and_tts(
        self, async_client: AsyncClient, admin_headers: dict, performance_test_data
    ):
        """Verify segment + TTS data is returned."""
        episode_id = performance_test_data["episode"].episode_id

        response = await async_client.get(
            f"/api/v1/admin/episodes/{episode_id}/performance",
            headers=admin_headers,
        )

        assert response.status_code == 200
        data = response.json()

        assert len(data["segments"]) == 2

        # First segment (intro) should have TTS jobs
        intro_seg = next(s for s in data["segments"] if s["segmentType"] == "intro")
        assert intro_seg["segmentOrder"] == 1
        assert intro_seg["audioDurationSeconds"] == 12
        assert len(intro_seg["ttsJobs"]) >= 1
        assert intro_seg["ttsJobs"][0]["provider"] == "chatterbox"

    async def test_get_episode_performance_with_sub_segments(
        self, async_client: AsyncClient, admin_headers: dict, performance_test_data
    ):
        """Verify F111 sub-segment inclusion."""
        episode_id = performance_test_data["episode"].episode_id

        response = await async_client.get(
            f"/api/v1/admin/episodes/{episode_id}/performance",
            headers=admin_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # News segment should have sub-segments
        news_seg = next(s for s in data["segments"] if s["segmentType"] == "news")
        assert len(news_seg["subSegments"]) >= 1

        sub = news_seg["subSegments"][0]
        assert sub["subSegmentType"] == "article"
        assert sub["audioDurationSeconds"] == 8.2
        assert len(sub["ttsJobs"]) >= 1

    async def test_get_episode_performance_not_found(
        self, async_client: AsyncClient, admin_headers: dict
    ):
        """Verify 404 response for non-existent episode."""
        response = await async_client.get(
            "/api/v1/admin/episodes/999999/performance",
            headers=admin_headers,
        )

        assert response.status_code == 404

    async def test_get_episode_performance_unauthorized(self, async_client: AsyncClient):
        """Verify 401/403 without auth."""
        response = await async_client.get("/api/v1/admin/episodes/1/performance")

        assert response.status_code in (401, 403)

    async def test_get_episode_performance_non_admin(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        """Verify 403 for regular users."""
        response = await async_client.get(
            "/api/v1/admin/episodes/1/performance",
            headers=auth_headers,
        )

        assert response.status_code == 403
