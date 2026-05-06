"""
Admin API endpoints for RSS Source management.
React-Admin CRUD interface for RSS feed sources.

F115: Enriched with health data from rss_fetch_jobs table.
"""

from datetime import UTC, datetime, timedelta

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import Integer, case, cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

# Import schemas from existing rss_sources API
from app.api.v1.rss_sources import RSSSourceCreate, RSSSourceResponse, RSSSourceUpdate
from app.auth.permissions import require_admin
from app.core.database import get_db
from app.models.rss import RSSFetchJob, RSSSource
from app.models.user import User
from app.schemas.rss_source import RssHealthSummaryResponse, RssSourceHealthData
from app.services.prompt_injection_validator import PromptInjectionValidator

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/admin/rss-sources",
    tags=["admin-rss-sources"],
    dependencies=[Depends(require_admin)],
)

# Module-level sort field map (shared between health-filter and standard paths)
SORT_FIELD_MAP = {
    "id": "rss_id",
    "rssId": "rss_id",
    "rss_id": "rss_id",
    "name": "rss_name",
    "rss_name": "rss_name",
    "feedUrl": "feed_url",
    "feed_url": "feed_url",
    "isActive": "is_active",
    "is_active": "is_active",
    "fetchIntervalMinutes": "fetch_interval_minutes",
    "fetch_interval_minutes": "fetch_interval_minutes",
    "lastFetchedAt": "last_fetched_date",
    "last_fetched_at": "last_fetched_date",
    "createdAt": "created_date",
    "created_at": "created_date",
    "created_date": "created_date",
    "updatedAt": "updated_at",
    "updated_at": "updated_at",
    "category": "category",
}

# Health fields that require pre-computing health data to sort
HEALTH_SORT_FIELDS = {
    "health_status",
    "healthStatus",
    "new_articles_last24h",
    "newArticlesLast24h",
    "failed_fetches_last24h",
    "failedFetchesLast24h",
    "last_fetch_error",
    "lastFetchError",
    "successful_fetches_last24h",
    "successfulFetchesLast24h",
}


def compute_health_status(
    successful_fetches_24h: int,
    failed_fetches_24h: int,
    has_any_fetch_history: bool,
) -> str:
    """Compute health status from fetch statistics.

    Returns one of: healthy, degraded, failing, stale, unknown
    """
    total_24h = successful_fetches_24h + failed_fetches_24h

    if not has_any_fetch_history:
        return "unknown"

    if total_24h == 0:
        return "stale"

    if failed_fetches_24h == 0:
        return "healthy"

    if successful_fetches_24h > 0 and failed_fetches_24h > 0:
        return "degraded"

    # All fetches failed
    return "failing"


def serialize_rss_source_with_both_cases(
    source: RSSSource,
    health_data: dict | None = None,
) -> dict:
    """Serialize RSS source with both snake_case and camelCase field names.

    The frontend expects both naming conventions for compatibility:
    - camelCase for modern APIs (feedUrl, isActive, etc.)
    - snake_case for timestamps and some fields (feed_url, created_at, etc.)
    """
    response = RSSSourceResponse.model_validate(source)

    # Get camelCase version
    data = response.model_dump(by_alias=True)

    # Add snake_case versions for fields that need both
    data["feed_url"] = str(source.feed_url)
    data["is_active"] = source.is_active
    data["fetch_interval_minutes"] = source.fetch_interval_minutes
    data["last_fetched_at"] = (
        source.last_fetched_date.isoformat() + "Z" if source.last_fetched_date else None
    )
    data["created_at"] = source.created_date.isoformat() + "Z" if source.created_date else None
    data["updated_at"] = source.updated_at.isoformat() + "Z" if source.updated_at else None

    # F115: Add health data if provided
    if health_data:
        health = RssSourceHealthData(**health_data)
        data.update(health.model_dump(by_alias=True))

    return data


