"""
Unit tests for EpisodeService get_episode_detail() enhancements.

Tests the enhanced episode detail retrieval including topics and articles.
Follows TDD Red-Green-Refactor methodology.
"""

import pytest
import uuid
from datetime import datetime, timezone
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.episode_service import EpisodeService
from app.models import Episode, Podcast, User
from app.models.topic import Topic, EpisodeTopic
from app.models.rss import RSSSource, RSSArticle
from app.models.topic import EpisodeArticle


@pytest.fixture
async def test_user(db_session: AsyncSession):
    """Create test user."""
    # Use unique email per test to avoid duplicate key violations
    unique_email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    user = User(
        email=unique_email, first_name="Test", last_name="User", hashed_password="hashed_password"
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def test_podcast(db_session: AsyncSession, test_user: User):
    """Create test podcast."""
    podcast = Podcast(
        user_id=test_user.user_id,
        title="Test Tech Podcast",
        description="A podcast about technology",
        language_code="en",
        target_duration_minutes=30,
        episode_frequency="weekly",
        is_public=True,
        cover_image=b"fake-image-data",  # Mock cover image data
        cover_image_content_type="image/png",
    )
    db_session.add(podcast)
    await db_session.commit()
    await db_session.refresh(podcast)
    return podcast


@pytest.fixture
async def test_episode(db_session: AsyncSession, test_podcast: Podcast):
    """Create test episode."""
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="AI Breakthroughs in Healthcare",
        description="Discussion of recent AI advances",
        status="completed",
        audio_file_path="file:///output/episodes/ep1/final.mp3",
        audio_duration_seconds=1850,
        audio_file_size_bytes=14800000,
        total_cost_usd=2.45,
        created_date=datetime(2025, 11, 15, 10, 0, 0, tzinfo=timezone.utc),
        completed_date=datetime(2025, 11, 15, 10, 25, 0, tzinfo=timezone.utc),
    )
    db_session.add(episode)
    await db_session.commit()
    await db_session.refresh(episode)
    return episode


@pytest.fixture
async def test_rss_source(db_session: AsyncSession):
    """Create test RSS source."""
    source = RSSSource(
        rss_name="MIT Technology Review",
        feed_url="https://example.com/feed",
        description="Tech news source",
        category="technology",
        is_active=True,
    )
    db_session.add(source)
    await db_session.commit()
    await db_session.refresh(source)
    return source


@pytest.fixture
async def test_rss_article(db_session: AsyncSession, test_rss_source: RSSSource):
    """Create test RSS article."""
    article = RSSArticle(
        source_id=test_rss_source.rss_id,
        title="Breakthrough in AI-Powered Cancer Detection",
        url="https://example.com/article/ai-cancer-detection",
        summary="Researchers at Stanford developed a new AI model",
        content="Full article content here...",
        author="Jane Doe",
        published_date=datetime(2025, 11, 14, 8, 0, 0, tzinfo=timezone.utc),
        fetched_date=datetime(2025, 11, 14, 9, 0, 0, tzinfo=timezone.utc),
    )
    db_session.add(article)
    await db_session.commit()
    await db_session.refresh(article)
    return article


@pytest.fixture
async def episode_with_topics(db_session: AsyncSession, test_episode: Episode):
    """Create episode with 3 topics."""
    topics = []
    for i in range(3):
        topic = Topic(
            podcast_id=test_episode.podcast_id,
            topic_title=f"AI Topic {i + 1}",
            topic_description=f"Description for topic {i + 1}",
            topic_source="llm",
            relevance_score=85 + i * 5,
            source_article_count=2,
            status="used",
            is_used=True,
            used_in_episode_id=test_episode.episode_id,
            created_date=datetime.now(timezone.utc),
        )
        db_session.add(topic)
        await db_session.flush()

        # Create junction table entry
        episode_topic = EpisodeTopic(
            episode_id=test_episode.episode_id,
            topic_id=topic.topic_id,
            topic_order=i + 1,
            time_allocated_minutes=5,
            assigned_date=datetime.now(timezone.utc),
        )
        db_session.add(episode_topic)
        topics.append(topic)

    await db_session.commit()
    for topic in topics:
        await db_session.refresh(topic)
    await db_session.refresh(test_episode)

    return test_episode


