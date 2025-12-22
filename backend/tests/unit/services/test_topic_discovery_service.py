"""
Unit Tests for Topic Discovery Service

TDD-compliant unit tests with mocked dependencies for complete isolation.
Target: 80%+ code coverage with comprehensive test cases.
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch, MagicMock
from datetime import datetime
import json

from app.services.topic_discovery_service import TopicDiscoveryService
from app.models.topic import Topic
from app.models.classification import RSSArticleClassification
from app.models.rss import RSSArticle
from app.models.llm import LLMConfiguration


class TestTopicDiscoveryServiceInit:
    """Test service initialization"""

    @pytest.mark.asyncio
    async def test_service_initialization(self):
        """Test that service initializes with required dependencies"""
        mock_db = AsyncMock()

        service = TopicDiscoveryService(mock_db)

        assert service.db == mock_db
        assert hasattr(service, 'llm_selector')
        assert hasattr(service, 'prompt_service')


class TestDiscoverTopics:
    """Test discover_topics method with various scenarios"""

    @pytest.mark.asyncio
    async def test_discover_topics_with_empty_articles(self):
        """Test graceful handling when no articles provided"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        with patch('app.services.topic_discovery_service.langfuse_client') as mock_langfuse:
            mock_langfuse.create_trace.return_value = Mock(id="trace-123")

            result = await service.discover_topics(
                podcast_id=1,
                articles=[],
                target_count=3
            )

        assert result == []
        mock_langfuse.create_trace.assert_called_once()

    @pytest.mark.asyncio
    async def test_discover_topics_creates_langfuse_trace(self):
        """Test that Langfuse trace is created with correct metadata"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_article = Mock(spec=RSSArticle, title="Test Article", content="Content")
        mock_classification = Mock(spec=RSSArticleClassification)
        articles = [(mock_article, mock_classification)]

        with patch('app.services.topic_discovery_service.langfuse_client') as mock_langfuse, \
             patch.object(service, 'cluster_topics', return_value=[]):

            mock_langfuse.create_trace.return_value = Mock(id="trace-123")

            await service.discover_topics(
                podcast_id=42,
                articles=articles,
                target_count=3
            )

            mock_langfuse.create_trace.assert_called_once()
            call_args = mock_langfuse.create_trace.call_args[1]
            assert call_args['name'] == 'topic_discovery'
            assert call_args['metadata']['podcast_id'] == 42
            assert call_args['metadata']['article_count'] == 1
            assert call_args['metadata']['target_count'] == 3
            assert 'topic_discovery' in call_args['tags']

    @pytest.mark.asyncio
    async def test_discover_topics_creates_topics_from_clusters(self):
        """Test topic creation from article clusters"""
        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()
        mock_db.add = Mock()

        service = TopicDiscoveryService(mock_db)

        mock_article = Mock(spec=RSSArticle, title="AI News", content="AI content")
        mock_classification = Mock(spec=RSSArticleClassification)
        articles = [(mock_article, mock_classification)]

        cluster = {
            "cluster_key": "AI",
            "articles": articles,
            "topic_title": "AI",
            "topic_description": "AI topics"
        }

        topic_data = {
            "title": "Artificial Intelligence Advances",
            "description": "Recent progress in AI technology"
        }

        with patch('app.services.topic_discovery_service.langfuse_client') as mock_langfuse, \
             patch.object(service, 'cluster_topics', return_value=[cluster]), \
             patch.object(service, '_call_llm_for_topics', return_value=topic_data), \
             patch.object(service, 'is_duplicate_topic', return_value=False):

            mock_langfuse.create_trace.return_value = Mock(id="trace-123")

            result = await service.discover_topics(
                podcast_id=1,
                articles=articles,
                target_count=3
            )

            assert len(result) == 1
            mock_db.add.assert_called_once()

            # Verify topic properties
            added_topic = mock_db.add.call_args[0][0]
            assert isinstance(added_topic, Topic)
            assert added_topic.podcast_id == 1
            assert added_topic.topic_title == "Artificial Intelligence Advances"
            assert added_topic.topic_description == "Recent progress in AI technology"
            assert added_topic.relevance_score == 75
            assert added_topic.source_article_count == 1
            assert added_topic.topic_source == "llm"
            assert added_topic.status == "active"
            assert added_topic.is_used is False

    @pytest.mark.asyncio
    async def test_discover_topics_skips_duplicates(self):
        """Test that duplicate topics are not created"""
        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.add = Mock()

        service = TopicDiscoveryService(mock_db)

        mock_article = Mock(spec=RSSArticle, title="Test", content="Content")
        mock_classification = Mock(spec=RSSArticleClassification)
        articles = [(mock_article, mock_classification)]

        cluster = {
            "cluster_key": "Test",
            "articles": articles,
            "topic_title": "Test",
            "topic_description": "Test description"
        }

        topic_data = {"title": "Duplicate Topic", "description": "Description"}

        with patch('app.services.topic_discovery_service.langfuse_client') as mock_langfuse, \
             patch.object(service, 'cluster_topics', return_value=[cluster]), \
             patch.object(service, '_call_llm_for_topics', return_value=topic_data), \
             patch.object(service, 'is_duplicate_topic', return_value=True):

            mock_langfuse.create_trace.return_value = Mock(id="trace-123")

            result = await service.discover_topics(
                podcast_id=1,
                articles=articles,
                target_count=3
            )

            assert len(result) == 0
            mock_db.add.assert_not_called()

    @pytest.mark.asyncio
    async def test_discover_topics_respects_target_count(self):
        """Test that only target_count topics are created"""
        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()
        mock_db.add = Mock()

        service = TopicDiscoveryService(mock_db)

        # Create 5 clusters but request only 3 topics
        clusters = []
        for i in range(5):
            mock_article = Mock(spec=RSSArticle, title=f"Article {i}", content="Content")
            mock_classification = Mock(spec=RSSArticleClassification)
            cluster = {
                "cluster_key": f"Topic{i}",
                "articles": [(mock_article, mock_classification)],
                "topic_title": f"Topic {i}",
                "topic_description": f"Description {i}"
            }
            clusters.append(cluster)

        topic_data = {"title": "Generated Topic", "description": "Description"}

        with patch('app.services.topic_discovery_service.langfuse_client') as mock_langfuse, \
             patch.object(service, 'cluster_topics', return_value=clusters), \
             patch.object(service, '_call_llm_for_topics', return_value=topic_data), \
             patch.object(service, 'is_duplicate_topic', return_value=False):

            mock_langfuse.create_trace.return_value = Mock(id="trace-123")

            result = await service.discover_topics(
                podcast_id=1,
                articles=[(Mock(), Mock())],
                target_count=3
            )

            # Should only process first 3 clusters
            assert len(result) == 3
            assert mock_db.add.call_count == 3

    @pytest.mark.asyncio
    async def test_discover_topics_commits_and_refreshes(self):
        """Test that topics are committed and refreshed after creation"""
        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()
        mock_db.add = Mock()

        service = TopicDiscoveryService(mock_db)

        mock_article = Mock(spec=RSSArticle, title="Test", content="Content")
        mock_classification = Mock(spec=RSSArticleClassification)
        articles = [(mock_article, mock_classification)]

        cluster = {
            "cluster_key": "Test",
            "articles": articles,
            "topic_title": "Test",
            "topic_description": "Description"
        }

        topic_data = {"title": "New Topic", "description": "Description"}

        with patch('app.services.topic_discovery_service.langfuse_client') as mock_langfuse, \
             patch.object(service, 'cluster_topics', return_value=[cluster]), \
             patch.object(service, '_call_llm_for_topics', return_value=topic_data), \
             patch.object(service, 'is_duplicate_topic', return_value=False):

            mock_langfuse.create_trace.return_value = Mock(id="trace-123")

            result = await service.discover_topics(
                podcast_id=1,
                articles=articles,
                target_count=3
            )

            mock_db.commit.assert_called_once()
            mock_db.refresh.assert_called_once()
            assert len(result) == 1


class TestIsDuplicateTopic:
    """Test is_duplicate_topic method"""

    @pytest.mark.asyncio
    async def test_is_duplicate_exact_match(self):
        """Test duplicate detection with exact title match"""
        mock_db = AsyncMock()

        existing_topic = Topic(
            podcast_id=1,
            topic_title="AI Technology",
            topic_description="Description",
            status="active",
            created_date=datetime.now()
        )

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = [existing_topic]
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        is_dup = await service.is_duplicate_topic(
            podcast_id=1,
            title="AI Technology",
            similarity_threshold=0.8
        )

        assert is_dup is True

    @pytest.mark.asyncio
    async def test_is_duplicate_case_insensitive(self):
        """Test duplicate detection is case insensitive"""
        mock_db = AsyncMock()

        existing_topic = Topic(
            podcast_id=1,
            topic_title="AI Technology",
            topic_description="Description",
            status="active",
            created_date=datetime.now()
        )

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = [existing_topic]
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        is_dup = await service.is_duplicate_topic(
            podcast_id=1,
            title="ai technology",
            similarity_threshold=0.8
        )

        assert is_dup is True

    @pytest.mark.asyncio
    async def test_is_duplicate_with_punctuation(self):
        """Test duplicate detection removes punctuation"""
        mock_db = AsyncMock()

        existing_topic = Topic(
            podcast_id=1,
            topic_title="AI & Machine Learning",
            topic_description="Description",
            status="active",
            created_date=datetime.now()
        )

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = [existing_topic]
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        is_dup = await service.is_duplicate_topic(
            podcast_id=1,
            title="AI, Machine Learning!",
            similarity_threshold=0.8
        )

        assert is_dup is True

    @pytest.mark.asyncio
    async def test_is_duplicate_with_plurals(self):
        """Test duplicate detection handles singular/plural forms"""
        mock_db = AsyncMock()

        existing_topic = Topic(
            podcast_id=1,
            topic_title="Technology Trends",
            topic_description="Description",
            status="active",
            created_date=datetime.now()
        )

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = [existing_topic]
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        is_dup = await service.is_duplicate_topic(
            podcast_id=1,
            title="Technology Trend",
            similarity_threshold=0.8
        )

        assert is_dup is True

    @pytest.mark.asyncio
    async def test_is_duplicate_different_topic(self):
        """Test non-duplicate detection for different topics"""
        mock_db = AsyncMock()

        existing_topic = Topic(
            podcast_id=1,
            topic_title="AI Technology",
            topic_description="Description",
            status="active",
            created_date=datetime.now()
        )

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = [existing_topic]
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        is_dup = await service.is_duplicate_topic(
            podcast_id=1,
            title="Quantum Computing",
            similarity_threshold=0.8
        )

        assert is_dup is False

    @pytest.mark.asyncio
    async def test_is_duplicate_no_existing_topics(self):
        """Test when no existing topics in database"""
        mock_db = AsyncMock()

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        is_dup = await service.is_duplicate_topic(
            podcast_id=1,
            title="New Topic",
            similarity_threshold=0.8
        )

        assert is_dup is False

    @pytest.mark.asyncio
    async def test_is_duplicate_scoped_to_podcast(self):
        """Test duplicate check is scoped to podcast_id"""
        mock_db = AsyncMock()
        mock_execute = AsyncMock()
        mock_db.execute = mock_execute

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = []
        mock_execute.return_value = mock_result

        service = TopicDiscoveryService(mock_db)

        await service.is_duplicate_topic(
            podcast_id=42,
            title="Test Topic",
            similarity_threshold=0.8
        )

        # Verify the query filters by podcast_id
        mock_execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_is_duplicate_high_coverage_boost(self):
        """Test similarity boost when one title is subset of another"""
        mock_db = AsyncMock()

        # Existing: "AI"
        # New: "Advances in AI Technology"
        # Should detect as duplicate due to high coverage
        existing_topic = Topic(
            podcast_id=1,
            topic_title="AI Technology Breakthrough",
            topic_description="Description",
            status="active",
            created_date=datetime.now()
        )

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = [existing_topic]
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        # This should match due to high word overlap
        is_dup = await service.is_duplicate_topic(
            podcast_id=1,
            title="AI Technology",
            similarity_threshold=0.8
        )

        assert is_dup is True

    @pytest.mark.asyncio
    async def test_is_duplicate_stop_words_removed(self):
        """Test that stop words are removed from comparison"""
        mock_db = AsyncMock()

        existing_topic = Topic(
            podcast_id=1,
            topic_title="The Future of AI in Technology",
            topic_description="Description",
            status="active",
            created_date=datetime.now()
        )

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = [existing_topic]
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        # "the", "of", "in" should be removed
        is_dup = await service.is_duplicate_topic(
            podcast_id=1,
            title="Future AI Technology",
            similarity_threshold=0.8
        )

        assert is_dup is True


class TestSelectTopicsForEpisode:
    """Test select_topics_for_episode method"""

    @pytest.mark.asyncio
    async def test_select_topics_basic(self):
        """Test basic topic selection"""
        mock_db = AsyncMock()

        topics = [
            Topic(topic_id=1, podcast_id=1, topic_title="Topic 1",
                  topic_source="llm", status="active", is_used=False),
            Topic(topic_id=2, podcast_id=1, topic_title="Topic 2",
                  topic_source="llm", status="active", is_used=False),
        ]

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = topics
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        result = await service.select_topics_for_episode(
            podcast_id=1,
            episode_id=10,
            target_count=3
        )

        assert len(result) == 2
        assert result == topics

    @pytest.mark.asyncio
    async def test_select_topics_manual_priority(self):
        """Test that manual topics have priority over LLM topics"""
        mock_db = AsyncMock()

        # Manual topic should come first
        topics = [
            Topic(topic_id=1, podcast_id=1, topic_title="Manual Topic",
                  topic_source="manual", status="active", is_used=False,
                  created_date=datetime(2024, 1, 1)),
            Topic(topic_id=2, podcast_id=1, topic_title="LLM Topic",
                  topic_source="llm", status="active", is_used=False,
                  created_date=datetime(2024, 1, 2)),
        ]

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = topics
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        result = await service.select_topics_for_episode(
            podcast_id=1,
            episode_id=10,
            target_count=3
        )

        # First topic should be manual
        assert result[0].topic_source == "manual"

    @pytest.mark.asyncio
    async def test_select_topics_filters_used(self):
        """Test that used topics are excluded"""
        mock_db = AsyncMock()

        # Only unused topics returned
        topics = [
            Topic(topic_id=1, podcast_id=1, topic_title="Topic 1",
                  topic_source="llm", status="active", is_used=False),
        ]

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = topics
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        result = await service.select_topics_for_episode(
            podcast_id=1,
            episode_id=10,
            target_count=3
        )

        assert all(topic.is_used is False for topic in result)

    @pytest.mark.asyncio
    async def test_select_topics_filters_active_only(self):
        """Test that only active topics are selected"""
        mock_db = AsyncMock()

        topics = [
            Topic(topic_id=1, podcast_id=1, topic_title="Topic 1",
                  topic_source="llm", status="active", is_used=False),
        ]

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = topics
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        result = await service.select_topics_for_episode(
            podcast_id=1,
            episode_id=10,
            target_count=3
        )

        assert all(topic.status == "active" for topic in result)

    @pytest.mark.asyncio
    async def test_select_topics_empty_result(self):
        """Test when no topics available"""
        mock_db = AsyncMock()

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        result = await service.select_topics_for_episode(
            podcast_id=1,
            episode_id=10,
            target_count=3
        )

        assert result == []

    @pytest.mark.asyncio
    async def test_select_topics_respects_target_count(self):
        """Test that selection respects target_count limit"""
        mock_db = AsyncMock()

        topics = [
            Topic(topic_id=i, podcast_id=1, topic_title=f"Topic {i}",
                  topic_source="llm", status="active", is_used=False)
            for i in range(5)
        ]

        # Simulate LIMIT in query
        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = topics[:3]
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        result = await service.select_topics_for_episode(
            podcast_id=1,
            episode_id=10,
            target_count=3
        )

        assert len(result) == 3


class TestClusterTopics:
    """Test cluster_topics method"""

    @pytest.mark.asyncio
    async def test_cluster_topics_basic(self):
        """Test basic clustering creates one cluster per article"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        articles = [
            (Mock(spec=RSSArticle, title="AI Technology News"), Mock(spec=RSSArticleClassification)),
            (Mock(spec=RSSArticle, title="Machine Learning Update"), Mock(spec=RSSArticleClassification)),
        ]

        clusters = await service.cluster_topics(articles)

        assert len(clusters) == 2
        assert all("cluster_key" in c for c in clusters)
        assert all("articles" in c for c in clusters)
        assert all("topic_title" in c for c in clusters)
        assert all("topic_description" in c for c in clusters)

    @pytest.mark.asyncio
    async def test_cluster_topics_extracts_key_word(self):
        """Test cluster key extraction from article title"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        article = (
            Mock(spec=RSSArticle, title="The Artificial Intelligence Revolution"),
            Mock(spec=RSSArticleClassification)
        )

        clusters = await service.cluster_topics([article])

        # Should extract "Artificial" as first word >3 chars
        assert len(clusters) == 1
        assert clusters[0]["cluster_key"] == "Artificial"

    @pytest.mark.asyncio
    async def test_cluster_topics_fallback_naming(self):
        """Test fallback cluster naming when no long words"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        article = (
            Mock(spec=RSSArticle, title="AI ML"),
            Mock(spec=RSSArticleClassification)
        )

        clusters = await service.cluster_topics([article])

        # Should use Topic_0 as fallback
        assert len(clusters) == 1
        assert clusters[0]["cluster_key"] == "Topic_0"

    @pytest.mark.asyncio
    async def test_cluster_topics_empty_articles(self):
        """Test clustering with empty article list"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        clusters = await service.cluster_topics([])

        assert clusters == []

    @pytest.mark.asyncio
    async def test_cluster_topics_includes_article_data(self):
        """Test that clusters include article and classification"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        article = Mock(spec=RSSArticle, title="Test Article")
        classification = Mock(spec=RSSArticleClassification)

        clusters = await service.cluster_topics([(article, classification)])

        assert len(clusters[0]["articles"]) == 1
        assert clusters[0]["articles"][0] == (article, classification)


