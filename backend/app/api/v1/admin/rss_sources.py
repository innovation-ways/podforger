"""
Admin API endpoints for RSS Source management.
React-Admin CRUD interface for RSS feed sources.
"""

from datetime import datetime
from typing import Optional
import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_

from app.core.database import get_db
from app.models.user import User
from app.models.rss import RSSSource
from app.auth.permissions import require_admin
from app.services.prompt_injection_validator import PromptInjectionValidator
# Import schemas from existing rss_sources API
from app.api.v1.rss_sources import RSSSourceCreate, RSSSourceUpdate, RSSSourceResponse

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/admin/rss-sources",
    tags=["admin-rss-sources"],
    dependencies=[Depends(require_admin)]
)


def serialize_rss_source_with_both_cases(source: RSSSource) -> dict:
    """Serialize RSS source with both snake_case and camelCase field names.

    The frontend expects both naming conventions for compatibility:
    - camelCase for modern APIs (feedUrl, isActive, etc.)
    - snake_case for timestamps and some fields (feed_url, created_at, etc.)
    """
    response = RSSSourceResponse.model_validate(source)

    # Get camelCase version
    data = response.model_dump(by_alias=True)

    # Add snake_case versions for fields that need both
    data['feed_url'] = str(source.feed_url)
    data['is_active'] = source.is_active
    data['fetch_interval_minutes'] = source.fetch_interval_minutes
    data['last_fetched_at'] = source.last_fetched_date.isoformat() + 'Z' if source.last_fetched_date else None
    data['created_at'] = source.created_date.isoformat() + 'Z' if source.created_date else None
    data['updated_at'] = source.updated_at.isoformat() + 'Z' if source.updated_at else None

    return data


@router.get("", response_model=dict)
@router.get("/", response_model=dict)
async def list_rss_sources(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=1000),
    sort_field: str = Query("created_date", alias="sortField"),
    sort_order: str = Query("DESC", alias="sortOrder"),
    q: Optional[str] = Query(None, description="Search query"),
    is_active: Optional[bool] = Query(None, alias="isActive", description="Filter by active status"),
    category: Optional[str] = Query(None, description="Filter by category"),
    fetch_interval_minutes: Optional[int] = Query(
        None, alias="fetchIntervalMinutes", description="Filter by fetch interval"
    ),
    last_fetched_after: Optional[datetime] = Query(
        None, alias="lastFetchedAfter", description="Filter by last fetched after date"
    ),
    last_fetched_from: Optional[datetime] = Query(
        None, alias="lastFetchedFrom", description="Filter by last fetched from date"
    ),
    last_fetched_to: Optional[datetime] = Query(
        None, alias="lastFetchedTo", description="Filter by last fetched to date"
    ),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """List RSS sources with pagination, sorting, and filtering.

    Supports filtering by:
    - q: Search in name and feed_url
    - is_active/isActive: Filter by active status
    - category: Filter by category
    - fetch_interval_minutes/fetchIntervalMinutes: Filter by fetch frequency
    - last_fetched_after/lastFetchedAfter: Filter fetched after date (quick filter)
    - last_fetched_from/lastFetchedFrom: Filter fetched from date (range start)
    - last_fetched_to/lastFetchedTo: Filter fetched to date (range end)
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

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # Map camelCase sort fields to database column names
    sort_field_map = {
        'id': 'rss_id',
        'rssId': 'rss_id',
        'name': 'rss_name',
        'feedUrl': 'feed_url',
        'isActive': 'is_active',
        'fetchIntervalMinutes': 'fetch_interval_minutes',
        'lastFetchedAt': 'last_fetched_date',
        'createdAt': 'created_date',
        'updatedAt': 'updated_at',
    }
    mapped_sort_field = sort_field_map.get(sort_field, sort_field)

    # Apply sorting
    sort_column = getattr(RSSSource, mapped_sort_field, RSSSource.created_date)
    if sort_order.upper() == "DESC":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)

    result = await session.execute(query)
    sources = result.scalars().all()

    return {
        "items": [serialize_rss_source_with_both_cases(source) for source in sources],
        "total": total,
    }


@router.get("/{rss_id}", response_model=dict)
async def get_rss_source(
    rss_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Get single RSS source by ID."""
    result = await session.execute(
        select(RSSSource).where(RSSSource.rss_id == rss_id)
    )
    source = result.scalar_one_or_none()

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"RSS Source {rss_id} not found"
        )

    return serialize_rss_source_with_both_cases(source)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=dict)
@router.post("/", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_rss_source(
    data: RSSSourceCreate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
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
            detail="RSS source with this feed URL already exists"
        )

    # Sanitize name to prevent XSS
    validator = PromptInjectionValidator()
    source_data = data.model_dump(by_alias=False)
    if source_data.get('rss_name'):
        source_data['rss_name'] = validator.sanitize_content(source_data['rss_name'], max_length=500)

    # Convert Url object to string for SQLAlchemy
    if source_data.get('feed_url'):
        source_data['feed_url'] = str(source_data['feed_url'])

    # Create source with mapped fields
    source = RSSSource(**source_data)
    session.add(source)
    await session.commit()
    await session.refresh(source)

    logger.info(
        "admin_rss_source_created",
        source_id=source.rss_id,
        admin_id=admin.id,
        name=source.rss_name
    )

    return serialize_rss_source_with_both_cases(source)


@router.put("/{rss_id}", response_model=dict)
async def update_rss_source(
    rss_id: int,
    data: RSSSourceUpdate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Update RSS source (supports partial updates).

    Accepts field names as used by frontend (name, not rss_name).
    Field aliases handle the mapping to database columns.
    """
    result = await session.execute(
        select(RSSSource).where(RSSSource.rss_id == rss_id)
    )
    source = result.scalar_one_or_none()

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"RSS Source {rss_id} not found"
        )

    # Update fields - use by_alias=False to get database field names
    update_data = data.model_dump(exclude_unset=True, by_alias=False)

    # Convert Url object to string for SQLAlchemy
    if 'feed_url' in update_data and update_data['feed_url'] is not None:
        update_data['feed_url'] = str(update_data['feed_url'])

    for field, value in update_data.items():
        setattr(source, field, value)

    await session.commit()
    await session.refresh(source)

    logger.info(
        "admin_rss_source_updated",
        source_id=rss_id,
        admin_id=admin.id,
        fields_updated=list(update_data.keys())
    )

    return serialize_rss_source_with_both_cases(source)


@router.delete("/{rss_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rss_source(
    rss_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Delete RSS source."""
    result = await session.execute(
        select(RSSSource).where(RSSSource.rss_id == rss_id)
    )
    source = result.scalar_one_or_none()

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"RSS Source {rss_id} not found"
        )

    await session.delete(source)
    await session.commit()

    logger.info(
        "admin_rss_source_deleted",
        source_id=rss_id,
        admin_id=admin.id
    )
