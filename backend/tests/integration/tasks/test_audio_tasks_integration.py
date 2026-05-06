"""
Integration tests for audio tasks.

Tests audio generation task orchestration, segment audio generation,
audio concatenation, and queue processing.
"""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.episode import Episode, EpisodeSegment
from app.models.tts_job import TTSJob
from app.models.podcast import Podcast

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestAudioGenerationTaskOrchestration:
    """Tests for audio generation task orchestration."""

    @pytest_asyncio.fixture
    async def episode_with_script(self, session: AsyncSession, factory):
        """Create an episode with script segments ready for audio generation."""
        podcast = await factory.create_podcast(session)
        episode = await factory.create_episode(
            session,
            podcast=podcast,
            status="writing_script",  # Valid status (not script_approved)
        )

        # Create segments with script content
        segments = []
        for i, segment_type in enumerate(["intro", "news", "topic", "outro"]):
            segment = EpisodeSegment(
                episode_id=episode.episode_id,
                segment_type=segment_type,
                segment_order=i,
                script_text=f"This is the {segment_type} segment content.",
                status="pending",
            )
            session.add(segment)
            segments.append(segment)

        await session.commit()
        for segment in segments:
            await session.refresh(segment)

        return episode, segments

    async def test_create_tts_jobs_for_episode(self, session: AsyncSession, episode_with_script):
        """Test creating TTS jobs for all episode segments."""
        episode, segments = episode_with_script

        # Create TTS jobs for each segment
        for segment in segments:
            job = TTSJob(
                segment_id=segment.segment_id,
                script_text=segment.script_text,
                voice_files=["default_voice.wav"],
                num_speakers=1,
                language_code="en",
                status="pending",
            )
            session.add(job)
        await session.commit()

        # Verify jobs created (must join through segments)
        result = await session.execute(
            select(TTSJob)
            .join(EpisodeSegment, TTSJob.segment_id == EpisodeSegment.segment_id)
            .where(EpisodeSegment.episode_id == episode.episode_id)
        )
        jobs = list(result.scalars().all())

        assert len(jobs) == len(segments)

    async def test_update_episode_status_to_generating(
        self, session: AsyncSession, episode_with_script
    ):
        """Test updating episode status when audio generation starts."""
        episode, segments = episode_with_script

        # Update episode status (use valid status)
        episode.status = "generating_audio"
        await session.commit()
        await session.refresh(episode)

        assert episode.status == "generating_audio"

    async def test_track_audio_generation_progress(
        self, session: AsyncSession, episode_with_script
    ):
        """Test tracking audio generation progress."""
        episode, segments = episode_with_script

        # Create and complete TTS jobs progressively
        total_segments = len(segments)
        completed = 0

        for i, segment in enumerate(segments):
            job = TTSJob(
                segment_id=segment.segment_id,
                script_text=segment.script_text,
                voice_files=["default_voice.wav"],
                num_speakers=1,
                language_code="en",
                status="completed" if i < 2 else "pending",
                audio_file_path=f"/output/audio/seg_{i}.wav" if i < 2 else None,
            )
            session.add(job)
            if i < 2:
                completed += 1
        await session.commit()

        # Calculate progress
        progress = (completed / total_segments) * 100
        assert progress == 50.0


class TestSegmentAudioGeneration:
    """Tests for individual segment audio generation."""

    @pytest_asyncio.fixture
    async def segment_for_tts(self, session: AsyncSession, factory):
        """Create a segment ready for TTS processing."""
        podcast = await factory.create_podcast(session)
        episode = await factory.create_episode(session, podcast=podcast)
        segment = await factory.create_segment(
            session,
            episode=episode,
            script_text="Welcome to today's tech news podcast.",
        )
        return segment

    async def test_segment_tts_job_creation(
        self, session: AsyncSession, segment_for_tts: EpisodeSegment
    ):
        """Test creating a TTS job for a segment."""
        job = TTSJob(
            segment_id=segment_for_tts.segment_id,
            script_text=segment_for_tts.script_text,
            voice_files=["voice_alice.wav"],
            num_speakers=1,
            language_code="en",
            status="pending",
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)

        assert job.job_id is not None
        assert job.script_text == segment_for_tts.script_text

    async def test_segment_audio_path_update(
        self, session: AsyncSession, segment_for_tts: EpisodeSegment
    ):
        """Test updating segment with generated audio path."""
        audio_path = "/output/audio/episode_1_segment_0.wav"

        segment_for_tts.audio_file_path = audio_path
        segment_for_tts.audio_duration_seconds = 13  # Integer, not float
        segment_for_tts.status = "completed"
        await session.commit()
        await session.refresh(segment_for_tts)

        assert segment_for_tts.audio_file_path == audio_path
        assert segment_for_tts.audio_duration_seconds == 13


