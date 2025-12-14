"""
Unit tests for TopicResearchService.

Tests the topic research pipeline with mocked dependencies.
Following TDD RED phase - writing tests before implementation.
"""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.llm_extended import TopicResearchJob, TopicSearchResult
from app.models.topic import Topic
from app.services.tavily_client import TavilyAPIError, TavilySearchResult
from app.services.topic_research_service import TopicResearchService


class TestTopicResearchServiceInit:
    """Tests for TopicResearchService initialization."""

    def test_init_with_dependencies(self):
        """Test service initialization with custom dependencies."""
        mock_db = AsyncMock()
        mock_tavily = MagicMock()
        mock_extractor = MagicMock()

        service = TopicResearchService(
            db=mock_db,
            tavily_client=mock_tavily,
            content_extractor=mock_extractor,
        )

        assert service.db == mock_db
        assert service.tavily_client == mock_tavily
        assert service.content_extractor == mock_extractor

    def test_status_constants_defined(self):
        """Test all status constants are defined."""
        assert TopicResearchService.STATUS_PENDING == "pending"
        assert TopicResearchService.STATUS_SEARCHING == "searching"
        assert TopicResearchService.STATUS_EXTRACTING == "extracting"
        assert TopicResearchService.STATUS_SUMMARIZING == "summarizing"
        assert TopicResearchService.STATUS_COMPLETED == "completed"
        assert TopicResearchService.STATUS_FAILED == "failed"


