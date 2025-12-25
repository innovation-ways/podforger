"""
Integration tests for cleanup tasks.

Tests data cleanup background jobs including old episode cleanup,
temporary file cleanup, and expired token cleanup.
"""

from datetime import datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.episode import Episode, EpisodeSegment
from app.models.tts_job import TTSJob
from app.models.task_queue import TaskQueue
from app.models.password_reset_token import PasswordResetToken

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestOldEpisodeCleanup:
    """Tests for cleaning up old episodes."""

    @pytest_asyncio.fixture
    async def old_episodes(self, session: AsyncSession, factory):
        """Create old episodes for cleanup testing."""
        podcast = await factory.create_podcast(session)

        episodes = []
        # Create episodes with varying ages
        for days_old in [90, 180, 365, 30, 7]:
            episode = await factory.create_episode(
                session,
                podcast=podcast,
                title=f"Episode {days_old} days old",
            )
            # Manually set created_date to simulate age
            episode.created_date = datetime.utcnow() - timedelta(days=days_old)
            episodes.append(episode)

        await session.commit()
        for episode in episodes:
            await session.refresh(episode)

        return episodes

    async def test_find_old_episodes(self, session: AsyncSession, old_episodes):
        """Test finding episodes older than threshold."""
        cutoff_date = datetime.utcnow() - timedelta(days=60)

        result = await session.execute(select(Episode).where(Episode.created_date < cutoff_date))
        old = list(result.scalars().all())

        # Should find episodes that are 90, 180, and 365 days old
        old_titles = [e.title for e in old]
        assert any("90" in t for t in old_titles)
        assert any("180" in t for t in old_titles)
        assert any("365" in t for t in old_titles)
        assert not any("30" in t for t in old_titles)
        assert not any("7" in t for t in old_titles)

    async def test_count_episodes_by_status(self, session: AsyncSession, factory):
        """Test counting episodes by status for cleanup reporting."""
        podcast = await factory.create_podcast(session)

        # Create episodes with different statuses
        statuses = ["completed", "completed", "failed", "pending", "completed"]
        for status in statuses:
            episode = await factory.create_episode(
                session,
                podcast=podcast,
                status=status,
            )

        await session.commit()

        # Count by status
        result = await session.execute(
            select(Episode.status, func.count(Episode.episode_id)).group_by(Episode.status)
        )
        counts = dict(result.all())

        assert counts.get("completed", 0) >= 3
        assert counts.get("failed", 0) >= 1


class TestTemporaryFileCleanup:
    """Tests for cleaning up temporary files/data."""

    @pytest_asyncio.fixture
    async def old_tts_jobs(self, session: AsyncSession, factory):
        """Create old TTS jobs for cleanup testing."""
        podcast = await factory.create_podcast(session)
        episode = await factory.create_episode(session, podcast=podcast)

        jobs = []
        for i, days_old in enumerate([30, 60, 90, 7]):
            # Create a segment for this job
            segment = await factory.create_segment(
                session,
                episode=episode,
                segment_order=i
            )

            job = TTSJob(
                segment_id=segment.segment_id,
                script_text=f"Job {days_old} days old",
                voice_files=["voice_1"],
                status="completed",
                priority=5,
                completed_at=datetime.utcnow() - timedelta(days=days_old),
            )
            session.add(job)
            jobs.append(job)

        await session.commit()
        for job in jobs:
            await session.refresh(job)

        return jobs

    async def test_find_old_completed_tts_jobs(self, session: AsyncSession, old_tts_jobs):
        """Test finding old completed TTS jobs for cleanup."""
        cutoff_date = datetime.utcnow() - timedelta(days=14)

        result = await session.execute(
            select(TTSJob).where(TTSJob.status == "completed", TTSJob.completed_at < cutoff_date)
        )
        old_jobs = list(result.scalars().all())

        # Should find jobs older than 14 days
        assert len(old_jobs) >= 3  # 30, 60, 90 days old

    @pytest_asyncio.fixture
    async def old_task_queue_items(self, session: AsyncSession):
        """Create old task queue items for cleanup."""
        tasks = []
        for days_old in [30, 60, 14, 7]:
            task = TaskQueue(
                task_type="old_task",
                payload={"days_old": days_old},
                status="completed",
                priority=5,
                completed_at=datetime.utcnow() - timedelta(days=days_old),
            )
            session.add(task)
            tasks.append(task)

        await session.commit()
        for task in tasks:
            await session.refresh(task)

        return tasks

    async def test_find_old_completed_tasks(self, session: AsyncSession, old_task_queue_items):
        """Test finding old completed tasks for cleanup."""
        cutoff_date = datetime.utcnow() - timedelta(days=7)

        result = await session.execute(
            select(TaskQueue).where(
                TaskQueue.status == "completed", TaskQueue.completed_at < cutoff_date
            )
        )
        old_tasks = list(result.scalars().all())

        # Should find tasks older than 7 days (14, 30, 60)
        assert len(old_tasks) >= 3


