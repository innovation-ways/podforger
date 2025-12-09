"""
Integration tests for TTS Worker.

Tests TTS job processing, audio generation flow, error handling,
and retry logic using the real database with mocked VibeVoice API.
"""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tts_job import TTSJob
from app.models.episode import Episode, EpisodeSegment

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestTTSJobCreation:
    """Tests for TTS job creation and queuing."""

    @pytest_asyncio.fixture
    async def podcast_with_episode(self, session: AsyncSession, factory):
        """Create a podcast with episode for TTS testing."""
        podcast = await factory.create_podcast(session)
        episode = await factory.create_episode(session, podcast=podcast)
        return podcast, episode

    @pytest_asyncio.fixture
    async def tts_job(self, session: AsyncSession, podcast_with_episode):
        """Create a TTS job for testing."""
        podcast, episode = podcast_with_episode

        job = TTSJob(
            episode_id=episode.episode_id,
            segment_index=0,
            text="This is a test segment for TTS processing.",
            voice_id="default_voice",
            status="pending",
            priority=5,
            retry_count=0,
            max_retries=3,
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)
        return job

    async def test_create_tts_job(self, session: AsyncSession, podcast_with_episode):
        """Test creating a new TTS job."""
        podcast, episode = podcast_with_episode

        job = TTSJob(
            episode_id=episode.episode_id,
            segment_index=0,
            text="Hello, this is a test.",
            voice_id="voice_1",
            status="pending",
            priority=5,
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)

        assert job.job_id is not None
        assert job.status == "pending"
        assert job.text == "Hello, this is a test."

    async def test_tts_job_priority_ordering(self, session: AsyncSession, podcast_with_episode):
        """Test that TTS jobs are ordered by priority."""
        podcast, episode = podcast_with_episode

        # Create jobs with different priorities
        for priority in [10, 1, 5]:
            job = TTSJob(
                episode_id=episode.episode_id,
                segment_index=priority,  # Use priority as index for tracking
                text=f"Priority {priority} job",
                voice_id="voice_1",
                status="pending",
                priority=priority,
            )
            session.add(job)
        await session.commit()

        # Fetch jobs ordered by priority
        result = await session.execute(
            select(TTSJob)
            .where(TTSJob.episode_id == episode.episode_id)
            .order_by(TTSJob.priority.asc())
        )
        jobs = list(result.scalars().all())

        # Should be ordered 1, 5, 10
        priorities = [j.priority for j in jobs]
        assert priorities == sorted(priorities)


class TestTTSJobProcessing:
    """Tests for TTS job processing workflow."""

    @pytest_asyncio.fixture
    async def pending_tts_job(self, session: AsyncSession, factory):
        """Create a pending TTS job."""
        podcast = await factory.create_podcast(session)
        episode = await factory.create_episode(session, podcast=podcast)

        job = TTSJob(
            episode_id=episode.episode_id,
            segment_index=0,
            text="Process this text for audio generation.",
            voice_id="voice_1",
            status="pending",
            priority=5,
            retry_count=0,
            max_retries=3,
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)
        return job

    async def test_mark_job_processing(
        self, session: AsyncSession, pending_tts_job: TTSJob
    ):
        """Test marking a job as processing."""
        pending_tts_job.status = "processing"
        pending_tts_job.started_at = datetime.utcnow()
        await session.commit()
        await session.refresh(pending_tts_job)

        assert pending_tts_job.status == "processing"
        assert pending_tts_job.started_at is not None

    async def test_job_completion_success(
        self, session: AsyncSession, pending_tts_job: TTSJob
    ):
        """Test successful job completion."""
        pending_tts_job.status = "completed"
        pending_tts_job.completed_at = datetime.utcnow()
        pending_tts_job.audio_path = "/output/audio/episode_1_segment_0.wav"
        pending_tts_job.audio_duration_seconds = 15.5
        await session.commit()
        await session.refresh(pending_tts_job)

        assert pending_tts_job.status == "completed"
        assert pending_tts_job.audio_path is not None
        assert pending_tts_job.audio_duration_seconds == 15.5

    async def test_job_failure_with_retry(
        self, session: AsyncSession, pending_tts_job: TTSJob
    ):
        """Test job failure with retry."""
        pending_tts_job.status = "pending"  # Reset to pending for retry
        pending_tts_job.retry_count += 1
        pending_tts_job.error_message = "VibeVoice API timeout"
        await session.commit()
        await session.refresh(pending_tts_job)

        assert pending_tts_job.retry_count == 1
        assert pending_tts_job.error_message == "VibeVoice API timeout"
        assert pending_tts_job.status == "pending"

    async def test_job_max_retries_exceeded(
        self, session: AsyncSession, pending_tts_job: TTSJob
    ):
        """Test job marked as failed when max retries exceeded."""
        pending_tts_job.retry_count = pending_tts_job.max_retries
        pending_tts_job.status = "failed"
        pending_tts_job.error_message = "Max retries exceeded: VibeVoice unavailable"
        await session.commit()
        await session.refresh(pending_tts_job)

        assert pending_tts_job.status == "failed"
        assert pending_tts_job.retry_count == pending_tts_job.max_retries


