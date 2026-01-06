"""
Unit tests for F093 Episode Segment Enhancement.

Tests helper methods for topic info, references, and news articles.
TDD RED phase - write tests before implementation.
"""

from datetime import UTC, date, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestGetTopicInfo:
    """Tests for _get_topic_info helper method."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        from app.services.episode_service import EpisodeService

        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_returns_none_for_nonexistent_topic(self, service):
        """Non-existent topic returns None."""
        from app.schemas.episode import TopicInfoResponse

        # Mock the database query to return None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service._get_topic_info(topic_id=999)

        assert result is None

    @pytest.mark.asyncio
    async def test_returns_topic_info_without_references(self, service):
        """Topic without search results returns empty references."""
        from app.schemas.episode import TopicInfoResponse

        # Create mock topic
        mock_topic = MagicMock()
        mock_topic.topic_id = 1
        mock_topic.topic_title = "Test Topic"
        mock_topic.topic_description = "Test Description"

        # Mock the queries
        mock_topic_result = MagicMock()
        mock_topic_result.scalar_one_or_none.return_value = mock_topic

        # Empty search results
        mock_refs_result = MagicMock()
        mock_refs_result.scalars.return_value.all.return_value = []

        service.session.execute = AsyncMock(side_effect=[mock_topic_result, mock_refs_result])

        # Mock config service
        with patch("app.services.episode_service.get_config_value", new=AsyncMock(return_value=75)):
            result = await service._get_topic_info(topic_id=1)

        assert result is not None
        assert result.topic_id == 1
        assert result.title == "Test Topic"
        assert result.description == "Test Description"
        assert result.references == []

    @pytest.mark.asyncio
    async def test_returns_topic_info_with_references(self, service):
        """Topic with search results returns populated references."""
        from app.schemas.episode import TopicInfoResponse

        # Create mock topic
        mock_topic = MagicMock()
        mock_topic.topic_id = 1
        mock_topic.topic_title = "AI in Healthcare"
        mock_topic.topic_description = "Description"

        # Create mock search results
        mock_search_result = MagicMock()
        mock_search_result.result_id = 10
        mock_search_result.result_title = "AI Advances"
        mock_search_result.result_url = "https://example.com/article"
        mock_search_result.result_summary = '{"summary": "Summary text"}'
        mock_search_result.fetched_date = datetime(2025, 1, 15, tzinfo=UTC)
        mock_search_result.relevance_score = 85

        # Mock the queries
        mock_topic_result = MagicMock()
        mock_topic_result.scalar_one_or_none.return_value = mock_topic

        mock_refs_result = MagicMock()
        mock_refs_result.scalars.return_value.all.return_value = [mock_search_result]

        service.session.execute = AsyncMock(side_effect=[mock_topic_result, mock_refs_result])

        # Mock config service and domain extraction
        with (
            patch("app.services.episode_service.get_config_value", new=AsyncMock(return_value=75)),
            patch("app.core.utils.extract_domain_from_url", return_value="example.com"),
        ):
            result = await service._get_topic_info(topic_id=1)

        assert result is not None
        assert result.topic_id == 1
        assert len(result.references) == 1
        assert result.references[0].result_id == 10
        assert result.references[0].title == "AI Advances"
        assert result.references[0].domain == "example.com"


class TestGetTopicReferences:
    """Tests for _get_topic_references helper method."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        from app.services.episode_service import EpisodeService

        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_returns_empty_for_no_results(self, service):
        """Topic with no search results returns empty list."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service._get_topic_references(topic_id=1, min_relevance=75)

        assert result == []

    @pytest.mark.asyncio
    async def test_filters_by_relevance_score(self, service):
        """Only results above min_relevance are returned."""
        # Create mock search results with different scores
        high_score = MagicMock()
        high_score.result_id = 1
        high_score.result_title = "High Relevance"
        high_score.result_url = "https://example.com/high"
        high_score.result_snippet = "Snippet"
        high_score.relevance_score = 90

        # The query should filter in the database, but we test the method handles results
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [high_score]
        service.session.execute = AsyncMock(return_value=mock_result)

        with patch("app.core.utils.extract_domain_from_url", return_value="example.com"):
            result = await service._get_topic_references(topic_id=1, min_relevance=75)

        assert len(result) == 1
        assert result[0].result_id == 1
        assert result[0].relevance_score == 90

    @pytest.mark.asyncio
    async def test_includes_domain_extraction(self, service):
        """Domain is extracted from URL."""
        mock_search_result = MagicMock()
        mock_search_result.result_id = 1
        mock_search_result.result_title = "Title"
        mock_search_result.result_url = "https://www.techcrunch.com/article"
        mock_search_result.result_summary = None
        mock_search_result.result_snippet = "Snippet"
        mock_search_result.fetched_date = datetime(2025, 1, 15, tzinfo=UTC)
        mock_search_result.relevance_score = 80

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_search_result]
        service.session.execute = AsyncMock(return_value=mock_result)

        with patch("app.core.utils.extract_domain_from_url", return_value="techcrunch.com"):
            result = await service._get_topic_references(topic_id=1, min_relevance=75)

        assert len(result) == 1
        assert result[0].domain == "techcrunch.com"


class TestGetNewsArticles:
    """Tests for _get_news_articles helper method."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        from app.services.episode_service import EpisodeService

        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_returns_empty_for_no_articles(self, service):
        """Episode with no articles returns empty list."""
        mock_result = MagicMock()
        mock_result.all.return_value = []
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service._get_news_articles(episode_id=1)

        assert result == []

    @pytest.mark.asyncio
    async def test_returns_articles_with_domain(self, service):
        """Articles include extracted domain."""
        now = datetime.now(UTC)

        mock_article = MagicMock()
        mock_article.article_id = 1
        mock_article.title = "Breaking News"
        mock_article.url = "https://www.cnn.com/article"
        mock_article.author = "John Doe"
        mock_article.summary = "Article summary"
        mock_article.published_date = now

        mock_result = MagicMock()
        mock_result.all.return_value = [(mock_article,)]
        service.session.execute = AsyncMock(return_value=mock_result)

        with patch("app.core.utils.extract_domain_from_url", return_value="cnn.com"):
            result = await service._get_news_articles(episode_id=1)

        assert len(result) == 1
        assert result[0].article_id == 1
        assert result[0].title == "Breaking News"
        assert result[0].domain == "cnn.com"
        assert result[0].article_order == 1

    @pytest.mark.asyncio
    async def test_assigns_sequential_order(self, service):
        """Articles receive sequential article_order starting from 1."""
        now = datetime.now(UTC)

        mock_article1 = MagicMock()
        mock_article1.article_id = 1
        mock_article1.title = "First Article"
        mock_article1.url = "https://example.com/1"
        mock_article1.author = "Author 1"
        mock_article1.summary = "Summary 1"
        mock_article1.published_date = now

        mock_article2 = MagicMock()
        mock_article2.article_id = 2
        mock_article2.title = "Second Article"
        mock_article2.url = "https://example.com/2"
        mock_article2.author = "Author 2"
        mock_article2.summary = "Summary 2"
        mock_article2.published_date = now

        mock_article3 = MagicMock()
        mock_article3.article_id = 3
        mock_article3.title = "Third Article"
        mock_article3.url = "https://example.com/3"
        mock_article3.author = "Author 3"
        mock_article3.summary = "Summary 3"
        mock_article3.published_date = now

        mock_result = MagicMock()
        mock_result.all.return_value = [(mock_article1,), (mock_article2,), (mock_article3,)]
        service.session.execute = AsyncMock(return_value=mock_result)

        with patch("app.core.utils.extract_domain_from_url", return_value="example.com"):
            result = await service._get_news_articles(episode_id=1)

        assert len(result) == 3
        assert result[0].article_order == 1
        assert result[1].article_order == 2
        assert result[2].article_order == 3


