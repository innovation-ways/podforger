"""
Integration tests for Parallel TTS Service (F111).

Tests parallel TTS job processing with real database interactions.
"""

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.episode import Episode, EpisodeSegment
from app.models.episode_sub_segment import EpisodeSubSegment, SubSegmentStatus, SubSegmentType
from app.models.podcast import Podcast
from app.models.tts_job import TTSJob
from app.models.user import User
from app.services.parallel_tts_service import ParallelTTSService
from app.services.sub_segment_service import SubSegmentService


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession, factory) -> User:
    """Create test user for podcast ownership."""
    return await factory.create_user(db_session)


@pytest_asyncio.fixture
async def test_podcast(db_session: AsyncSession, test_user: User, factory) -> Podcast:
    """Create test podcast."""
    return await factory.create_podcast(
        db_session,
        user=test_user,
        title="Parallel TTS Test Podcast",
        description="Test podcast for F111",
    )


@pytest_asyncio.fixture
async def test_episode(db_session: AsyncSession, test_podcast: Podcast, factory) -> Episode:
    """Create test episode."""
    return await factory.create_episode(
        db_session,
        podcast=test_podcast,
        title="Test Episode",
        status="pending",
    )


@pytest_asyncio.fixture
async def test_segments(db_session: AsyncSession, test_episode: Episode) -> list[EpisodeSegment]:
    """Create test segments."""
    segments = []
    for i in range(3):
        segment = EpisodeSegment(
            episode_id=test_episode.episode_id,
            segment_order=i,
            segment_type="topic" if i > 0 else "intro",
            script_text=f"Test script content for segment {i}",
            status="pending",
            participating_casters=[1],
        )
        db_session.add(segment)
        segments.append(segment)

    await db_session.commit()
    for seg in segments:
        await db_session.refresh(seg)
    return segments


class TestEpisodeSubSegmentModel:
    """Integration tests for EpisodeSubSegment model."""

    @pytest.mark.asyncio
    async def test_create_sub_segment_in_database(
        self, db_session: AsyncSession, test_segments: list[EpisodeSegment]
    ):
        """Create and persist sub-segment in database."""
        segment = test_segments[0]

        sub_segment = EpisodeSubSegment(
            segment_id=segment.segment_id,
            sub_segment_order=0,
            sub_segment_type=SubSegmentType.ARTICLE.value,
            script_text="Test article content",
            status=SubSegmentStatus.PENDING.value,
        )

        db_session.add(sub_segment)
        await db_session.commit()
        await db_session.refresh(sub_segment)

        assert sub_segment.sub_segment_id is not None
        assert sub_segment.segment_id == segment.segment_id
        assert sub_segment.created_at is not None

    @pytest.mark.asyncio
    async def test_sub_segment_unique_order_constraint(
        self, db_session: AsyncSession, test_segments: list[EpisodeSegment]
    ):
        """Unique constraint on (segment_id, sub_segment_order)."""
        segment = test_segments[0]

        # Create first sub-segment
        sub1 = EpisodeSubSegment(
            segment_id=segment.segment_id,
            sub_segment_order=0,
            sub_segment_type=SubSegmentType.ARTICLE.value,
            script_text="First article",
        )
        db_session.add(sub1)
        await db_session.commit()

        # Try to create second with same order - should fail
        sub2 = EpisodeSubSegment(
            segment_id=segment.segment_id,
            sub_segment_order=0,  # Same order
            sub_segment_type=SubSegmentType.ARTICLE.value,
            script_text="Second article",
        )
        db_session.add(sub2)

        with pytest.raises(Exception):  # IntegrityError expected
            await db_session.commit()

    @pytest.mark.asyncio
    async def test_sub_segment_cascade_delete(
        self, db_session: AsyncSession, test_segments: list[EpisodeSegment]
    ):
        """Sub-segments deleted when parent segment deleted."""
        segment = test_segments[0]

        # Create sub-segments
        for i in range(3):
            sub = EpisodeSubSegment(
                segment_id=segment.segment_id,
                sub_segment_order=i,
                sub_segment_type=SubSegmentType.ARTICLE.value,
                script_text=f"Article {i}",
            )
            db_session.add(sub)

        await db_session.commit()

        # Verify sub-segments exist
        result = await db_session.execute(
            text("SELECT COUNT(*) FROM episode_sub_segments WHERE segment_id = :sid"),
            {"sid": segment.segment_id},
        )
        count_before = result.scalar()
        assert count_before == 3

        # Delete parent segment
        await db_session.delete(segment)
        await db_session.commit()

        # Verify sub-segments are gone
        result = await db_session.execute(
            text("SELECT COUNT(*) FROM episode_sub_segments WHERE segment_id = :sid"),
            {"sid": segment.segment_id},
        )
        count_after = result.scalar()
        assert count_after == 0


