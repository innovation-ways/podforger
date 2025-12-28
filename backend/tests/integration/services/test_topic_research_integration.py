"""
Integration tests for TopicResearchService.

Tests the topic research pipeline with real database operations.
"""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy import select

from app.models.llm_extended import TopicResearchJob, TopicSearchResult
from app.models.podcast import Podcast
from app.models.topic import Topic
from app.models.user import User
from app.services.tavily_client import TavilySearchResult as TavilyResult
from app.services.topic_research_service import TopicResearchService


@pytest.fixture
async def sample_user(db_session):
    """Create a sample user for testing."""
    user = User(
        email="test-research@example.com",
        hashed_password="hashed_password",
        first_name="Test",
        last_name="User",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def sample_podcast(db_session, sample_user):
    """Create a sample podcast for testing."""
    podcast = Podcast(
        user_id=sample_user.id,
        title="Test Podcast",
        description="Test podcast for research integration tests",
        status="active",
    )
    db_session.add(podcast)
    await db_session.commit()
    await db_session.refresh(podcast)
    return podcast


@pytest.fixture
async def sample_topic(db_session, sample_podcast):
    """Create a sample topic for testing."""
    topic = Topic(
        podcast_id=sample_podcast.podcast_id,
        topic_title="AI Regulation in Europe",
        topic_description="Discussion about EU AI Act and its implications",
        relevance_score=75,
        topic_source="llm",
        status="active",
        is_used=False,
    )
    db_session.add(topic)
    await db_session.commit()
    await db_session.refresh(topic)
    return topic


@pytest.fixture
def mock_tavily_client():
    """Create mock Tavily client with sample results."""
    client = AsyncMock()
    client.search = AsyncMock(
        return_value=[
            TavilyResult(
                title="EU AI Act: Complete Guide",
                url="https://example.com/eu-ai-act",
                content="The European Union's AI Act is a landmark regulation...",
                score=0.95,
                position=1,
            ),
            TavilyResult(
                title="AI Regulation in Europe 2025",
                url="https://example.com/ai-europe-2025",
                content="European regulators have introduced new AI rules...",
                score=0.87,
                position=2,
            ),
        ]
    )
    return client


@pytest.fixture
def mock_content_extractor():
    """Create mock content extractor."""
    extractor = AsyncMock()
    extractor.extract_content = AsyncMock(
        return_value={
            "content": "This is the full extracted content from the page about AI regulation.",
            "title": "Page Title",
            "word_count": 500,
        }
    )
    return extractor


class TestTopicResearchIntegration:
    """Integration tests with real database."""

    @pytest.mark.asyncio
    async def test_research_creates_job_and_results(
        self, db_session, sample_topic, mock_tavily_client, mock_content_extractor
    ):
        """Test full pipeline creates job and results in database."""
        with (
            patch.object(
                TopicResearchService,
                "_generate_summary",
                return_value="This is a generated summary.",
            ),
            patch("app.services.topic_research_service.ConfigService") as MockConfigService,
        ):
            mock_config = AsyncMock()
            mock_config.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): True,
                    ("research", "tavily_results_count"): 5,
                    ("research", "tavily_search_depth"): "advanced",
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config

            service = TopicResearchService(
                db=db_session,
                tavily_client=mock_tavily_client,
                content_extractor=mock_content_extractor,
            )

            job = await service.research_topic(sample_topic.topic_id)

            # Verify job was created
            assert job is not None
            assert job.topic_id == sample_topic.topic_id
            assert job.status == TopicResearchService.STATUS_COMPLETED

            # Verify results were created
            result = await db_session.execute(
                select(TopicSearchResult).where(TopicSearchResult.topic_id == sample_topic.topic_id)
            )
            results = list(result.scalars().all())
            assert len(results) == 2

            # Verify result data
            assert results[0].search_provider == "tavily"
            assert results[0].result_summary == "This is a generated summary."

    @pytest.mark.asyncio
    async def test_research_job_status_transitions(
        self, db_session, sample_topic, mock_tavily_client, mock_content_extractor
    ):
        """Test job status transitions through pipeline."""
        statuses_seen = []

        original_commit = db_session.commit

        async def tracking_commit():
            # Get the job and record its status
            result = await db_session.execute(
                select(TopicResearchJob).where(TopicResearchJob.topic_id == sample_topic.topic_id)
            )
            job = result.scalar_one_or_none()
            if job:
                statuses_seen.append(job.status)
            await original_commit()

        with (
            patch.object(
                TopicResearchService,
                "_generate_summary",
                return_value="Summary",
            ),
            patch("app.services.topic_research_service.ConfigService") as MockConfigService,
        ):
            mock_config = AsyncMock()
            mock_config.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): True,
                    ("research", "tavily_results_count"): 2,
                    ("research", "tavily_search_depth"): "advanced",
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config

            service = TopicResearchService(
                db=db_session,
                tavily_client=mock_tavily_client,
                content_extractor=mock_content_extractor,
            )

            job = await service.research_topic(sample_topic.topic_id)

            # Verify final status
            assert job.status == TopicResearchService.STATUS_COMPLETED

    @pytest.mark.asyncio
    async def test_research_results_linked_to_topic(
        self, db_session, sample_topic, mock_tavily_client, mock_content_extractor
    ):
        """Test results are properly linked to topic."""
        with (
            patch.object(
                TopicResearchService,
                "_generate_summary",
                return_value="Summary",
            ),
            patch("app.services.topic_research_service.ConfigService") as MockConfigService,
        ):
            mock_config = AsyncMock()
            mock_config.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): True,
                    ("research", "tavily_results_count"): 5,
                    ("research", "tavily_search_depth"): "advanced",
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config

            service = TopicResearchService(
                db=db_session,
                tavily_client=mock_tavily_client,
                content_extractor=mock_content_extractor,
            )

            await service.research_topic(sample_topic.topic_id)

            # Verify all results have correct topic_id
            result = await db_session.execute(
                select(TopicSearchResult).where(TopicSearchResult.topic_id == sample_topic.topic_id)
            )
            results = list(result.scalars().all())

            for r in results:
                assert r.topic_id == sample_topic.topic_id

    @pytest.mark.asyncio
    async def test_duplicate_research_prevented(
        self, db_session, sample_topic, mock_tavily_client, mock_content_extractor
    ):
        """Test duplicate research prevented without force_refresh."""
        with (
            patch.object(
                TopicResearchService,
                "_generate_summary",
                return_value="Summary",
            ),
            patch("app.services.topic_research_service.ConfigService") as MockConfigService,
        ):
            mock_config = AsyncMock()
            mock_config.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): True,
                    ("research", "tavily_results_count"): 5,
                    ("research", "tavily_search_depth"): "advanced",
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config

            service = TopicResearchService(
                db=db_session,
                tavily_client=mock_tavily_client,
                content_extractor=mock_content_extractor,
            )

            # First research
            job1 = await service.research_topic(sample_topic.topic_id)
            assert job1 is not None

            # Second research without force_refresh should skip
            job2 = await service.research_topic(sample_topic.topic_id)
            assert job2 is None

            # Verify only 2 results (from first research)
            result = await db_session.execute(
                select(TopicSearchResult).where(TopicSearchResult.topic_id == sample_topic.topic_id)
            )
            results = list(result.scalars().all())
            assert len(results) == 2

    @pytest.mark.asyncio
    async def test_get_research_for_script_integration(
        self, db_session, sample_topic, mock_tavily_client, mock_content_extractor
    ):
        """Test get_research_for_script with real database data."""
        with (
            patch.object(
                TopicResearchService,
                "_generate_summary",
                return_value="Generated script-ready summary.",
            ),
            patch("app.services.topic_research_service.ConfigService") as MockConfigService,
        ):
            mock_config = AsyncMock()
            mock_config.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): True,
                    ("research", "tavily_results_count"): 5,
                    ("research", "tavily_search_depth"): "advanced",
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config

            service = TopicResearchService(
                db=db_session,
                tavily_client=mock_tavily_client,
                content_extractor=mock_content_extractor,
            )

            # Research the topic first
            await service.research_topic(sample_topic.topic_id)

            # Get research for script
            script_data = await service.get_research_for_script(sample_topic.topic_id)

            assert len(script_data) == 2
            assert script_data[0]["summary"] == "Generated script-ready summary."
            assert "url" in script_data[0]
            assert "title" in script_data[0]


