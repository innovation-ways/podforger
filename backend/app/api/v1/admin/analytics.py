"""
Admin analytics endpoints (DD-F005 Phase 5).

Provides analytics and reporting for:
- LLM cost tracking
- Episode performance statistics
- RSS feed health monitoring
- User activity and growth

All endpoints require admin authentication.
"""

import csv
import io
import time
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from prometheus_client import Counter, Histogram
from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.permissions import require_admin
from app.core.database import get_db
from app.models.episode import Episode
from app.models.llm_extended import LLMUsageLog
from app.models.rss import RSSFetchJob, RSSSource
from app.models.user import User
from app.schemas.admin.analytics import (
    DateRangeFilter,
    EpisodeStatisticsResponse,
    EpisodeStatusCount,
    LLMCostsResponse,
    ProviderCostBreakdown,
    RSSHealthResponse,
    RSSSourceHealth,
    UserActivityResponse,
    UserGrowthDataPoint,
)

router = APIRouter(prefix="/admin/analytics", tags=["admin-analytics"])
logger = structlog.get_logger()


# ============================================================================
# Prometheus Metrics
# ============================================================================

# Counter for analytics operations (success/error)
analytics_operations = Counter(
    "admin_analytics_operations_total",
    "Total admin analytics operations",
    ["endpoint", "status"],
)

# Histogram for response times (lenient buckets for slower queries)
analytics_response_time = Histogram(
    "admin_analytics_response_seconds",
    "Analytics endpoint response time",
    ["endpoint"],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

# Counter for cache hits/misses
analytics_cache_hits = Counter(
    "admin_analytics_cache_hits_total",
    "Analytics cache hits and misses",
    ["endpoint", "result"],
)

# Histogram for query durations (database query time)
analytics_query_duration = Histogram(
    "admin_analytics_query_duration_seconds",
    "Analytics database query duration",
    ["endpoint", "query_type"],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

# Counter for query errors
analytics_query_errors = Counter(
    "admin_analytics_query_errors_total",
    "Analytics database query errors",
    ["endpoint", "error_type"],
)


# ============================================================================
# Helper Functions
# ============================================================================


def get_date_range(
    date_range: str, start_date: date | None = None, end_date: date | None = None
) -> tuple[datetime, datetime]:
    """
    Calculate start and end datetime based on date range filter.

    Args:
        date_range: Date range filter (today, 3days, 7days, 30days, custom)
        start_date: Custom start date (required if date_range is 'custom')
        end_date: Custom end date (required if date_range is 'custom')

    Returns:
        Tuple of (start_datetime, end_datetime)
    """
    now = datetime.now(UTC)
    end_dt = now

    if date_range == DateRangeFilter.TODAY:
        start_dt = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif date_range == DateRangeFilter.THREE_DAYS:
        start_dt = now - timedelta(days=3)
    elif date_range == DateRangeFilter.SEVEN_DAYS:
        start_dt = now - timedelta(days=7)
    elif date_range == DateRangeFilter.THIRTY_DAYS:
        start_dt = now - timedelta(days=30)
    elif date_range == DateRangeFilter.CUSTOM:
        if not start_date or not end_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="start_date and end_date required for custom date range",
            )
        start_dt = datetime.combine(start_date, datetime.min.time())
        end_dt = datetime.combine(end_date, datetime.max.time())
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid date range: {date_range}"
        )

    return start_dt, end_dt


def export_to_csv(data: list[dict], filename: str) -> StreamingResponse:
    """
    Export data to CSV format.

    Args:
        data: List of dictionaries to export
        filename: Base filename (without extension)

    Returns:
        StreamingResponse with CSV data
    """
    if not data:
        # Return empty CSV with headers if no data
        output = io.StringIO()
        output.write("No data available for export\n")
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}.csv"},
        )

    # Create CSV from data
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=data[0].keys())
    writer.writeheader()
    writer.writerows(data)
    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}.csv"},
    )


# ============================================================================
# Endpoints
# ============================================================================


