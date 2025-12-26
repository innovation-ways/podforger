"""
Integration tests for F093 Episode Segment Enhancement.

Tests the enhanced episode detail API that returns topic_info and news_articles
in segment data.
"""

from datetime import UTC, datetime

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Episode, EpisodeSegment, Podcast
from app.models.caster import Caster
from app.models.llm_extended import TopicSearchResult
from app.models.rss import RSSArticle, RSSSource
from app.models.topic import EpisodeArticle, EpisodeTopic, Topic


@pytest_asyncio.fixture
async def f093_episode_with_data(session: AsyncSession, test_user, factory):
    """
    Create a complete episode with topics, search results, and articles.

    This fixture creates:
    - Podcast and Episode
    - Topic with TopicSearchResult entries
    - RSS articles linked via EpisodeArticle
    - Segments (topic and news types)
    - Caster for segments

    Note: Sets crossfade_ms to 0 for predictable start_time_seconds calculations.
    """
    # Configure crossfade to 0 for predictable timing in tests
    from app.models.podforger_config import PodforgerConfig

    crossfade_config = PodforgerConfig(
        module="tts",
        config_key="crossfade_ms",
        config_value="0",
        value_type="integer",
        description="Crossfade duration for test"
    )
    session.add(crossfade_config)
    await session.flush()

    # Create podcast
    podcast = await factory.create_podcast(session, user=test_user, title="F093 Test Podcast")

    # Create caster
    caster = Caster(
        podcast_id=podcast.podcast_id,
        caster_name="Test Host",
        caster_bio="A test host for F093",
        role="host",
        personality_traits="Friendly, informative",
        expertise_areas=["technology", "science"],
        voice_provider="vibevoice",
        is_active=True,
    )
    session.add(caster)
    await session.flush()

    # Create episode
    episode = Episode(
        podcast_id=podcast.podcast_id,
        episode_number=1,
        title="F093 Test Episode",
        description="Episode for testing F093 segment enhancement",
        status="completed",
        audio_duration_seconds=300,
        total_cost_usd=0.50,
    )
    session.add(episode)
    await session.flush()

    # Create topic
    topic = Topic(
        podcast_id=podcast.podcast_id,
        topic_title="AI in Healthcare",
        topic_description="Exploring AI applications in medical diagnosis",
        status="used",  # Valid statuses: active, used, archived
        topic_source="llm",
    )
    session.add(topic)
    await session.flush()

    # Link topic to episode
    episode_topic = EpisodeTopic(
        episode_id=episode.episode_id,
        topic_id=topic.topic_id,
        topic_order=1,  # Required field
    )
    session.add(episode_topic)
    await session.flush()

    # Create topic search results with varying relevance
    search_result_high = TopicSearchResult(
        topic_id=topic.topic_id,
        search_query="AI healthcare diagnosis",
        search_provider="tavily",
        result_title="AI Revolutionizes Medical Diagnostics",
        result_url="https://www.techcrunch.com/ai-medical",
        result_snippet="AI systems are now outperforming doctors in detecting diseases...",
        relevance_score=90,
        position=1,
    )
    search_result_low = TopicSearchResult(
        topic_id=topic.topic_id,
        search_query="AI healthcare diagnosis",
        search_provider="tavily",
        result_title="Basic AI Info",
        result_url="https://example.com/basic-ai",
        result_snippet="General AI information...",
        relevance_score=50,  # Below default threshold of 75
        position=2,
    )
    session.add_all([search_result_high, search_result_low])
    await session.flush()

    # Create RSS source and articles
    rss_source = RSSSource(
        feed_url="https://news.example.com/rss",
        rss_name="Example News",
        is_active=True,
    )
    session.add(rss_source)
    await session.flush()

    article1 = RSSArticle(
        source_id=rss_source.rss_id,
        title="Breaking: New AI Breakthrough",
        url="https://www.cnn.com/breaking-ai",
        published_date=datetime.now(UTC),
    )
    article2 = RSSArticle(
        source_id=rss_source.rss_id,
        title="Tech Industry Update",
        url="https://www.bbc.com/tech-update",
        published_date=datetime.now(UTC),
    )
    session.add_all([article1, article2])
    await session.flush()

    # Link articles to episode
    episode_article1 = EpisodeArticle(
        episode_id=episode.episode_id,
        article_id=article1.article_id,
        assigned_date=datetime.now(UTC),
    )
    episode_article2 = EpisodeArticle(
        episode_id=episode.episode_id,
        article_id=article2.article_id,
        assigned_date=datetime.now(UTC),
    )
    session.add_all([episode_article1, episode_article2])
    await session.flush()

    # Create segments
    intro_segment = EpisodeSegment(
        episode_id=episode.episode_id,
        segment_type="intro",
        segment_order=1,
        script_text="Welcome to today's episode!",
        participating_casters=[caster.caster_id],
        audio_duration_seconds=30,
        status="completed",
    )
    news_segment = EpisodeSegment(
        episode_id=episode.episode_id,
        segment_type="news",
        segment_order=2,
        script_text="Here are today's top stories...",
        participating_casters=[caster.caster_id],
        audio_duration_seconds=120,
        status="completed",
    )
    topic_segment = EpisodeSegment(
        episode_id=episode.episode_id,
        topic_id=topic.topic_id,
        segment_type="topic",
        segment_order=3,
        script_text="Let's dive into AI in healthcare...",
        participating_casters=[caster.caster_id],
        audio_duration_seconds=120,
        status="completed",
    )
    outro_segment = EpisodeSegment(
        episode_id=episode.episode_id,
        segment_type="outro",
        segment_order=4,
        script_text="Thanks for listening!",
        participating_casters=[caster.caster_id],
        audio_duration_seconds=30,
        status="completed",
    )
    session.add_all([intro_segment, news_segment, topic_segment, outro_segment])
    await session.commit()

    return {
        "podcast": podcast,
        "episode": episode,
        "topic": topic,
        "caster": caster,
        "search_results": [search_result_high, search_result_low],
        "articles": [article1, article2],
        "segments": [intro_segment, news_segment, topic_segment, outro_segment],
    }


