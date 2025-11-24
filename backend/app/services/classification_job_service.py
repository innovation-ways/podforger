"""
Classification Job Service.

Manages batch classification jobs and metrics tracking.
"""

import structlog
from datetime import datetime
from typing import List, Any, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from langfuse import Langfuse

from app.models.classification import ClassificationJob, RSSArticleClassification
from app.models.rss import RSSArticle
from app.services.article_classification_service import ArticleClassificationService

logger = structlog.get_logger(__name__)


class ClassificationJobService:
    """Service for managing batch classification jobs."""

    def __init__(
        self,
        session: AsyncSession,
        llm_client: Optional[Any] = None,
        langfuse_client: Optional[Langfuse] = None,
    ) -> None:
        self.session = session
        self.classification_service = ArticleClassificationService(
            session, llm_client=llm_client, langfuse_client=langfuse_client
        )

    async def create_and_run_job(
        self,
        podcast_id: int,
        article_ids: List[int],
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
        job.articles_classified_irrelevant = articles_irrelevant
        job.articles_failed = articles_failed
        job.total_cost_eur = total_cost
        job.completed_at = datetime.utcnow()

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
    ) -> List[int]:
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