async def _get_health_data_for_sources(
    session: AsyncSession,
    source_ids: list[int],
) -> dict[int, dict]:
    """Fetch health data for a batch of source IDs from rss_fetch_jobs.

    Returns a dict mapping source_id -> health data dict.
    """
    if not source_ids:
        return {}

    now = datetime.now(UTC)
    cutoff_24h = now - timedelta(hours=24)

    # Query 1: Latest fetch job per source
    latest_job_subq = (
        select(
            RSSFetchJob.source_id,
            RSSFetchJob.status.label("last_status"),
            RSSFetchJob.error_message.label("last_error"),
            RSSFetchJob.completed_at.label("last_completed_at"),
            RSSFetchJob.started_at.label("last_started_at"),
            func.row_number()
            .over(
                partition_by=RSSFetchJob.source_id,
                order_by=RSSFetchJob.started_at.desc(),
            )
            .label("rn"),
        )
        .where(RSSFetchJob.source_id.in_(source_ids))
        .subquery()
    )

    latest_query = select(
        latest_job_subq.c.source_id,
        latest_job_subq.c.last_status,
        latest_job_subq.c.last_error,
        latest_job_subq.c.last_completed_at,
        latest_job_subq.c.last_started_at,
    ).where(latest_job_subq.c.rn == 1)

    latest_result = await session.execute(latest_query)
    latest_rows = {row.source_id: row for row in latest_result.all()}

    # Query 2: 24h aggregation per source
    agg_query = (
        select(
            RSSFetchJob.source_id,
            func.coalesce(
                func.sum(
                    case(
                        (RSSFetchJob.status == "completed", RSSFetchJob.articles_new),
                        else_=0,
                    )
                ),
                0,
            ).label("new_articles_24h"),
            func.coalesce(
                func.sum(
                    case(
                        (RSSFetchJob.status == "failed", cast(1, Integer)),
                        else_=cast(0, Integer),
                    )
                ),
                0,
            ).label("failed_24h"),
            func.coalesce(
                func.sum(
                    case(
                        (RSSFetchJob.status == "completed", cast(1, Integer)),
                        else_=cast(0, Integer),
                    )
                ),
                0,
            ).label("successful_24h"),
        )
        .where(
            RSSFetchJob.source_id.in_(source_ids),
            RSSFetchJob.started_at >= cutoff_24h,
        )
        .group_by(RSSFetchJob.source_id)
    )

    agg_result = await session.execute(agg_query)
    agg_rows = {row.source_id: row for row in agg_result.all()}

    # Check which sources have ANY fetch history
    any_history_query = (
        select(RSSFetchJob.source_id)
        .where(RSSFetchJob.source_id.in_(source_ids))
        .group_by(RSSFetchJob.source_id)
    )
    any_history_result = await session.execute(any_history_query)
    sources_with_history = {row[0] for row in any_history_result.all()}

    # Build health data dict
    health_map: dict[int, dict] = {}
    for sid in source_ids:
        latest = latest_rows.get(sid)
        agg = agg_rows.get(sid)

        successful_24h = agg.successful_24h if agg else 0
        failed_24h = agg.failed_24h if agg else 0
        new_articles_24h = agg.new_articles_24h if agg else 0

        has_history = sid in sources_with_history

        health_status = compute_health_status(successful_24h, failed_24h, has_history)

        last_fetch_at = None
        if latest:
            last_fetch_at = latest.last_completed_at or latest.last_started_at

        health_map[sid] = {
            "health_status": health_status,
            "last_fetch_status": latest.last_status if latest else None,
            "last_fetch_error": latest.last_error if latest else None,
            "last_fetch_at": last_fetch_at,
            "new_articles_last_24h": new_articles_24h,
            "failed_fetches_last_24h": failed_24h,
            "successful_fetches_last_24h": successful_24h,
        }

    return health_map