@pytest.fixture
async def episode_with_articles(
    db_session: AsyncSession, test_episode: Episode, test_rss_article: RSSArticle
):
    """Create episode with associated articles."""
    # Create episode article association
    episode_article = EpisodeArticle(
        episode_id=test_episode.episode_id,
        article_id=test_rss_article.article_id,
        used_in_segment="topic",
        assigned_date=datetime(2025, 11, 15, 10, 2, 0, tzinfo=timezone.utc),
    )
    db_session.add(episode_article)
    await db_session.commit()
    await db_session.refresh(test_episode)

    return test_episode


class TestEpisodeServiceGetDetailEnhanced:
    """Test enhanced get_episode_detail() method."""

    async def test_get_episode_detail_includes_podcast_cover_url(
        self, db_session: AsyncSession, test_episode: Episode
    ):
        """
        🔴 RED Phase
        GIVEN an episode with a podcast
        WHEN get_episode_detail() is called
        THEN response includes podcastCoverUrl field
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(test_episode.episode_id)

        # Verify podcastCoverUrl is present
        assert "podcast_cover_url" in result
        # URL format: /api/v1/podcasts/{id}/cover
        assert result["podcast_cover_url"].startswith("/api/v1/podcasts/")
        assert result["podcast_cover_url"].endswith("/cover")

    async def test_get_episode_detail_includes_audio_stream_url(
        self, db_session: AsyncSession, test_episode: Episode
    ):
        """
        🔴 RED Phase
        GIVEN a completed episode with audio file
        WHEN get_episode_detail() is called
        THEN response includes audioStreamUrl field
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(test_episode.episode_id)

        # Verify audioStreamUrl is present
        assert "audio_stream_url" in result
        # URL format: /api/v1/episodes/{id}/audio
        expected_url = f"/api/v1/episodes/{test_episode.episode_id}/audio"
        assert result["audio_stream_url"] == expected_url

    async def test_get_episode_detail_includes_topics_array(
        self, db_session: AsyncSession, episode_with_topics: Episode
    ):
        """
        🔴 RED Phase
        GIVEN an episode with 3 topics
        WHEN get_episode_detail() is called
        THEN response includes topics array with all topics
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(episode_with_topics.episode_id)

        # Verify topics array exists
        assert "topics" in result
        assert isinstance(result["topics"], list)
        assert len(result["topics"]) == 3

    async def test_get_episode_detail_topic_structure(
        self, db_session: AsyncSession, episode_with_topics: Episode
    ):
        """
        🔴 RED Phase
        GIVEN an episode with topics
        WHEN get_episode_detail() is called
        THEN each topic has correct structure with all fields
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(episode_with_topics.episode_id)

        # Verify first topic structure
        topic = result["topics"][0]
        assert "topic_id" in topic
        assert "podcast_id" in topic
        assert "title" in topic
        assert "description" in topic
        assert "topic_source" in topic
        assert "relevance_score" in topic
        assert "source_article_count" in topic
        assert "status" in topic
        assert "is_used" in topic
        assert "created_date" in topic
        assert "research_sources" in topic  # NEW field

    async def test_get_episode_detail_topics_ordered(
        self, db_session: AsyncSession, episode_with_topics: Episode
    ):
        """
        🔴 RED Phase
        GIVEN an episode with topics
        WHEN get_episode_detail() is called
        THEN topics are ordered by topic_order from episode_topics
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(episode_with_topics.episode_id)

        # Verify topics are ordered
        topics = result["topics"]
        assert topics[0]["title"] == "AI Topic 1"
        assert topics[1]["title"] == "AI Topic 2"
        assert topics[2]["title"] == "AI Topic 3"

    async def test_get_episode_detail_includes_articles_array(
        self, db_session: AsyncSession, episode_with_articles: Episode
    ):
        """
        🔴 RED Phase
        GIVEN an episode with associated articles
        WHEN get_episode_detail() is called
        THEN response includes articles array (not empty)
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(episode_with_articles.episode_id)

        # Verify articles array exists and is not empty
        assert "articles" in result
        assert isinstance(result["articles"], list)
        assert len(result["articles"]) > 0

    async def test_get_episode_detail_article_structure(
        self, db_session: AsyncSession, episode_with_articles: Episode
    ):
        """
        🔴 RED Phase
        GIVEN an episode with articles
        WHEN get_episode_detail() is called
        THEN each article has correct structure with RSS source
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(episode_with_articles.episode_id)

        # Verify article structure
        article = result["articles"][0]
        assert "article_id" in article
        assert "title" in article
        assert "url" in article
        assert "summary" in article
        assert "published_at" in article
        assert "rss_source" in article
        assert "used_in_segment" in article
        assert "assigned_date" in article

        # Verify RSS source nested structure
        rss_source = article["rss_source"]
        assert "source_id" in rss_source
        assert "source_name" in rss_source

    async def test_get_episode_detail_article_rss_source_populated(
        self, db_session: AsyncSession, episode_with_articles: Episode
    ):
        """
        🔴 RED Phase
        GIVEN an episode with articles from RSS sources
        WHEN get_episode_detail() is called
        THEN articles include RSS source name
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(episode_with_articles.episode_id)

        # Verify RSS source is populated
        article = result["articles"][0]
        assert article["rss_source"]["source_name"] == "MIT Technology Review"

    async def test_get_episode_detail_empty_topics_returns_empty_array(
        self, db_session: AsyncSession, test_episode: Episode
    ):
        """
        🔴 RED Phase
        GIVEN an episode with NO topics
        WHEN get_episode_detail() is called
        THEN response includes empty topics array
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(test_episode.episode_id)

        # Verify empty topics array
        assert "topics" in result
        assert isinstance(result["topics"], list)
        assert len(result["topics"]) == 0

    async def test_get_episode_detail_empty_articles_returns_empty_array(
        self, db_session: AsyncSession, test_episode: Episode
    ):
        """
        🔴 RED Phase
        GIVEN an episode with NO articles
        WHEN get_episode_detail() is called
        THEN response includes empty articles array
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(test_episode.episode_id)

        # Verify empty articles array
        assert "articles" in result
        assert isinstance(result["articles"], list)
        assert len(result["articles"]) == 0

    async def test_get_episode_detail_no_audio_returns_null_stream_url(
        self, db_session: AsyncSession, test_podcast: Podcast
    ):
        """
        🔴 RED Phase
        GIVEN an episode without audio file
        WHEN get_episode_detail() is called
        THEN audioStreamUrl is None
        """
        # Create episode without audio
        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=99,
            title="Episode Without Audio",
            status="pending",
            audio_file_path=None,  # No audio
        )
        db_session.add(episode)
        await db_session.commit()
        await db_session.refresh(episode)

        service = EpisodeService(db_session)
        result = await service.get_episode_detail(episode.episode_id)

        # Verify audioStreamUrl is None
        assert result["audio_stream_url"] is None

    async def test_get_episode_detail_nonexistent_episode_raises_error(
        self, db_session: AsyncSession
    ):
        """
        🔴 RED Phase
        GIVEN a non-existent episode ID
        WHEN get_episode_detail() is called
        THEN ValueError is raised
        """
        service = EpisodeService(db_session)

        with pytest.raises(ValueError, match="Episode .* not found"):
            await service.get_episode_detail(9999999)

    async def test_get_episode_detail_preserves_existing_fields(
        self, db_session: AsyncSession, test_episode: Episode
    ):
        """
        🔴 RED Phase
        GIVEN an episode
        WHEN get_episode_detail() is called
        THEN all existing fields are still present
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(test_episode.episode_id)

        # Verify all existing fields
        assert result["episode_id"] == test_episode.episode_id
        assert result["podcast_id"] == test_episode.podcast_id
        assert result["episode_number"] == test_episode.episode_number
        assert result["title"] == test_episode.title
        assert result["status"] == test_episode.status
        assert result["audio_file_path"] == test_episode.audio_file_path
        assert result["audio_duration_seconds"] == test_episode.audio_duration_seconds
        assert result["audio_file_size_bytes"] == test_episode.audio_file_size_bytes
        assert result["total_cost_usd"] == float(test_episode.total_cost_usd)
        assert "segments" in result  # Existing segments field


# Import additional models for timing tests
from app.models.episode import EpisodeSegment
from app.models.podforger_config import PodforgerConfig


@pytest.fixture
async def episode_with_segments(db_session: AsyncSession, test_podcast: Podcast):
    """Create episode with multiple segments for timing tests."""
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=10,
        title="Episode with Segments for Timing",
        status="completed",
        audio_file_path="file:///output/episodes/ep10/final.mp3",
        audio_duration_seconds=120,
        created_date=datetime.now(timezone.utc),
    )
    db_session.add(episode)
    await db_session.flush()

    # Create segments with specific durations
    segment_data = [
        ("intro", 1, 10),  # 10 seconds
        ("news", 2, 30),  # 30 seconds
        ("topic", 3, 45),  # 45 seconds
        ("outro", 4, 15),  # 15 seconds
    ]

    for segment_type, order, duration in segment_data:
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type=segment_type,
            segment_order=order,
            script_text=f"Script for {segment_type}",
            status="completed",
            audio_file_path=f"file:///output/segments/{order}.mp3",
            audio_duration_seconds=duration,
        )
        db_session.add(segment)

    await db_session.commit()
    await db_session.refresh(episode)
    return episode


@pytest.fixture
async def delay_configs(db_session: AsyncSession):
    """Set up delay configs in podforger_config for testing."""
    # Clear any existing delay configs first
    await db_session.execute(
        text("""DELETE FROM podforger_config WHERE module = 'tts'
           AND config_key IN ('intro_delay', 'news_delay', 'topics_delay',
                             'outro_delay', 'main_trans_delay', 'quick_trans_delay', 'crossfade_ms')""")
    )
    await db_session.commit()

    delay_configs = [
        ("intro_delay", "500"),
        ("news_delay", "500"),
        ("topics_delay", "500"),
        ("outro_delay", "500"),
        ("main_trans_delay", "500"),
        ("quick_trans_delay", "500"),
        ("crossfade_ms", "500"),
    ]

    for key, value in delay_configs:
        config = PodforgerConfig(
            module="tts",
            config_key=key,
            config_value=value,
            value_type="integer",
            description=f"Test delay config for {key}",
        )
        db_session.add(config)

    await db_session.commit()
    return delay_configs


class TestSegmentTimingIntegration:
    """Integration tests for segment timing calculation with delays and crossfade."""

    async def test_first_segment_starts_at_delay_value(
        self, db_session: AsyncSession, episode_with_segments: Episode, delay_configs
    ):
        """
        GIVEN an episode with segments and delay configs (500ms each)
        WHEN get_episode_detail() is called
        THEN first segment starts at its delay (0.5s for intro)
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(episode_with_segments.episode_id)

        segments = result["segments"]
        assert len(segments) >= 1

        # First segment (intro) should start at 0.5s (intro_delay = 500ms)
        first_segment = segments[0]
        assert first_segment.start_time_seconds == pytest.approx(0.5, abs=0.01)

    async def test_second_segment_accounts_for_crossfade(
        self, db_session: AsyncSession, episode_with_segments: Episode, delay_configs
    ):
        """
        GIVEN an episode with segments and delay/crossfade configs (500ms each)
        WHEN get_episode_detail() is called
        THEN second segment accounts for crossfade overlap

        Formula for segment 1 (0-indexed):
        content_start = duration[0] + delay[0] + delay[1] - 1 * crossfade
        = 10 + 0.5 + 0.5 - 0.5 = 10.5s
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(episode_with_segments.episode_id)

        segments = result["segments"]
        assert len(segments) >= 2

        # Second segment timing: 10 + 0.5 + 0.5 - 0.5 = 10.5s
        second_segment = segments[1]
        assert second_segment.start_time_seconds == pytest.approx(10.5, abs=0.01)

    async def test_all_segments_have_correct_timing(
        self, db_session: AsyncSession, episode_with_segments: Episode, delay_configs
    ):
        """
        GIVEN an episode with 4 segments (intro=10s, news=30s, topic=45s, outro=15s)
              and delays=500ms, crossfade=500ms
        WHEN get_episode_detail() is called
        THEN all segments have correctly calculated start times

        Expected timing:
        - Segment 0 (intro): 0.5s (delay)
        - Segment 1 (news): 10 + 0.5 + 0.5 - 0.5 = 10.5s
        - Segment 2 (topic): (10+30) + (0.5+0.5+0.5) - 2*0.5 = 40 + 1.5 - 1 = 40.5s
        - Segment 3 (outro): (10+30+45) + (0.5+0.5+0.5+0.5) - 3*0.5 = 85 + 2.0 - 1.5 = 85.5s
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(episode_with_segments.episode_id)

        segments = result["segments"]
        assert len(segments) == 4

        expected_times = [0.5, 10.5, 40.5, 85.5]

        for i, segment in enumerate(segments):
            assert segment.start_time_seconds == pytest.approx(expected_times[i], abs=0.01), (
                f"Segment {i} ({segment.segment_type}) expected {expected_times[i]}, got {segment.start_time_seconds}"
            )

    async def test_timing_with_zero_delays_from_missing_configs(
        self, db_session: AsyncSession, episode_with_segments: Episode
    ):
        """
        GIVEN an episode with segments but NO delay configs in database
        WHEN get_episode_detail() is called
        THEN timing defaults to simple cumulative duration

        With 0 delays and 0 crossfade:
        - Segment 0: 0 (first segment, no delay)
        - Segment 1: 10 (just duration of seg 0)
        - Segment 2: 40 (10 + 30)
        - Segment 3: 85 (10 + 30 + 45)
        """
        # Clear all delay configs and set crossfade to 0
        await db_session.execute(
            text("""DELETE FROM podforger_config WHERE module = 'tts'
               AND config_key IN ('intro_delay', 'news_delay', 'topics_delay',
                                 'outro_delay', 'main_trans_delay', 'quick_trans_delay', 'crossfade_ms')""")
        )
        # Insert crossfade_ms=0 explicitly (default is 500ms)
        from app.models.podforger_config import PodforgerConfig

        crossfade_config = PodforgerConfig(
            module="tts",
            config_key="crossfade_ms",
            config_value="0",
            value_type="integer",
            description="Test crossfade config",
        )
        db_session.add(crossfade_config)
        await db_session.commit()

        service = EpisodeService(db_session)
        result = await service.get_episode_detail(episode_with_segments.episode_id)

        segments = result["segments"]
        assert len(segments) == 4

        # With zero delays and crossfade, timing is simple cumulative
        expected_times = [0.0, 10.0, 40.0, 85.0]

        for i, segment in enumerate(segments):
            assert segment.start_time_seconds == pytest.approx(expected_times[i], abs=0.01), (
                f"Segment {i} expected {expected_times[i]}, got {segment.start_time_seconds}"
            )

    async def test_segment_timing_preserves_float_precision(
        self, db_session: AsyncSession, episode_with_segments: Episode, delay_configs
    ):
        """
        GIVEN segment timing calculation with fractional seconds
        WHEN get_episode_detail() is called
        THEN start_time_seconds preserves decimal precision (not truncated to int)
        """
        service = EpisodeService(db_session)
        result = await service.get_episode_detail(episode_with_segments.episode_id)

        segments = result["segments"]

        # Verify all segments have float values (not truncated integers)
        for segment in segments:
            start_time = segment.start_time_seconds
            # First segment should be 0.5, not 0
            if segment.segment_order == 1:
                assert start_time == 0.5, "First segment should preserve 0.5s, not truncate to 0"
            # All values should be floats with proper precision
            assert isinstance(start_time, (int, float))
            # Verify we have fractional components where expected
            if segment.segment_order > 0:
                # Non-first segments should have .5 fractional part with 500ms delays
                fractional = start_time - int(start_time)
                assert fractional == pytest.approx(0.5, abs=0.01) or fractional == pytest.approx(
                    0.0, abs=0.01
                )