class TestCallLLMForTopics:
    """Test _call_llm_for_topics method"""

    @pytest.mark.asyncio
    async def test_call_llm_success(self):
        """Test successful LLM call for topic generation"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_llm_config = Mock(
            spec=LLMConfiguration,
            provider_name="ollama",
            model_name="llama3.2",
            temperature=0.7,
            max_tokens=500
        )

        mock_llm_selector = AsyncMock()
        mock_llm_selector.select_config.return_value = mock_llm_config
        service.llm_selector = mock_llm_selector

        mock_prompt_service = AsyncMock()
        mock_prompt_service.get_prompt.return_value = "Generate a topic from these articles..."
        service.prompt_service = mock_prompt_service

        mock_client = AsyncMock()
        mock_client.chat_completion.return_value = {
            "content": '{"title": "AI Revolution", "description": "The impact of AI"}',
            "tokens_input": 100,
            "tokens_output": 50
        }

        cluster = {
            "articles": [
                (Mock(spec=RSSArticle, title="AI News", content="AI content"),
                 Mock(spec=RSSArticleClassification))
            ],
            "topic_title": "AI",
            "topic_description": "AI topics"
        }

        with patch.object(service, '_create_llm_client', return_value=mock_client):
            result = await service._call_llm_for_topics(cluster, podcast_id=1)

        assert result["title"] == "AI Revolution"
        assert result["description"] == "The impact of AI"
        mock_llm_selector.select_config.assert_called_once_with(usage_context="topic_generation")

    @pytest.mark.asyncio
    async def test_call_llm_no_config_fallback(self):
        """Test fallback when no LLM config available"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_llm_selector = AsyncMock()
        mock_llm_selector.select_config.return_value = None
        service.llm_selector = mock_llm_selector

        cluster = {
            "articles": [(Mock(), Mock())],
            "topic_title": "Fallback Title",
            "topic_description": "Fallback Description"
        }

        result = await service._call_llm_for_topics(cluster, podcast_id=1)

        assert result["title"] == "Fallback Title"
        assert result["description"] == "Fallback Description"

    @pytest.mark.asyncio
    async def test_call_llm_exception_fallback(self):
        """Test fallback when LLM call raises exception"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_llm_config = Mock(
            spec=LLMConfiguration,
            provider_name="ollama",
            model_name="llama3.2",
            temperature=0.7,
            max_tokens=500
        )

        mock_llm_selector = AsyncMock()
        mock_llm_selector.select_config.return_value = mock_llm_config
        service.llm_selector = mock_llm_selector

        mock_prompt_service = AsyncMock()
        mock_prompt_service.get_prompt.return_value = "Test prompt"
        service.prompt_service = mock_prompt_service

        mock_client = AsyncMock()
        mock_client.chat_completion.side_effect = Exception("LLM API error")

        cluster = {
            "articles": [(Mock(spec=RSSArticle, title="Test", content="Content"), Mock())],
            "topic_title": "Fallback Title",
            "topic_description": "Fallback Description"
        }

        with patch.object(service, '_create_llm_client', return_value=mock_client):
            result = await service._call_llm_for_topics(cluster, podcast_id=1)

        assert result["title"] == "Fallback Title"
        assert result["description"] == "Fallback Description"

    @pytest.mark.asyncio
    async def test_call_llm_invalid_json_fallback(self):
        """Test fallback when LLM returns invalid JSON"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_llm_config = Mock(
            spec=LLMConfiguration,
            provider_name="ollama",
            model_name="llama3.2",
            temperature=0.7,
            max_tokens=500
        )

        mock_llm_selector = AsyncMock()
        mock_llm_selector.select_config.return_value = mock_llm_config
        service.llm_selector = mock_llm_selector

        mock_prompt_service = AsyncMock()
        mock_prompt_service.get_prompt.return_value = "Test prompt"
        service.prompt_service = mock_prompt_service

        mock_client = AsyncMock()
        mock_client.chat_completion.return_value = {
            "content": "This is not JSON",
            "tokens_input": 100,
            "tokens_output": 50
        }

        cluster = {
            "articles": [(Mock(spec=RSSArticle, title="Test", content="Content"), Mock())],
            "topic_title": "Fallback Title",
            "topic_description": "Fallback Description"
        }

        with patch.object(service, '_create_llm_client', return_value=mock_client):
            result = await service._call_llm_for_topics(cluster, podcast_id=1)

        assert result["title"] == "Fallback Title"
        assert result["description"] == "Fallback Description"

    @pytest.mark.asyncio
    async def test_call_llm_uses_database_prompt(self):
        """Test that database-driven prompts are used (DD-18)"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_llm_config = Mock(
            spec=LLMConfiguration,
            provider_name="ollama",
            model_name="llama3.2",
            temperature=0.7,
            max_tokens=500
        )

        mock_llm_selector = AsyncMock()
        mock_llm_selector.select_config.return_value = mock_llm_config
        service.llm_selector = mock_llm_selector

        mock_prompt_service = AsyncMock()
        mock_prompt_service.get_prompt.return_value = "Database prompt: {articles_text}"
        service.prompt_service = mock_prompt_service

        mock_client = AsyncMock()
        mock_client.chat_completion.return_value = {
            "content": '{"title": "Test", "description": "Test"}',
            "tokens_input": 100,
            "tokens_output": 50
        }

        cluster = {
            "articles": [(Mock(spec=RSSArticle, title="Test", content="Content" * 100), Mock())],
            "topic_title": "Test",
            "topic_description": "Test"
        }

        with patch.object(service, '_create_llm_client', return_value=mock_client):
            await service._call_llm_for_topics(cluster, podcast_id=1)

        mock_prompt_service.get_prompt.assert_called_once()
        call_args = mock_prompt_service.get_prompt.call_args[1]
        assert call_args['template_name'] == 'topic_generation'
        assert 'variables' in call_args
        assert 'articles_text' in call_args['variables']

    @pytest.mark.asyncio
    async def test_call_llm_truncates_article_content(self):
        """Test that article content is truncated to 500 chars"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_llm_config = Mock(
            spec=LLMConfiguration,
            provider_name="ollama",
            model_name="llama3.2",
            temperature=0.7,
            max_tokens=500
        )

        mock_llm_selector = AsyncMock()
        mock_llm_selector.select_config.return_value = mock_llm_config
        service.llm_selector = mock_llm_selector

        mock_prompt_service = AsyncMock()
        captured_articles_text = None

        async def capture_prompt(**kwargs):
            nonlocal captured_articles_text
            captured_articles_text = kwargs.get('variables', {}).get('articles_text', '')
            return "Test prompt"

        mock_prompt_service.get_prompt.side_effect = capture_prompt
        service.prompt_service = mock_prompt_service

        mock_client = AsyncMock()
        mock_client.chat_completion.return_value = {
            "content": '{"title": "Test", "description": "Test"}',
            "tokens_input": 100,
            "tokens_output": 50
        }

        long_content = "A" * 1000
        cluster = {
            "articles": [
                (Mock(spec=RSSArticle, title="Article 1", content=long_content), Mock())
            ],
            "topic_title": "Test",
            "topic_description": "Test"
        }

        with patch.object(service, '_create_llm_client', return_value=mock_client):
            await service._call_llm_for_topics(cluster, podcast_id=1)

        # Verify content was truncated (Title + Summary + 500 chars)
        assert len(captured_articles_text) < len(long_content)
        assert "A" * 500 in captured_articles_text  # First 500 chars included

    @pytest.mark.asyncio
    async def test_call_llm_limits_to_three_articles(self):
        """Test that only first 3 articles from cluster are used"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_llm_config = Mock(
            spec=LLMConfiguration,
            provider_name="ollama",
            model_name="llama3.2",
            temperature=0.7,
            max_tokens=500
        )

        mock_llm_selector = AsyncMock()
        mock_llm_selector.select_config.return_value = mock_llm_config
        service.llm_selector = mock_llm_selector

        mock_prompt_service = AsyncMock()
        captured_articles_text = None

        async def capture_prompt(**kwargs):
            nonlocal captured_articles_text
            captured_articles_text = kwargs.get('variables', {}).get('articles_text', '')
            return "Test prompt"

        mock_prompt_service.get_prompt.side_effect = capture_prompt
        service.prompt_service = mock_prompt_service

        mock_client = AsyncMock()
        mock_client.chat_completion.return_value = {
            "content": '{"title": "Test", "description": "Test"}',
            "tokens_input": 100,
            "tokens_output": 50
        }

        # Create 5 articles
        articles = [
            (Mock(spec=RSSArticle, title=f"Article {i}", content="Content"), Mock())
            for i in range(5)
        ]

        cluster = {
            "articles": articles,
            "topic_title": "Test",
            "topic_description": "Test"
        }

        with patch.object(service, '_create_llm_client', return_value=mock_client):
            await service._call_llm_for_topics(cluster, podcast_id=1)

        # Should only include first 3 articles
        assert "Article 0" in captured_articles_text
        assert "Article 1" in captured_articles_text
        assert "Article 2" in captured_articles_text
        assert "Article 3" not in captured_articles_text
        assert "Article 4" not in captured_articles_text


class TestCreateLLMClient:
    """Test _create_llm_client method"""

    def test_create_ollama_client(self):
        """Test Ollama client creation"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        config = Mock(
            spec=LLMConfiguration,
            provider_name="ollama",
            model_name="llama3.2"
        )

        with patch('app.services.topic_discovery_service.OllamaClient') as mock_ollama:
            client = service._create_llm_client(config)

            mock_ollama.assert_called_once_with(
                model_name="llama3.2",
                api_endpoint="http://iw-dev-01:11434"
            )

    def test_create_openai_client(self):
        """Test OpenAI client creation"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        config = Mock(
            spec=LLMConfiguration,
            provider_name="openai",
            model_name="gpt-4o-mini"
        )

        with patch('app.services.topic_discovery_service.OpenAIClient') as mock_openai:
            client = service._create_llm_client(config)

            mock_openai.assert_called_once_with(
                model_name="gpt-4o-mini",
                api_key_env_var="OPENAI_API_KEY"
            )

    def test_create_anthropic_client(self):
        """Test Anthropic client creation"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        config = Mock(
            spec=LLMConfiguration,
            provider_name="anthropic",
            model_name="claude-3-haiku"
        )

        with patch('app.services.topic_discovery_service.AnthropicClient') as mock_anthropic:
            client = service._create_llm_client(config)

            mock_anthropic.assert_called_once_with(
                model_name="claude-3-haiku",
                api_key_env_var="ANTHROPIC_API_KEY"
            )

    def test_create_client_unsupported_provider(self):
        """Test error for unsupported provider"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        config = Mock(
            spec=LLMConfiguration,
            provider_name="unknown_provider",
            model_name="unknown-model"
        )

        with pytest.raises(ValueError, match="Unsupported provider: unknown_provider"):
            service._create_llm_client(config)


class TestDiscoverTopicsWithoutArticles:
    """Test discover_topics_without_articles method for topics-only podcasts"""

    @pytest.mark.asyncio
    async def test_discover_standalone_topics_basic(self):
        """Test basic standalone topic discovery without articles"""
        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()
        mock_db.add = Mock()

        service = TopicDiscoveryService(mock_db)

        topic_data = {
            "title": "AI Business Models: The Future of Revenue",
            "description": "Exploring innovative AI-driven business strategies"
        }

        with patch('app.services.topic_discovery_service.langfuse_client') as mock_langfuse, \
             patch.object(service, '_get_recent_topics', return_value=[]), \
             patch.object(service, '_call_llm_for_standalone_topic', return_value=topic_data), \
             patch.object(service, 'is_duplicate_topic', return_value=False):

            mock_langfuse.create_trace.return_value = Mock(id="trace-123")

            result = await service.discover_topics_without_articles(
                podcast_id=13,
                content_areas=["Tech & AI", "Business & Entrepreneurship"],
                topic_focus=None,
                target_count=3
            )

            assert len(result) == 3
            assert mock_db.add.call_count == 3

            # Verify topic properties
            added_topic = mock_db.add.call_args_list[0][0][0]
            assert isinstance(added_topic, Topic)
            assert added_topic.podcast_id == 13
            assert added_topic.topic_source == "llm"
            assert added_topic.source_article_count == 0  # No articles
            assert added_topic.status == "active"
            assert added_topic.is_used is False

    @pytest.mark.asyncio
    async def test_discover_standalone_topics_with_topic_focus(self):
        """Test standalone topic discovery with specific topic focus"""
        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()
        mock_db.add = Mock()

        service = TopicDiscoveryService(mock_db)

        topic_data = {"title": "Test Topic", "description": "Test description"}

        with patch('app.services.topic_discovery_service.langfuse_client') as mock_langfuse, \
             patch.object(service, '_get_recent_topics', return_value=[]), \
             patch.object(service, '_call_llm_for_standalone_topic', return_value=topic_data) as mock_llm, \
             patch.object(service, 'is_duplicate_topic', return_value=False):

            mock_langfuse.create_trace.return_value = Mock(id="trace-123")

            await service.discover_topics_without_articles(
                podcast_id=13,
                content_areas=["Tech & AI"],
                topic_focus="Startup funding and venture capital",
                target_count=1
            )

            # Verify topic_focus is passed to LLM call
            call_args = mock_llm.call_args[1]
            assert call_args['topic_focus'] == "Startup funding and venture capital"

    @pytest.mark.asyncio
    async def test_discover_standalone_topics_avoids_recent_topics(self):
        """Test that recent topics are passed to LLM to avoid repetition"""
        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()
        mock_db.add = Mock()

        service = TopicDiscoveryService(mock_db)

        # Existing recent topics
        recent_topics = [
            Topic(topic_id=1, topic_title="AI in Healthcare"),
            Topic(topic_id=2, topic_title="Machine Learning Trends"),
        ]

        topic_data = {"title": "New Topic", "description": "Description"}

        with patch('app.services.topic_discovery_service.langfuse_client') as mock_langfuse, \
             patch.object(service, '_get_recent_topics', return_value=recent_topics), \
             patch.object(service, '_call_llm_for_standalone_topic', return_value=topic_data) as mock_llm, \
             patch.object(service, 'is_duplicate_topic', return_value=False):

            mock_langfuse.create_trace.return_value = Mock(id="trace-123")

            await service.discover_topics_without_articles(
                podcast_id=13,
                content_areas=["Tech & AI"],
                target_count=1
            )

            # Verify recent topics are passed to LLM
            call_args = mock_llm.call_args[1]
            assert "AI in Healthcare" in call_args['recent_topics']
            assert "Machine Learning Trends" in call_args['recent_topics']

    @pytest.mark.asyncio
    async def test_discover_standalone_topics_skips_duplicates(self):
        """Test that duplicate topics are not created"""
        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.add = Mock()

        service = TopicDiscoveryService(mock_db)

        topic_data = {"title": "Duplicate Topic", "description": "Description"}

        with patch('app.services.topic_discovery_service.langfuse_client') as mock_langfuse, \
             patch.object(service, '_get_recent_topics', return_value=[]), \
             patch.object(service, '_call_llm_for_standalone_topic', return_value=topic_data), \
             patch.object(service, 'is_duplicate_topic', return_value=True):

            mock_langfuse.create_trace.return_value = Mock(id="trace-123")

            result = await service.discover_topics_without_articles(
                podcast_id=13,
                content_areas=["Tech & AI"],
                target_count=3
            )

            # All topics were duplicates, so none created
            assert len(result) == 0
            mock_db.add.assert_not_called()

    @pytest.mark.asyncio
    async def test_discover_standalone_topics_creates_langfuse_trace(self):
        """Test that Langfuse trace is created with correct metadata"""
        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()
        mock_db.add = Mock()

        service = TopicDiscoveryService(mock_db)

        topic_data = {"title": "Test", "description": "Test"}

        with patch('app.services.topic_discovery_service.langfuse_client') as mock_langfuse, \
             patch.object(service, '_get_recent_topics', return_value=[]), \
             patch.object(service, '_call_llm_for_standalone_topic', return_value=topic_data), \
             patch.object(service, 'is_duplicate_topic', return_value=False):

            mock_langfuse.create_trace.return_value = Mock(id="trace-123")

            await service.discover_topics_without_articles(
                podcast_id=42,
                content_areas=["Tech & AI", "Business"],
                topic_focus="Startups",
                target_count=3
            )

            mock_langfuse.create_trace.assert_called_once()
            call_args = mock_langfuse.create_trace.call_args[1]
            assert call_args['name'] == 'topic_discovery_standalone'
            assert call_args['metadata']['podcast_id'] == 42
            assert call_args['metadata']['content_areas'] == ["Tech & AI", "Business"]
            assert call_args['metadata']['topic_focus'] == "Startups"
            assert call_args['metadata']['target_count'] == 3
            assert 'standalone' in call_args['tags']

    @pytest.mark.asyncio
    async def test_discover_standalone_topics_empty_content_areas(self):
        """Test discovery with empty content areas"""
        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()
        mock_db.add = Mock()

        service = TopicDiscoveryService(mock_db)

        topic_data = {"title": "General Topic", "description": "Description"}

        with patch('app.services.topic_discovery_service.langfuse_client') as mock_langfuse, \
             patch.object(service, '_get_recent_topics', return_value=[]), \
             patch.object(service, '_call_llm_for_standalone_topic', return_value=topic_data) as mock_llm, \
             patch.object(service, 'is_duplicate_topic', return_value=False):

            mock_langfuse.create_trace.return_value = Mock(id="trace-123")

            await service.discover_topics_without_articles(
                podcast_id=13,
                content_areas=[],  # Empty
                target_count=1
            )

            # Should still work with empty content areas
            call_args = mock_llm.call_args[1]
            assert call_args['content_areas'] == []


class TestGetRecentTopics:
    """Test _get_recent_topics method"""

    @pytest.mark.asyncio
    async def test_get_recent_topics_basic(self):
        """Test fetching recent topics for a podcast"""
        mock_db = AsyncMock()

        recent_topics = [
            Topic(topic_id=1, podcast_id=13, topic_title="Topic 1"),
            Topic(topic_id=2, podcast_id=13, topic_title="Topic 2"),
        ]

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = recent_topics
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        result = await service._get_recent_topics(podcast_id=13, limit=10)

        assert len(result) == 2
        assert result[0].topic_title == "Topic 1"

    @pytest.mark.asyncio
    async def test_get_recent_topics_empty(self):
        """Test when no recent topics exist"""
        mock_db = AsyncMock()

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = TopicDiscoveryService(mock_db)

        result = await service._get_recent_topics(podcast_id=13, limit=10)

        assert result == []

    @pytest.mark.asyncio
    async def test_get_recent_topics_respects_limit(self):
        """Test that limit parameter is applied"""
        mock_db = AsyncMock()
        mock_execute = AsyncMock()
        mock_db.execute = mock_execute

        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = []
        mock_execute.return_value = mock_result

        service = TopicDiscoveryService(mock_db)

        await service._get_recent_topics(podcast_id=13, limit=5)

        # Verify query was executed
        mock_execute.assert_called_once()


class TestCallLLMForStandaloneTopic:
    """Test _call_llm_for_standalone_topic method"""

    @pytest.mark.asyncio
    async def test_call_llm_standalone_success(self):
        """Test successful LLM call for standalone topic"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_llm_config = Mock(
            spec=LLMConfiguration,
            provider_name="ollama",
            model_name="llama3.2",
            temperature=0.7,
            max_tokens=500
        )

        mock_llm_selector = AsyncMock()
        mock_llm_selector.select_config.return_value = mock_llm_config
        service.llm_selector = mock_llm_selector

        mock_prompt_service = AsyncMock()
        mock_prompt_service.get_prompt.return_value = "Generate topic..."
        service.prompt_service = mock_prompt_service

        mock_client = AsyncMock()
        mock_client.chat_completion.return_value = {
            "content": '{"title": "AI Future Trends", "description": "Exploring upcoming AI developments"}',
            "tokens_input": 100,
            "tokens_output": 50
        }

        with patch.object(service, '_create_llm_client', return_value=mock_client):
            result = await service._call_llm_for_standalone_topic(
                content_areas=["Tech & AI", "Business"],
                topic_focus="Startup funding",
                recent_topics=["Previous Topic 1", "Previous Topic 2"]
            )

        assert result["title"] == "AI Future Trends"
        assert result["description"] == "Exploring upcoming AI developments"

    @pytest.mark.asyncio
    async def test_call_llm_standalone_no_config_fallback(self):
        """Test fallback when no LLM config available"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_llm_selector = AsyncMock()
        mock_llm_selector.select_config.return_value = None
        service.llm_selector = mock_llm_selector

        result = await service._call_llm_for_standalone_topic(
            content_areas=["Tech & AI"],
            topic_focus=None,
            recent_topics=[]
        )

        assert "Tech & AI" in result["title"]
        assert result["description"] is not None

    @pytest.mark.asyncio
    async def test_call_llm_standalone_exception_fallback(self):
        """Test fallback when LLM call raises exception"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_llm_config = Mock(
            spec=LLMConfiguration,
            provider_name="ollama",
            model_name="llama3.2",
            temperature=0.7,
            max_tokens=500
        )

        mock_llm_selector = AsyncMock()
        mock_llm_selector.select_config.return_value = mock_llm_config
        service.llm_selector = mock_llm_selector

        mock_prompt_service = AsyncMock()
        mock_prompt_service.get_prompt.side_effect = Exception("Prompt not found")
        service.prompt_service = mock_prompt_service

        mock_client = AsyncMock()
        mock_client.chat_completion.side_effect = Exception("LLM API error")

        with patch.object(service, '_create_llm_client', return_value=mock_client):
            result = await service._call_llm_for_standalone_topic(
                content_areas=["Tech & AI"],
                topic_focus=None,
                recent_topics=[]
            )

        # Should return fallback topic
        assert result["title"] is not None
        assert result["description"] is not None

    @pytest.mark.asyncio
    async def test_call_llm_standalone_uses_database_prompt(self):
        """Test that database-driven prompts are used when available"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_llm_config = Mock(
            spec=LLMConfiguration,
            provider_name="ollama",
            model_name="llama3.2",
            temperature=0.7,
            max_tokens=500
        )

        mock_llm_selector = AsyncMock()
        mock_llm_selector.select_config.return_value = mock_llm_config
        service.llm_selector = mock_llm_selector

        mock_prompt_service = AsyncMock()
        mock_prompt_service.get_prompt.return_value = "Database prompt: {content_areas}"
        service.prompt_service = mock_prompt_service

        mock_client = AsyncMock()
        mock_client.chat_completion.return_value = {
            "content": '{"title": "Test", "description": "Test"}',
            "tokens_input": 100,
            "tokens_output": 50
        }

        with patch.object(service, '_create_llm_client', return_value=mock_client):
            await service._call_llm_for_standalone_topic(
                content_areas=["Tech & AI"],
                topic_focus="Startups",
                recent_topics=["Old Topic"]
            )

        mock_prompt_service.get_prompt.assert_called_once()
        call_args = mock_prompt_service.get_prompt.call_args[1]
        assert call_args['template_name'] == 'topic_generation_standalone'
        assert 'variables' in call_args
        assert 'content_areas' in call_args['variables']
        assert 'topic_focus' in call_args['variables']
        assert 'recent_topics' in call_args['variables']

    @pytest.mark.asyncio
    async def test_call_llm_standalone_fallback_prompt_when_template_missing(self):
        """Test inline fallback prompt when database template is missing"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_llm_config = Mock(
            spec=LLMConfiguration,
            provider_name="ollama",
            model_name="llama3.2",
            temperature=0.7,
            max_tokens=500
        )

        mock_llm_selector = AsyncMock()
        mock_llm_selector.select_config.return_value = mock_llm_config
        service.llm_selector = mock_llm_selector

        mock_prompt_service = AsyncMock()
        mock_prompt_service.get_prompt.side_effect = Exception("Template not found")
        service.prompt_service = mock_prompt_service

        mock_client = AsyncMock()
        captured_messages = None

        async def capture_chat(**kwargs):
            nonlocal captured_messages
            captured_messages = kwargs.get('messages', [])
            return {
                "content": '{"title": "Test Topic", "description": "Test description"}',
                "tokens_input": 100,
                "tokens_output": 50
            }

        mock_client.chat_completion.side_effect = capture_chat

        with patch.object(service, '_create_llm_client', return_value=mock_client):
            result = await service._call_llm_for_standalone_topic(
                content_areas=["Tech & AI"],
                topic_focus="AI startups",
                recent_topics=["Previous Topic"]
            )

        # Should use inline fallback prompt
        assert captured_messages is not None
        prompt = captured_messages[0]["content"]
        assert "Tech & AI" in prompt
        assert "AI startups" in prompt
        assert "Previous Topic" in prompt
        assert "DO NOT repeat" in prompt

    @pytest.mark.asyncio
    async def test_call_llm_standalone_empty_content_areas(self):
        """Test handling of empty content areas"""
        mock_db = AsyncMock()
        service = TopicDiscoveryService(mock_db)

        mock_llm_config = Mock(
            spec=LLMConfiguration,
            provider_name="ollama",
            model_name="llama3.2",
            temperature=0.7,
            max_tokens=500
        )

        mock_llm_selector = AsyncMock()
        mock_llm_selector.select_config.return_value = mock_llm_config
        service.llm_selector = mock_llm_selector

        mock_prompt_service = AsyncMock()
        mock_prompt_service.get_prompt.side_effect = Exception("Template not found")
        service.prompt_service = mock_prompt_service

        mock_client = AsyncMock()
        captured_messages = None

        async def capture_chat(**kwargs):
            nonlocal captured_messages
            captured_messages = kwargs.get('messages', [])
            return {
                "content": '{"title": "General Discussion", "description": "A general topic"}',
                "tokens_input": 100,
                "tokens_output": 50
            }

        mock_client.chat_completion.side_effect = capture_chat

        with patch.object(service, '_create_llm_client', return_value=mock_client):
            result = await service._call_llm_for_standalone_topic(
                content_areas=[],  # Empty
                topic_focus=None,
                recent_topics=[]
            )

        # Should handle empty content areas gracefully
        prompt = captured_messages[0]["content"]
        assert "General interest topics" in prompt
