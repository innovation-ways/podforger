"""
Classification Job Service.

Manages batch classification jobs and metrics tracking.

F088: Enhanced with content area filtering for integrated classification
during episode generation workflow.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

import structlog
from langfuse import Langfuse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.classification import ClassificationJob, RSSArticleClassification
from app.models.content_area import ContentAreaRSSSource, PodcastContentArea
from app.models.rss import RSSArticle
from app.services.article_classification_service import ArticleClassificationService

logger = structlog.get_logger(__name__)


class ClassificationJobService:
    """Service for managing batch classification jobs."""

    def __init__(
        self,
        session: AsyncSession,
        llm_client: Any | None = None,
        langfuse_client: Langfuse | None = None,
    ) -> None:
        self.session = session
        self.classification_service = ArticleClassificationService(
            session, llm_client=llm_client, langfuse_client=langfuse_client
        )

    async def create_and_run_job(
        self,
        podcast_id: int,
        article_ids: list[int],
        llm_config_id: int,
        job_type: str = "scheduled",
    ) -> ClassificationJob:
        """
        Create and execute batch classification job.

        Args:
            podcast_id: Podcast ID to classify for
            article_ids: List of article IDs to classify
            llm_config_id: LLM configuration to use
            job_type: Job type ('scheduled', 'manual', 'backfill')

        Returns:
            ClassificationJob with final metrics
        """
        # Create job
        job = ClassificationJob(
            podcast_id=podcast_id,
            llm_config_id=llm_config_id,
            job_type=job_type,
            status="running",
            total_articles=len(article_ids),
            started_at=datetime.utcnow(),
        )
        self.session.add(job)
        await self.session.commit()
        await self.session.refresh(job)

        # Store job_id before entering the loop to avoid lazy loading issues after rollback
        job_id = job.job_id

        logger.info(
            "classification_job_started",
            job_id=job_id,
            podcast_id=podcast_id,
            total_articles=len(article_ids),
        )

        # Process each article
        articles_processed = 0
        articles_relevant = 0
        articles_irrelevant = 0
        articles_failed = 0
        total_cost = 0.0

        for article_id in article_ids:
            try:
                result = await self.classification_service.classify_article(
                    article_id=article_id,
                    podcast_id=podcast_id,
                    llm_config_id=llm_config_id,
                    job_id=job_id,
                )

                if result["status"] == "completed":
                    articles_processed += 1
                    total_cost += result.get("cost_eur", 0.0)

                    if result["is_relevant"]:
                        articles_relevant += 1
                    else:
                        articles_irrelevant += 1
                elif result["status"] == "failed":
                    articles_failed += 1

            except Exception as e:
                logger.exception(
                    "article_classification_failed", article_id=article_id, error=str(e)
                )
                articles_failed += 1
                # Rollback session to clear any failed transaction state
                try:
                    await self.session.rollback()
                except Exception:
                    pass

        # Update job with final metrics
        # Re-fetch the job object to ensure it's attached to the session after potential rollbacks
        job_result = await self.session.execute(
            select(ClassificationJob).where(ClassificationJob.job_id == job_id)
        )
        job = job_result.scalar_one()

        job.status = "completed" if articles_failed == 0 else "failed"
        job.articles_processed = articles_processed
        job.articles_classified_relevant = articles_relevant
        # Note: articles_classified_irrelevant is computed but not persisted to DB
        # It's available via: total_articles - articles_classified_relevant - articles_failed
        job.articles_failed = articles_failed
        job.total_cost_eur = total_cost
        job.completed_at = datetime.utcnow()

        # Store computed irrelevant count as attribute for test compatibility
        job.articles_classified_irrelevant = articles_irrelevant

        await self.session.commit()

        logger.info(
            "classification_job_completed",
            job_id=job.job_id,
            processed=articles_processed,
            relevant=articles_relevant,
            irrelevant=articles_irrelevant,
            failed=articles_failed,
            cost_eur=total_cost,
        )

        return job

    async def get_unclassified_articles(
        self, podcast_id: int, limit: int = 100
    ) -> list[int]:
        """
        Get article IDs that haven't been classified for this podcast.

        Args:
            podcast_id: Podcast ID to get unclassified articles for
            limit: Maximum number of article IDs to return

        Returns:
            List of article IDs
        """
        # Get all article IDs with content
        all_articles = await self.session.execute(
            select(RSSArticle.article_id)
            .where(RSSArticle.content != None)  # noqa: E711
            .order_by(RSSArticle.published_date.desc())
            .limit(limit * 2)  # Fetch extra to account for already classified
        )
        all_article_ids = [row[0] for row in all_articles]

        # Get already classified article IDs
        classified = await self.session.execute(
            select(RSSArticleClassification.article_id).where(
                RSSArticleClassification.podcast_id == podcast_id
            )
        )
        classified_ids = {row[0] for row in classified}

        # Return unclassified
        unclassified = [aid for aid in all_article_ids if aid not in classified_ids]
        return unclassified[:limit]

    # ==================== F088: Podcast Content Area Filtering ====================

    async def get_unclassified_articles_for_podcast(
        self,
        podcast_id: int,
        limit: int = 50,
        max_age_days: int = 7,
    ) -> list[int]:
        """
        Get unclassified article IDs for a podcast based on its content areas.

        F088: This method filters articles by:
        1. Podcast → podcast_content_areas → ContentArea
        2. ContentArea → content_area_rss_sources → RSSSource
        3. RSSSource → rss_articles → RSSArticle

        Only returns articles that:
        - Belong to RSS sources linked to the podcast's content areas
        - Have not been classified for this podcast yet
        - Have content (not null)
        - Were published within max_age_days

        Args:
            podcast_id: Podcast ID to get unclassified articles for
            limit: Maximum number of article IDs to return (default: 50)
            max_age_days: Only include articles published within this many days (default: 7)

        Returns:
            List of article IDs that need classification
        """
        # Calculate cutoff date for article age
        cutoff_date = datetime.now(UTC) - timedelta(days=max_age_days)

        # Build subquery for RSS source IDs linked to podcast's content areas
        # Podcast → PodcastContentArea → ContentArea → ContentAreaRSSSource → RSSSource
        rss_source_subquery = (
            select(ContentAreaRSSSource.rss_source_id)
            .join(
                PodcastContentArea,
                PodcastContentArea.content_area_id == ContentAreaRSSSource.content_area_id
            )
            .where(PodcastContentArea.podcast_id == podcast_id)
            .distinct()
        )

        # Get articles from those RSS sources
        # Note: RSSArticle.source_id maps to RSSSource.rss_id
        all_articles_query = (
            select(RSSArticle.article_id)
            .where(
                RSSArticle.source_id.in_(rss_source_subquery),
                RSSArticle.content.isnot(None),
                RSSArticle.published_date >= cutoff_date,
            )
            .order_by(RSSArticle.published_date.desc())
            .limit(limit * 2)  # Fetch extra to account for already classified
        )

        all_articles_result = await self.session.execute(all_articles_query)
        all_article_ids = [row[0] for row in all_articles_result]

        if not all_article_ids:
            return []

        # Get already classified article IDs for this podcast
        classified_query = (
            select(RSSArticleClassification.article_id)
            .where(RSSArticleClassification.podcast_id == podcast_id)
        )
        classified_result = await self.session.execute(classified_query)
        classified_ids = {row[0] for row in classified_result}

        # Return unclassified articles
        unclassified = [aid for aid in all_article_ids if aid not in classified_ids]

        logger.info(
            "get_unclassified_articles_for_podcast",
            podcast_id=podcast_id,
            total_articles=len(all_article_ids),
            classified_count=len(classified_ids),
            unclassified_count=len(unclassified[:limit]),
            max_age_days=max_age_days,
        )

        return unclassified[:limit]

    async def get_relevant_article_count(
        self,
        podcast_id: int,
        max_age_days: int = 7,
    ) -> int:
        """
        Get count of relevant classified articles for a podcast.

        F088: Counts articles that have been classified as relevant
        for the given podcast within the specified time window.

        Args:
            podcast_id: Podcast ID
            max_age_days: Only count articles classified within this many days

        Returns:
            Count of relevant classified articles
        """
        cutoff_date = datetime.now(UTC) - timedelta(days=max_age_days)

        count_query = (
            select(func.count(RSSArticleClassification.classification_id))
            .where(
                RSSArticleClassification.podcast_id == podcast_id,
                RSSArticleClassification.is_relevant == True,  # noqa: E712
                RSSArticleClassification.classified_date >= cutoff_date,
            )
        )

        result = await self.session.execute(count_query)
        count = result.scalar_one()

        return count

    async def ensure_minimum_relevant_articles(
        self,
        podcast_id: int,
        min_count: int,
        max_age_days: int = 7,
    ) -> bool:
        """
        Check if podcast has minimum required relevant articles.

        F088: Used to verify enough articles are classified and relevant
        before proceeding with episode generation.

        Args:
            podcast_id: Podcast ID
            min_count: Minimum number of relevant articles required
            max_age_days: Only count recent articles

        Returns:
            True if minimum is met, False otherwise
        """
        relevant_count = await self.get_relevant_article_count(
            podcast_id=podcast_id,
            max_age_days=max_age_days,
        )

        return relevant_count >= min_count

    async def classify_unclassified_for_podcast(
        self,
        podcast_id: int,
        llm_config_id: int,
        limit: int = 50,
        max_age_days: int = 7,
    ) -> dict[str, Any]:
        """
        Classify all unclassified articles for a podcast.

        F088: Main entry point for integrated classification during
        episode generation. Gets unclassified articles based on
        podcast's content areas and runs batch classification.

        Args:
            podcast_id: Podcast ID
            llm_config_id: LLM configuration ID for classification
            limit: Maximum articles to classify in this batch
            max_age_days: Only classify recent articles

        Returns:
            Dict with classification results:
            - status: 'completed', 'failed', or 'skipped'
            - relevant_count: Number of newly classified relevant articles
            - total_classified: Total articles classified
            - message: Optional message (for skipped status)
        """
        # Get unclassified articles for this podcast's content areas
        unclassified_ids = await self.get_unclassified_articles_for_podcast(
            podcast_id=podcast_id,
            limit=limit,
            max_age_days=max_age_days,
        )

        if not unclassified_ids:
            logger.info(
                "classify_unclassified_skipped",
                podcast_id=podcast_id,
                reason="no_unclassified_articles",
            )
            return {
                "status": "skipped",
                "message": "No unclassified articles found",
                "relevant_count": 0,
                "total_classified": 0,
            }

        logger.info(
            "classify_unclassified_starting",
            podcast_id=podcast_id,
            article_count=len(unclassified_ids),
            llm_config_id=llm_config_id,
        )

        # Run batch classification
        job = await self.create_and_run_job(
            podcast_id=podcast_id,
            article_ids=unclassified_ids,
            llm_config_id=llm_config_id,
            job_type="episode_generation",
        )

        return {
            "status": job.status,
            "relevant_count": job.articles_classified_relevant,
            "total_classified": job.articles_processed,
            "irrelevant_count": job.articles_classified_irrelevant,
            "failed_count": job.articles_failed,
            "job_id": job.job_id,
        }
