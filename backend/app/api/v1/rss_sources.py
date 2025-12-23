"""
RSS Sources API endpoints.

Provides REST API for managing RSS feed sources with RBAC protection.
"""

from datetime import datetime

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_role
from app.core.database import get_db
from app.core.metrics import rss_source_fetch_triggered_total, rss_source_operations_total
from app.models.user import User
from app.services.rss_source_service import RSSSourceService

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1/rss-sources", tags=["rss-sources"])


# Request/Response Models
class RSSSourceCreate(BaseModel):
    """Request schema for creating RSS source.

    Uses field aliases to map frontend field names to backend database columns:
    - name → rss_name
    - feedUrl → feed_url
    - fetchIntervalMinutes → fetch_interval_minutes
    - isActive → is_active
    """

    rss_name: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="RSS source name",
        alias="name",
        validation_alias="name",
    )
    feed_url: HttpUrl = Field(
        ...,
        description="RSS feed URL (http/https only)",
        validation_alias="feedUrl",
    )
    description: str | None = Field(None, description="RSS source description")
    category: str | None = Field(None, max_length=100, description="Content category")
    fetch_interval_minutes: int = Field(
        default=60,
        ge=15,
        le=1440,
        description="Fetch interval in minutes (15-1440)",
        validation_alias="fetchIntervalMinutes",
    )
    is_active: bool = Field(
        default=True,
        description="Whether source is active",
        validation_alias="isActive",
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "name": "TechCrunch",
                "feed_url": "https://techcrunch.com/feed/",
                "description": "Technology news and analysis",
                "category": "Technology",
                "fetch_interval_minutes": 60,
                "is_active": True,
            }
        }
    )


class RSSSourceUpdate(BaseModel):
    """Request schema for updating RSS source.

    Uses field aliases to map frontend field names to backend database columns:
    - name → rss_name
    - feedUrl → feed_url
    - fetchIntervalMinutes → fetch_interval_minutes
    - isActive → is_active
    """

    rss_name: str | None = Field(
        None,
        min_length=1,
        max_length=200,
        alias="name",
        validation_alias="name",
    )
    feed_url: HttpUrl | None = Field(
        None,
        description="RSS feed URL (http/https only)",
        validation_alias="feedUrl",
    )
    description: str | None = None
    category: str | None = Field(None, max_length=100)
    fetch_interval_minutes: int | None = Field(
        None,
        ge=15,
        le=1440,
        validation_alias="fetchIntervalMinutes",
    )
    is_active: bool | None = Field(
        None,
        validation_alias="isActive",
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "name": "TechCrunch Updated",
                "description": "Updated description",
                "category": "Technology",
                "fetch_interval_minutes": 120,
            }
        }
    )