class TestResearchTopic:
    """Tests for TopicResearchService.research_topic method."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        db.add = MagicMock()
        return db

    @pytest.fixture
    def mock_tavily_client(self):
        """Create mock Tavily client."""
        client = AsyncMock()
        client.search = AsyncMock(
            return_value=[
                TavilySearchResult(
                    title="Test Article 1",
                    url="https://example.com/article1",
                    content="Article 1 content",
                    score=0.95,
                    position=1,
                ),
                TavilySearchResult(
                    title="Test Article 2",
                    url="https://example.com/article2",
                    content="Article 2 content",
                    score=0.85,
                    position=2,
                ),
            ]
        )
        return client

    @pytest.fixture
    def mock_content_extractor(self):
        """Create mock content extractor."""
        extractor = AsyncMock()
        extractor.extract_content = AsyncMock(
            return_value={
                "content": "This is the full extracted content from the page.",
                "title": "Page Title",
                "word_count": 500,
            }
        )
        return extractor

    @pytest.fixture
    def sample_topic(self):
        """Create sample topic."""
        topic = MagicMock(spec=Topic)
        topic.topic_id = 1
        topic.topic_title = "AI Regulation in Europe"
        topic.topic_description = "Discussion about EU AI Act and its implications"
        return topic

    @pytest.mark.asyncio
    async def test_research_topic_success(
        self, mock_db, mock_tavily_client, mock_content_extractor, sample_topic
    ):
        """Test full research pipeline succeeds."""
        mock_db.get = AsyncMock(return_value=sample_topic)

        with patch.object(
            TopicResearchService, "_get_existing_results", return_value=[]
        ), patch.object(
            TopicResearchService,
            "_generate_summary",
            return_value="This is a summary",
        ), patch(
            "app.services.topic_research_service.ConfigService"
        ) as MockConfigService:
            mock_config_instance = AsyncMock()
            mock_config_instance.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): True,
                    ("research", "tavily_results_count"): 5,
                    ("research", "tavily_search_depth"): "advanced",
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config_instance

            service = TopicResearchService(
                db=mock_db,
                tavily_client=mock_tavily_client,
                content_extractor=mock_content_extractor,
            )

            job = await service.research_topic(topic_id=1)

            assert job is not None
            assert job.status == TopicResearchService.STATUS_COMPLETED
            assert mock_tavily_client.search.called

    @pytest.mark.asyncio
    async def test_research_topic_creates_job(
        self, mock_db, mock_tavily_client, mock_content_extractor, sample_topic
    ):
        """Test research creates TopicResearchJob record."""
        mock_db.get = AsyncMock(return_value=sample_topic)

        with patch.object(
            TopicResearchService, "_get_existing_results", return_value=[]
        ), patch.object(
            TopicResearchService,
            "_generate_summary",
            return_value="Summary",
        ), patch(
            "app.services.topic_research_service.ConfigService"
        ) as MockConfigService:
            mock_config_instance = AsyncMock()
            mock_config_instance.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): True,
                    ("research", "tavily_results_count"): 5,
                    ("research", "tavily_search_depth"): "advanced",
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config_instance

            service = TopicResearchService(
                db=mock_db,
                tavily_client=mock_tavily_client,
                content_extractor=mock_content_extractor,
            )

            job = await service.research_topic(topic_id=1)

            # Verify job was added to session
            mock_db.add.assert_called()
            mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_research_disabled_skips(self, mock_db):
        """Test research skipped when research_enabled=false."""
        with patch(
            "app.services.topic_research_service.ConfigService"
        ) as MockConfigService:
            mock_config_instance = AsyncMock()
            mock_config_instance.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): False,
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config_instance

            service = TopicResearchService(db=mock_db)

            result = await service.research_topic(topic_id=1)

            assert result is None
            mock_db.get.assert_not_called()

    @pytest.mark.asyncio
    async def test_research_existing_results_skips(
        self, mock_db, sample_topic
    ):
        """Test research skipped when results exist (no force_refresh)."""
        mock_db.get = AsyncMock(return_value=sample_topic)
        existing_results = [MagicMock(spec=TopicSearchResult)]

        with patch.object(
            TopicResearchService,
            "_get_existing_results",
            return_value=existing_results,
        ), patch(
            "app.services.topic_research_service.ConfigService"
        ) as MockConfigService:
            mock_config_instance = AsyncMock()
            mock_config_instance.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): True,
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config_instance

            service = TopicResearchService(db=mock_db)

            result = await service.research_topic(topic_id=1, force_refresh=False)

            assert result is None

    @pytest.mark.asyncio
    async def test_research_force_refresh(
        self, mock_db, mock_tavily_client, mock_content_extractor, sample_topic
    ):
        """Test force_refresh re-researches existing topic."""
        mock_db.get = AsyncMock(return_value=sample_topic)

        with patch.object(
            TopicResearchService,
            "_generate_summary",
            return_value="Summary",
        ), patch(
            "app.services.topic_research_service.ConfigService"
        ) as MockConfigService:
            mock_config_instance = AsyncMock()
            mock_config_instance.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): True,
                    ("research", "tavily_results_count"): 5,
                    ("research", "tavily_search_depth"): "advanced",
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config_instance

            service = TopicResearchService(
                db=mock_db,
                tavily_client=mock_tavily_client,
                content_extractor=mock_content_extractor,
            )

            job = await service.research_topic(topic_id=1, force_refresh=True)

            # Should research even with existing results when force_refresh=True
            assert job is not None
            assert mock_tavily_client.search.called

    @pytest.mark.asyncio
    async def test_research_tavily_error_graceful(
        self, mock_db, sample_topic
    ):
        """Test Tavily error marks job failed but doesn't raise."""
        mock_db.get = AsyncMock(return_value=sample_topic)

        mock_tavily = AsyncMock()
        mock_tavily.search = AsyncMock(
            side_effect=TavilyAPIError("API error")
        )

        with patch.object(
            TopicResearchService, "_get_existing_results", return_value=[]
        ), patch(
            "app.services.topic_research_service.ConfigService"
        ) as MockConfigService:
            mock_config_instance = AsyncMock()
            mock_config_instance.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): True,
                    ("research", "tavily_results_count"): 5,
                    ("research", "tavily_search_depth"): "advanced",
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config_instance

            service = TopicResearchService(
                db=mock_db,
                tavily_client=mock_tavily,
            )

            # Should not raise, but return failed job
            job = await service.research_topic(topic_id=1)

            assert job is not None
            assert job.status == TopicResearchService.STATUS_FAILED
            assert "API error" in job.error_message

    @pytest.mark.asyncio
    async def test_research_topic_not_found(self, mock_db):
        """Test error raised when topic not found."""
        mock_db.get = AsyncMock(return_value=None)

        with patch(
            "app.services.topic_research_service.ConfigService"
        ) as MockConfigService:
            mock_config_instance = AsyncMock()
            mock_config_instance.get_config_value = AsyncMock(
                side_effect=lambda module, key, default=None: {
                    ("research", "research_enabled"): True,
                }.get((module, key), default)
            )
            MockConfigService.return_value = mock_config_instance

            service = TopicResearchService(db=mock_db)

            with pytest.raises(ValueError, match="not found"):
                await service.research_topic(topic_id=999)


