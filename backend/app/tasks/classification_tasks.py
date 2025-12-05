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

        logger.info(
            "classify_batch_completed",
            podcast_id=podcast_id,
            job_id=job.job_id,
            total=job.total_articles,
            processed=job.articles_processed,
            relevant=job.articles_classified_relevant,
            irrelevant=job.articles_classified_irrelevant,
            failed=job.articles_failed,
            cost_eur=job.total_cost_eur,
        )