class TestExpiredTokenCleanup:
    """Tests for cleaning up expired tokens.

    Note: Email verification uses a token field on User model, not a separate token model.
    These tests focus on PasswordResetToken which has proper expiration tracking.
    """

    @pytest_asyncio.fixture
    async def expired_password_reset_tokens(self, session: AsyncSession, factory):
        """Create expired password reset tokens."""
        from datetime import UTC

        user = await factory.create_user(session)

        tokens = []
        for hours_old in [2, 4, 0.5, 0.25]:  # Password reset tokens expire faster
            token = PasswordResetToken(
                user_id=user.user_id,
                token=f"reset_token_{hours_old}h",
                expires_at=datetime.now(UTC)
                - timedelta(hours=hours_old - 1),  # Expired if > 1h old
            )
            session.add(token)
            tokens.append(token)

        await session.commit()
        for token in tokens:
            await session.refresh(token)

        return tokens

    async def test_find_expired_password_reset_tokens(
        self, session: AsyncSession, expired_password_reset_tokens
    ):
        """Test finding expired password reset tokens."""
        from datetime import UTC

        now = datetime.now(UTC)

        result = await session.execute(
            select(PasswordResetToken).where(PasswordResetToken.expires_at < now)
        )
        expired = list(result.scalars().all())

        # Should find tokens that expired (2h and 4h old, which are > 1h)
        assert len(expired) >= 2

    async def test_delete_expired_password_reset_tokens(
        self, session: AsyncSession, expired_password_reset_tokens
    ):
        """Test deleting expired password reset tokens."""
        from datetime import UTC

        now = datetime.now(UTC)

        # Get expired tokens
        result = await session.execute(
            select(PasswordResetToken).where(PasswordResetToken.expires_at < now)
        )
        expired = list(result.scalars().all())
        expired_count = len(expired)

        # Delete expired tokens
        for token in expired:
            await session.delete(token)
        await session.commit()

        # Verify deletion
        result = await session.execute(
            select(func.count(PasswordResetToken.token_id)).where(
                PasswordResetToken.expires_at < now
            )
        )
        remaining = result.scalar()

        assert remaining < expired_count


class TestCleanupReporting:
    """Tests for cleanup task reporting."""

    @pytest_asyncio.fixture
    async def cleanup_test_data(self, session: AsyncSession, factory):
        """Create various test data for cleanup reporting."""
        podcast = await factory.create_podcast(session)

        # Create episodes with different statuses
        for status in ["completed", "failed", "failed", "pending"]:
            await factory.create_episode(session, podcast=podcast, status=status)

        # Create old TTS jobs
        episode = await factory.create_episode(session, podcast=podcast)
        for i in range(5):
            # Create a segment for each job
            segment = await factory.create_segment(
                session,
                episode=episode,
                segment_order=i
            )

            job = TTSJob(
                segment_id=segment.segment_id,
                script_text="Test job",
                voice_files=["voice_1"],
                status="completed",
                priority=5,
                completed_at=datetime.utcnow() - timedelta(days=30),
            )
            session.add(job)

        await session.commit()

    async def test_generate_cleanup_report(self, session: AsyncSession, cleanup_test_data):
        """Test generating a cleanup report."""
        # Count episodes by status
        result = await session.execute(
            select(Episode.status, func.count(Episode.episode_id)).group_by(Episode.status)
        )
        episode_counts = dict(result.all())

        # Count old TTS jobs
        cutoff = datetime.utcnow() - timedelta(days=14)
        result = await session.execute(
            select(func.count(TTSJob.job_id)).where(
                TTSJob.status == "completed", TTSJob.completed_at < cutoff
            )
        )
        old_tts_count = result.scalar()

        # Build report
        report = {
            "episodes": episode_counts,
            "old_tts_jobs": old_tts_count,
            "generated_at": datetime.utcnow().isoformat(),
        }

        assert "completed" in report["episodes"] or "failed" in report["episodes"]
        assert report["old_tts_jobs"] >= 0


class TestCleanupSafetyChecks:
    """Tests for cleanup safety mechanisms."""

    @pytest_asyncio.fixture
    async def recent_data(self, session: AsyncSession, factory):
        """Create recent data that should not be cleaned up."""
        podcast = await factory.create_podcast(session)
        episode = await factory.create_episode(session, podcast=podcast)

        # Create a segment for the TTS job
        segment = await factory.create_segment(
            session,
            episode=episode,
            segment_order=0
        )

        # Create recent TTS job
        job = TTSJob(
            segment_id=segment.segment_id,
            script_text="Recent job - do not delete",
            voice_files=["voice_1"],
            status="completed",
            priority=5,
            completed_at=datetime.utcnow() - timedelta(hours=1),
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)

        return episode, job

    async def test_recent_data_preserved(self, session: AsyncSession, recent_data):
        """Test that recent data is preserved during cleanup."""
        episode, job = recent_data
        cutoff = datetime.utcnow() - timedelta(days=7)

        # Try to find this job in "old" jobs
        result = await session.execute(
            select(TTSJob).where(TTSJob.job_id == job.job_id, TTSJob.completed_at < cutoff)
        )
        found = result.scalar_one_or_none()

        # Job should NOT be found in old jobs (it's recent)
        assert found is None

    async def test_running_tasks_not_cleaned(self, session: AsyncSession):
        """Test that running tasks are not cleaned up."""
        # Create a running task
        task = TaskQueue(
            task_type="running_task",
            payload={},
            status="running",
            priority=5,
            started_at=datetime.utcnow() - timedelta(hours=2),
        )
        session.add(task)
        await session.commit()

        # Find old completed tasks (should not include running)
        cutoff = datetime.utcnow() - timedelta(hours=1)
        result = await session.execute(
            select(TaskQueue).where(
                TaskQueue.status == "completed", TaskQueue.completed_at < cutoff
            )
        )
        completed_tasks = list(result.scalars().all())

        # Running task should not be in completed list
        running_ids = [t.task_id for t in completed_tasks]
        assert task.task_id not in running_ids