class TestBuildSearchQuery:
    """Tests for TopicResearchService._build_search_query method."""

    @pytest.fixture
    def service(self):
        """Create service for testing."""
        mock_db = AsyncMock()
        return TopicResearchService(db=mock_db)

    def test_build_search_query_title_only(self, service):
        """Test query built from topic title."""
        topic = MagicMock(spec=Topic)
        topic.topic_title = "AI Regulation"
        topic.topic_description = None

        query = service._build_search_query(topic)

        assert query == "AI Regulation"

    def test_build_search_query_with_description(self, service):
        """Test query includes description when available."""
        topic = MagicMock(spec=Topic)
        topic.topic_title = "AI Regulation"
        topic.topic_description = "European Union's new rules for artificial intelligence"

        query = service._build_search_query(topic)

        assert "AI Regulation" in query
        assert "European Union" in query

    def test_build_search_query_long_description_truncated(self, service):
        """Test long description is truncated."""
        topic = MagicMock(spec=Topic)
        topic.topic_title = "Test"
        topic.topic_description = "A" * 200  # 200 chars

        query = service._build_search_query(topic)

        # Should be title + first 100 chars of description
        assert len(query) < 200


class TestGenerateSummary:
    """Tests for TopicResearchService._generate_summary method."""

    @pytest.fixture
    def service(self):
        """Create service for testing."""
        mock_db = AsyncMock()
        return TopicResearchService(db=mock_db)

    @pytest.mark.asyncio
    async def test_generate_summary_uses_prompt_template(self, service):
        """Test summary generation uses PromptTemplateService (DD-18 compliance)."""
        topic_title = "AI Regulation"
        topic_description = "Test description"

        with patch.object(
            service.prompt_service,
            "get_prompt",
            return_value="Summarize this content...",
        ) as mock_get_prompt, patch(
            "app.services.topic_research_service.OllamaClient"
        ) as MockOllama:
            mock_llm = AsyncMock()
            mock_llm.chat_completion = AsyncMock(
                return_value={"content": "This is the summary."}
            )
            MockOllama.return_value = mock_llm

            summary = await service._generate_summary(
                topic_title=topic_title,
                topic_description=topic_description,
                url="https://example.com",
                title="Test Page",
                content="Full page content here",
            )

            # Verify PromptTemplateService was used (DD-18)
            mock_get_prompt.assert_called_once()
            call_args = mock_get_prompt.call_args
            assert call_args[1]["template_name"] == "topic_research_summary"
            assert "topic_title" in call_args[1]["variables"]
            assert "page_content" in call_args[1]["variables"]

    @pytest.mark.asyncio
    async def test_generate_summary_truncates_long_content(self, service):
        """Test very long content is truncated."""
        topic_title = "Test"
        topic_description = ""

        long_content = "X" * 10000  # 10K chars

        with patch.object(
            service.prompt_service,
            "get_prompt",
            return_value="Prompt",
        ) as mock_get_prompt, patch(
            "app.services.topic_research_service.OllamaClient"
        ) as MockOllama:
            mock_llm = AsyncMock()
            mock_llm.chat_completion = AsyncMock(
                return_value={"content": "Summary"}
            )
            MockOllama.return_value = mock_llm

            await service._generate_summary(
                topic_title=topic_title,
                topic_description=topic_description,
                url="https://example.com",
                title="Test",
                content=long_content,
            )

            # Check content was truncated in variables
            call_args = mock_get_prompt.call_args
            page_content = call_args[1]["variables"]["page_content"]
            assert len(page_content) <= 8003  # 8000 + "..."

    @pytest.mark.asyncio
    async def test_generate_summary_handles_llm_failure(self, service):
        """Test LLM failure returns empty string."""
        topic_title = "Test"
        topic_description = ""

        with patch.object(
            service.prompt_service,
            "get_prompt",
            side_effect=Exception("LLM error"),
        ):
            summary = await service._generate_summary(
                topic_title=topic_title,
                topic_description=topic_description,
                url="https://example.com",
                title="Test",
                content="Content",
            )

            assert summary == ""