class RSSSourceResponse(BaseModel):
    """Response schema for RSS source.

    Uses field aliases to map database columns to frontend-expected field names:
    - rss_id → id
    - rss_name → name
    - feed_url → feedUrl
    - fetch_interval_minutes → fetchIntervalMinutes
    - is_active → isActive
    - created_date → createdAt
    - last_fetched_date → lastFetchedAt
    - updated_at → updatedAt
    """

    rss_id: int = Field(..., alias="id", serialization_alias="id")
    rss_name: str = Field(..., alias="name", serialization_alias="name")
    feed_url: str = Field(..., serialization_alias="feedUrl")
    description: str | None = None
    category: str | None = None
    fetch_interval_minutes: int = Field(..., serialization_alias="fetchIntervalMinutes")
    is_active: bool = Field(..., serialization_alias="isActive")
    last_fetched_date: datetime | None = Field(
        None,
        alias="last_fetched_at",
        serialization_alias="lastFetchedAt",
    )
    created_date: datetime = Field(
        ...,
        alias="created_at",
        serialization_alias="createdAt",
    )
    updated_at: datetime = Field(..., serialization_alias="updatedAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class RSSSourceList(BaseModel):
    """Response schema for paginated RSS source list."""

    items: list[RSSSourceResponse]
    total_count: int = Field(..., serialization_alias="totalCount")
    page: int
    page_size: int = Field(..., serialization_alias="pageSize")


class ManualFetchResponse(BaseModel):
    """Response schema for manual fetch trigger."""

    task_id: int = Field(..., serialization_alias="taskId")
    message: str


# Endpoints
@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=RSSSourceResponse,
    summary="Create RSS source",
    description="Create new RSS feed source. Requires system_admin or podcast_owner role.",
)
async def create_rss_source(
    request: RSSSourceCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(["system_admin", "podcast_owner"])),
) -> RSSSourceResponse:
    """Create new RSS source."""
    service = RSSSourceService(session)

    try:
        rss_source = await service.create_rss_source(
            rss_name=request.rss_name,
            feed_url=str(request.feed_url),
            fetch_interval_minutes=request.fetch_interval_minutes,
        )

        rss_source_operations_total.labels(operation="create", status="success").inc()
        logger.info(
            "rss_source_created_via_api",
            rss_id=rss_source.rss_id,
            rss_name=rss_source.rss_name,
            user_id=current_user.id,
        )

        return RSSSourceResponse.model_validate(rss_source)

    except ValueError as e:
        await session.rollback()
        rss_source_operations_total.labels(operation="create", status="failure").inc()
        logger.warning("rss_source_creation_failed", error=str(e), user_id=current_user.id)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))
    except Exception as e:
        await session.rollback()
        rss_source_operations_total.labels(operation="create", status="failure").inc()
        logger.error("rss_source_creation_error", error=str(e), user_id=current_user.id, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create RSS source"
        )


@router.get(
    "/{rss_id}",
    response_model=RSSSourceResponse,
    summary="Get RSS source",
    description="Retrieve RSS source by ID.",
)
async def get_rss_source(
    rss_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RSSSourceResponse:
    """Get RSS source by ID."""
    service = RSSSourceService(session)
    rss_source = await service.get_rss_source(rss_id)

    if not rss_source:
        logger.warning("rss_source_not_found", rss_id=rss_id, user_id=current_user.id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"RSS source {rss_id} not found"
        )

    return RSSSourceResponse.model_validate(rss_source)


@router.put(
    "/{rss_id}",
    response_model=RSSSourceResponse,
    summary="Update RSS source",
    description="Update RSS source. Requires system_admin or podcast_owner role.",
)
async def update_rss_source(
    rss_id: int,
    request: RSSSourceUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(["system_admin", "podcast_owner"])),
) -> RSSSourceResponse:
    """Update RSS source."""
    service = RSSSourceService(session)

    try:
        rss_source = await service.update_rss_source(
            rss_id=rss_id,
            rss_name=request.rss_name,
            feed_url=str(request.feed_url) if request.feed_url else None,
            fetch_interval_minutes=request.fetch_interval_minutes,
        )

        logger.info(
            "rss_source_updated_via_api",
            rss_id=rss_id,
            user_id=current_user.id,
        )

        return RSSSourceResponse.model_validate(rss_source)

    except ValueError as e:
        await session.rollback()
        if "not found" in str(e):
            logger.warning("rss_source_not_found", rss_id=rss_id, user_id=current_user.id)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
        else:
            logger.warning("rss_source_update_failed", rss_id=rss_id, error=str(e))
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))
    except Exception as e:
        await session.rollback()
        logger.error("rss_source_update_error", rss_id=rss_id, error=str(e), user_id=current_user.id, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update RSS source"
        )