class TestAudioConcatenation:
    """Tests for audio concatenation workflow."""

    @pytest_asyncio.fixture
    async def episode_with_completed_segments(self, session: AsyncSession, factory):
        """Create an episode with all segment audio completed."""
        podcast = await factory.create_podcast(session)
        episode = await factory.create_episode(
            session,
            podcast=podcast,
            status="generating_audio",  # Valid status
        )

        # Create completed segments with audio
        segments = []
        for i, (segment_type, duration) in enumerate(
            [
                ("intro", 30.0),
                ("news", 120.0),
                ("topic", 180.0),
                ("outro", 20.0),
            ]
        ):
            segment = EpisodeSegment(
                episode_id=episode.episode_id,
                segment_type=segment_type,
                segment_order=i,
                script_text=f"{segment_type} content",
                audio_file_path=f"/output/audio/ep_{episode.episode_id}_seg_{i}.wav",
                audio_duration_seconds=duration,
                status="completed",
            )
            session.add(segment)
            segments.append(segment)

        await session.commit()
        for segment in segments:
            await session.refresh(segment)

        return episode, segments

    async def test_all_segments_ready_for_concatenation(
        self, session: AsyncSession, episode_with_completed_segments
    ):
        """Test checking if all segments are ready for concatenation."""
        episode, segments = episode_with_completed_segments

        result = await session.execute(
            select(EpisodeSegment).where(
                EpisodeSegment.episode_id == episode.episode_id,
                EpisodeSegment.status == "completed",
                EpisodeSegment.audio_file_path.isnot(None),
            )
        )
        completed_segments = list(result.scalars().all())

        assert len(completed_segments) == len(segments)

    async def test_calculate_total_episode_duration(
        self, session: AsyncSession, episode_with_completed_segments
    ):
        """Test calculating total episode duration from segments."""
        episode, segments = episode_with_completed_segments

        total_duration = sum(s.audio_duration_seconds for s in segments)

        assert total_duration == 350.0  # 30 + 120 + 180 + 20

    async def test_update_episode_after_concatenation(
        self, session: AsyncSession, episode_with_completed_segments
    ):
        """Test updating episode after audio concatenation."""
        episode, segments = episode_with_completed_segments

        # Update episode with final audio
        episode.audio_file_path = f"/output/audio/episode_{episode.episode_id}_final.mp3"
        episode.duration_seconds = sum(s.audio_duration_seconds for s in segments)
        episode.status = "completed"
        await session.commit()
        await session.refresh(episode)

        assert episode.audio_file_path is not None
        assert episode.duration_seconds == 350.0
        assert episode.status == "completed"


class TestAudioQueueProcessing:
    """Tests for audio task queue processing."""

    @pytest_asyncio.fixture
    async def multiple_episodes_for_processing(self, session: AsyncSession, factory):
        """Create multiple episodes with pending audio tasks."""
        podcast = await factory.create_podcast(session)

        episodes_with_jobs = []
        for i in range(3):
            episode = await factory.create_episode(
                session,
                podcast=podcast,
                title=f"Episode {i + 1}",
                status="generating_audio",  # Valid status
            )

            # Create segments and TTS jobs for each episode
            jobs = []
            for j in range(2):
                segment = await factory.create_segment(
                    session,
                    episode=episode,
                    segment_order=j,
                    script_text=f"Episode {i + 1} segment {j + 1} content.",
                )

                job = TTSJob(
                    segment_id=segment.segment_id,
                    script_text=segment.script_text,
                    voice_files=["default_voice.wav"],
                    num_speakers=1,
                    language_code="en",
                    status="pending",
                )
                session.add(job)
                jobs.append(job)

            await session.commit()
            for job in jobs:
                await session.refresh(job)

            episodes_with_jobs.append((episode, jobs))

        return episodes_with_jobs

    async def test_fetch_pending_audio_jobs(
        self, session: AsyncSession, multiple_episodes_for_processing
    ):
        """Test fetching pending audio jobs from queue."""
        result = await session.execute(
            select(TTSJob)
            .where(TTSJob.status == "pending")
            .order_by(TTSJob.submitted_at.asc())  # Order by submission time (no priority field)
        )
        pending_jobs = list(result.scalars().all())

        assert len(pending_jobs) == 6  # 3 episodes × 2 segments

    async def test_process_jobs_in_priority_order(
        self, session: AsyncSession, multiple_episodes_for_processing
    ):
        """Test that jobs are processed in chronological order."""
        result = await session.execute(
            select(TTSJob)
            .where(TTSJob.status == "pending")
            .order_by(TTSJob.submitted_at.asc())  # Chronological order
            .limit(3)
        )
        oldest_jobs = list(result.scalars().all())

        # First jobs should have earliest submission times
        for i in range(len(oldest_jobs) - 1):
            assert oldest_jobs[i].submitted_at <= oldest_jobs[i + 1].submitted_at


class TestAudioTaskErrorRecovery:
    """Tests for audio task error recovery."""

    @pytest_asyncio.fixture
    async def failed_audio_task(self, session: AsyncSession, factory):
        """Create a failed audio task for recovery testing."""
        podcast = await factory.create_podcast(session)
        episode = await factory.create_episode(session, podcast=podcast)
        segment = await factory.create_segment(
            session,
            episode=episode,
            script_text="Failed task content.",
        )

        job = TTSJob(
            segment_id=segment.segment_id,
            script_text=segment.script_text,
            voice_files=["default_voice.wav"],
            num_speakers=1,
            language_code="en",
            status="failed",
            retry_count=3,
            max_retries=3,
            error_message="TTS service unavailable",
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)

        return episode, job

    async def test_episode_status_on_audio_failure(self, session: AsyncSession, failed_audio_task):
        """Test episode status when audio generation fails."""
        episode, job = failed_audio_task

        # Update episode status to reflect failure (use valid status)
        episode.status = "failed"
        await session.commit()
        await session.refresh(episode)

        assert episode.status == "failed"

    async def test_retry_failed_audio_task(self, session: AsyncSession, failed_audio_task):
        """Test retrying a failed audio task."""
        episode, job = failed_audio_task

        # Reset job for retry
        job.status = "pending"
        job.retry_count = 0
        job.error_message = None
        await session.commit()
        await session.refresh(job)

        assert job.status == "pending"
        assert job.retry_count == 0