class TestTTSJobSubSegmentRelationship:
    """Integration tests for TTSJob sub_segment_id relationship."""

    @pytest.mark.asyncio
    async def test_tts_job_with_sub_segment_id(
        self, db_session: AsyncSession, test_segments: list[EpisodeSegment]
    ):
        """Create TTS job with sub_segment_id reference."""
        segment = test_segments[0]

        # Create sub-segment
        sub_segment = EpisodeSubSegment(
            segment_id=segment.segment_id,
            sub_segment_order=0,
            sub_segment_type=SubSegmentType.ARTICLE.value,
            script_text="Article content",
        )
        db_session.add(sub_segment)
        await db_session.commit()
        await db_session.refresh(sub_segment)

        # Create TTS job with sub_segment_id
        tts_job = TTSJob(
            segment_id=segment.segment_id,
            sub_segment_id=sub_segment.sub_segment_id,
            script_text="Article content",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language_code="en",
            status="pending",
        )
        db_session.add(tts_job)
        await db_session.commit()
        await db_session.refresh(tts_job)

        assert tts_job.sub_segment_id == sub_segment.sub_segment_id

    @pytest.mark.asyncio
    async def test_tts_job_without_sub_segment_id(
        self, db_session: AsyncSession, test_segments: list[EpisodeSegment]
    ):
        """TTS job works without sub_segment_id (backward compatible)."""
        segment = test_segments[0]

        tts_job = TTSJob(
            segment_id=segment.segment_id,
            sub_segment_id=None,  # No sub-segment
            script_text="Full segment content",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language_code="en",
            status="pending",
        )
        db_session.add(tts_job)
        await db_session.commit()
        await db_session.refresh(tts_job)

        assert tts_job.sub_segment_id is None
        assert tts_job.job_id is not None

    @pytest.mark.asyncio
    async def test_tts_job_cascade_delete_from_sub_segment(
        self, db_session: AsyncSession, test_segments: list[EpisodeSegment]
    ):
        """TTS job deleted when sub-segment deleted."""
        segment = test_segments[0]

        # Create sub-segment
        sub_segment = EpisodeSubSegment(
            segment_id=segment.segment_id,
            sub_segment_order=0,
            sub_segment_type=SubSegmentType.ARTICLE.value,
            script_text="Article",
        )
        db_session.add(sub_segment)
        await db_session.commit()
        await db_session.refresh(sub_segment)

        # Create TTS job referencing sub-segment
        tts_job = TTSJob(
            segment_id=segment.segment_id,
            sub_segment_id=sub_segment.sub_segment_id,
            script_text="Article",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language_code="en",
        )
        db_session.add(tts_job)
        await db_session.commit()

        job_id = tts_job.job_id

        # Delete sub-segment
        await db_session.delete(sub_segment)
        await db_session.commit()

        # Verify TTS job is deleted
        result = await db_session.execute(
            text("SELECT COUNT(*) FROM tts_jobs WHERE job_id = :jid"),
            {"jid": job_id},
        )
        count = result.scalar()
        assert count == 0


