"""
Classification Task Executors.

Task implementations for article classification.
"""

from structlog import get_logger

from app.core.database import async_session_maker
from app.services.article_classification_service import ArticleClassificationService
from app.services.classification_job_service import ClassificationJobService
from app.services.llm_config_selector import LLMConfigSelector
from app.tasks.registry import register_task

logger = get_logger(__name__)


@register_task("classify_article")
async def classify_article_task(payload: dict) -> None:
    """
    Classify single article for podcast relevance.

    Payload:
        article_id (int): Article ID to classify
        podcast_id (int): Podcast ID to classify for

    Raises:
        ValueError: If article_id or podcast_id is missing
        Exception: If classification fails
    """
    article_id = payload.get("article_id")
    podcast_id = payload.get("podcast_id")

    if not article_id or not podcast_id:
        raise ValueError("article_id and podcast_id are required in payload")

    logger.info("classify_article_started", article_id=article_id, podcast_id=podcast_id)

    async with async_session_maker() as session:
        # Select LLM config for classification
        selector = LLMConfigSelector(session)
        llm_config = await selector.select_config(usage_context="classification")

        if not llm_config:
            raise ValueError("No LLM config found for classification context")

        # Classify article
        service = ArticleClassificationService(session)
        result = await service.classify_article(
            article_id=article_id, podcast_id=podcast_id, llm_config_id=llm_config.llm_config_id
        )

        logger.info(
            "classify_article_completed",
            article_id=article_id,
            podcast_id=podcast_id,
            status=result.get("status"),
            is_relevant=result.get("is_relevant"),
            confidence=result.get("confidence_score"),
        )


@register_task("classify_batch")
async def classify_batch_task(payload: dict) -> None:
    """
    Classify batch of articles for podcast.

    Automatically selects unclassified articles and processes them.

    Payload:
        podcast_id (int): Podcast ID to classify articles for
        limit (int, optional): Maximum number of articles to classify (default: 100)

    Raises:
        ValueError: If podcast_id is missing
        Exception: If batch classification fails
    """
    podcast_id = payload.get("podcast_id")
    limit = payload.get("limit", 100)

    if not podcast_id:
        raise ValueError("podcast_id is required in payload")

    logger.info("classify_batch_started", podcast_id=podcast_id, limit=limit)

    async with async_session_maker() as session:
        # Select LLM config for classification
        selector = LLMConfigSelector(session)
        llm_config = await selector.select_config(usage_context="classification")

        if not llm_config:
            raise ValueError("No LLM config found for classification context")

        # Get unclassified articles
        job_service = ClassificationJobService(session)
        article_ids = await job_service.get_unclassified_articles(
            podcast_id=podcast_id, limit=limit
        )

        if not article_ids:
            logger.info("classify_batch_no_articles", podcast_id=podcast_id)
            return

        # Run classification job
        job = await job_service.create_and_run_job(
            podcast_id=podcast_id,
            article_ids=article_ids,
            llm_config_id=llm_config.llm_config_id,
            job_type="scheduled",
        )

        irrelevant = job.total_articles - job.articles_classified_relevant - job.articles_failed
        logger.info(
            "classify_batch_completed",
            podcast_id=podcast_id,
            job_id=job.job_id,
            total=job.total_articles,
            processed=job.articles_processed,
            relevant=job.articles_classified_relevant,
            irrelevant=irrelevant,
            failed=job.articles_failed,
        )


@register_task("classify_all")
async def classify_all_task(payload: dict) -> None:
    """
    Run classification for all active podcasts.

    Creates batch classification jobs for each active podcast.

    Payload:
        limit (int, optional): Maximum articles per podcast (default: 100)
    """
    from sqlalchemy import select

    from app.models.podcast import Podcast

    limit = payload.get("limit", 100)

    logger.info("classify_all_started", limit=limit)

    async with async_session_maker() as session:
        # Get all active podcasts
        query = select(Podcast).where(Podcast.is_active == True)  # noqa: E712
        result = await session.execute(query)
        podcasts = result.scalars().all()

        logger.info("classify_all_podcasts_found", count=len(podcasts))

        # Select LLM config once
        selector = LLMConfigSelector(session)
        llm_config = await selector.select_config(usage_context="classification")

        if not llm_config:
            raise ValueError("No LLM config found for classification context")

        success_count = 0
        failure_count = 0
        skipped_count = 0
        total_classified = 0

        for podcast in podcasts:
            try:
                job_service = ClassificationJobService(session)
                article_ids = await job_service.get_unclassified_articles(
                    podcast_id=podcast.podcast_id, limit=limit
                )

                if not article_ids:
                    skipped_count += 1
                    logger.info(
                        "classify_all_podcast_no_articles",
                        podcast_id=podcast.podcast_id,
                        podcast_name=podcast.title,
                    )
                    continue

                job = await job_service.create_and_run_job(
                    podcast_id=podcast.podcast_id,
                    article_ids=article_ids,
                    llm_config_id=llm_config.llm_config_id,
                    job_type="scheduled",
                )

                success_count += 1
                total_classified += job.articles_processed
                logger.info(
                    "classify_all_podcast_completed",
                    podcast_id=podcast.podcast_id,
                    podcast_name=podcast.title,
                    articles_processed=job.articles_processed,
                )

            except Exception as e:
                failure_count += 1
                logger.error(
                    "classify_all_podcast_failed",
                    podcast_id=podcast.podcast_id,
                    error=str(e),
                )

        logger.info(
            "classify_all_completed",
            total_podcasts=len(podcasts),
            success=success_count,
            skipped=skipped_count,
            failed=failure_count,
            total_classified=total_classified,
        )