class TestGetResearchForScript:
    """Tests for TopicResearchService.get_research_for_script method."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_get_research_for_script(self, mock_db):
        """Test get_research_for_script returns formatted results."""
        mock_results = [
            MagicMock(
                spec=TopicSearchResult,
                result_url="https://example.com/1",
                result_title="Article 1",
                result_summary="Summary 1",
                result_snippet="Snippet 1",
                relevance_score=95,
            ),
            MagicMock(
                spec=TopicSearchResult,
                result_url="https://example.com/2",
                result_title="Article 2",
                result_summary=None,
                result_snippet="Snippet 2",
                relevance_score=85,
            ),
        ]

        with patch.object(
            TopicResearchService,
            "_get_existing_results",
            return_value=mock_results,
        ):
            service = TopicResearchService(db=mock_db)
            results = await service.get_research_for_script(topic_id=1)

            assert len(results) == 2
            assert results[0]["url"] == "https://example.com/1"
            assert results[0]["title"] == "Article 1"
            assert results[0]["summary"] == "Summary 1"
            assert results[1]["summary"] == "Snippet 2"  # Falls back to snippet

    @pytest.mark.asyncio
    async def test_get_research_for_script_filters_empty(self, mock_db):
        """Test results without summary or snippet are filtered out."""
        mock_results = [
            MagicMock(
                spec=TopicSearchResult,
                result_url="https://example.com/1",
                result_title="Article 1",
                result_summary="Summary 1",
                result_snippet="Snippet 1",
                relevance_score=95,
            ),
            MagicMock(
                spec=TopicSearchResult,
                result_url="https://example.com/2",
                result_title="Article 2",
                result_summary=None,
                result_snippet=None,  # Both None
                relevance_score=85,
            ),
        ]

        with patch.object(
            TopicResearchService,
            "_get_existing_results",
            return_value=mock_results,
        ):
            service = TopicResearchService(db=mock_db)
            results = await service.get_research_for_script(topic_id=1)

            assert len(results) == 1  # Second result filtered out


class TestProcessSearchResult:
    """Tests for TopicResearchService._process_search_result method."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.add = MagicMock()
        db.commit = AsyncMock()
        return db

    @pytest.fixture
    def mock_content_extractor(self):
        """Create mock content extractor."""
        extractor = AsyncMock()
        extractor.extract_content = AsyncMock(
            return_value={
                "content": "Full extracted content",
                "title": "Extracted Title",
                "word_count": 500,
            }
        )
        return extractor

    @pytest.mark.asyncio
    async def test_process_search_result_stores_result(
        self, mock_db, mock_content_extractor
    ):
        """Test _process_search_result stores TopicSearchResult."""
        topic_id = 1
        topic_title = "Test"
        topic_description = ""

        result = TavilySearchResult(
            title="Test Article",
            url="https://example.com",
            content="Snippet",
            score=0.9,
            position=1,
        )

        with patch.object(
            TopicResearchService,
            "_generate_summary",
            return_value="Generated summary",
        ):
            service = TopicResearchService(
                db=mock_db,
                content_extractor=mock_content_extractor,
            )

            search_result = await service._process_search_result(
                topic_id=topic_id,
                topic_title=topic_title,
                topic_description=topic_description,
                search_query="test query",
                result=result,
            )

            # Verify result was added to session
            mock_db.add.assert_called_once()
            mock_db.commit.assert_called_once()
            mock_content_extractor.extract_content.assert_called_once_with(
                "https://example.com"
            )