@router.get("/health-summary", response_model=dict)
async def get_health_summary(
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict:
    """Get aggregate health summary across all RSS sources.

    F115: Returns counts of healthy/degraded/failing/stale sources
    and aggregate article/failure counts for the last 24 hours.
    """
    # Get all source IDs and active count
    sources_query = select(RSSSource.rss_id, RSSSource.is_active)
    sources_result = await session.execute(sources_query)
    all_sources = sources_result.all()

    total_sources = len(all_sources)
    active_sources = sum(1 for s in all_sources if s.is_active)
    all_source_ids = [s.rss_id for s in all_sources]

    if not all_source_ids:
        return RssHealthSummaryResponse(
            total_sources=0,
            active_sources=0,
        ).model_dump(by_alias=True)

    # Get health data for all sources
    health_map = await _get_health_data_for_sources(session, all_source_ids)

    # Aggregate
    counts = {"healthy": 0, "degraded": 0, "failing": 0, "stale": 0, "unknown": 0}
    total_new_articles = 0
    total_failed_fetches = 0

    for sid in all_source_ids:
        health = health_map.get(sid, {"health_status": "unknown"})
        hs = health.get("health_status", "unknown")
        if hs in counts:
            counts[hs] += 1
        total_new_articles += health.get("new_articles_last_24h", 0)
        total_failed_fetches += health.get("failed_fetches_last_24h", 0)

    summary = RssHealthSummaryResponse(
        total_sources=total_sources,
        active_sources=active_sources,
        healthy=counts["healthy"],
        degraded=counts["degraded"],
        failing=counts["failing"],
        stale=counts["stale"],
        unknown=counts["unknown"],
        total_new_articles_last_24h=total_new_articles,
        total_failed_fetches_last_24h=total_failed_fetches,
    )

    return summary.model_dump(by_alias=True)


@router.get("", response_model=dict)
@router.get("/", response_model=dict)
async def list_rss_sources(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=1000),
    sort_field: str = Query("created_date"),
    sort_order: str = Query("DESC"),
    q: str | None = Query(None, description="Search query"),
    is_active: bool | None = Query(None, alias="isActive", description="Filter by active status"),
    category: str | None = Query(None, description="Filter by category"),
    fetch_interval_minutes: int | None = Query(
        None, alias="fetchIntervalMinutes", description="Filter by fetch interval"
    ),
    last_fetched_after: datetime | None = Query(
        None, alias="lastFetchedAfter", description="Filter by last fetched after date"
    ),
    last_fetched_from: datetime | None = Query(
        None, alias="lastFetchedFrom", description="Filter by last fetched from date"
    ),
    last_fetched_to: datetime | None = Query(
        None, alias="lastFetchedTo", description="Filter by last fetched to date"
    ),
    health_status: str | None = Query(
        None,
        alias="healthStatus",
        description="Filter by health status (comma-separated): healthy, degraded, failing, stale, unknown",
    ),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict:
    """List RSS sources with pagination, sorting, filtering, and health data.

    F115: Enriched with health data from rss_fetch_jobs. Supports filtering
    by healthStatus (healthy, degraded, failing, stale, unknown).
    """

    # Base query
    query = select(RSSSource)

    # Apply search filter
    if q:
        query = query.where(
            or_(
                RSSSource.rss_name.ilike(f"%{q}%"),
                RSSSource.feed_url.ilike(f"%{q}%"),
                RSSSource.description.ilike(f"%{q}%"),
            )
        )

    # Apply is_active filter
    if is_active is not None:
        query = query.where(RSSSource.is_active == is_active)

    # Apply category filter
    if category is not None:
        query = query.where(RSSSource.category == category)

    # Apply fetch_interval_minutes filter
    if fetch_interval_minutes is not None:
        query = query.where(RSSSource.fetch_interval_minutes == fetch_interval_minutes)

    # Apply last_fetched_after filter (quick filter from dropdown)
    if last_fetched_after is not None:
        query = query.where(RSSSource.last_fetched_date >= last_fetched_after)

    # Apply last_fetched_from filter (date range start)
    if last_fetched_from is not None:
        query = query.where(RSSSource.last_fetched_date >= last_fetched_from)

    # Apply last_fetched_to filter (date range end)
    if last_fetched_to is not None:
        query = query.where(RSSSource.last_fetched_date <= last_fetched_to)

    # Determine if we need to pre-compute health data (for health filter or health sort)
    needs_health_precompute = health_status is not None or sort_field in HEALTH_SORT_FIELDS

    if needs_health_precompute:
        # Get all matching source IDs (before pagination)
        all_ids_query = (
            select(RSSSource.rss_id).where(query.whereclause)
            if query.whereclause is not None
            else select(RSSSource.rss_id)
        )
        all_ids_result = await session.execute(all_ids_query)
        all_ids = [row[0] for row in all_ids_result.all()]

        # Compute health for all matching sources
        health_map = await _get_health_data_for_sources(session, all_ids)

        # Filter by health status if provided (supports comma-separated values)
        if health_status is not None:
            requested_statuses = {s.strip() for s in health_status.split(",")}
            matching_ids = [
                sid
                for sid in all_ids
                if health_map.get(sid, {}).get("health_status") in requested_statuses
            ]
        else:
            matching_ids = all_ids

        total = len(matching_ids)

        # Sort by health field in Python if requested
        if sort_field in HEALTH_SORT_FIELDS:
            # Normalize to snake_case key for health_map lookup
            health_key_map = {
                "healthStatus": "health_status",
                "health_status": "health_status",
                "newArticlesLast24h": "new_articles_last_24h",
                "new_articles_last24h": "new_articles_last_24h",
                "failedFetchesLast24h": "failed_fetches_last_24h",
                "failed_fetches_last24h": "failed_fetches_last_24h",
                "lastFetchError": "last_fetch_error",
                "last_fetch_error": "last_fetch_error",
                "successfulFetchesLast24h": "successful_fetches_last_24h",
                "successful_fetches_last24h": "successful_fetches_last_24h",
            }
            health_key = health_key_map.get(sort_field, sort_field)
            reverse = sort_order.upper() == "DESC"

            matching_ids.sort(
                key=lambda sid: (
                    health_map.get(sid, {}).get(health_key) is None,
                    health_map.get(sid, {}).get(health_key, ""),
                ),
                reverse=reverse,
            )

            # Paginate the sorted IDs
            offset = (page - 1) * limit
            page_ids = matching_ids[offset : offset + limit]

            if page_ids:
                result = await session.execute(
                    select(RSSSource).where(RSSSource.rss_id.in_(page_ids))
                )
                sources_by_id = {s.rss_id: s for s in result.scalars().all()}
                sources = [sources_by_id[sid] for sid in page_ids if sid in sources_by_id]
            else:
                sources = []
        else:
            # Sort by database column
            mapped_sort_field = SORT_FIELD_MAP.get(sort_field, sort_field)
            sort_column = getattr(RSSSource, mapped_sort_field, RSSSource.created_date)

            if matching_ids:
                paginated_query = select(RSSSource).where(RSSSource.rss_id.in_(matching_ids))
                if sort_order.upper() == "DESC":
                    paginated_query = paginated_query.order_by(sort_column.desc())
                else:
                    paginated_query = paginated_query.order_by(sort_column.asc())

                offset = (page - 1) * limit
                paginated_query = paginated_query.offset(offset).limit(limit)

                result = await session.execute(paginated_query)
                sources = list(result.scalars().all())
            else:
                sources = []

        return {
            "items": [
                serialize_rss_source_with_both_cases(source, health_map.get(source.rss_id))
                for source in sources
            ],
            "total": total,
        }

    # Standard path (no health filter or health sort)
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    mapped_sort_field = SORT_FIELD_MAP.get(sort_field, sort_field)
    sort_column = getattr(RSSSource, mapped_sort_field, RSSSource.created_date)
    if sort_order.upper() == "DESC":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)

    result = await session.execute(query)
    sources = list(result.scalars().all())

    # F115: Fetch health data for the page of sources
    source_ids = [s.rss_id for s in sources]
    health_map = await _get_health_data_for_sources(session, source_ids)

    return {
        "items": [
            serialize_rss_source_with_both_cases(source, health_map.get(source.rss_id))
            for source in sources
        ],
        "total": total,
    }


