"""
Unit Tests for Episode Workflow Service

Tests the episode workflow orchestration service with mocked dependencies.
Follows TDD principles with comprehensive coverage of all methods and edge cases.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch, call
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.services.episode_workflow_service import EpisodeWorkflowService
from app.models.episode import Episode, EpisodeSegment
from app.models.podcast import Podcast
from app.models.caster import Caster
from app.models.topic import Topic, EpisodeTopic
from app.models.classification import RSSArticleClassification
from app.models.rss import RSSArticle


@pytest.mark.unit
class TestEpisodeWorkflowServiceInitialization:
    """Test service initialization"""

    @pytest.mark.asyncio
    async def test_service_initialization(self, mock_db_session):
        """Should initialize service with all sub-services"""
        service = EpisodeWorkflowService(mock_db_session)

        assert service.db == mock_db_session
        assert service.topic_service is not None
        assert service.script_service is not None
        assert service.caster_service is not None
        assert service.article_service is not None


@pytest.mark.unit
class TestGenerateCompleteEpisode:
    """Test complete episode generation workflow"""

    @pytest.fixture
    def mock_episode(self):
        """Create mock episode object"""
        episode = MagicMock(spec=Episode)
        episode.episode_id = 1
        episode.podcast_id = 1
        episode.status = "pending"
        episode.error_message = None
        return episode

    @pytest.fixture
    def mock_articles(self):
        """Create mock articles with classifications"""
        articles = []
        for i in range(5):
            article = MagicMock(spec=RSSArticle)
            article.article_id = i + 1
            article.title = f"Article {i+1}"
            article.content = f"Content {i+1}"

            classification = MagicMock(spec=RSSArticleClassification)
            classification.article_id = i + 1
            classification.confidence_score = 90 + i

            articles.append((article, classification))
        return articles

    @pytest.fixture
    def mock_topics(self):
        """Create mock topics"""
        topics = []
        for i in range(3):
            topic = MagicMock(spec=Topic)
            topic.topic_id = i + 1
            topic.topic_title = f"Topic {i+1}"
            topic.topic_description = f"Description {i+1}"
            topics.append(topic)
        return topics

    @pytest.fixture
    def mock_segments(self):
        """Create mock episode segments"""
        segments = []
        segment_types = ["intro", "news", "main_transition", "topic", "outro"]
        for i, seg_type in enumerate(segment_types):
            segment = MagicMock(spec=EpisodeSegment)
            segment.segment_id = i + 1
            segment.segment_type = seg_type
            segment.script = f"Script for {seg_type}"
            segments.append(segment)
        return segments

    @pytest.mark.asyncio
    async def test_generate_complete_episode_success(
        self, mock_db_session, mock_episode, mock_articles, mock_topics, mock_segments
    ):
        """Should successfully generate complete episode through all steps"""
        # Setup mocks
        mock_db_session.get = AsyncMock(return_value=mock_episode)
        mock_db_session.commit = AsyncMock()

        service = EpisodeWorkflowService(mock_db_session)

        # Mock private methods
        service._select_articles_for_episode = AsyncMock(return_value=mock_articles)
        service._discover_and_assign_topics = AsyncMock(return_value=mock_topics)
        service._generate_all_scripts = AsyncMock(return_value=mock_segments)

        # Execute
        result = await service.generate_complete_episode(episode_id=1, target_topic_count=3)

        # Verify
        assert result == mock_episode
        mock_db_session.get.assert_called_once_with(Episode, 1)

        # Verify status transitions
        assert mock_episode.status == "generating_audio"
        assert mock_episode.script_generated_at is not None

        # Verify workflow steps called
        service._select_articles_for_episode.assert_called_once_with(mock_episode)
        service._discover_and_assign_topics.assert_called_once_with(
            mock_episode, mock_articles, 3
        )
        service._generate_all_scripts.assert_called_once_with(
            mock_episode, mock_topics, mock_articles
        )

        # Verify commits (status updates + final)
        assert mock_db_session.commit.call_count >= 3

    @pytest.mark.asyncio
    async def test_generate_complete_episode_not_found(self, mock_db_session):
        """Should raise ValueError when episode not found"""
        mock_db_session.get = AsyncMock(return_value=None)

        service = EpisodeWorkflowService(mock_db_session)

        with pytest.raises(ValueError, match="Episode 999 not found"):
            await service.generate_complete_episode(episode_id=999)

    @pytest.mark.asyncio
    @patch("app.services.episode_service.create_storage_service")
    async def test_generate_complete_episode_article_selection_fails(
        self, mock_create_storage, mock_db_session, mock_episode
    ):
        """Should handle article selection failure and update episode status"""
        mock_create_storage.return_value = MagicMock()
        mock_db_session.get = AsyncMock(return_value=mock_episode)
        mock_db_session.commit = AsyncMock()

        service = EpisodeWorkflowService(mock_db_session)
        service._select_articles_for_episode = AsyncMock(
            side_effect=Exception("Article selection failed")
        )

        with pytest.raises(Exception, match="Article selection failed"):
            await service.generate_complete_episode(episode_id=1)

        # Verify error handling
        assert mock_episode.status == "failed"
        assert mock_episode.error_message == "Article selection failed"
        mock_db_session.commit.assert_called()

    @pytest.mark.asyncio
    @patch("app.services.episode_service.create_storage_service")
    async def test_generate_complete_episode_topic_discovery_fails(
        self, mock_create_storage, mock_db_session, mock_episode, mock_articles
    ):
        """Should handle topic discovery failure and update episode status"""
        mock_create_storage.return_value = MagicMock()
        mock_db_session.get = AsyncMock(return_value=mock_episode)
        mock_db_session.commit = AsyncMock()

        service = EpisodeWorkflowService(mock_db_session)
        service._select_articles_for_episode = AsyncMock(return_value=mock_articles)
        service._discover_and_assign_topics = AsyncMock(
            side_effect=Exception("Topic discovery failed")
        )

        with pytest.raises(Exception, match="Topic discovery failed"):
            await service.generate_complete_episode(episode_id=1)

        assert mock_episode.status == "failed"
        assert "Topic discovery failed" in mock_episode.error_message

    @pytest.mark.asyncio
    @patch("app.services.episode_service.create_storage_service")
    async def test_generate_complete_episode_script_generation_fails(
        self, mock_create_storage, mock_db_session, mock_episode, mock_articles, mock_topics
    ):
        """Should handle script generation failure and update episode status"""
        mock_create_storage.return_value = MagicMock()
        mock_db_session.get = AsyncMock(return_value=mock_episode)
        mock_db_session.commit = AsyncMock()

        service = EpisodeWorkflowService(mock_db_session)
        service._select_articles_for_episode = AsyncMock(return_value=mock_articles)
        service._discover_and_assign_topics = AsyncMock(return_value=mock_topics)
        service._generate_all_scripts = AsyncMock(
            side_effect=Exception("Script generation failed")
        )

        with pytest.raises(Exception, match="Script generation failed"):
            await service.generate_complete_episode(episode_id=1)

        assert mock_episode.status == "failed"
        assert "Script generation failed" in mock_episode.error_message

    @pytest.mark.asyncio
    async def test_generate_complete_episode_custom_topic_count(
        self, mock_db_session, mock_episode, mock_articles, mock_topics, mock_segments
    ):
        """Should use custom target topic count"""
        mock_db_session.get = AsyncMock(return_value=mock_episode)
        mock_db_session.commit = AsyncMock()

        service = EpisodeWorkflowService(mock_db_session)
        service._select_articles_for_episode = AsyncMock(return_value=mock_articles)
        service._discover_and_assign_topics = AsyncMock(return_value=mock_topics[:5])
        service._generate_all_scripts = AsyncMock(return_value=mock_segments)

        await service.generate_complete_episode(episode_id=1, target_topic_count=5)

        service._discover_and_assign_topics.assert_called_once_with(
            mock_episode, mock_articles, 5
        )


@pytest.mark.unit
class TestSelectArticlesForEpisode:
    """Test article selection for episode"""

    @pytest.mark.asyncio
    async def test_select_articles_for_episode_success(self, mock_db_session):
        """Should select and return articles with classifications"""
        # Setup mocks
        mock_episode = MagicMock(spec=Episode)
        mock_episode.podcast_id = 1

        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 1

        mock_classifications = []
        mock_articles = []
        for i in range(5):
            article = MagicMock(spec=RSSArticle)
            article.article_id = i + 1
            article.title = f"Article {i+1}"

            classification = MagicMock(spec=RSSArticleClassification)
            classification.article_id = i + 1

            mock_classifications.append(classification)
            mock_articles.append(article)

        mock_db_session.get = AsyncMock(side_effect=[mock_podcast] + mock_articles)

        service = EpisodeWorkflowService(mock_db_session)
        service.article_service.select_articles = AsyncMock(
            return_value=mock_classifications
        )

        result = await service._select_articles_for_episode(mock_episode)

        assert len(result) == 5
        assert all(isinstance(item, tuple) for item in result)
        assert all(len(item) == 2 for item in result)

        service.article_service.select_articles.assert_called_once_with(
            podcast_id=1, min_articles=5, max_articles=15
        )

    @pytest.mark.asyncio
    async def test_select_articles_no_classifications(self, mock_db_session):
        """Should return empty list when no classifications available"""
        mock_episode = MagicMock(spec=Episode)
        mock_episode.podcast_id = 1

        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 1

        mock_db_session.get = AsyncMock(return_value=mock_podcast)

        service = EpisodeWorkflowService(mock_db_session)
        service.article_service.select_articles = AsyncMock(return_value=[])

        result = await service._select_articles_for_episode(mock_episode)

        assert result == []

    @pytest.mark.asyncio
    async def test_select_articles_some_articles_not_found(self, mock_db_session):
        """Should skip classifications when corresponding article not found"""
        mock_episode = MagicMock(spec=Episode)
        mock_episode.podcast_id = 1

        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 1

        mock_classification = MagicMock(spec=RSSArticleClassification)
        mock_classification.article_id = 1

        # Article not found
        mock_db_session.get = AsyncMock(side_effect=[mock_podcast, None])

        service = EpisodeWorkflowService(mock_db_session)
        service.article_service.select_articles = AsyncMock(
            return_value=[mock_classification]
        )

        result = await service._select_articles_for_episode(mock_episode)

        assert result == []


@pytest.mark.unit
class TestDiscoverAndAssignTopics:
    """Test topic discovery and assignment"""

    @pytest.fixture
    def mock_episode(self):
        """Create mock episode"""
        episode = MagicMock(spec=Episode)
        episode.episode_id = 1
        episode.podcast_id = 1
        return episode

    @pytest.fixture
    def mock_articles(self):
        """Create mock articles"""
        articles = []
        for i in range(5):
            article = MagicMock(spec=RSSArticle)
            classification = MagicMock(spec=RSSArticleClassification)
            articles.append((article, classification))
        return articles

    @pytest.mark.asyncio
    async def test_discover_and_assign_topics_all_manual(
        self, mock_db_session, mock_episode, mock_articles
    ):
        """Should use all manual topics when enough are available"""
        manual_topics = [MagicMock(spec=Topic, topic_id=i) for i in range(1, 4)]

        service = EpisodeWorkflowService(mock_db_session)
        service.topic_service.select_topics_for_episode = AsyncMock(
            return_value=manual_topics
        )
        service.topic_service.discover_topics = AsyncMock()

        mock_db_session.add = MagicMock()
        mock_db_session.commit = AsyncMock()

        result = await service._discover_and_assign_topics(
            mock_episode, mock_articles, target_count=3
        )

        assert len(result) == 3
        assert result == manual_topics

        # Should not call discover_topics when enough manual topics
        service.topic_service.discover_topics.assert_not_called()

        # Verify EpisodeTopic creation
        assert mock_db_session.add.call_count == 3
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_discover_and_assign_topics_partial_manual(
        self, mock_db_session, mock_episode, mock_articles
    ):
        """Should discover additional topics when manual topics insufficient"""
        manual_topics = [MagicMock(spec=Topic, topic_id=1)]
        discovered_topics = [
            MagicMock(spec=Topic, topic_id=i) for i in range(2, 4)
        ]

        service = EpisodeWorkflowService(mock_db_session)
        service.topic_service.select_topics_for_episode = AsyncMock(
            return_value=manual_topics
        )
        service.topic_service.discover_topics = AsyncMock(
            return_value=discovered_topics
        )

        mock_db_session.add = MagicMock()
        mock_db_session.commit = AsyncMock()

        result = await service._discover_and_assign_topics(
            mock_episode, mock_articles, target_count=3
        )

        assert len(result) == 3
        assert result[0] == manual_topics[0]
        assert result[1:] == discovered_topics

        # Verify discover_topics called with correct count
        service.topic_service.discover_topics.assert_called_once_with(
            podcast_id=1, articles=mock_articles, target_count=2
        )

    @pytest.mark.asyncio
    async def test_discover_and_assign_topics_all_discovered(
        self, mock_db_session, mock_episode, mock_articles
    ):
        """Should discover all topics when no manual topics available"""
        discovered_topics = [MagicMock(spec=Topic, topic_id=i) for i in range(1, 4)]

        service = EpisodeWorkflowService(mock_db_session)
        service.topic_service.select_topics_for_episode = AsyncMock(return_value=[])
        service.topic_service.discover_topics = AsyncMock(
            return_value=discovered_topics
        )

        mock_db_session.add = MagicMock()
        mock_db_session.commit = AsyncMock()

        result = await service._discover_and_assign_topics(
            mock_episode, mock_articles, target_count=3
        )

        assert len(result) == 3
        assert result == discovered_topics

        service.topic_service.discover_topics.assert_called_once_with(
            podcast_id=1, articles=mock_articles, target_count=3
        )

    @pytest.mark.asyncio
    async def test_discover_and_assign_topics_correct_order(
        self, mock_db_session, mock_episode, mock_articles
    ):
        """Should assign topics with correct order"""
        topics = [MagicMock(spec=Topic, topic_id=i) for i in range(1, 4)]

        service = EpisodeWorkflowService(mock_db_session)
        service.topic_service.select_topics_for_episode = AsyncMock(return_value=topics)

        mock_db_session.add = MagicMock()
        mock_db_session.commit = AsyncMock()

        await service._discover_and_assign_topics(
            mock_episode, mock_articles, target_count=3
        )

        # Verify topic order in EpisodeTopic objects
        add_calls = mock_db_session.add.call_args_list
        assert len(add_calls) == 3

        for order, call_item in enumerate(add_calls, 1):
            episode_topic = call_item[0][0]
            assert episode_topic.topic_order == order
            assert episode_topic.episode_id == 1

    @pytest.mark.asyncio
    async def test_discover_and_assign_topics_excess_manual_topics(
        self, mock_db_session, mock_episode, mock_articles
    ):
        """Should limit to target_count when more manual topics available"""
        manual_topics = [MagicMock(spec=Topic, topic_id=i) for i in range(1, 6)]

        service = EpisodeWorkflowService(mock_db_session)
        service.topic_service.select_topics_for_episode = AsyncMock(
            return_value=manual_topics
        )
        service.topic_service.discover_topics = AsyncMock()

        mock_db_session.add = MagicMock()
        mock_db_session.commit = AsyncMock()

        result = await service._discover_and_assign_topics(
            mock_episode, mock_articles, target_count=3
        )

        assert len(result) == 3
        assert result == manual_topics[:3]
        service.topic_service.discover_topics.assert_not_called()


@pytest.mark.unit
class TestGetSegmentConfig:
    """Test segment configuration extraction from podcast"""

    def test_get_segment_config_new_format(self, mock_db_session):
        """Should extract config from new segment_mix format (Format B - Frontend)"""
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 1
        mock_podcast.segment_mix = {
            "segments": {
                "introSegment": {"enabled": True, "targetDuration": 3},
                "newsSegment": {"enabled": True, "targetDuration": 12},
                "topicSegments": [{"enabled": True, "targetDuration": 20}],
                "outroSegment": {"enabled": False, "targetDuration": 2},
            }
        }

        service = EpisodeWorkflowService(mock_db_session)
        config = service._get_segment_config(mock_podcast)

        assert config["intro"]["enabled"] is True
        assert config["intro"]["targetDuration"] == 3
        assert config["news"]["enabled"] is True
        assert config["news"]["targetDuration"] == 12
        assert config["topics"]["enabled"] is True
        assert config["topics"]["targetDuration"] == 20
        assert config["outro"]["enabled"] is False
        assert config["outro"]["targetDuration"] == 2

    def test_get_segment_config_database_format(self, mock_db_session):
        """Should extract config from database segment_mix format (Format A - API/Database).

        This format uses 'included' and 'targetMinutes' keys with simple segment names
        (intro, news, topics, outro) instead of the frontend format.

        This is the actual format stored in the database by the podcast wizard API.
        """
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 13
        mock_podcast.segment_mix = {
            "segments": {
                "intro": {"included": False, "targetMinutes": 0.5, "estimatedMinutes": 0.5},
                "news": {"included": False, "targetMinutes": 0, "estimatedMinutes": 0},
                "topics": {"included": True, "targetMinutes": 4, "estimatedMinutes": 4},
                "outro": {"included": False, "targetMinutes": 0, "estimatedMinutes": 0},
            },
            "totalDurationMinutes": 20,
        }

        service = EpisodeWorkflowService(mock_db_session)
        config = service._get_segment_config(mock_podcast)

        # Format A uses 'included' and 'targetMinutes', should be converted correctly
        assert config["intro"]["enabled"] is False
        assert config["intro"]["targetDuration"] == 0.5
        assert config["news"]["enabled"] is False
        assert config["news"]["targetDuration"] == 0
        assert config["topics"]["enabled"] is True
        assert config["topics"]["targetDuration"] == 4  # This is the key test - should be 4, not 15!
        assert config["outro"]["enabled"] is False
        assert config["outro"]["targetDuration"] == 0

    def test_get_segment_config_database_format_all_enabled(self, mock_db_session):
        """Should extract config from database format with all segments enabled."""
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 1
        mock_podcast.segment_mix = {
            "segments": {
                "intro": {"included": True, "targetMinutes": 2},
                "news": {"included": True, "targetMinutes": 10},
                "topics": {"included": True, "targetMinutes": 15},
                "outro": {"included": True, "targetMinutes": 1},
            },
            "totalDurationMinutes": 28,
        }

        service = EpisodeWorkflowService(mock_db_session)
        config = service._get_segment_config(mock_podcast)

        assert config["intro"]["enabled"] is True
        assert config["intro"]["targetDuration"] == 2
        assert config["news"]["enabled"] is True
        assert config["news"]["targetDuration"] == 10
        assert config["topics"]["enabled"] is True
        assert config["topics"]["targetDuration"] == 15
        assert config["outro"]["enabled"] is True
        assert config["outro"]["targetDuration"] == 1

    def test_get_segment_config_legacy_format(self, mock_db_session):
        """Should extract config from legacy segment_mix format"""
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 1
        mock_podcast.segment_mix = {
            "includeIntro": True,
            "includeNews": False,
            "includeTopics": True,
            "includeOutro": True,
        }

        service = EpisodeWorkflowService(mock_db_session)
        config = service._get_segment_config(mock_podcast)

        assert config["intro"]["enabled"] is True
        assert config["news"]["enabled"] is False
        assert config["topics"]["enabled"] is True
        assert config["outro"]["enabled"] is True
        # Legacy format uses default durations
        assert config["intro"]["targetDuration"] == 2
        assert config["news"]["targetDuration"] == 10

    def test_get_segment_config_empty_segment_mix(self, mock_db_session):
        """Should return defaults when segment_mix is empty"""
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 1
        mock_podcast.segment_mix = {}

        service = EpisodeWorkflowService(mock_db_session)
        config = service._get_segment_config(mock_podcast)

        # Should use default values
        assert config["intro"]["enabled"] is True
        assert config["intro"]["targetDuration"] == 2
        assert config["news"]["enabled"] is True
        assert config["news"]["targetDuration"] == 10
        assert config["topics"]["enabled"] is True
        assert config["topics"]["targetDuration"] == 15
        assert config["outro"]["enabled"] is True
        assert config["outro"]["targetDuration"] == 1

    def test_get_segment_config_none_segment_mix(self, mock_db_session):
        """Should return defaults when segment_mix is None"""
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 1
        mock_podcast.segment_mix = None

        service = EpisodeWorkflowService(mock_db_session)
        config = service._get_segment_config(mock_podcast)

        # Should use default values
        assert config["intro"]["enabled"] is True
        assert config["news"]["enabled"] is True
        assert config["topics"]["enabled"] is True
        assert config["outro"]["enabled"] is True

    def test_get_segment_config_partial_new_format(self, mock_db_session):
        """Should handle partial segment configuration in new format"""
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 1
        mock_podcast.segment_mix = {
            "segments": {
                "newsSegment": {"enabled": True, "targetDuration": 15},
                # Missing intro, topics, outro
            }
        }

        service = EpisodeWorkflowService(mock_db_session)
        config = service._get_segment_config(mock_podcast)

        # Should use defaults for missing segments
        assert config["intro"]["enabled"] is True
        assert config["intro"]["targetDuration"] == 2
        assert config["news"]["enabled"] is True
        assert config["news"]["targetDuration"] == 15
        assert config["topics"]["targetDuration"] == 15  # default


@pytest.mark.unit
class TestGenerateAllScripts:
    """Test episode script generation for all segments"""

    @pytest.fixture
    def mock_episode(self):
        """Create mock episode"""
        episode = MagicMock(spec=Episode)
        episode.episode_id = 1
        episode.podcast_id = 1
        return episode

    @pytest.fixture
    def mock_podcast(self):
        """Create mock podcast with segment config"""
        podcast = MagicMock(spec=Podcast)
        podcast.podcast_id = 1
        podcast.segment_mix = {
            "segments": {
                "introSegment": {"enabled": True, "targetDuration": 2},
                "newsSegment": {"enabled": True, "targetDuration": 10},
                "topicSegments": [{"enabled": True, "targetDuration": 15}],
                "outroSegment": {"enabled": True, "targetDuration": 1},
            }
        }
        return podcast

    @pytest.fixture
    def mock_casters(self):
        """Create mock casters"""
        casters = [
            MagicMock(spec=Caster, caster_id=1, caster_name="Alex", is_active=True),
            MagicMock(spec=Caster, caster_id=2, caster_name="Sam", is_active=True),
        ]
        return casters

    @pytest.fixture
    def mock_topics(self):
        """Create mock topics"""
        return [
            MagicMock(spec=Topic, topic_id=i, topic_title=f"Topic {i}")
            for i in range(1, 4)
        ]

    @pytest.fixture
    def mock_articles(self):
        """Create mock articles"""
        articles = []
        for i in range(10):
            article = MagicMock(spec=RSSArticle)
            classification = MagicMock(spec=RSSArticleClassification)
            articles.append((article, classification))
        return articles

    @pytest.mark.asyncio
    async def test_generate_all_scripts_complete_workflow(
        self, mock_db_session, mock_episode, mock_podcast, mock_casters, mock_topics, mock_articles
    ):
        """Should generate all segments in correct order using podcast config"""
        # Setup database query mock for podcast and casters
        mock_db_session.get = AsyncMock(return_value=mock_podcast)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_casters
        mock_db_session.execute = AsyncMock(return_value=mock_result)
        mock_db_session.commit = AsyncMock()

        # Create mock segments
        mock_intro = MagicMock(spec=EpisodeSegment, segment_type="intro")
        mock_news = MagicMock(spec=EpisodeSegment, segment_type="news")
        mock_main_trans = MagicMock(spec=EpisodeSegment, segment_type="main_transition")
        mock_topic_seg = MagicMock(spec=EpisodeSegment, segment_type="topic")
        mock_quick_trans = MagicMock(spec=EpisodeSegment, segment_type="quick_transition")
        mock_outro = MagicMock(spec=EpisodeSegment, segment_type="outro")

        service = EpisodeWorkflowService(mock_db_session)
        service.caster_service.match_casters_to_segment = AsyncMock(
            return_value=mock_casters
        )

        # Mock script generation methods
        service.script_service.generate_intro_segment = AsyncMock(return_value=mock_intro)
        service.script_service.generate_news_segment = AsyncMock(return_value=mock_news)
        service.script_service.generate_transition_segment = AsyncMock(
            side_effect=[mock_main_trans, mock_quick_trans, mock_quick_trans]
        )
        service.script_service.generate_topic_segment = AsyncMock(
            return_value=mock_topic_seg
        )
        service.script_service.generate_outro_segment = AsyncMock(return_value=mock_outro)

        result = await service._generate_all_scripts(
            mock_episode, mock_topics, mock_articles
        )

        # Verify podcast was fetched to get segment config
        mock_db_session.get.assert_called_once_with(Podcast, 1)

        # Verify all segments generated
        # Expected: intro + news + main_trans + (topic + quick_trans) * 2 + topic + outro
        # = 1 + 1 + 1 + 2 + 2 + 1 + 1 = 9 segments
        assert len(result) == 9

        # Verify segment types in order
        assert result[0].segment_type == "intro"
        assert result[1].segment_type == "news"
        assert result[2].segment_type == "main_transition"

        # Verify script generation calls
        service.script_service.generate_intro_segment.assert_called_once()
        service.script_service.generate_news_segment.assert_called_once()
        service.script_service.generate_outro_segment.assert_called_once()

        # 3 topics = 3 topic segments
        assert service.script_service.generate_topic_segment.call_count == 3

        # 3 topics = 2 quick transitions (between topics, not after last)
        assert service.script_service.generate_transition_segment.call_count == 3

        # Verify news segment was called with config duration (10 min)
        news_call = service.script_service.generate_news_segment.call_args
        assert news_call[1]["target_duration_minutes"] == 10

    @pytest.mark.asyncio
    async def test_generate_all_scripts_no_casters_raises_error(
        self, mock_db_session, mock_episode, mock_podcast, mock_topics, mock_articles
    ):
        """Should raise error when no active casters found"""
        # Setup database query mock for podcast and casters
        mock_db_session.get = AsyncMock(return_value=mock_podcast)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        service = EpisodeWorkflowService(mock_db_session)

        with pytest.raises(ValueError, match="No active casters found"):
            await service._generate_all_scripts(
                mock_episode, mock_topics, mock_articles
            )

    @pytest.mark.asyncio
    async def test_generate_all_scripts_insufficient_articles_skips_news(
        self, mock_db_session, mock_episode, mock_podcast, mock_casters, mock_topics
    ):
        """Should skip news segment when insufficient articles"""
        # Only 2 articles (less than 3 required)
        mock_articles = [
            (MagicMock(spec=RSSArticle), MagicMock(spec=RSSArticleClassification))
            for _ in range(2)
        ]

        mock_db_session.get = AsyncMock(return_value=mock_podcast)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_casters
        mock_db_session.execute = AsyncMock(return_value=mock_result)
        mock_db_session.commit = AsyncMock()

        mock_intro = MagicMock(spec=EpisodeSegment, segment_type="intro")
        mock_topic_seg = MagicMock(spec=EpisodeSegment, segment_type="topic")
        mock_quick_trans = MagicMock(spec=EpisodeSegment, segment_type="quick_transition")
        mock_outro = MagicMock(spec=EpisodeSegment, segment_type="outro")

        service = EpisodeWorkflowService(mock_db_session)
        service.caster_service.match_casters_to_segment = AsyncMock(
            return_value=mock_casters
        )
        service.script_service.generate_intro_segment = AsyncMock(return_value=mock_intro)
        service.script_service.generate_news_segment = AsyncMock()
        service.script_service.generate_transition_segment = AsyncMock(
            return_value=mock_quick_trans
        )
        service.script_service.generate_topic_segment = AsyncMock(
            return_value=mock_topic_seg
        )
        service.script_service.generate_outro_segment = AsyncMock(return_value=mock_outro)

        result = await service._generate_all_scripts(
            mock_episode, mock_topics, mock_articles
        )

        # Should not generate news or main transition
        service.script_service.generate_news_segment.assert_not_called()

        # Verify no main_transition in results
        segment_types = [seg.segment_type for seg in result]
        assert "news" not in segment_types
        assert "main_transition" not in segment_types

    @pytest.mark.asyncio
    async def test_generate_all_scripts_uses_matched_casters(
        self, mock_db_session, mock_episode, mock_podcast, mock_casters, mock_topics, mock_articles
    ):
        """Should use matched casters for each segment type"""
        # Setup database query mock for podcast and casters
        mock_db_session.get = AsyncMock(return_value=mock_podcast)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_casters
        mock_db_session.execute = AsyncMock(return_value=mock_result)
        mock_db_session.commit = AsyncMock()

        # Different casters for different segments
        intro_casters = [mock_casters[0]]
        news_casters = [mock_casters[1]]
        topic_casters = mock_casters

        service = EpisodeWorkflowService(mock_db_session)
        service.caster_service.match_casters_to_segment = AsyncMock(
            side_effect=[intro_casters, news_casters, topic_casters, topic_casters,
                        topic_casters, intro_casters]
        )

        service.script_service.generate_intro_segment = AsyncMock(
            return_value=MagicMock(spec=EpisodeSegment)
        )
        service.script_service.generate_news_segment = AsyncMock(
            return_value=MagicMock(spec=EpisodeSegment)
        )
        service.script_service.generate_transition_segment = AsyncMock(
            return_value=MagicMock(spec=EpisodeSegment)
        )
        service.script_service.generate_topic_segment = AsyncMock(
            return_value=MagicMock(spec=EpisodeSegment)
        )
        service.script_service.generate_outro_segment = AsyncMock(
            return_value=MagicMock(spec=EpisodeSegment)
        )

        await service._generate_all_scripts(mock_episode, mock_topics, mock_articles)

        # Verify intro used matched casters
        intro_call = service.script_service.generate_intro_segment.call_args
        assert intro_call[1]["casters"] == intro_casters

        # Verify news used matched casters
        news_call = service.script_service.generate_news_segment.call_args
        assert news_call[1]["casters"] == news_casters

    @pytest.mark.asyncio
    async def test_generate_all_scripts_fallback_to_all_casters(
        self, mock_db_session, mock_episode, mock_podcast, mock_casters, mock_topics, mock_articles
    ):
        """Should fallback to all casters when matching returns None"""
        # Setup database query mock for podcast and casters
        mock_db_session.get = AsyncMock(return_value=mock_podcast)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_casters
        mock_db_session.execute = AsyncMock(return_value=mock_result)
        mock_db_session.commit = AsyncMock()

        service = EpisodeWorkflowService(mock_db_session)
        # Return None for caster matching (no specific match)
        service.caster_service.match_casters_to_segment = AsyncMock(return_value=None)

        service.script_service.generate_intro_segment = AsyncMock(
            return_value=MagicMock(spec=EpisodeSegment)
        )
        service.script_service.generate_news_segment = AsyncMock(
            return_value=MagicMock(spec=EpisodeSegment)
        )
        service.script_service.generate_transition_segment = AsyncMock(
            return_value=MagicMock(spec=EpisodeSegment)
        )
        service.script_service.generate_topic_segment = AsyncMock(
            return_value=MagicMock(spec=EpisodeSegment)
        )
        service.script_service.generate_outro_segment = AsyncMock(
            return_value=MagicMock(spec=EpisodeSegment)
        )

        await service._generate_all_scripts(mock_episode, mock_topics, mock_articles)

        # Verify intro used all casters as fallback
        intro_call = service.script_service.generate_intro_segment.call_args
        assert intro_call[1]["casters"] == mock_casters

    @pytest.mark.asyncio
    async def test_generate_all_scripts_topics_disabled_skips_topic_segments(
        self, mock_db_session, mock_episode, mock_casters, mock_topics, mock_articles
    ):
        """Should skip topic segments when topics are disabled in segment_mix configuration.

        This is a critical test for the bug fix where episodes were including topic segments
        even when topics.included was set to False in the podcast configuration.
        """
        # Create podcast with topics DISABLED
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 1
        mock_podcast.segment_mix = {
            "segments": {
                "intro": {"included": True, "targetMinutes": 0.5},
                "news": {"included": True, "targetMinutes": 11},
                "topics": {"included": False, "targetMinutes": 0},  # Topics disabled!
                "outro": {"included": False, "targetMinutes": 0},
            },
            "totalDurationMinutes": 11.5,
        }

        mock_db_session.get = AsyncMock(return_value=mock_podcast)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_casters
        mock_db_session.execute = AsyncMock(return_value=mock_result)
        mock_db_session.commit = AsyncMock()

        mock_intro = MagicMock(spec=EpisodeSegment, segment_type="intro")
        mock_news = MagicMock(spec=EpisodeSegment, segment_type="news")

        service = EpisodeWorkflowService(mock_db_session)
        service.caster_service.match_casters_to_segment = AsyncMock(return_value=mock_casters)

        service.script_service.generate_intro_segment = AsyncMock(return_value=mock_intro)
        service.script_service.generate_news_segment = AsyncMock(return_value=mock_news)
        service.script_service.generate_transition_segment = AsyncMock()
        service.script_service.generate_topic_segment = AsyncMock()
        service.script_service.generate_outro_segment = AsyncMock()

        result = await service._generate_all_scripts(mock_episode, mock_topics, mock_articles)

        # Verify topic segments were NOT generated
        service.script_service.generate_topic_segment.assert_not_called()

        # Verify main_transition to topics was NOT generated (since topics are disabled)
        service.script_service.generate_transition_segment.assert_not_called()

        # Verify only intro and news segments were created
        segment_types = [seg.segment_type for seg in result]
        assert "intro" in segment_types
        assert "news" in segment_types
        assert "topic" not in segment_types
        assert "main_transition" not in segment_types
        assert "quick_transition" not in segment_types

        # Should only have 2 segments (intro + news)
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_generate_all_scripts_topics_disabled_no_main_transition(
        self, mock_db_session, mock_episode, mock_casters, mock_topics, mock_articles
    ):
        """Should not generate main_transition when topics are disabled.

        The main_transition segment is used to transition from news to topics.
        If topics are disabled, this transition should not be generated.
        """
        # Create podcast with topics DISABLED but news ENABLED
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 1
        mock_podcast.segment_mix = {
            "segments": {
                "intro": {"included": True, "targetMinutes": 0.5},
                "news": {"included": True, "targetMinutes": 11},
                "topics": {"included": False, "targetMinutes": 0},  # Topics disabled!
                "outro": {"included": True, "targetMinutes": 0.5},
            },
            "totalDurationMinutes": 12,
        }

        mock_db_session.get = AsyncMock(return_value=mock_podcast)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_casters
        mock_db_session.execute = AsyncMock(return_value=mock_result)
        mock_db_session.commit = AsyncMock()

        mock_intro = MagicMock(spec=EpisodeSegment, segment_type="intro")
        mock_news = MagicMock(spec=EpisodeSegment, segment_type="news")
        mock_outro = MagicMock(spec=EpisodeSegment, segment_type="outro")

        service = EpisodeWorkflowService(mock_db_session)
        service.caster_service.match_casters_to_segment = AsyncMock(return_value=mock_casters)

        service.script_service.generate_intro_segment = AsyncMock(return_value=mock_intro)
        service.script_service.generate_news_segment = AsyncMock(return_value=mock_news)
        service.script_service.generate_transition_segment = AsyncMock()
        service.script_service.generate_topic_segment = AsyncMock()
        service.script_service.generate_outro_segment = AsyncMock(return_value=mock_outro)

        result = await service._generate_all_scripts(mock_episode, mock_topics, mock_articles)

        # Verify no transition segments were generated (no main_transition or quick_transition)
        service.script_service.generate_transition_segment.assert_not_called()

        # Verify the expected segments: intro, news, outro
        segment_types = [seg.segment_type for seg in result]
        assert segment_types == ["intro", "news", "outro"]

    @pytest.mark.asyncio
    async def test_generate_all_scripts_topics_enabled_generates_topics(
        self, mock_db_session, mock_episode, mock_casters, mock_topics, mock_articles
    ):
        """Should generate topic segments when topics are explicitly enabled.

        This test confirms normal behavior when topics are enabled.
        """
        # Create podcast with topics ENABLED
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 1
        mock_podcast.segment_mix = {
            "segments": {
                "intro": {"included": True, "targetMinutes": 0.5},
                "news": {"included": True, "targetMinutes": 5},
                "topics": {"included": True, "targetMinutes": 15},  # Topics enabled!
                "outro": {"included": True, "targetMinutes": 0.5},
            },
            "totalDurationMinutes": 21,
        }

        mock_db_session.get = AsyncMock(return_value=mock_podcast)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_casters
        mock_db_session.execute = AsyncMock(return_value=mock_result)
        mock_db_session.commit = AsyncMock()

        mock_intro = MagicMock(spec=EpisodeSegment, segment_type="intro")
        mock_news = MagicMock(spec=EpisodeSegment, segment_type="news")
        mock_main_trans = MagicMock(spec=EpisodeSegment, segment_type="main_transition")
        mock_topic_seg = MagicMock(spec=EpisodeSegment, segment_type="topic")
        mock_quick_trans = MagicMock(spec=EpisodeSegment, segment_type="quick_transition")
        mock_outro = MagicMock(spec=EpisodeSegment, segment_type="outro")

        service = EpisodeWorkflowService(mock_db_session)
        service.caster_service.match_casters_to_segment = AsyncMock(return_value=mock_casters)

        service.script_service.generate_intro_segment = AsyncMock(return_value=mock_intro)
        service.script_service.generate_news_segment = AsyncMock(return_value=mock_news)
        service.script_service.generate_transition_segment = AsyncMock(
            side_effect=[mock_main_trans, mock_quick_trans, mock_quick_trans]
        )
        service.script_service.generate_topic_segment = AsyncMock(return_value=mock_topic_seg)
        service.script_service.generate_outro_segment = AsyncMock(return_value=mock_outro)

        result = await service._generate_all_scripts(mock_episode, mock_topics, mock_articles)

        # Verify topic segments WERE generated (3 topics)
        assert service.script_service.generate_topic_segment.call_count == 3

        # Verify transitions were generated (1 main + 2 quick between topics)
        assert service.script_service.generate_transition_segment.call_count == 3

        # Expected: intro + news + main_trans + topic*3 + quick_trans*2 + outro = 9 segments
        assert len(result) == 9


@pytest.mark.unit
class TestGenerateScriptsForExistingEpisode:
    """Test script generation for episodes with existing topics"""

    @pytest.fixture
    def mock_episode(self):
        """Create mock episode"""
        episode = MagicMock(spec=Episode)
        episode.episode_id = 1
        episode.podcast_id = 1
        episode.status = "pending"
        return episode

    @pytest.fixture
    def mock_topics(self):
        """Create mock topics"""
        return [
            MagicMock(spec=Topic, topic_id=i, topic_title=f"Topic {i}")
            for i in range(1, 4)
        ]

    @pytest.mark.asyncio
    async def test_generate_scripts_for_existing_episode_success(
        self, mock_db_session, mock_episode, mock_topics
    ):
        """Should generate scripts using existing topic assignments"""
        # Create mock podcast with segment_mix attribute
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.segment_mix = {}

        # Use side_effect to return different mocks based on call order
        # First call gets Episode, second call gets Podcast
        mock_db_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])
        mock_db_session.commit = AsyncMock()

        # Mock topic query
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_topics
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        mock_articles = [(MagicMock(), MagicMock())] * 5
        mock_segments = [MagicMock(spec=EpisodeSegment)] * 7

        service = EpisodeWorkflowService(mock_db_session)
        service._select_articles_for_episode = AsyncMock(return_value=mock_articles)
        service._generate_all_scripts = AsyncMock(return_value=mock_segments)

        result = await service.generate_scripts_for_existing_episode(episode_id=1)

        assert result == mock_episode
        assert mock_episode.status == "generating_audio"
        assert mock_episode.script_generated_at is not None

        service._select_articles_for_episode.assert_called_once_with(mock_episode)
        service._generate_all_scripts.assert_called_once()

    @pytest.mark.asyncio
    async def test_generate_scripts_for_existing_episode_not_found(
        self, mock_db_session
    ):
        """Should raise error when episode not found"""
        mock_db_session.get = AsyncMock(return_value=None)

        service = EpisodeWorkflowService(mock_db_session)

        with pytest.raises(ValueError, match="Episode 999 not found"):
            await service.generate_scripts_for_existing_episode(episode_id=999)

    @pytest.mark.asyncio
    @patch("app.services.episode_service.create_storage_service")
    async def test_generate_scripts_for_existing_episode_no_topics(
        self, mock_create_storage, mock_db_session, mock_episode
    ):
        """Should raise error when no topics assigned"""
        mock_create_storage.return_value = MagicMock()

        # Create mock podcast with segment_mix attribute (topics enabled by default)
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.segment_mix = {}

        # Use side_effect to return different mocks based on call order
        mock_db_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])

        # Mock empty topic query
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        service = EpisodeWorkflowService(mock_db_session)

        with pytest.raises(ValueError, match="No topics assigned to episode 1"):
            await service.generate_scripts_for_existing_episode(episode_id=1)

    @pytest.mark.asyncio
    @patch("app.services.episode_service.create_storage_service")
    async def test_generate_scripts_for_existing_episode_handles_errors(
        self, mock_create_storage, mock_db_session, mock_episode, mock_topics
    ):
        """Should handle errors and update episode status"""
        mock_create_storage.return_value = MagicMock()

        # Create mock podcast with segment_mix attribute
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.segment_mix = {}

        # Use side_effect to return different mocks based on call order
        mock_db_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])
        mock_db_session.commit = AsyncMock()

        # Mock topic query
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_topics
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        service = EpisodeWorkflowService(mock_db_session)
        service._select_articles_for_episode = AsyncMock(
            side_effect=Exception("Article fetch failed")
        )

        with pytest.raises(Exception, match="Article fetch failed"):
            await service.generate_scripts_for_existing_episode(episode_id=1)

        assert mock_episode.status == "failed"
        assert "Article fetch failed" in mock_episode.error_message


@pytest.mark.unit
class TestRegenerateEpisodeScripts:
    """Test episode script regeneration"""

    @pytest.fixture
    def mock_episode(self):
        """Create mock episode"""
        episode = MagicMock(spec=Episode)
        episode.episode_id = 1
        episode.podcast_id = 1
        episode.status = "completed"
        return episode

    @pytest.fixture
    def mock_topics(self):
        """Create mock topics"""
        return [
            MagicMock(spec=Topic, topic_id=i, topic_title=f"Topic {i}")
            for i in range(1, 4)
        ]

    @pytest.mark.asyncio
    async def test_regenerate_episode_scripts_without_topic_regeneration(
        self, mock_db_session, mock_episode, mock_topics
    ):
        """Should regenerate scripts using existing topics"""
        mock_db_session.get = AsyncMock(return_value=mock_episode)
        mock_db_session.commit = AsyncMock()

        # Mock segment query and topic query
        mock_segment_result = MagicMock()
        mock_topic_result = MagicMock()
        mock_topic_result.scalars.return_value.all.return_value = mock_topics

        mock_db_session.execute = AsyncMock(
            side_effect=[mock_segment_result, mock_topic_result]
        )

        mock_articles = [(MagicMock(), MagicMock())] * 5
        mock_segments = [MagicMock(spec=EpisodeSegment)] * 7

        service = EpisodeWorkflowService(mock_db_session)
        service._select_articles_for_episode = AsyncMock(return_value=mock_articles)
        service._generate_all_scripts = AsyncMock(return_value=mock_segments)

        result = await service.regenerate_episode_scripts(
            episode_id=1, regenerate_topics=False
        )

        assert result == mock_episode
        assert mock_episode.status == "generating_audio"

        # Verify topics not re-discovered
        service._select_articles_for_episode.assert_called_once()

    @pytest.mark.asyncio
    async def test_regenerate_episode_scripts_with_topic_regeneration(
        self, mock_db_session, mock_episode, mock_topics
    ):
        """Should regenerate both topics and scripts"""
        mock_db_session.get = AsyncMock(return_value=mock_episode)
        mock_db_session.commit = AsyncMock()

        # Mock segment query
        mock_segment_result = MagicMock()
        mock_db_session.execute = AsyncMock(return_value=mock_segment_result)

        mock_articles = [(MagicMock(), MagicMock())] * 5
        mock_segments = [MagicMock(spec=EpisodeSegment)] * 7

        service = EpisodeWorkflowService(mock_db_session)
        service._select_articles_for_episode = AsyncMock(return_value=mock_articles)
        service._discover_and_assign_topics = AsyncMock(return_value=mock_topics)
        service._generate_all_scripts = AsyncMock(return_value=mock_segments)

        result = await service.regenerate_episode_scripts(
            episode_id=1, regenerate_topics=True
        )

        assert result == mock_episode
        assert mock_episode.status == "generating_audio"

        # Verify topics were re-discovered
        service._discover_and_assign_topics.assert_called_once_with(
            mock_episode, mock_articles, 3
        )

        # Verify status was set to generating_topics first
        # (checked via commit calls)
        assert mock_db_session.commit.called

    @pytest.mark.asyncio
    async def test_regenerate_episode_scripts_not_found(self, mock_db_session):
        """Should raise error when episode not found"""
        mock_db_session.get = AsyncMock(return_value=None)

        service = EpisodeWorkflowService(mock_db_session)

        with pytest.raises(ValueError, match="Episode 999 not found"):
            await service.regenerate_episode_scripts(episode_id=999)

    @pytest.mark.asyncio
    async def test_regenerate_episode_scripts_deletes_existing_segments(
        self, mock_db_session, mock_episode, mock_topics
    ):
        """Should query existing segments for deletion"""
        mock_db_session.get = AsyncMock(return_value=mock_episode)
        mock_db_session.commit = AsyncMock()

        # Mock segment query and topic query
        mock_segment_result = MagicMock()
        mock_topic_result = MagicMock()
        mock_topic_result.scalars.return_value.all.return_value = mock_topics

        mock_db_session.execute = AsyncMock(
            side_effect=[mock_segment_result, mock_topic_result]
        )

        mock_articles = [(MagicMock(), MagicMock())] * 5
        mock_segments = [MagicMock(spec=EpisodeSegment)] * 7

        service = EpisodeWorkflowService(mock_db_session)
        service._select_articles_for_episode = AsyncMock(return_value=mock_articles)
        service._generate_all_scripts = AsyncMock(return_value=mock_segments)

        await service.regenerate_episode_scripts(episode_id=1, regenerate_topics=False)

        # Verify segment query was executed (for deletion)
        assert mock_db_session.execute.called
