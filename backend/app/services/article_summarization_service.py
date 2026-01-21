"""
Article Summarization Service (F103, F112).

Creates podcast-tailored summaries of articles during episode generation.
These summaries provide better context to the script LLM than truncated raw content.

F112: Added parallel summarization with shared rate limiter via global registry.
"""

import asyncio
from typing import TYPE_CHECKING, Any

import structlog

if TYPE_CHECKING:
    from app.services.llm_config_selector import LLMConfigSelector
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.classification import RSSArticleClassification
from app.models.podcast import Podcast
from app.models.rss import RSSArticle
from app.models.topic import EpisodeArticle
from app.services.config_service import ConfigService
from app.services.prompt_template_service import PromptTemplateService

logger = structlog.get_logger(__name__)


class ArticleSummarizationService:
    """
    Service for generating podcast-tailored article summaries.

    F103: Creates concise summaries during episode generation that the script
    LLM can use instead of truncated raw content.

    F112: Parallel summarization with shared rate limiter via global registry.

    Usage:
        service = ArticleSummarizationService(session)
        result = await service.summarize_articles_for_episode(
            episode_id, podcast, max_concurrent=5
        )
        # result = {"summary_count": 5, "skipped_count": 2, "error_count": 0}
    """

    def __init__(
        self,
        session: AsyncSession,
        llm_client: Any = None,
    ) -> None:
        """
        Initialize the summarization service.

        Args:
            session: Database session
            llm_client: Optional LLM client (for testing). If not provided,
                       will use LLMConfigSelector to get appropriate client.
        """
        self.session = session
        self.llm_client = llm_client
        self.prompt_service = PromptTemplateService(session)
        self.config_service = ConfigService(session)
        self._llm_config_selector: LLMConfigSelector | None = None  # Lazy init

    async def _get_or_create_llm_client(self) -> Any:
        """
        Get or create the LLM client using config selector (F112).

        Uses the 'article_summarization' usage context to select the appropriate
        LLM configuration, which should be configured with shared rate limiting.

        Returns:
            LLM client instance
        """
        if self.llm_client:
            return self.llm_client

        # Lazy imports to avoid settings validation at module import time
        from app.services.llm_client_factory import create_llm_client
        from app.services.llm_config_selector import LLMConfigSelector

        # Create config selector lazily
        if self._llm_config_selector is None:
            self._llm_config_selector = LLMConfigSelector(self.session)

        # Use config selector to get appropriate LLM config
        config = await self._llm_config_selector.select_config(
            usage_context="article_summarization"
        )
        if config is None:
            raise ValueError(
                "No LLM configuration found for 'article_summarization' usage context. "
                "Ensure seed data 024_f112_article_summarization_config.sql has been applied."
            )
        self.llm_client = create_llm_client(config)
        return self.llm_client

    async def summarize_articles_for_episode(
        self,
        episode_id: int,
        podcast: Podcast,
        max_concurrent: int = 5,
    ) -> dict[str, Any]:
        """
        Summarize all articles linked to an episode in parallel (F112).

        Queries the episode_articles table to get all linked articles,
        then generates summaries in parallel with rate limiting.

        Args:
            episode_id: Episode ID
            podcast: Podcast with description_llm and content_areas
            max_concurrent: Maximum concurrent summarization tasks (default: 5)

        Returns:
            Dict with:
            - summary_count: number of newly summarized articles
            - skipped_count: number of already-summarized articles
            - error_count: number of failed summarizations
        """
        # Get articles linked to episode via episode_articles
        query = (
            select(EpisodeArticle)
            .where(EpisodeArticle.episode_id == episode_id)
            .options(joinedload(EpisodeArticle.article))
        )
        result = await self.session.execute(query)
        episode_articles = result.scalars().all()

        # Prepare tasks for articles that need summarization
        tasks_to_run = []
        skipped_count = 0

        for ea in episode_articles:
            article = ea.article
            if not article:
                logger.warning(
                    "episode_article_missing_article",
                    episode_article_id=ea.episode_article_id,
                    article_id=ea.article_id,
                )
                continue

            # Get classification for this article/podcast
            classification = await self._get_classification(
                article.article_id, podcast.podcast_id
            )
            if not classification:
                logger.warning(
                    "classification_not_found",
                    article_id=article.article_id,
                    podcast_id=podcast.podcast_id,
                )
                continue

            # Skip if already summarized
            if classification.article_summary:
                skipped_count += 1
                continue

            # Add to tasks list
            tasks_to_run.append((classification, article, podcast))

        logger.info(
            "parallel_summarization_starting",
            episode_id=episode_id,
            total_articles=len(episode_articles),
            to_summarize=len(tasks_to_run),
            skipped=skipped_count,
            max_concurrent=max_concurrent,
        )

        # Run summarization tasks in parallel with semaphore for concurrency control
        summary_count = 0
        error_count = 0

        if tasks_to_run:
            semaphore = asyncio.Semaphore(max_concurrent)

            async def summarize_with_semaphore(
                classification: RSSArticleClassification,
                article: RSSArticle,
                podcast: Podcast,
            ) -> tuple[bool, str | None]:
                """Run single summarization with semaphore control."""
                async with semaphore:
                    try:
                        summary = await self.summarize_article(
                            classification, article, podcast
                        )
                        return True, summary
                    except Exception as e:
                        logger.error(
                            "parallel_summarization_failed",
                            article_id=article.article_id,
                            error=str(e),
                        )
                        return False, None

            # Execute all tasks in parallel
            results = await asyncio.gather(
                *[
                    summarize_with_semaphore(classification, article, podcast)
                    for classification, article, podcast in tasks_to_run
                ],
                return_exceptions=False,  # We handle exceptions inside
            )

            # Process results and update classifications
            for (classification, _article, _), (success, summary) in zip(
                tasks_to_run, results, strict=True
            ):
                if success and summary:
                    classification.article_summary = summary
                    summary_count += 1
                else:
                    error_count += 1

        await self.session.commit()

        logger.info(
            "parallel_summarization_complete",
            episode_id=episode_id,
            summary_count=summary_count,
            skipped_count=skipped_count,
            error_count=error_count,
        )

        return {
            "summary_count": summary_count,
            "skipped_count": skipped_count,
            "error_count": error_count,
        }

    async def summarize_article(
        self,
        classification: RSSArticleClassification,
        article: RSSArticle,
        podcast: Podcast,
    ) -> str:
        """
        Generate podcast-tailored summary for a single article.

        Returns existing summary if already present (no LLM call).

        Uses the 'article_summarize' prompt template with:
        - Podcast context (title, description, content_areas, description_llm)
        - Article content
        - Max words from config

        Args:
            classification: Article classification record
            article: RSS article to summarize
            podcast: Podcast for context

        Returns:
            Generated or existing summary string
        """
        # Skip if already summarized
        if classification.article_summary:
            return str(classification.article_summary)

        # Get max words from config
        max_words = await self.config_service.get_config_value(
            "classification", "max_article_summary_size", default=1000
        )

        # Get RSS source name
        source_name = "Unknown Source"
        if hasattr(article, "rss_source") and article.rss_source:
            source_name = article.rss_source.rss_name or source_name

        # Get content areas as comma-separated string
        content_areas_str = ""
        if podcast.content_areas:
            content_areas_str = ", ".join(
                [ca.name for ca in podcast.content_areas if hasattr(ca, "name")]
            )

        # Build prompt using template
        prompt = await self.prompt_service.get_prompt(
            template_name="article_summarize",
            variables={
                "podcast_title": podcast.title,
                "podcast_description": podcast.description or "",
                "content_areas": content_areas_str,
                "description_llm": podcast.description_llm or "No specific guidelines",
                "article_title": article.title or "Untitled",
                "source_name": source_name,
                "published_date": (
                    str(article.published_date) if article.published_date else "Unknown"
                ),
                "article_content": article.content or article.summary or "",
                "max_words": str(max_words),
            },
        )

        # Get or create LLM client (F112: uses config selector)
        llm_client = await self._get_or_create_llm_client()

        # Generate summary (F112: use text mode, not JSON)
        response = await llm_client.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=1500,
            response_format="text",
        )

        summary: str = response.get("content", "")

        logger.debug(
            "article_summarized",
            article_id=article.article_id,
            summary_length=len(summary),
        )

        return summary

    async def _get_classification(
        self,
        article_id: int,
        podcast_id: int,
    ) -> RSSArticleClassification | None:
        """
        Get classification for article/podcast pair.

        Args:
            article_id: Article ID
            podcast_id: Podcast ID

        Returns:
            Classification record or None if not found
        """
        query = select(RSSArticleClassification).where(
            RSSArticleClassification.article_id == article_id,
            RSSArticleClassification.podcast_id == podcast_id,
        )
        result = await self.session.execute(query)
        classification: RSSArticleClassification | None = result.scalar_one_or_none()
        return classification