class TestSubSegmentServiceIntegration:
    """Integration tests for SubSegmentService."""

    @pytest.mark.asyncio
    async def test_create_news_sub_segments(self, db_session: AsyncSession, test_episode: Episode):
        """Create sub-segments from news segment."""
        # Create news segment
        news_segment = EpisodeSegment(
            episode_id=test_episode.episode_id,
            segment_order=0,
            segment_type="news",
            script_text="""[INTRO]
Welcome to today's news!

[ARTICLE_1]
First story about technology.

[TRANSITION]
Next up...

[ARTICLE_2]
Second story about science.

[OUTRO]
That's all for the news.""",
            status="pending",
            participating_casters=[1],
        )
        db_session.add(news_segment)
        await db_session.commit()
        await db_session.refresh(news_segment)

        # Create sub-segments
        service = SubSegmentService(db_session)
        sub_segments = await service.create_news_sub_segments(
            segment=news_segment,
            articles=[],
        )

        assert len(sub_segments) >= 4  # intro, 2 articles, outro
        assert any(s.sub_segment_type == "news_intro" for s in sub_segments)
        assert any(s.sub_segment_type == "news_outro" for s in sub_segments)
        assert sum(1 for s in sub_segments if s.sub_segment_type == "article") == 2

    @pytest.mark.asyncio
    async def test_get_sub_segments_ordered(
        self, db_session: AsyncSession, test_segments: list[EpisodeSegment]
    ):
        """Retrieve sub-segments in order."""
        segment = test_segments[0]

        # Create sub-segments out of order
        for order in [2, 0, 1]:
            sub = EpisodeSubSegment(
                segment_id=segment.segment_id,
                sub_segment_order=order,
                sub_segment_type=SubSegmentType.ARTICLE.value,
                script_text=f"Article {order}",
            )
            db_session.add(sub)
        await db_session.commit()

        # Retrieve - should be ordered
        service = SubSegmentService(db_session)
        sub_segments = await service.get_sub_segments(segment.segment_id)

        orders = [s.sub_segment_order for s in sub_segments]
        assert orders == sorted(orders)

    @pytest.mark.asyncio
    async def test_mark_sub_segment_completed(
        self, db_session: AsyncSession, test_segments: list[EpisodeSegment]
    ):
        """Update sub-segment status to completed."""
        segment = test_segments[0]

        sub = EpisodeSubSegment(
            segment_id=segment.segment_id,
            sub_segment_order=0,
            sub_segment_type=SubSegmentType.ARTICLE.value,
            script_text="Article",
            status=SubSegmentStatus.AUDIO_GENERATING.value,
        )
        db_session.add(sub)
        await db_session.commit()
        await db_session.refresh(sub)

        # Mark as completed
        service = SubSegmentService(db_session)
        await service.mark_as_completed(
            sub_segment_id=sub.sub_segment_id,
            audio_file_path="/output/audio/article.mp3",
            audio_duration_seconds=30.5,
        )

        # Refresh and verify
        await db_session.refresh(sub)
        assert sub.status == SubSegmentStatus.AUDIO_GENERATED.value
        assert sub.audio_file_path == "/output/audio/article.mp3"
        assert sub.audio_duration_seconds == 30.5


class TestParallelConfigIntegration:
    """Integration tests for parallel TTS configuration."""

    @pytest.mark.asyncio
    async def test_config_loading(self, db_session: AsyncSession):
        """Load parallel TTS configuration from database."""
        from app.services.config_service import get_config_value

        # Set config value
        await db_session.execute(
            text("""
                INSERT INTO podforger_config (module, config_key, config_value, description, created_date, updated_date)
                VALUES ('parallel_tts', 'test_key', 'test_value', 'Test config', NOW(), NOW())
                ON CONFLICT (module, config_key) DO UPDATE SET config_value = 'test_value'
            """)
        )
        await db_session.commit()

        # Read config value
        value = await get_config_value(db_session, "parallel_tts", "test_key", None)
        assert value == "test_value"

    @pytest.mark.asyncio
    async def test_parallel_enabled_flag(self, db_session: AsyncSession):
        """Test parallel TTS enabled flag."""
        # Set enabled = true
        await db_session.execute(
            text("""
                INSERT INTO podforger_config (module, config_key, config_value, description, created_date, updated_date)
                VALUES ('parallel_tts', 'enabled', 'true', 'F111 enable flag', NOW(), NOW())
                ON CONFLICT (module, config_key) DO UPDATE SET config_value = 'true'
            """)
        )
        await db_session.commit()

        service = ParallelTTSService(db_session)
        enabled = await service.is_parallel_enabled()
        assert enabled is True

        # Set enabled = false
        await db_session.execute(
            text("""
                UPDATE podforger_config SET config_value = 'false'
                WHERE module = 'parallel_tts' AND config_key = 'enabled'
            """)
        )
        await db_session.commit()

        enabled = await service.is_parallel_enabled()
        assert enabled is False