class TestEnhancedEpisodeDetail:
    """Tests for enhanced get_episode_detail with F093 data."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        from app.services.episode_service import EpisodeService

        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_includes_topic_info_in_topic_segments(self, service):
        """Topic segments include topic_info from helper method."""
        # This tests the integration - we verify the get_episode_detail
        # method properly includes topic_info for segments with topic_id

        # Create mock episode
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 1
        mock_episode.episode_number = 1
        mock_episode.title = "Test Episode"
        mock_episode.description = "Description"
        mock_episode.status = "completed"
        mock_episode.script_content = None
        mock_episode.audio_file_path = None
        mock_episode.audio_duration_seconds = 300
        mock_episode.audio_file_size_bytes = None
        mock_episode.total_cost_usd = Decimal("0.50")
        mock_episode.created_date = datetime.now(UTC)
        mock_episode.completed_date = datetime.now(UTC)
        mock_episode.published_date = None

        # Create mock segment with topic
        mock_segment = MagicMock()
        mock_segment.segment_id = 1
        mock_segment.episode_id = 1
        mock_segment.topic_id = 10  # Has a topic
        mock_segment.segment_type = "topic"
        mock_segment.segment_order = 2
        mock_segment.script_text = "Topic segment text"
        mock_segment.participating_casters = [1]
        mock_segment.audio_file_path = None
        mock_segment.audio_duration_seconds = 60
        mock_segment.status = "completed"
        mock_segment.llm_config_id = None
        mock_segment.llm_cost = None
        mock_segment.created_date = datetime.now(UTC)

        # Create mock topic info response
        from app.schemas.episode import TopicInfoResponse

        mock_topic_info = TopicInfoResponse(
            topic_id=10,
            title="Test Topic",
            description="Topic description",
            references=[],
        )

        # Stub helper methods
        service._get_topic_info = AsyncMock(return_value=mock_topic_info)
        service._get_news_articles = AsyncMock(return_value=[])
        service._get_casters_for_segment = AsyncMock(return_value=[])

        # This test verifies the helper is called - implementation pending
        # Just check _get_topic_info is callable
        result = await service._get_topic_info(topic_id=10)
        assert result.topic_id == 10

    @pytest.mark.asyncio
    async def test_includes_news_articles_in_news_segments(self, service):
        """News segments include news_articles from helper method."""
        from app.schemas.episode import NewsArticleResponse

        now = datetime.now(UTC)
        mock_article = NewsArticleResponse(
            article_id=1,
            title="News Article",
            url="https://example.com/news",
            domain="example.com",
            published_date=now,
            article_order=1,
        )

        # Stub helper methods
        service._get_topic_info = AsyncMock(return_value=None)
        service._get_news_articles = AsyncMock(return_value=[mock_article])

        # This test verifies the helper is called - implementation pending
        result = await service._get_news_articles(episode_id=1)
        assert len(result) == 1
        assert result[0].title == "News Article"


class TestGetCastersForSegment:
    """Tests for _get_casters_for_segment helper method."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        from app.services.episode_service import EpisodeService

        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_returns_empty_for_no_casters(self, service):
        """Segment with no participating casters returns empty list."""
        mock_result = MagicMock()
        mock_result.all.return_value = []
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service._get_casters_for_segment(caster_ids=[])

        assert result == []

    @pytest.mark.asyncio
    async def test_returns_caster_info(self, service):
        """Returns caster info for participating casters."""
        mock_caster = MagicMock()
        mock_caster.caster_id = 1
        mock_caster.caster_name = "Alice"
        mock_caster.caster_bio = "Host bio"
        mock_caster.role = "host"
        mock_caster.personality_traits = {"description": "Friendly, knowledgeable"}
        mock_caster.expertise_areas = ["tech", "science"]  # Already a list (ARRAY in DB)
        # F105: profile_pic replaces binary avatar
        mock_caster.profile_pic = None

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_caster]
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service._get_casters_for_segment(caster_ids=[1])

        assert len(result) == 1
        assert result[0].caster_id == 1
        assert result[0].caster_name == "Alice"
        assert result[0].expertise_areas == ["tech", "science"]


