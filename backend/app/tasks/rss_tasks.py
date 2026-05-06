"""
RSS Task Executors.

Task implementations for RSS feed fetching and processing.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from structlog import get_logger

from app.core.database import async_session_maker
from app.services.email_alerting import AlertContext, AlertLevel, EmailAlertingService
from app.services.fetch_job_service import FetchJobService
from app.tasks.registry import register_task

logger = get_logger(__name__)

# Number of consecutive hourly rss_fetch_all runs with zero new articles required
# before sending a health alert. Chosen to tolerate a single bad fetch (feeds slow,
# network blip) while still catching a broken extraction pipeline within a few hours.
# At 1 run/hour, threshold 3 means we alert ~3 hours after the regression starts.
ZERO_NEW_ARTICLES_ALERT_THRESHOLD = 3

_email_alerting = EmailAlertingService()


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
            articles_error=job.articles_error,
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
        query = select(RSSSource).where(RSSSource.is_active)
        if limit:
            query = query.limit(limit)

        result = await session.execute(query)
        sources = result.scalars().all()

        logger.info("rss_fetch_all_sources_found", count=len(sources))

        # Fetch each source
        success_count = 0
        failure_count = 0
        total_new = 0
        total_error = 0

        for source in sources:
            try:
                fetch_service = FetchJobService(session)
                job = await fetch_service.run_fetch_job(source.rss_id)

                success_count += 1
                total_new += job.articles_new
                total_error += job.articles_error
                logger.info(
                    "rss_fetch_source_completed",
                    source_id=source.rss_id,
                    source_name=source.rss_name,
                    articles_new=job.articles_new,
                )

            except Exception as e:
                failure_count += 1
                logger.error(
                    "rss_fetch_source_failed",
                    source_id=source.rss_id,
                    source_name=source.rss_name,
                    error=str(e),
                )
                # Continue with next source instead of failing entire job

        logger.info(
            "rss_fetch_all_completed",
            total=len(sources),
            success=success_count,
            failed=failure_count,
            articles_new=total_new,
            articles_error=total_error,
        )

        # Health check: if every fetch job succeeded but nothing new was ingested and
        # errors are piling up, the extraction pipeline is probably broken (e.g., the
        # Playwright/Chromium browser in the worker image stopped working). This was
        # the blind spot that let a real prod outage run silently for 14 days.
        if success_count > 0 and total_new == 0 and total_error > 0:
            await _check_and_alert_extraction_health(session, limit)


async def _check_and_alert_extraction_health(session: AsyncSession, limit: int | None) -> None:
    """
    Check recent fetch-job history and alert if extraction has been failing.

    Triggers an alert only when the last N complete rss_fetch_all cycles have all
    returned zero new articles with non-zero errors. This avoids paging on a single
    flaky hour.
    """
    from datetime import UTC, datetime, timedelta

    from sqlalchemy import func, select

    from app.models.rss import RSSFetchJob

    # Look back over a window that covers THRESHOLD completed hourly cycles, plus a
    # small buffer for clock skew. At cron "0 * * * *", each cycle completes within
    # minutes, so THRESHOLD hours + 30 min is a safe window.
    window_hours = ZERO_NEW_ARTICLES_ALERT_THRESHOLD
    lookback = datetime.now(UTC) - timedelta(hours=window_hours, minutes=30)

    result = await session.execute(
        select(
            func.coalesce(func.sum(RSSFetchJob.articles_new), 0),
            func.coalesce(func.sum(RSSFetchJob.articles_error), 0),
            func.count(RSSFetchJob.job_id),
        ).where(
            RSSFetchJob.started_at >= lookback,
            RSSFetchJob.status == "completed",
        )
    )
    new_sum, error_sum, job_count = result.one()

    logger.info(
        "rss_extraction_health_check",
        window_hours=window_hours,
        recent_jobs=job_count,
        recent_articles_new=int(new_sum),
        recent_articles_error=int(error_sum),
    )

    # Only alert if we have enough jobs to be confident (e.g., worker didn't just
    # start up) and the pattern is "many fetches succeeding, nothing getting in".
    if job_count >= ZERO_NEW_ARTICLES_ALERT_THRESHOLD and new_sum == 0 and error_sum > 0:
        await _email_alerting.send_alert(
            level=AlertLevel.ERROR,
            subject="RSS extraction pipeline appears broken",
            context=AlertContext(
                error_message=(
                    f"Over the last {window_hours}h, {job_count} RSS fetch jobs "
                    f"completed but produced 0 new articles and {int(error_sum)} "
                    f"extraction errors. Content extraction (Playwright/Chromium) "
                    f"is likely broken in the worker."
                ),
                failed_stage="rss_fetch_all",
                additional_context={
                    "window_hours": window_hours,
                    "recent_jobs": job_count,
                    "recent_articles_new": int(new_sum),
                    "recent_articles_error": int(error_sum),
                    "limit": limit,
                },
            ),
        )
        logger.error(
            "rss_extraction_health_alert_sent",
            window_hours=window_hours,
            recent_jobs=job_count,
            recent_articles_error=int(error_sum),
        )