@router.delete(
    "/{rss_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete RSS source",
    description="Soft delete RSS source (sets is_active=false). Requires system_admin or podcast_owner role.",
)
async def delete_rss_source(
    rss_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(["system_admin", "podcast_owner"])),
) -> None:
    """Soft delete RSS source."""
    service = RSSSourceService(session)

    try:
        await service.delete_rss_source(rss_id)

        logger.info(
            "rss_source_deleted_via_api",
            rss_id=rss_id,
            user_id=current_user.id,
        )

    except ValueError as e:
        await session.rollback()
        logger.warning("rss_source_not_found", rss_id=rss_id, user_id=current_user.id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        await session.rollback()
        logger.error("rss_source_deletion_error", rss_id=rss_id, error=str(e), user_id=current_user.id, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete RSS source"
        )


@router.get(
    "/",
    response_model=RSSSourceList,
    summary="List RSS sources",
    description="List RSS sources with pagination and filtering.",
)
async def list_rss_sources(
    page: int = 1,
    page_size: int = 20,
    is_active: bool | None = None,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RSSSourceList:
    """List RSS sources with pagination."""
    service = RSSSourceService(session)

    result = await service.list_rss_sources(
        page=page,
        page_size=page_size,
        is_active=is_active,
    )

    items = [RSSSourceResponse.model_validate(item) for item in result["items"]]

    return RSSSourceList(
        items=items,
        total_count=result["total_count"],
        page=result["page"],
        page_size=result["page_size"],
    )


@router.post(
    "/fetch-all",
    response_model=dict,
    summary="Trigger fetch for all active sources",
    description="Trigger RSS feed fetch for all active sources. Requires system_admin or podcast_owner role.",
)
async def trigger_fetch_all(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(["system_admin", "podcast_owner"])),
) -> dict:
    """Trigger fetch for all active RSS sources."""
    service = RSSSourceService(session)

    try:
        # Get all active sources
        result = await service.list_rss_sources(page=1, page_size=1000, is_active=True)
        active_sources = result["items"]

        if not active_sources:
            return {
                "message": "No active RSS sources found",
                "results": [],
                "total_sources": 0,
            }

        # Trigger fetch for each source
        results = []
        for source in active_sources:
            try:
                fetch_result = await service.trigger_manual_fetch(source.rss_id)
                results.append({
                    "rss_id": source.rss_id,
                    "rss_name": source.rss_name,
                    "status": "queued",
                    "task_id": fetch_result["task_id"],
                })
            except Exception as e:
                results.append({
                    "rss_id": source.rss_id,
                    "rss_name": source.rss_name,
                    "status": "failed",
                    "error": str(e),
                })

        logger.info(
            "fetch_all_triggered_via_api",
            total_sources=len(active_sources),
            successful=len([r for r in results if r.get("status") == "queued"]),
            user_id=current_user.id,
        )

        rss_source_fetch_triggered_total.labels(status="success").inc()

        return {
            "message": f"Fetch triggered for {len(results)} sources",
            "results": results,
            "total_sources": len(active_sources),
        }

    except Exception as e:
        logger.error("fetch_all_failed", error=str(e), user_id=current_user.id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to trigger fetch for all sources: {str(e)}"
        )


@router.post(
    "/{rss_id}/fetch",
    response_model=ManualFetchResponse,
    summary="Trigger manual fetch",
    description="Trigger manual RSS feed fetch. Requires system_admin or podcast_owner role.",
)
async def trigger_manual_fetch(
    rss_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(["system_admin", "podcast_owner"])),
) -> ManualFetchResponse:
    """Trigger manual RSS feed fetch."""
    service = RSSSourceService(session)

    try:
        result = await service.trigger_manual_fetch(rss_id)

        logger.info(
            "manual_fetch_triggered_via_api",
            rss_id=rss_id,
            task_id=result["task_id"],
            user_id=current_user.id,
        )

        return ManualFetchResponse(
            task_id=result["task_id"],
            message=result["message"],
        )

    except ValueError as e:
        logger.warning("manual_fetch_trigger_failed", rss_id=rss_id, error=str(e))
        if "not found" in str(e):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
        else:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))