@router.get("/llm-costs", response_model=dict)
async def get_llm_costs(
    date_range: str = Query(DateRangeFilter.THIRTY_DAYS, description="Date range filter"),
    start_date: date | None = Query(None, description="Custom start date"),
    end_date: date | None = Query(None, description="Custom end date"),
    export: str | None = Query(None, description="Export format (csv)"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> dict | StreamingResponse:
    """
    Get LLM cost analytics with breakdown by provider.

    **Important**: Ollama costs are tracked as $0.00 since it's self-hosted.
    OpenAI and Anthropic costs are calculated based on token usage.

    **Query Parameters**:
    - date_range: today, 3days, 7days, 30days, custom
    - start_date: Required if date_range=custom
    - end_date: Required if date_range=custom
    - export: Set to 'csv' to download as CSV

    **Returns**: Cost breakdown by provider, total costs, and usage statistics.
    """
    start_time = time.time()

    try:
        logger.info("llm_costs_analytics_requested", admin_id=admin.id, date_range=date_range)

        # Get date range
        start_dt, end_dt = get_date_range(date_range, start_date, end_date)

        # Query LLM usage logs grouped by provider
        query_start = time.time()
        query = (
            select(
                LLMUsageLog.provider,
                func.count(LLMUsageLog.log_id).label("request_count"),
                func.sum(LLMUsageLog.input_tokens).label("total_input_tokens"),
                func.sum(LLMUsageLog.output_tokens).label("total_output_tokens"),
                func.sum(LLMUsageLog.total_tokens).label("total_tokens"),
                func.sum(LLMUsageLog.cost_usd).label("total_cost"),
            )
            .where(
                and_(
                    LLMUsageLog.created_date >= start_dt,
                    LLMUsageLog.created_date <= end_dt,
                )
            )
            .group_by(LLMUsageLog.provider)
        )

        result = await session.execute(query)
        rows = result.all()

        # Track query duration
        query_duration = time.time() - query_start
        analytics_query_duration.labels(endpoint="llm_costs", query_type="usage_logs").observe(
            query_duration
        )

        # Build provider breakdowns
        costs_by_provider = []
        total_cost = Decimal("0.00")
        total_requests = 0
        total_tokens = 0

        for row in rows:
            provider_cost = Decimal(str(row.total_cost)) if row.total_cost else Decimal("0.00")
            avg_cost = (
                provider_cost / row.request_count if row.request_count > 0 else Decimal("0.00")
            )

            costs_by_provider.append(
                ProviderCostBreakdown(
                    provider=row.provider,
                    request_count=row.request_count,
                    total_input_tokens=row.total_input_tokens or 0,
                    total_output_tokens=row.total_output_tokens or 0,
                    total_tokens=row.total_tokens or 0,
                    total_cost=provider_cost,
                    average_cost_per_request=avg_cost,
                )
            )

            total_cost += provider_cost
            total_requests += row.request_count
            total_tokens += row.total_tokens or 0

        # Handle CSV export
        if export == "csv":
            csv_data = [
                {
                    "provider": p.provider,
                    "request_count": p.request_count,
                    "total_input_tokens": p.total_input_tokens,
                    "total_output_tokens": p.total_output_tokens,
                    "total_tokens": p.total_tokens,
                    "total_cost_usd": str(p.total_cost),
                    "average_cost_per_request": str(p.average_cost_per_request),
                }
                for p in costs_by_provider
            ]
            logger.info("llm_costs_csv_export", admin_id=admin.id, row_count=len(csv_data))

            # Track metrics
            analytics_operations.labels(endpoint="llm_costs", status="success").inc()
            analytics_response_time.labels(endpoint="llm_costs").observe(time.time() - start_time)

            return export_to_csv(csv_data, f"llm_costs_{date_range}")

        response = LLMCostsResponse(
            costs_by_provider=costs_by_provider,
            total_cost=total_cost,
            total_requests=total_requests,
            total_tokens=total_tokens,
            date_range=date_range,
            period_start=start_dt.date() if date_range == DateRangeFilter.CUSTOM else None,
            period_end=end_dt.date() if date_range == DateRangeFilter.CUSTOM else None,
        )

        logger.info(
            "llm_costs_analytics_success",
            admin_id=admin.id,
            total_cost=str(total_cost),
            total_requests=total_requests,
        )

        # Track success metrics
        analytics_operations.labels(endpoint="llm_costs", status="success").inc()
        analytics_response_time.labels(endpoint="llm_costs").observe(time.time() - start_time)

        return response.model_dump(by_alias=True, mode="json")

    except HTTPException:
        # Re-raise HTTP exceptions (validation errors)
        analytics_operations.labels(endpoint="llm_costs", status="error").inc()
        analytics_response_time.labels(endpoint="llm_costs").observe(time.time() - start_time)
        raise
    except Exception as e:
        # Track database/unexpected errors
        analytics_operations.labels(endpoint="llm_costs", status="error").inc()
        analytics_query_errors.labels(endpoint="llm_costs", error_type=type(e).__name__).inc()
        analytics_response_time.labels(endpoint="llm_costs").observe(time.time() - start_time)
        logger.error("llm_costs_analytics_error", admin_id=admin.id, error=str(e))
        raise


@router.get("/episode-stats", response_model=dict)
async def get_episode_stats(
    date_range: str = Query(DateRangeFilter.THIRTY_DAYS, description="Date range filter"),
    start_date: date | None = Query(None, description="Custom start date"),
    end_date: date | None = Query(None, description="Custom end date"),
    export: str | None = Query(None, description="Export format (csv)"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> dict | StreamingResponse:
    """
    Get episode generation statistics and performance metrics.

    **Query Parameters**:
    - date_range: today, 3days, 7days, 30days, custom
    - start_date: Required if date_range=custom
    - end_date: Required if date_range=custom
    - export: Set to 'csv' to download as CSV

    **Returns**: Episode counts by status, success rate, and average generation time.
    """
    start_time = time.time()

    try:
        logger.info("episode_stats_requested", admin_id=admin.id, date_range=date_range)

        # Get date range
        start_dt, end_dt = get_date_range(date_range, start_date, end_date)

        # Query episode counts by status
        query_start = time.time()
        status_query = (
            select(
                Episode.status,
                func.count(Episode.episode_id).label("count"),
            )
            .where(
                and_(
                    Episode.created_date >= start_dt,
                    Episode.created_date <= end_dt,
                )
            )
            .group_by(Episode.status)
        )

        status_result = await session.execute(status_query)
        status_rows = status_result.all()

        # Track query duration
        analytics_query_duration.labels(
            endpoint="episode_stats", query_type="status_counts"
        ).observe(time.time() - query_start)

        # Calculate total and status breakdown
        total_episodes = sum(row.count for row in status_rows)
        status_breakdown = []

        for row in status_rows:
            percentage = (row.count / total_episodes * 100) if total_episodes > 0 else 0.0
            status_breakdown.append(
                EpisodeStatusCount(
                    status=row.status,
                    count=row.count,
                    percentage=round(percentage, 2),
                )
            )

        # Calculate success rate
        completed_count = sum(s.count for s in status_breakdown if s.status == "completed")
        failed_count = sum(s.count for s in status_breakdown if s.status == "failed")
        processable_episodes = completed_count + failed_count

        if processable_episodes > 0:
            success_rate = (completed_count / processable_episodes) * 100
        else:
            success_rate = 100.0 if total_episodes == 0 else 0.0

        # Calculate average generation time for completed episodes
        query_start = time.time()
        avg_time_query = select(
            func.avg(func.extract("epoch", Episode.completed_date - Episode.created_date) / 60)
        ).where(
            and_(
                Episode.status == "completed",
                Episode.completed_date.isnot(None),
                Episode.created_date >= start_dt,
                Episode.created_date <= end_dt,
            )
        )

        avg_time_result = await session.execute(avg_time_query)
        avg_generation_time = avg_time_result.scalar() or 0.0

        # Track query duration
        analytics_query_duration.labels(
            endpoint="episode_stats", query_type="generation_time"
        ).observe(time.time() - query_start)

        # Handle CSV export
        if export == "csv":
            csv_data = [
                {
                    "status": s.status,
                    "count": s.count,
                    "percentage": s.percentage,
                }
                for s in status_breakdown
            ]
            logger.info("episode_stats_csv_export", admin_id=admin.id, row_count=len(csv_data))

            # Track metrics
            analytics_operations.labels(endpoint="episode_stats", status="success").inc()
            analytics_response_time.labels(endpoint="episode_stats").observe(
                time.time() - start_time
            )

            return export_to_csv(csv_data, f"episode_stats_{date_range}")

        response = EpisodeStatisticsResponse(
            total_episodes=total_episodes,
            status_breakdown=status_breakdown,
            success_rate=round(success_rate, 2),
            average_generation_time_minutes=round(avg_generation_time, 2),
            date_range=date_range,
            period_start=start_dt.date() if date_range == DateRangeFilter.CUSTOM else None,
            period_end=end_dt.date() if date_range == DateRangeFilter.CUSTOM else None,
        )

        logger.info(
            "episode_stats_success",
            admin_id=admin.id,
            total_episodes=total_episodes,
            success_rate=success_rate,
        )

        # Track success metrics
        analytics_operations.labels(endpoint="episode_stats", status="success").inc()
        analytics_response_time.labels(endpoint="episode_stats").observe(time.time() - start_time)

        return response.model_dump(by_alias=True, mode="json")

    except HTTPException:
        analytics_operations.labels(endpoint="episode_stats", status="error").inc()
        analytics_response_time.labels(endpoint="episode_stats").observe(time.time() - start_time)
        raise
    except Exception as e:
        analytics_operations.labels(endpoint="episode_stats", status="error").inc()
        analytics_query_errors.labels(endpoint="episode_stats", error_type=type(e).__name__).inc()
        analytics_response_time.labels(endpoint="episode_stats").observe(time.time() - start_time)
        logger.error("episode_stats_error", admin_id=admin.id, error=str(e))
        raise


@router.get("/rss-health", response_model=dict)
async def get_rss_health(
    date_range: str = Query(DateRangeFilter.THIRTY_DAYS, description="Date range filter"),
    start_date: date | None = Query(None, description="Custom start date"),
    end_date: date | None = Query(None, description="Custom end date"),
    export: str | None = Query(None, description="Export format (csv)"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> dict | StreamingResponse:
    """
    Get RSS feed health monitoring and fetch statistics.

    **Stale Sources**: Sources not fetched in 48+ hours are marked as stale.

    **Query Parameters**:
    - date_range: today, 3days, 7days, 30days, custom
    - start_date: Required if date_range=custom
    - end_date: Required if date_range=custom
    - export: Set to 'csv' to download as CSV

    **Returns**: RSS source health metrics, fetch success rates, and stale source detection.
    """
    start_time = time.time()

    try:
        logger.info("rss_health_requested", admin_id=admin.id, date_range=date_range)

        # Get date range
        start_dt, end_dt = get_date_range(date_range, start_date, end_date)

        # Define stale threshold (48 hours)
        stale_threshold = datetime.now(UTC) - timedelta(hours=48)

        # Get all RSS sources
        query_start = time.time()
        sources_query = select(RSSSource)
        sources_result = await session.execute(sources_query)
        sources = sources_result.scalars().all()

        # Track query duration
        analytics_query_duration.labels(endpoint="rss_health", query_type="sources_list").observe(
            time.time() - query_start
        )

        total_sources = len(sources)
        stale_sources_count = 0
        source_stats = []

        for source in sources:
            # Check if stale
            is_stale = (
                source.last_fetched_date is None or source.last_fetched_date < stale_threshold
            )

            if is_stale:
                stale_sources_count += 1

            # Get fetch job statistics for this source
            query_start = time.time()
            fetch_stats_query = select(
                func.count(RSSFetchJob.job_id).label("total_jobs"),
                func.sum(case((RSSFetchJob.status == "completed", 1), else_=0)).label("successful"),
                func.sum(case((RSSFetchJob.status == "failed", 1), else_=0)).label("failed"),
                func.sum(RSSFetchJob.articles_fetched).label("total_articles"),
            ).where(
                and_(
                    RSSFetchJob.source_id == source.rss_id,
                    RSSFetchJob.started_at >= start_dt,
                    RSSFetchJob.started_at <= end_dt,
                )
            )

            fetch_stats_result = await session.execute(fetch_stats_query)
            fetch_stats = fetch_stats_result.first()

            # Track per-source query duration
            analytics_query_duration.labels(
                endpoint="rss_health", query_type="fetch_stats"
            ).observe(time.time() - query_start)

            total_jobs = fetch_stats.total_jobs or 0
            successful = fetch_stats.successful or 0
            failed = fetch_stats.failed or 0
            total_articles = fetch_stats.total_articles or 0

            success_rate = (successful / total_jobs * 100) if total_jobs > 0 else 0.0
            avg_articles = (total_articles / successful) if successful > 0 else 0.0

            source_stats.append(
                RSSSourceHealth(
                    source_id=source.rss_id,
                    source_name=source.rss_name,
                    source_url=source.feed_url,
                    is_stale=is_stale,
                    last_fetch=source.last_fetched_date,
                    total_fetch_jobs=total_jobs,
                    successful_fetches=successful,
                    failed_fetches=failed,
                    fetch_success_rate=round(success_rate, 2),
                    total_articles_fetched=total_articles,
                    average_articles_per_fetch=round(avg_articles, 2),
                )
            )

        active_sources = total_sources - stale_sources_count

        # Calculate overall success rate
        total_successful = sum(s.successful_fetches for s in source_stats)
        total_jobs = sum(s.total_fetch_jobs for s in source_stats)
        overall_success_rate = (total_successful / total_jobs * 100) if total_jobs > 0 else 0.0

        # Handle CSV export
        if export == "csv":
            csv_data = [
                {
                    "source_id": s.source_id,
                    "source_name": s.source_name,
                    "source_url": s.source_url,
                    "is_stale": s.is_stale,
                    "last_fetch": s.last_fetch.isoformat() if s.last_fetch else None,
                    "total_fetch_jobs": s.total_fetch_jobs,
                    "successful_fetches": s.successful_fetches,
                    "failed_fetches": s.failed_fetches,
                    "fetch_success_rate": s.fetch_success_rate,
                    "total_articles_fetched": s.total_articles_fetched,
                    "average_articles_per_fetch": s.average_articles_per_fetch,
                }
                for s in source_stats
            ]
            logger.info("rss_health_csv_export", admin_id=admin.id, row_count=len(csv_data))

            # Track metrics
            analytics_operations.labels(endpoint="rss_health", status="success").inc()
            analytics_response_time.labels(endpoint="rss_health").observe(time.time() - start_time)

            return export_to_csv(csv_data, f"rss_health_{date_range}")

        response = RSSHealthResponse(
            total_sources=total_sources,
            active_sources=active_sources,
            stale_sources=stale_sources_count,
            overall_fetch_success_rate=round(overall_success_rate, 2),
            source_stats=source_stats,
            date_range=date_range,
            period_start=start_dt.date() if date_range == DateRangeFilter.CUSTOM else None,
            period_end=end_dt.date() if date_range == DateRangeFilter.CUSTOM else None,
        )

        logger.info(
            "rss_health_success",
            admin_id=admin.id,
            total_sources=total_sources,
            stale_sources=stale_sources_count,
        )

        # Track success metrics
        analytics_operations.labels(endpoint="rss_health", status="success").inc()
        analytics_response_time.labels(endpoint="rss_health").observe(time.time() - start_time)

        return response.model_dump(by_alias=True, mode="json")

    except HTTPException:
        analytics_operations.labels(endpoint="rss_health", status="error").inc()
        analytics_response_time.labels(endpoint="rss_health").observe(time.time() - start_time)
        raise
    except Exception as e:
        analytics_operations.labels(endpoint="rss_health", status="error").inc()
        analytics_query_errors.labels(endpoint="rss_health", error_type=type(e).__name__).inc()
        analytics_response_time.labels(endpoint="rss_health").observe(time.time() - start_time)
        logger.error("rss_health_error", admin_id=admin.id, error=str(e))
        raise


@router.get("/user-activity", response_model=dict)
async def get_user_activity(
    date_range: str = Query(DateRangeFilter.THIRTY_DAYS, description="Date range filter"),
    start_date: date | None = Query(None, description="Custom start date"),
    end_date: date | None = Query(None, description="Custom end date"),
    export: str | None = Query(None, description="Export format (csv)"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> dict | StreamingResponse:
    """
    Get user activity analytics and growth trends.

    **Active Users**: Users with last_login in the specified period.

    **Query Parameters**:
    - date_range: today, 3days, 7days, 30days, custom
    - start_date: Required if date_range=custom
    - end_date: Required if date_range=custom
    - export: Set to 'csv' to download as CSV

    **Returns**: User counts, active user metrics, and growth time series.
    """
    start_time = time.time()

    try:
        logger.info("user_activity_requested", admin_id=admin.id, date_range=date_range)

        # Get date range
        start_dt, end_dt = get_date_range(date_range, start_date, end_date)

        now = datetime.now(UTC)

        # Get total users
        query_start = time.time()
        total_users_query = select(func.count(User.id))
        total_users_result = await session.execute(total_users_query)
        total_users = total_users_result.scalar() or 0

        analytics_query_duration.labels(endpoint="user_activity", query_type="total_users").observe(
            time.time() - query_start
        )

        # Get active users (based on last_login)
        query_start = time.time()
        active_today_query = select(func.count(User.id)).where(
            and_(
                User.last_login.isnot(None),
                User.last_login >= now - timedelta(days=1),
            )
        )
        active_today_result = await session.execute(active_today_query)
        active_users_today = active_today_result.scalar() or 0

        active_7days_query = select(func.count(User.id)).where(
            and_(
                User.last_login.isnot(None),
                User.last_login >= now - timedelta(days=7),
            )
        )
        active_7days_result = await session.execute(active_7days_query)
        active_users_7days = active_7days_result.scalar() or 0

        active_30days_query = select(func.count(User.id)).where(
            and_(
                User.last_login.isnot(None),
                User.last_login >= now - timedelta(days=30),
            )
        )
        active_30days_result = await session.execute(active_30days_query)
        active_users_30days = active_30days_result.scalar() or 0

        analytics_query_duration.labels(
            endpoint="user_activity", query_type="active_users"
        ).observe(time.time() - query_start)

        # Get new users
        query_start = time.time()
        new_today_query = select(func.count(User.id)).where(
            User.created_date >= now - timedelta(days=1)
        )
        new_today_result = await session.execute(new_today_query)
        new_users_today = new_today_result.scalar() or 0

        new_7days_query = select(func.count(User.id)).where(
            User.created_date >= now - timedelta(days=7)
        )
        new_7days_result = await session.execute(new_7days_query)
        new_users_7days = new_7days_result.scalar() or 0

        new_30days_query = select(func.count(User.id)).where(
            User.created_date >= now - timedelta(days=30)
        )
        new_30days_result = await session.execute(new_30days_query)
        new_users_30days = new_30days_result.scalar() or 0

        analytics_query_duration.labels(endpoint="user_activity", query_type="new_users").observe(
            time.time() - query_start
        )

        # Get user growth data (cumulative counts by date)
        query_start = time.time()
        growth_query = (
            select(
                func.date(User.created_date).label("date"),
                func.count(User.id).label("new_users"),
            )
            .where(
                and_(
                    User.created_date >= start_dt,
                    User.created_date <= end_dt,
                )
            )
            .group_by(func.date(User.created_date))
            .order_by(func.date(User.created_date))
        )

        growth_result = await session.execute(growth_query)
        growth_rows = growth_result.all()

        # Calculate cumulative counts
        baseline_query = select(func.count(User.id)).where(User.created_date < start_dt)
        baseline_result = await session.execute(baseline_query)
        cumulative = baseline_result.scalar() or 0

        analytics_query_duration.labels(endpoint="user_activity", query_type="growth_data").observe(
            time.time() - query_start
        )

        user_growth_data = []
        for row in growth_rows:
            cumulative += row.new_users
            user_growth_data.append(
                UserGrowthDataPoint(
                    date=row.date,
                    count=cumulative,
                )
            )

        # Handle CSV export
        if export == "csv":
            csv_data = [
                {
                    "date": point.date.isoformat(),
                    "cumulative_users": point.count,
                }
                for point in user_growth_data
            ]
            logger.info("user_activity_csv_export", admin_id=admin.id, row_count=len(csv_data))

            # Track metrics
            analytics_operations.labels(endpoint="user_activity", status="success").inc()
            analytics_response_time.labels(endpoint="user_activity").observe(
                time.time() - start_time
            )

            return export_to_csv(csv_data, f"user_activity_{date_range}")

        response = UserActivityResponse(
            total_users=total_users,
            active_users_today=active_users_today,
            active_users_7days=active_users_7days,
            active_users_30days=active_users_30days,
            new_users_today=new_users_today,
            new_users_7days=new_users_7days,
            new_users_30days=new_users_30days,
            user_growth_data=user_growth_data,
            date_range=date_range,
            period_start=start_dt.date() if date_range == DateRangeFilter.CUSTOM else None,
            period_end=end_dt.date() if date_range == DateRangeFilter.CUSTOM else None,
        )

        logger.info(
            "user_activity_success",
            admin_id=admin.id,
            total_users=total_users,
            active_users_30days=active_users_30days,
        )

        # Track success metrics
        analytics_operations.labels(endpoint="user_activity", status="success").inc()
        analytics_response_time.labels(endpoint="user_activity").observe(time.time() - start_time)

        return response.model_dump(by_alias=True, mode="json")

    except HTTPException:
        analytics_operations.labels(endpoint="user_activity", status="error").inc()
        analytics_response_time.labels(endpoint="user_activity").observe(time.time() - start_time)
        raise
    except Exception as e:
        analytics_operations.labels(endpoint="user_activity", status="error").inc()
        analytics_query_errors.labels(endpoint="user_activity", error_type=type(e).__name__).inc()
        analytics_response_time.labels(endpoint="user_activity").observe(time.time() - start_time)
        logger.error("user_activity_error", admin_id=admin.id, error=str(e))
        raise