class TestTopicResearchErrorHandling:
    """Integration tests for error handling scenarios."""

    @pytest.mark.asyncio
    async def test_research_with_disabled_config(self, db_session, sample_topic):
        """Test research skipped when disabled in config."""
        with patch("app.services.topic_research_service.ConfigService") as MockConfigService:
            mock_config = AsyncMock()
            mock_config.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): False,
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config

            service = TopicResearchService(db=db_session)

            result = await service.research_topic(sample_topic.topic_id)

            assert result is None

    @pytest.mark.asyncio
    async def test_research_with_extraction_failure(
        self, db_session, sample_topic, mock_tavily_client
    ):
        """Test pipeline continues when content extraction fails."""
        failing_extractor = AsyncMock()
        failing_extractor.extract_content = AsyncMock(return_value=None)

        with (
            patch.object(
                TopicResearchService,
                "_generate_summary",
                return_value="Summary from snippet only",
            ),
            patch("app.services.topic_research_service.ConfigService") as MockConfigService,
        ):
            mock_config = AsyncMock()
            mock_config.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): True,
                    ("research", "tavily_results_count"): 5,
                    ("research", "tavily_search_depth"): "advanced",
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config

            service = TopicResearchService(
                db=db_session,
                tavily_client=mock_tavily_client,
                content_extractor=failing_extractor,
            )

            job = await service.research_topic(sample_topic.topic_id)

            # Should complete despite extraction failure
            assert job.status == TopicResearchService.STATUS_COMPLETED
