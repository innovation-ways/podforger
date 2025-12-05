"""
RSS Task Executors.

Task implementations for RSS feed fetching and processing.
"""

from structlog import get_logger

from app.core.database import async_session_maker
from app.services.fetch_job_service import FetchJobService
from app.tasks.registry import register_task

logger = get_logger(__name__)


@register_task("rss_fetch_single")
async def rss_fetch_single_task(payload: dict) -> None:
    """
    Fetch RSS feed for a single source.

    Payload:
        source_id (int): RSS source ID to fetch

    Raises:
        ValueError: If source_id is missing
        Exception: If fetch fails
    """
    source_id = payload.get("source_id")
    if not source_id:
        raise ValueError("source_id is required in payload")

    logger.info("rss_fetch_single_started", source_id=source_id)

    async with async_session_maker() as session:
        fetch_service = FetchJobService(session)
        job = await fetch_service.run_fetch_job(source_id)

        logger.info(
            "rss_fetch_single_completed",
            source_id=source_id,
            job_id=job.job_id,
            articles_new=job.articles_new,
            articles_duplicate=job.articles_duplicate,
            articles_error=job.articles_error
        )


@register_task("rss_fetch_all")
async def rss_fetch_all_task(payload: dict) -> None:
    """
    Fetch RSS feeds for all active sources.

    Creates individual tasks for each source to enable parallel processing.

    Payload:
        limit (int, optional): Maximum number of sources to fetch (for testing)
    """
    from sqlalchemy import select

    from app.models.rss import RSSSource

    limit = payload.get("limit")

    logger.info("rss_fetch_all_started", limit=limit)

    async with async_session_maker() as session:
        # Get all active RSS sources
        query = select(RSSSource).where(RSSSource.is_active == True)
        if limit:
            query = query.limit(limit)

        result = await session.execute(query)
        sources = result.scalars().all()

        logger.info("rss_fetch_all_sources_found", count=len(sources))

        # Fetch each source
        success_count = 0
        failure_count = 0

        for source in sources:
            try:
                fetch_service = FetchJobService(session)
                job = await fetch_service.run_fetch_job(source.rss_id)

                success_count += 1
                logger.info(
                    "rss_fetch_source_completed",
                    source_id=source.rss_id,
                    source_name=source.rss_name,
                    articles_new=job.articles_new
                )

            except Exception as e:
                failure_count += 1
                logger.error(
                    "rss_fetch_source_failed",
                    source_id=source.rss_id,
                    source_name=source.rss_name,
                    error=str(e)
                )
                # Continue with next source instead of failing entire job

        logger.info(
            "rss_fetch_all_completed",
            total=len(sources),
            success=success_count,
            failed=failure_count
        )
