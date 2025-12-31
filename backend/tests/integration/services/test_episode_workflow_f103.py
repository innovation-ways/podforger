"""
Integration tests for F103 Episode Workflow Enhancements.

Tests the F103 bug fixes and enhancements:
1. Article selection uses linked articles (not re-selection)
2. Tavily research integration for topic scripts
3. Article summarization pipeline
"""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

import pytest

from app.models.classification import RSSArticleClassification
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.rss import RSSArticle, RSSSource
from app.models.topic import EpisodeArticle, Topic
from app.models.user import User
from app.services.article_summarization_service import ArticleSummarizationService
from app.services.episode_workflow_service import EpisodeWorkflowService

# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
async def sample_user(db_session):
    """Create a sample user for testing."""
    user = User(
        email="f103-test@example.com",
        hashed_password="hashed_password",
        first_name="F103",
        last_name="Test",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def sample_podcast(db_session, sample_user):
    """Create a sample podcast with description_llm for testing."""
    podcast = Podcast(
        user_id=sample_user.id,
        title="F103 Test Podcast",
        description="Test podcast for F103 integration tests",
        description_llm="Focus on business impact and technology trends",
        status="active",
    )
    db_session.add(podcast)
    await db_session.commit()
    # Eagerly load content_areas to avoid lazy loading issues in service
    await db_session.refresh(podcast, ["content_areas"])
    return podcast


@pytest.fixture
async def sample_rss_source(db_session):
    """Create a sample RSS source."""
    source = RSSSource(
        feed_url="https://example.com/feed.xml",
        rss_name="Tech News Daily",
        description="Daily tech news",
        is_active=True,
    )
    db_session.add(source)
    await db_session.commit()
    await db_session.refresh(source)
    return source


@pytest.fixture
async def sample_articles(db_session, sample_rss_source):
    """Create sample RSS articles."""
    articles = []
    titles = [
        "Climate Tech Breakthrough in 2025",
        "Ocean Conservation and Lobster Populations",
        "Windows on Arm Performance Analysis",
    ]
    for i, title in enumerate(titles):
        article = RSSArticle(
            source_id=sample_rss_source.rss_id,
            title=title,
            content=f"Full content about {title.lower()}. " * 50,
            description=f"Description of {title.lower()}",
            url=f"https://example.com/article-f103-{i}",
            published_date=datetime.now(UTC),
        )
        db_session.add(article)
        articles.append(article)

    await db_session.commit()
    for article in articles:
        await db_session.refresh(article)
    return articles


@pytest.fixture
async def sample_classifications(db_session, sample_podcast, sample_articles):
    """Create sample classifications for articles."""
    classifications = []
    for article in sample_articles:
        classification = RSSArticleClassification(
            article_id=article.article_id,
            podcast_id=sample_podcast.podcast_id,
            is_relevant=True,
            confidence_score=85,
            reasoning_snippet="Relevant to podcast topics",
            status="completed",
        )
        db_session.add(classification)
        classifications.append(classification)

    await db_session.commit()
    for c in classifications:
        await db_session.refresh(c)
    return classifications


@pytest.fixture
async def sample_episode(db_session, sample_podcast):
    """Create a sample episode."""
    episode = Episode(
        podcast_id=sample_podcast.podcast_id,
        episode_number=1,
        title="F103 Test Episode",
        status="pending",
    )
    db_session.add(episode)
    await db_session.commit()
    await db_session.refresh(episode)
    return episode


@pytest.fixture
async def linked_episode_articles(db_session, sample_episode, sample_articles):
    """Link articles to episode via episode_articles table."""
    episode_articles = []
    for article in sample_articles:
        ea = EpisodeArticle(
            episode_id=sample_episode.episode_id,
            article_id=article.article_id,
        )
        db_session.add(ea)
        episode_articles.append(ea)

    await db_session.commit()
    for ea in episode_articles:
        await db_session.refresh(ea)
    return episode_articles


# =============================================================================
# Test Classes
# =============================================================================


class TestArticleSummarizationIntegration:
    """Integration tests for article summarization (F103)."""

    @pytest.mark.asyncio
    async def test_summarize_articles_for_episode_creates_summaries(
        self,
        db_session,
        sample_podcast,
        sample_episode,
        sample_articles,
        sample_classifications,
        linked_episode_articles,
    ):
        """Test that summarization creates summaries for all linked articles."""
        # Mock LLM client to avoid actual API calls
        mock_llm = AsyncMock()
        mock_llm.chat_completion = AsyncMock(
            return_value={
                "content": "This is a generated summary about the article topic.",
                "tokens_input": 100,
                "tokens_output": 50,
            }
        )

        service = ArticleSummarizationService(db_session, llm_client=mock_llm)

        # Mock prompt service and config service
        with patch.object(service, "prompt_service") as mock_prompt:
            mock_prompt.get_prompt = AsyncMock(return_value="Summarize this article...")

            with patch.object(service, "config_service") as mock_config:
                mock_config.get_config_value = AsyncMock(return_value=1000)

                result = await service.summarize_articles_for_episode(
                    episode_id=sample_episode.episode_id,
                    podcast=sample_podcast,
                )

        # Should have summarized all 3 articles
        assert result["summary_count"] == 3
        assert result["skipped_count"] == 0

    @pytest.mark.asyncio
    async def test_summarize_skips_already_summarized(
        self,
        db_session,
        sample_podcast,
        sample_episode,
        sample_articles,
        sample_classifications,
        linked_episode_articles,
    ):
        """Test that already-summarized articles are skipped."""
        # Pre-set summary on first classification
        sample_classifications[0].article_summary = "Existing summary"
        await db_session.commit()

        mock_llm = AsyncMock()
        mock_llm.chat_completion = AsyncMock(
            return_value={"content": "New summary", "tokens_input": 100, "tokens_output": 50}
        )

        service = ArticleSummarizationService(db_session, llm_client=mock_llm)

        with patch.object(service, "prompt_service") as mock_prompt:
            mock_prompt.get_prompt = AsyncMock(return_value="Summarize...")

            with patch.object(service, "config_service") as mock_config:
                mock_config.get_config_value = AsyncMock(return_value=1000)

                result = await service.summarize_articles_for_episode(
                    episode_id=sample_episode.episode_id,
                    podcast=sample_podcast,
                )

        # Should skip the one with existing summary
        assert result["summary_count"] == 2
        assert result["skipped_count"] == 1


class TestLinkedArticlesIntegration:
    """Integration tests for article/script linkage (F103 bug fix)."""

    @pytest.mark.asyncio
    async def test_get_linked_articles_returns_episode_articles(
        self,
        db_session,
        sample_podcast,
        sample_episode,
        sample_articles,
        sample_classifications,
        linked_episode_articles,
    ):
        """
        CRITICAL: Verify _get_linked_articles_for_episode returns
        articles from episode_articles table.
        """
        service = EpisodeWorkflowService(db_session)

        result = await service._get_linked_articles_for_episode(
            sample_episode.episode_id
        )

        # Should return all 3 linked articles
        assert len(result) == 3

        # Verify they are the correct articles
        article_ids = {article.article_id for article, _ in result}
        expected_ids = {a.article_id for a in sample_articles}
        assert article_ids == expected_ids

    @pytest.mark.asyncio
    async def test_linked_articles_include_classifications(
        self,
        db_session,
        sample_podcast,
        sample_episode,
        sample_articles,
        sample_classifications,
        linked_episode_articles,
    ):
        """Test that linked articles include their classifications."""
        service = EpisodeWorkflowService(db_session)

        result = await service._get_linked_articles_for_episode(
            sample_episode.episode_id
        )

        # Each result should have article and classification
        for article, classification in result:
            assert article is not None
            assert classification is not None
            assert classification.article_id == article.article_id
            assert classification.podcast_id == sample_podcast.podcast_id


class TestTavilyIntegration:
    """Integration tests for Tavily research in topic scripts (F103 bug fix)."""

    @pytest.mark.asyncio
    async def test_topic_research_service_called(
        self,
        db_session,
        sample_podcast,
    ):
        """Test that TopicResearchService is initialized in ScriptGenerationService."""
        from app.services.script_generation_service import ScriptGenerationService

        service = ScriptGenerationService(db_session)

        # Verify TopicResearchService is initialized
        assert hasattr(service, "topic_research_service")
        assert service.topic_research_service is not None

    @pytest.mark.asyncio
    async def test_topic_prompt_includes_research_text_variable(
        self,
        db_session,
        sample_podcast,
    ):
        """Test that topic prompt template includes research_text variable."""
        from app.services.script_generation_service import ScriptGenerationService

        # Create topic
        topic = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="AI Regulation",
            topic_description="Discussion about AI regulation",
            relevance_score=80,
            topic_source="llm",
            status="active",
        )
        db_session.add(topic)
        await db_session.commit()
        await db_session.refresh(topic)

        # Link topic to podcast for the prompt builder
        topic.podcast = sample_podcast

        service = ScriptGenerationService(db_session)

        # Mock the topic research service
        mock_research = [
            {
                "title": "EU AI Act Guide",
                "url": "https://example.com/eu-ai-act",
                "summary": "The EU AI Act is a landmark regulation...",
            }
        ]

        with patch.object(
            service.topic_research_service,
            "get_research_for_script",
            new_callable=AsyncMock,
        ) as mock_get_research:
            mock_get_research.return_value = mock_research

            with patch.object(service, "prompt_service") as mock_prompt:
                mock_prompt.get_prompt = AsyncMock(return_value="Generated prompt")

                # Build topic prompt
                casters = []  # Empty for this test
                await service._build_topic_prompt(
                    topic=topic,
                    articles=[],
                    casters=casters,
                    target_duration=5,
                )

                # Verify research service was called
                mock_get_research.assert_called_once_with(topic.topic_id)

                # Verify prompt includes research_text
                call_kwargs = mock_prompt.get_prompt.call_args
                variables = call_kwargs.kwargs.get("variables", {})
                assert "research_text" in variables