class TestSubSegmentParallelizationIntegration:
    """Integration tests for F111 sub-segment parallelization."""

    @pytest.mark.asyncio
    async def test_sub_segment_parallel_enabled_flag(self, db_session: AsyncSession):
        """Test sub-segment parallelization enabled flag in database."""
        # Set enabled = true
        await db_session.execute(
            text("""
                INSERT INTO podforger_config (module, config_key, config_value, description, created_date, updated_date)
                VALUES ('parallel_tts', 'news_sub_segments_enabled', 'true', 'F111 sub-segment flag', NOW(), NOW())
                ON CONFLICT (module, config_key) DO UPDATE SET config_value = 'true'
            """)
        )
        await db_session.commit()

        service = ParallelTTSService(db_session)
        enabled = await service.is_sub_segment_parallel_enabled()
        assert enabled is True

        # Set enabled = false
        await db_session.execute(
            text("""
                UPDATE podforger_config SET config_value = 'false'
                WHERE module = 'parallel_tts' AND config_key = 'news_sub_segments_enabled'
            """)
        )
        await db_session.commit()

        enabled = await service.is_sub_segment_parallel_enabled()
        assert enabled is False

    @pytest.mark.asyncio
    async def test_news_segment_with_sub_segments_workflow(
        self, db_session: AsyncSession, test_episode: Episode
    ):
        """Test complete news segment sub-segment workflow with database."""
        # Create news segment with formatted script
        news_segment = EpisodeSegment(
            episode_id=test_episode.episode_id,
            segment_order=0,
            segment_type="news",
            script_text="""[INTRO]
Welcome to today's news roundup. Let me share the top stories.

[ARTICLE_1]
First story covers the latest technology developments. AI is advancing rapidly.

[TRANSITION]
Moving on to our next topic.

[ARTICLE_2]
Second story explores new scientific discoveries. Researchers made a breakthrough.

[OUTRO]
That's all for today's news. Stay informed!""",
            status="pending",
            participating_casters=[1],
        )
        db_session.add(news_segment)
        await db_session.commit()
        await db_session.refresh(news_segment)

        # Create sub-segments using service
        sub_segment_service = SubSegmentService(db_session)
        sub_segments = await sub_segment_service.create_news_sub_segments(
            segment=news_segment,
            articles=[],
        )

        # Verify sub-segments created with correct types
        assert len(sub_segments) >= 4

        types_found = [s.sub_segment_type for s in sub_segments]
        assert "news_intro" in types_found
        assert "news_outro" in types_found
        assert types_found.count("article") == 2

        # Verify ordering
        orders = [s.sub_segment_order for s in sub_segments]
        assert orders == sorted(orders)

        # Verify all sub-segments are in pending status
        for sub in sub_segments:
            assert sub.status == SubSegmentStatus.PENDING.value
            assert sub.segment_id == news_segment.segment_id

    @pytest.mark.asyncio
    async def test_tts_job_creation_for_sub_segments(
        self, db_session: AsyncSession, test_episode: Episode
    ):
        """Test TTS job creation with sub_segment_id references."""
        # Create news segment
        news_segment = EpisodeSegment(
            episode_id=test_episode.episode_id,
            segment_order=0,
            segment_type="news",
            script_text="[INTRO]\nHello\n\n[ARTICLE_1]\nContent\n\n[OUTRO]\nBye",
            status="pending",
            participating_casters=[1],
        )
        db_session.add(news_segment)
        await db_session.commit()
        await db_session.refresh(news_segment)

        # Create sub-segments
        sub_segment_service = SubSegmentService(db_session)
        sub_segments = await sub_segment_service.create_news_sub_segments(
            segment=news_segment,
            articles=[],
        )

        # Create TTS jobs for each sub-segment
        tts_jobs = []
        for sub in sub_segments:
            tts_job = TTSJob(
                segment_id=news_segment.segment_id,
                sub_segment_id=sub.sub_segment_id,
                script_text=sub.script_text,
                voice_files=["voice1.wav"],
                num_speakers=1,
                language_code="en",
                status="pending",
            )
            db_session.add(tts_job)
            tts_jobs.append(tts_job)

        await db_session.commit()

        # Verify each TTS job has correct sub_segment_id
        for i, tts_job in enumerate(tts_jobs):
            await db_session.refresh(tts_job)
            assert tts_job.sub_segment_id == sub_segments[i].sub_segment_id
            assert tts_job.segment_id == news_segment.segment_id

    @pytest.mark.asyncio
    async def test_sub_segment_status_updates_cascade(
        self, db_session: AsyncSession, test_episode: Episode
    ):
        """Test sub-segment status updates during TTS processing."""
        # Create segment with sub-segments
        news_segment = EpisodeSegment(
            episode_id=test_episode.episode_id,
            segment_order=0,
            segment_type="news",
            script_text="[INTRO]\nHi\n\n[ARTICLE_1]\nStory\n\n[OUTRO]\nBye",
            status="pending",
            participating_casters=[1],
        )
        db_session.add(news_segment)
        await db_session.commit()
        await db_session.refresh(news_segment)

        sub_segment_service = SubSegmentService(db_session)
        sub_segments = await sub_segment_service.create_news_sub_segments(
            segment=news_segment,
            articles=[],
        )

        # Simulate TTS processing workflow
        for i, sub in enumerate(sub_segments):
            # Mark as generating
            sub.status = SubSegmentStatus.AUDIO_GENERATING.value
            await db_session.commit()
            await db_session.refresh(sub)
            assert sub.status == SubSegmentStatus.AUDIO_GENERATING.value

            # Mark as completed with audio path
            await sub_segment_service.mark_as_completed(
                sub_segment_id=sub.sub_segment_id,
                audio_file_path=f"/audio/sub_{i}.mp3",
                audio_duration_seconds=10.0 * (i + 1),
            )
            await db_session.refresh(sub)
            assert sub.status == SubSegmentStatus.AUDIO_GENERATED.value
            assert sub.audio_file_path == f"/audio/sub_{i}.mp3"

    @pytest.mark.asyncio
    async def test_mixed_segment_episode_structure(
        self, db_session: AsyncSession, test_episode: Episode
    ):
        """Test episode with both news and regular segments."""
        # Create intro segment (regular)
        intro_segment = EpisodeSegment(
            episode_id=test_episode.episode_id,
            segment_order=0,
            segment_type="intro",
            script_text="Welcome to the podcast!",
            status="pending",
            participating_casters=[1],
        )
        db_session.add(intro_segment)

        # Create news segment
        news_segment = EpisodeSegment(
            episode_id=test_episode.episode_id,
            segment_order=1,
            segment_type="news",
            script_text="[INTRO]\nNews\n\n[ARTICLE_1]\nStory\n\n[OUTRO]\nEnd",
            status="pending",
            participating_casters=[1, 2],
        )
        db_session.add(news_segment)

        # Create outro segment (regular)
        outro_segment = EpisodeSegment(
            episode_id=test_episode.episode_id,
            segment_order=2,
            segment_type="outro",
            script_text="Thanks for listening!",
            status="pending",
            participating_casters=[1],
        )
        db_session.add(outro_segment)

        await db_session.commit()

        # Verify structure
        from sqlalchemy import select as sa_select

        result = await db_session.execute(
            sa_select(EpisodeSegment)
            .where(EpisodeSegment.episode_id == test_episode.episode_id)
            .order_by(EpisodeSegment.segment_order)
        )
        segments = result.scalars().all()

        assert len(segments) == 3
        assert segments[0].segment_type == "intro"
        assert segments[1].segment_type == "news"
        assert segments[2].segment_type == "outro"

        # Only news segment should need sub-segments
        news = next(s for s in segments if s.segment_type == "news")
        sub_service = SubSegmentService(db_session)
        sub_segments = await sub_service.create_news_sub_segments(
            segment=news,
            articles=[],
        )
        assert len(sub_segments) >= 3

        # Regular segments should not have sub-segments
        for seg in [s for s in segments if s.segment_type != "news"]:
            existing = await sub_service.get_sub_segments(seg.segment_id)
            assert len(existing) == 0

    @pytest.mark.asyncio
    async def test_sub_segment_audio_paths_stored_correctly(
        self, db_session: AsyncSession, test_episode: Episode
    ):
        """Test that audio paths are stored correctly for sub-segments."""
        news_segment = EpisodeSegment(
            episode_id=test_episode.episode_id,
            segment_order=0,
            segment_type="news",
            script_text="[INTRO]\nHi\n\n[ARTICLE_1]\nStory\n\n[OUTRO]\nBye",
            status="pending",
            participating_casters=[1],
        )
        db_session.add(news_segment)
        await db_session.commit()
        await db_session.refresh(news_segment)

        sub_segment_service = SubSegmentService(db_session)
        sub_segments = await sub_segment_service.create_news_sub_segments(
            segment=news_segment,
            articles=[],
        )

        # Simulate completed TTS with audio paths
        expected_paths = []
        for i, sub in enumerate(sub_segments):
            audio_path = (
                f"/output/audio/episode_{test_episode.episode_id}/sub_{sub.sub_segment_id}.mp3"
            )
            expected_paths.append(audio_path)

            await sub_segment_service.mark_as_completed(
                sub_segment_id=sub.sub_segment_id,
                audio_file_path=audio_path,
                audio_duration_seconds=15.5,
            )

        # Reload sub-segments and verify paths
        loaded_subs = await sub_segment_service.get_sub_segments(news_segment.segment_id)
        loaded_paths = [s.audio_file_path for s in loaded_subs]

        assert len(loaded_paths) == len(expected_paths)
        for path in expected_paths:
            assert path in loaded_paths

    @pytest.mark.asyncio
    async def test_sub_segment_total_duration_calculation(
        self, db_session: AsyncSession, test_episode: Episode
    ):
        """Test total duration calculation across sub-segments."""
        news_segment = EpisodeSegment(
            episode_id=test_episode.episode_id,
            segment_order=0,
            segment_type="news",
            script_text="[INTRO]\nHi\n\n[ARTICLE_1]\nA\n\n[ARTICLE_2]\nB\n\n[OUTRO]\nBye",
            status="pending",
            participating_casters=[1],
        )
        db_session.add(news_segment)
        await db_session.commit()
        await db_session.refresh(news_segment)

        sub_segment_service = SubSegmentService(db_session)
        sub_segments = await sub_segment_service.create_news_sub_segments(
            segment=news_segment,
            articles=[],
        )

        # Set durations for each sub-segment
        durations = [5.0, 30.0, 45.0, 3.0]  # intro, article1, article2, outro
        for i, sub in enumerate(sub_segments[: len(durations)]):
            await sub_segment_service.mark_as_completed(
                sub_segment_id=sub.sub_segment_id,
                audio_file_path=f"/audio/{i}.mp3",
                audio_duration_seconds=durations[i],
            )

        # Reload sub-segments and calculate total duration
        loaded_subs = await sub_segment_service.get_sub_segments(news_segment.segment_id)
        total_duration = await sub_segment_service.get_total_duration(loaded_subs)
        expected_total = sum(durations[: len(sub_segments)])

        assert abs(total_duration - expected_total) < 0.1  # Allow small float variance