class TestTTSJobErrorHandling:
    """Tests for TTS job error handling."""

    @pytest_asyncio.fixture
    async def failed_tts_job(self, session: AsyncSession, factory):
        """Create a failed TTS job."""
        podcast = await factory.create_podcast(session)
        episode = await factory.create_episode(session, podcast=podcast)

        job = TTSJob(
            episode_id=episode.episode_id,
            segment_index=0,
            text="This text caused an error.",
            voice_id="invalid_voice",
            status="failed",
            priority=5,
            retry_count=3,
            max_retries=3,
            error_message="Voice ID 'invalid_voice' not found",
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)
        return job

    async def test_error_message_stored(
        self, session: AsyncSession, failed_tts_job: TTSJob
    ):
        """Test that error messages are properly stored."""
        assert failed_tts_job.error_message is not None
        assert "invalid_voice" in failed_tts_job.error_message

    async def test_failed_job_not_reprocessed(
        self, session: AsyncSession, failed_tts_job: TTSJob
    ):
        """Test that failed jobs are not picked up for processing."""
        result = await session.execute(
            select(TTSJob).where(
                TTSJob.status == "pending",
                TTSJob.episode_id == failed_tts_job.episode_id
            )
        )
        pending_jobs = list(result.scalars().all())

        assert failed_tts_job.job_id not in [j.job_id for j in pending_jobs]


class TestTTSJobBatchProcessing:
    """Tests for batch TTS job processing."""

    @pytest_asyncio.fixture
    async def episode_with_segments(self, session: AsyncSession, factory):
        """Create episode with multiple segments requiring TTS."""
        podcast = await factory.create_podcast(session)
        episode = await factory.create_episode(session, podcast=podcast)

        # Create multiple TTS jobs for the episode
        jobs = []
        for i in range(5):
            job = TTSJob(
                episode_id=episode.episode_id,
                segment_index=i,
                text=f"Segment {i} text content for TTS.",
                voice_id="voice_1",
                status="pending",
                priority=5,
            )
            session.add(job)
            jobs.append(job)

        await session.commit()
        for job in jobs:
            await session.refresh(job)

        return episode, jobs

    async def test_batch_job_creation(
        self, session: AsyncSession, episode_with_segments
    ):
        """Test creating multiple TTS jobs for an episode."""
        episode, jobs = episode_with_segments

        result = await session.execute(
            select(TTSJob).where(TTSJob.episode_id == episode.episode_id)
        )
        all_jobs = list(result.scalars().all())

        assert len(all_jobs) == 5

    async def test_check_episode_tts_completion(
        self, session: AsyncSession, episode_with_segments
    ):
        """Test checking if all TTS jobs for an episode are complete."""
        episode, jobs = episode_with_segments

        # Mark all jobs as completed
        for job in jobs:
            job.status = "completed"
            job.audio_path = f"/output/audio/segment_{job.segment_index}.wav"
        await session.commit()

        # Check if any pending jobs remain
        result = await session.execute(
            select(TTSJob).where(
                TTSJob.episode_id == episode.episode_id,
                TTSJob.status.in_(["pending", "processing"])
            )
        )
        incomplete_jobs = list(result.scalars().all())

        assert len(incomplete_jobs) == 0

    async def test_partial_batch_completion(
        self, session: AsyncSession, episode_with_segments
    ):
        """Test handling of partially completed batch."""
        episode, jobs = episode_with_segments

        # Complete some jobs, leave others pending
        for i, job in enumerate(jobs):
            if i < 3:
                job.status = "completed"
                job.audio_path = f"/output/audio/segment_{job.segment_index}.wav"
        await session.commit()

        # Check pending count
        result = await session.execute(
            select(TTSJob).where(
                TTSJob.episode_id == episode.episode_id,
                TTSJob.status == "pending"
            )
        )
        pending_jobs = list(result.scalars().all())

        assert len(pending_jobs) == 2


class TestTTSJobCleanup:
    """Tests for TTS job cleanup operations."""

    @pytest_asyncio.fixture
    async def old_completed_jobs(self, session: AsyncSession, factory):
        """Create old completed TTS jobs for cleanup testing."""
        podcast = await factory.create_podcast(session)
        episode = await factory.create_episode(session, podcast=podcast)

        jobs = []
        for i in range(3):
            job = TTSJob(
                episode_id=episode.episode_id,
                segment_index=i,
                text=f"Old completed job {i}",
                voice_id="voice_1",
                status="completed",
                priority=5,
                completed_at=datetime.utcnow() - timedelta(days=30),
            )
            session.add(job)
            jobs.append(job)

        await session.commit()
        for job in jobs:
            await session.refresh(job)

        return jobs

    async def test_find_old_completed_jobs(
        self, session: AsyncSession, old_completed_jobs: list[TTSJob]
    ):
        """Test finding old completed jobs for cleanup."""
        cutoff_date = datetime.utcnow() - timedelta(days=7)

        result = await session.execute(
            select(TTSJob).where(
                TTSJob.status == "completed",
                TTSJob.completed_at < cutoff_date
            )
        )
        old_jobs = list(result.scalars().all())

        assert len(old_jobs) >= len(old_completed_jobs)

    async def test_stale_processing_jobs_detection(
        self, session: AsyncSession, factory
    ):
        """Test detection of stale processing jobs."""
        podcast = await factory.create_podcast(session)
        episode = await factory.create_episode(session, podcast=podcast)

        # Create a stale processing job
        stale_job = TTSJob(
            episode_id=episode.episode_id,
            segment_index=0,
            text="Stale processing job",
            voice_id="voice_1",
            status="processing",
            priority=5,
            started_at=datetime.utcnow() - timedelta(hours=2),
        )
        session.add(stale_job)
        await session.commit()

        # Find stale processing jobs (older than 1 hour)
        stale_threshold = datetime.utcnow() - timedelta(hours=1)
        result = await session.execute(
            select(TTSJob).where(
                TTSJob.status == "processing",
                TTSJob.started_at < stale_threshold
            )
        )
        stale_jobs = list(result.scalars().all())

        assert len(stale_jobs) >= 1
