"""
Article Summarization Service (F103).

Creates podcast-tailored summaries of articles during episode generation.
These summaries provide better context to the script LLM than truncated raw content.
"""

from typing import Any

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.config import settings
from app.models.classification import RSSArticleClassification
from app.models.podcast import Podcast
from app.models.rss import RSSArticle
from app.models.topic import EpisodeArticle
from app.services.config_service import ConfigService
from app.services.llm_clients.ollama_client import OllamaClient
from app.services.prompt_template_service import PromptTemplateService

logger = structlog.get_logger(__name__)


class ArticleSummarizationService:
    """
    Service for generating podcast-tailored article summaries.

    F103: Creates concise summaries during episode generation that the script
    LLM can use instead of truncated raw content.

    Usage:
        service = ArticleSummarizationService(session)
        result = await service.summarize_articles_for_episode(episode_id, podcast)
        # result = {"summary_count": 5, "skipped_count": 2}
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
                       will create OllamaClient with default settings.
        """
        self.session = session
        self.llm_client = llm_client
        self.prompt_service = PromptTemplateService(session)
        self.config_service = ConfigService(session)

    async def summarize_articles_for_episode(
        self,
        episode_id: int,
        podcast: Podcast,
    ) -> dict[str, Any]:
        """
        Summarize all articles linked to an episode.

        Queries the episode_articles table to get all linked articles,
        then generates summaries for each one that doesn't already have one.

        Args:
            episode_id: Episode ID
            podcast: Podcast with description_llm and content_areas

        Returns:
            Dict with summary_count (newly summarized) and skipped_count (already had summary)
        """
        # Get articles linked to episode via episode_articles
        query = (
            select(EpisodeArticle)
            .where(EpisodeArticle.episode_id == episode_id)
            .options(joinedload(EpisodeArticle.article))
        )
        result = await self.session.execute(query)
        episode_articles = result.scalars().all()

        summary_count = 0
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

            try:
                summary = await self.summarize_article(classification, article, podcast)
                classification.article_summary = summary
                summary_count += 1
            except Exception as e:
                logger.error(
                    "summarization_failed",
                    article_id=article.article_id,
                    error=str(e),
                )

        await self.session.commit()

        logger.info(
            "episode_articles_summarized",
            episode_id=episode_id,
            summary_count=summary_count,
            skipped_count=skipped_count,
        )

        return {
            "summary_count": summary_count,
            "skipped_count": skipped_count,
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
            return classification.article_summary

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

        # Initialize LLM client if not provided
        if not self.llm_client:
            self.llm_client = OllamaClient(
                model_name="gemma3:12b",
                api_endpoint=settings.OLLAMA_URL,
            )

        # Generate summary
        response = await self.llm_client.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=1500,
        )

        summary = response.get("content", "")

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
        return result.scalar_one_or_none()
