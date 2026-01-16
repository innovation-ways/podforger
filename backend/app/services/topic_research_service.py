"""
Topic Research Service (F086).

Orchestrates the topic research pipeline:
Search → Extract → Summarize → Store

Uses Tavily for web search, ContentExtractor for full page content,
and LLM for generating summaries.
"""

from datetime import UTC, datetime
from typing import cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from structlog import get_logger

from app.core.config import settings
from app.core.langfuse_client import langfuse_client
from app.models.llm_extended import TopicResearchJob, TopicSearchResult
from app.models.topic import Topic
from app.services.config_service import ConfigService
from app.services.content_extractor import ContentExtractor
from app.services.llm_clients.ollama_client import OllamaClient
from app.services.prompt_template_service import PromptTemplateService
from app.services.tavily_client import TavilyAPIError, TavilyClient, TavilySearchResult

logger = get_logger(__name__)


class TopicResearchService:
    """
    Orchestrates topic research pipeline.

    Pipeline stages:
    1. Generate search query from topic
    2. Search via Tavily API
    3. Extract full content from each URL
    4. Summarize each page with LLM
    5. Store results in database

    Usage:
        service = TopicResearchService(db_session)
        job = await service.research_topic(topic_id=123)
        if job.status == TopicResearchService.STATUS_COMPLETED:
            results = await service.get_research_for_script(topic_id=123)
    """

    # Job status constants
    STATUS_PENDING = "pending"
    STATUS_SEARCHING = "searching"
    STATUS_EXTRACTING = "extracting"
    STATUS_SUMMARIZING = "summarizing"
    STATUS_COMPLETED = "completed"
    STATUS_FAILED = "failed"

    def __init__(
        self,
        db: AsyncSession,
        tavily_client: TavilyClient | None = None,
        content_extractor: ContentExtractor | None = None,
    ):
        """
        Initialize topic research service.

        Args:
            db: Database session
            tavily_client: Optional Tavily client (for testing)
            content_extractor: Optional content extractor (for testing)
        """
        self.db = db
        self.tavily_client = tavily_client
        self.content_extractor = content_extractor or ContentExtractor()
        self.config_service = ConfigService(db)
        self.prompt_service = PromptTemplateService(db)

    def _get_tavily_client(self) -> TavilyClient:
        """Get Tavily client, creating if needed."""
        if self.tavily_client is None:
            self.tavily_client = TavilyClient()
        return self.tavily_client

    async def research_topic(
        self,
        topic_id: int,
        force_refresh: bool = False,
    ) -> TopicResearchJob | None:
        """
        Execute full research pipeline for topic.

        Args:
            topic_id: Topic to research
            force_refresh: Re-research even if results exist

        Returns:
            TopicResearchJob with final status, or None if skipped
        """
        # Check if research enabled
        enabled = await self.config_service.get_config_value(
            "research", "research_enabled", default=True
        )
        if not enabled:
            logger.info("research_disabled", topic_id=topic_id)
            return None

        # Get topic
        topic = await self.db.get(Topic, topic_id)
        if not topic:
            raise ValueError(f"Topic {topic_id} not found")

        # IMPORTANT: Extract topic attributes BEFORE any Playwright operations
        # to avoid MissingGreenlet errors when accessing SQLAlchemy objects
        # after Playwright's async context disrupts the greenlet context.
        topic_title = topic.topic_title
        topic_description = topic.topic_description or ""

        # Check for existing results (unless force_refresh)
        if not force_refresh:
            existing = await self._get_existing_results(topic_id)
            if existing:
                logger.info(
                    "research_exists",
                    topic_id=topic_id,
                    results_count=len(existing),
                )
                return None

        # Log to Langfuse
        langfuse_client.create_trace(
            name="topic_research",
            metadata={"topic_id": topic_id, "force_refresh": force_refresh},
            tags=["topic_research", f"topic_{topic_id}"],
        )

        # Create research job
        job = TopicResearchJob(
            topic_id=topic_id,
            status=self.STATUS_PENDING,
            started_at=datetime.now(UTC),
            search_queries_generated=0,
            search_results_fetched=0,
        )
        self.db.add(job)
        await self.db.commit()
        await self.db.refresh(job)

        try:
            # Stage 1: Search
            job.status = self.STATUS_SEARCHING
            await self.db.commit()

            search_query = self._build_search_query_from_values(topic_title, topic_description)
            max_results = await self.config_service.get_config_value(
                "research", "tavily_results_count", default=5
            )
            search_depth = await self.config_service.get_config_value(
                "research", "tavily_search_depth", default="advanced"
            )

            tavily = self._get_tavily_client()
            search_results = await tavily.search(
                query=search_query,
                max_results=max_results,
                search_depth=search_depth,
            )

            job.search_queries_generated = 1
            job.search_results_fetched = len(search_results)
            await self.db.commit()

            # Stage 2: Extract content and summarize
            job.status = self.STATUS_EXTRACTING
            await self.db.commit()

            for result in search_results:
                try:
                    await self._process_search_result(
                        topic_id=topic_id,
                        topic_title=topic_title,
                        topic_description=topic_description,
                        search_query=search_query,
                        result=result,
                    )
                except Exception as e:
                    # Log but continue with other results
                    logger.warning(
                        "process_result_failed",
                        topic_id=topic_id,
                        url=result.url,
                        error=str(e),
                    )

            # Stage 3: Complete
            job.status = self.STATUS_COMPLETED
            job.completed_at = datetime.now(UTC)
            await self.db.commit()

            logger.info(
                "research_completed",
                topic_id=topic_id,
                job_id=job.job_id,
                results_count=len(search_results),
            )

            return job

        except TavilyAPIError as e:
            job.status = self.STATUS_FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now(UTC)
            await self.db.commit()

            logger.error(
                "research_failed_tavily",
                topic_id=topic_id,
                error=str(e),
            )

            # Don't raise - research failure shouldn't block episode
            return job

        except Exception as e:
            job.status = self.STATUS_FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now(UTC)
            await self.db.commit()

            logger.error(
                "research_failed_unexpected",
                topic_id=topic_id,
                error=str(e),
            )
            # Re-raise unexpected errors
            raise

    async def _process_search_result(
        self,
        topic_id: int,
        topic_title: str,
        topic_description: str,
        search_query: str,
        result: TavilySearchResult,
    ) -> TopicSearchResult:
        """
        Process single search result: extract content and summarize.

        Args:
            topic_id: Topic ID
            topic_title: Topic title (extracted string, not SQLAlchemy object)
            topic_description: Topic description (extracted string)
            search_query: Search query used
            result: Tavily search result

        Returns:
            TopicSearchResult stored in database

        Note:
            This method accepts extracted string values instead of SQLAlchemy objects
            to avoid MissingGreenlet errors after Playwright operations.
        """
        # Extract full content (uses Playwright which can disrupt greenlet context)
        content_data = await self.content_extractor.extract_content(result.url)
        full_content = content_data.get("content", "") if content_data else ""

        # Generate summary with LLM (uses extracted string values, not SQLAlchemy objects)
        summary = await self._generate_summary(
            topic_title=topic_title,
            topic_description=topic_description,
            url=result.url,
            title=result.title,
            content=full_content or result.content,
        )

        # Store result
        search_result = TopicSearchResult(
            topic_id=topic_id,
            search_query=search_query,
            search_provider="tavily",
            result_title=result.title,
            result_url=result.url,
            result_snippet=result.content,
            result_content=full_content,
            result_summary=summary,
            relevance_score=int(result.score * 100),
            position=result.position,
        )
        self.db.add(search_result)
        await self.db.commit()

        return search_result

    def _build_search_query(self, topic: Topic) -> str:
        """
        Build search query from topic.

        Args:
            topic: Topic object

        Returns:
            Search query string

        Note:
            Prefer using _build_search_query_from_values() to avoid
            potential MissingGreenlet issues with SQLAlchemy objects.
        """
        return self._build_search_query_from_values(
            topic.topic_title, topic.topic_description or ""
        )

    def _build_search_query_from_values(
        self,
        topic_title: str,
        topic_description: str,
    ) -> str:
        """
        Build search query from extracted topic values.

        Args:
            topic_title: Topic title string
            topic_description: Topic description string

        Returns:
            Search query string

        Note:
            This method uses plain strings to avoid MissingGreenlet errors
            that can occur when accessing SQLAlchemy objects after Playwright.
        """
        # Use topic title, optionally enhanced with description
        query = topic_title
        if topic_description:
            # Add key terms from description (first 100 chars)
            query = f"{query} {topic_description[:100]}"
        return query

    async def _generate_summary(
        self,
        topic_title: str,
        topic_description: str,
        url: str,
        title: str,
        content: str,
    ) -> str:
        """
        Generate LLM summary of page content for topic context.

        IMPORTANT: Uses prompt_templates table per DD-18 guidelines.
        Template name: 'topic_research_summary'

        Args:
            topic_title: Topic title string (not SQLAlchemy object)
            topic_description: Topic description string
            url: Page URL
            title: Page title
            content: Page content

        Returns:
            Generated summary string, or empty string on failure

        Note:
            This method accepts extracted string values instead of SQLAlchemy objects
            to avoid MissingGreenlet errors after Playwright operations.
        """
        # Truncate content if too long
        max_content_length = 8000
        if len(content) > max_content_length:
            content = content[:max_content_length] + "..."

        try:
            # Load prompt from database (DD-18 compliance - NO hardcoded prompts)
            prompt = await self.prompt_service.get_prompt(
                template_name="topic_research_summary",
                variables={
                    "topic_title": topic_title,
                    "topic_description": topic_description,
                    "page_title": title,
                    "page_url": url,
                    "page_content": content,
                },
            )

            # Use Ollama for summarization (cost-effective)
            client = OllamaClient(
                model_name="gemma3:12b",
                api_endpoint=settings.OLLAMA_URL,
            )

            response = await client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=500,
            )

            return cast(str, response.get("content", ""))

        except Exception as e:
            logger.warning(
                "summary_generation_failed",
                url=url,
                error=str(e),
            )
            # Return empty summary on failure
            return ""

    async def _get_existing_results(
        self,
        topic_id: int,
    ) -> list[TopicSearchResult]:
        """
        Get existing search results for topic.

        Args:
            topic_id: Topic ID

        Returns:
            List of existing TopicSearchResult objects
        """
        result = await self.db.execute(
            select(TopicSearchResult).where(TopicSearchResult.topic_id == topic_id)
        )
        return list(result.scalars().all())

    async def get_research_for_script(
        self,
        topic_id: int,
    ) -> list[dict]:
        """
        Get research results formatted for script generation.

        Args:
            topic_id: Topic ID

        Returns:
            List of dicts with url, title, summary, relevance_score
        """
        results = await self._get_existing_results(topic_id)

        return [
            {
                "url": r.result_url,
                "title": r.result_title,
                "summary": r.result_summary or r.result_snippet or "",
                "relevance_score": r.relevance_score,
            }
            for r in results
            if r.result_summary or r.result_snippet
        ]