class TestEpisodeDetailF093:
    """Integration tests for F093 enhanced episode detail API."""

    @pytest.mark.asyncio
    async def test_episode_detail_includes_topic_info(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        f093_episode_with_data: dict,
    ):
        """Topic segments include topic_info with filtered references."""
        episode = f093_episode_with_data["episode"]

        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Find the topic segment
        topic_segment = None
        for seg in data["segments"]:
            if seg["segmentType"] == "topic":
                topic_segment = seg
                break

        assert topic_segment is not None, "Topic segment not found"
        assert "topicInfo" in topic_segment
        assert topic_segment["topicInfo"] is not None
        assert topic_segment["topicInfo"]["title"] == "AI in Healthcare"

        # References should only include high relevance (≥75)
        references = topic_segment["topicInfo"]["references"]
        assert len(references) >= 1
        # High relevance result should be included
        assert any(ref["title"] == "AI Revolutionizes Medical Diagnostics" for ref in references)
        # Low relevance result should be filtered out
        assert not any(ref["title"] == "Basic AI Info" for ref in references)

    @pytest.mark.asyncio
    async def test_episode_detail_includes_domain_in_references(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        f093_episode_with_data: dict,
    ):
        """References include extracted domain."""
        episode = f093_episode_with_data["episode"]

        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Find the topic segment
        topic_segment = next(
            (seg for seg in data["segments"] if seg["segmentType"] == "topic"),
            None
        )

        assert topic_segment is not None
        references = topic_segment["topicInfo"]["references"]

        # Check domain extraction worked
        high_relevance_ref = next(
            (ref for ref in references if ref["title"] == "AI Revolutionizes Medical Diagnostics"),
            None
        )
        assert high_relevance_ref is not None
        assert high_relevance_ref["domain"] == "techcrunch.com"

    @pytest.mark.asyncio
    async def test_episode_detail_includes_news_articles(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        f093_episode_with_data: dict,
    ):
        """News segments include news_articles with domain and order."""
        episode = f093_episode_with_data["episode"]

        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Find the news segment
        news_segment = next(
            (seg for seg in data["segments"] if seg["segmentType"] == "news"),
            None
        )

        assert news_segment is not None
        assert "newsArticles" in news_segment
        articles = news_segment["newsArticles"]

        # Should have 2 articles
        assert len(articles) == 2

        # Check article order
        assert articles[0]["articleOrder"] == 1
        assert articles[1]["articleOrder"] == 2

        # Check domains are extracted
        domains = [a["domain"] for a in articles]
        assert "cnn.com" in domains
        assert "bbc.com" in domains

    @pytest.mark.asyncio
    async def test_intro_segment_has_no_topic_info(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        f093_episode_with_data: dict,
    ):
        """Non-topic segments have null topic_info."""
        episode = f093_episode_with_data["episode"]

        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Find intro segment
        intro_segment = next(
            (seg for seg in data["segments"] if seg["segmentType"] == "intro"),
            None
        )

        assert intro_segment is not None
        assert intro_segment.get("topicInfo") is None

    @pytest.mark.asyncio
    async def test_segments_include_start_time_seconds(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        f093_episode_with_data: dict,
    ):
        """Segments include calculated startTimeSeconds."""
        episode = f093_episode_with_data["episode"]

        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        segments = data["segments"]
        assert len(segments) == 4

        # Check start times are calculated correctly
        # intro (30s) -> news (120s) -> topic (120s) -> outro (30s)
        # Intro starts at 0
        assert segments[0]["startTimeSeconds"] == 0
        # News starts after intro (30s)
        assert segments[1]["startTimeSeconds"] == 30
        # Topic starts after news (30 + 120 = 150s)
        assert segments[2]["startTimeSeconds"] == 150
        # Outro starts after topic (30 + 120 + 120 = 270s)
        assert segments[3]["startTimeSeconds"] == 270

    @pytest.mark.asyncio
    async def test_segments_include_caster_info(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        f093_episode_with_data: dict,
    ):
        """Segments include caster details."""
        episode = f093_episode_with_data["episode"]
        caster = f093_episode_with_data["caster"]

        response = await client.get(
            f"/api/v1/episodes/{episode.episode_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Check first segment has caster info
        segment = data["segments"][0]
        assert "casters" in segment
        assert len(segment["casters"]) == 1
        assert segment["casters"][0]["casterId"] == caster.caster_id
        assert segment["casters"][0]["casterName"] == "Test Host"
        assert segment["casters"][0]["role"] == "host"