class TestFullWorkflowIntegration:
    """End-to-end integration tests for F103 workflow."""

    @pytest.mark.asyncio
    async def test_episode_workflow_uses_summarization(
        self,
        db_session,
        sample_podcast,
        sample_episode,
        sample_articles,
        sample_classifications,
        linked_episode_articles,
    ):
        """
        Test that episode workflow includes article summarization step.

        Note: This is a partial integration test that verifies the
        summarization service is called correctly within the workflow context.
        """
        # Verify articles start without summaries
        for classification in sample_classifications:
            assert classification.article_summary is None

        # Create summarization service and run
        mock_llm = AsyncMock()
        mock_llm.chat_completion = AsyncMock(
            return_value={
                "content": "AI-generated summary of the article content.",
                "tokens_input": 100,
                "tokens_output": 50,
            }
        )

        service = ArticleSummarizationService(db_session, llm_client=mock_llm)

        with patch.object(service, "prompt_service") as mock_prompt:
            mock_prompt.get_prompt = AsyncMock(return_value="Summarize...")

            with patch.object(service, "config_service") as mock_config:
                mock_config.get_config_value = AsyncMock(return_value=1000)

                result = await service.summarize_articles_for_episode(
                    episode_id=sample_episode.episode_id,
                    podcast=sample_podcast,
                )

        # All articles should be summarized
        assert result["summary_count"] == 3

        # Verify summaries are stored (refresh from DB)
        for classification in sample_classifications:
            await db_session.refresh(classification)
            assert classification.article_summary is not None