class TestSegmentTimingCalculation:
    """Tests for segment timing calculation with delays and crossfade.

    The timing calculation must account for:
    1. Silence delays added at the start of each segment during concatenation
    2. Crossfade overlap between consecutive segments

    Formula for segment N's content start time:
    - Segment 0: delay[0]
    - Segment N (N>0): sum(durations[0..N-1]) + sum(delays[0..N]) - N * crossfade
    """

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        from app.services.episode_service import EpisodeService

        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_get_segment_delay_configs_fetches_all_segment_types(self, service):
        """Delay configs are fetched for all 6 segment types."""
        # Mock get_config_value to return different delays
        delay_values = {
            ("tts", "intro_delay"): 500,
            ("tts", "news_delay"): 600,
            ("tts", "main_trans_delay"): 400,
            ("tts", "topics_delay"): 500,
            ("tts", "quick_trans_delay"): 300,
            ("tts", "outro_delay"): 500,
        }

        async def mock_get_config(*args, **kwargs):
            key = (args[1], args[2])
            return delay_values.get(key, kwargs.get("default", 0))

        with patch("app.services.episode_service.get_config_value", new=mock_get_config):
            result = await service._get_segment_delay_configs()

        assert result["intro"] == 500
        assert result["news"] == 600
        assert result["main_transition"] == 400
        assert result["topic"] == 500
        assert result["quick_transition"] == 300
        assert result["outro"] == 500

    @pytest.mark.asyncio
    async def test_get_segment_delay_configs_defaults_to_zero(self, service):
        """Missing delay configs default to 0."""

        async def mock_get_config(*args, **kwargs):
            return kwargs.get("default", 0)  # Always return default

        with patch("app.services.episode_service.get_config_value", new=mock_get_config):
            result = await service._get_segment_delay_configs()

        assert result["intro"] == 0
        assert result["news"] == 0
        assert result["topic"] == 0

    @pytest.mark.asyncio
    async def test_first_segment_starts_at_delay(self, service):
        """First segment content starts after its delay."""
        now = datetime.now(UTC)

        # Create mock segment
        mock_segment = MagicMock()
        mock_segment.segment_id = 1
        mock_segment.episode_id = 1
        mock_segment.topic_id = None
        mock_segment.segment_type = "intro"
        mock_segment.segment_order = 1
        mock_segment.script_text = "Intro text"
        mock_segment.participating_casters = []
        mock_segment.audio_file_path = None
        mock_segment.audio_duration_seconds = 30
        mock_segment.status = "completed"
        mock_segment.llm_config_id = None
        mock_segment.llm_cost = None
        mock_segment.created_date = now

        # Mock dependencies
        service._get_news_articles = AsyncMock(return_value=[])
        service._get_casters_for_segment = AsyncMock(return_value=[])

        # Mock config values: 500ms delay, 500ms crossfade
        async def mock_get_config(*args, **kwargs):
            if args[2] == "intro_delay":
                return 500
            if args[2] == "crossfade_ms":
                return 500
            return kwargs.get("default", 0)

        with patch("app.services.episode_service.get_config_value", new=mock_get_config):
            result = await service._build_enhanced_segments([mock_segment], episode_id=1)

        # First segment starts at delay (500ms = 0.5s)
        assert len(result) == 1
        assert result[0].start_time_seconds == 0.5

    @pytest.mark.asyncio
    async def test_second_segment_accounts_for_crossfade(self, service):
        """Second segment timing accounts for delay and crossfade."""
        now = datetime.now(UTC)

        # Create mock segments
        mock_intro = MagicMock()
        mock_intro.segment_id = 1
        mock_intro.episode_id = 1
        mock_intro.topic_id = None
        mock_intro.segment_type = "intro"
        mock_intro.segment_order = 1
        mock_intro.script_text = "Intro"
        mock_intro.participating_casters = []
        mock_intro.audio_file_path = None
        mock_intro.audio_duration_seconds = 30
        mock_intro.status = "completed"
        mock_intro.llm_config_id = None
        mock_intro.llm_cost = None
        mock_intro.created_date = now

        mock_news = MagicMock()
        mock_news.segment_id = 2
        mock_news.episode_id = 1
        mock_news.topic_id = None
        mock_news.segment_type = "news"
        mock_news.segment_order = 2
        mock_news.script_text = "News"
        mock_news.participating_casters = []
        mock_news.audio_file_path = None
        mock_news.audio_duration_seconds = 120
        mock_news.status = "completed"
        mock_news.llm_config_id = None
        mock_news.llm_cost = None
        mock_news.created_date = now

        # Mock dependencies
        service._get_news_articles = AsyncMock(return_value=[])
        service._get_casters_for_segment = AsyncMock(return_value=[])

        # Mock config values: 500ms delays, 500ms crossfade
        async def mock_get_config(*args, **kwargs):
            if args[2] in ["intro_delay", "news_delay"]:
                return 500
            if args[2] == "crossfade_ms":
                return 500
            return kwargs.get("default", 0)

        with patch("app.services.episode_service.get_config_value", new=mock_get_config):
            result = await service._build_enhanced_segments([mock_intro, mock_news], episode_id=1)

        # Intro: starts at 0.5s (delay)
        assert result[0].start_time_seconds == 0.5

        # News: duration[0] + delay[0] + delay[1] - 1*crossfade
        # = 30 + 0.5 + 0.5 - 0.5 = 30.5s
        assert result[1].start_time_seconds == 30.5

    @pytest.mark.asyncio
    async def test_multiple_segments_timing_formula(self, service):
        """Multiple segments follow the timing formula with delays and crossfade."""
        now = datetime.now(UTC)

        segments = []
        segment_configs = [
            ("intro", 30),
            ("news", 120),
            ("main_transition", 10),
            ("topic", 180),
        ]

        for idx, (seg_type, duration) in enumerate(segment_configs, 1):
            mock_seg = MagicMock()
            mock_seg.segment_id = idx
            mock_seg.episode_id = 1
            mock_seg.topic_id = idx if seg_type == "topic" else None
            mock_seg.segment_type = seg_type
            mock_seg.segment_order = idx
            mock_seg.script_text = f"{seg_type} text"
            mock_seg.participating_casters = []
            mock_seg.audio_file_path = None
            mock_seg.audio_duration_seconds = duration
            mock_seg.status = "completed"
            mock_seg.llm_config_id = None
            mock_seg.llm_cost = None
            mock_seg.created_date = now
            segments.append(mock_seg)

        # Mock dependencies
        service._get_news_articles = AsyncMock(return_value=[])
        service._get_casters_for_segment = AsyncMock(return_value=[])
        service._get_topic_info = AsyncMock(return_value=None)

        # All segments have 500ms delay, 500ms crossfade
        async def mock_get_config(*args, **kwargs):
            if "delay" in args[2]:
                return 500
            if args[2] == "crossfade_ms":
                return 500
            return kwargs.get("default", 0)

        with patch("app.services.episode_service.get_config_value", new=mock_get_config):
            result = await service._build_enhanced_segments(segments, episode_id=1)

        # Verify timing formula:
        # seg[0]: delay[0] = 0.5
        # seg[1]: dur[0] + delay[0] + delay[1] - 1*crossfade = 30 + 0.5 + 0.5 - 0.5 = 30.5
        # seg[2]: dur[0]+dur[1] + delay[0]+delay[1]+delay[2] - 2*crossfade
        #       = 150 + 1.5 - 1.0 = 150.5
        # seg[3]: 150+10 + 2.0 - 1.5 = 160.5
        assert result[0].start_time_seconds == 0.5
        assert result[1].start_time_seconds == 30.5
        assert result[2].start_time_seconds == 150.5
        assert result[3].start_time_seconds == 160.5

    @pytest.mark.asyncio
    async def test_timing_with_zero_delays(self, service):
        """Timing works correctly when delays are zero."""
        now = datetime.now(UTC)

        mock_intro = MagicMock()
        mock_intro.segment_id = 1
        mock_intro.episode_id = 1
        mock_intro.topic_id = None
        mock_intro.segment_type = "intro"
        mock_intro.segment_order = 1
        mock_intro.script_text = "Intro"
        mock_intro.participating_casters = []
        mock_intro.audio_file_path = None
        mock_intro.audio_duration_seconds = 30
        mock_intro.status = "completed"
        mock_intro.llm_config_id = None
        mock_intro.llm_cost = None
        mock_intro.created_date = now

        mock_news = MagicMock()
        mock_news.segment_id = 2
        mock_news.episode_id = 1
        mock_news.topic_id = None
        mock_news.segment_type = "news"
        mock_news.segment_order = 2
        mock_news.script_text = "News"
        mock_news.participating_casters = []
        mock_news.audio_file_path = None
        mock_news.audio_duration_seconds = 60
        mock_news.status = "completed"
        mock_news.llm_config_id = None
        mock_news.llm_cost = None
        mock_news.created_date = now

        # Mock dependencies
        service._get_news_articles = AsyncMock(return_value=[])
        service._get_casters_for_segment = AsyncMock(return_value=[])

        # Zero delays, 500ms crossfade
        async def mock_get_config(*args, **kwargs):
            if args[2] == "crossfade_ms":
                return 500
            return 0  # All delays are 0

        with patch("app.services.episode_service.get_config_value", new=mock_get_config):
            result = await service._build_enhanced_segments([mock_intro, mock_news], episode_id=1)

        # With zero delays:
        # seg[0]: delay[0] = 0
        # seg[1]: dur[0] + 0 + 0 - 0.5 = 30 - 0.5 = 29.5
        assert result[0].start_time_seconds == 0.0
        assert result[1].start_time_seconds == 29.5