@router.get("/{rss_id}", response_model=dict)
async def get_rss_source(
    rss_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict:
    """Get single RSS source by ID."""
    result = await session.execute(select(RSSSource).where(RSSSource.rss_id == rss_id))
    source = result.scalar_one_or_none()

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"RSS Source {rss_id} not found"
        )

    return serialize_rss_source_with_both_cases(source)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=dict)
@router.post("/", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_rss_source(
    data: RSSSourceCreate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict:
    """Create new RSS source.

    Accepts field names as used by frontend (name, not rss_name).
    Field aliases handle the mapping to database columns.
    """

    # Check for duplicate feed URL - convert Url to string for SQLAlchemy
    existing = await session.execute(
        select(RSSSource).where(RSSSource.feed_url == str(data.feed_url))
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="RSS source with this feed URL already exists",
        )

    # Sanitize name to prevent XSS
    validator = PromptInjectionValidator()
    source_data = data.model_dump(by_alias=False)
    if source_data.get("rss_name"):
        source_data["rss_name"] = validator.sanitize_content(
            source_data["rss_name"], max_length=500
        )

    # Convert Url object to string for SQLAlchemy
    if source_data.get("feed_url"):
        source_data["feed_url"] = str(source_data["feed_url"])

    # Create source with mapped fields
    source = RSSSource(**source_data)
    session.add(source)
    await session.commit()
    await session.refresh(source)

    logger.info(
        "admin_rss_source_created", source_id=source.rss_id, admin_id=admin.id, name=source.rss_name
    )

    return serialize_rss_source_with_both_cases(source)


@router.put("/{rss_id}", response_model=dict)
async def update_rss_source(
    rss_id: int,
    data: RSSSourceUpdate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict:
    """Update RSS source (supports partial updates).

    Accepts field names as used by frontend (name, not rss_name).
    Field aliases handle the mapping to database columns.
    """
    result = await session.execute(select(RSSSource).where(RSSSource.rss_id == rss_id))
    source = result.scalar_one_or_none()

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"RSS Source {rss_id} not found"
        )

    # Update fields - use by_alias=False to get database field names
    update_data = data.model_dump(exclude_unset=True, by_alias=False)

    # Convert Url object to string for SQLAlchemy
    if "feed_url" in update_data and update_data["feed_url"] is not None:
        update_data["feed_url"] = str(update_data["feed_url"])

    for field, value in update_data.items():
        setattr(source, field, value)

    await session.commit()
    await session.refresh(source)

    logger.info(
        "admin_rss_source_updated",
        source_id=rss_id,
        admin_id=admin.id,
        fields_updated=list(update_data.keys()),
    )

    return serialize_rss_source_with_both_cases(source)


@router.delete("/{rss_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rss_source(
    rss_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> None:
    """Delete RSS source."""
    result = await session.execute(select(RSSSource).where(RSSSource.rss_id == rss_id))
    source = result.scalar_one_or_none()

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"RSS Source {rss_id} not found"
        )

    await session.delete(source)
    await session.commit()

    logger.info("admin_rss_source_deleted", source_id=rss_id, admin_id=admin.id)
