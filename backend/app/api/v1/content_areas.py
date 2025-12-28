"""
Content areas API endpoints.

Provides endpoints for listing and retrieving content areas.
"""

from typing import cast

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.content_area import ContentArea
from app.schemas.content_area import ContentAreaResponse

router = APIRouter(
    prefix="/admin/content-areas",
    tags=["content-areas"],
    responses={404: {"description": "Not found"}},
)


@router.get("", response_model=list[ContentAreaResponse])
async def get_content_areas(
    ids: list[int] | None = Query(None), db: AsyncSession = Depends(get_db)
) -> list[ContentAreaResponse]:
    """
    Get all active content areas ordered by display_order.

    Args:
        ids: Optional list of content area IDs to filter by (for getMany support)
        db: Database session

    Returns only active content areas for user selection.
    """
    stmt = select(ContentArea).where(ContentArea.is_active)

    # Filter by IDs if provided (for React Admin getMany)
    if ids:
        stmt = stmt.where(ContentArea.content_area_id.in_(ids))

    stmt = stmt.order_by(ContentArea.display_order, ContentArea.name)

    result = await db.execute(stmt)
    content_areas = result.scalars().all()

    return cast(list[ContentAreaResponse], content_areas)


@router.get("/{content_area_id}", response_model=ContentAreaResponse)
async def get_content_area(content_area_id: int, db: AsyncSession = Depends(get_db)) -> ContentAreaResponse:
    """
    Get single content area by ID.

    Args:
        content_area_id: The content area ID to retrieve

    Returns:
        Content area details

    Raises:
        404: Content area not found
    """
    stmt = select(ContentArea).where(ContentArea.content_area_id == content_area_id)
    result = await db.execute(stmt)
    content_area = result.scalar_one_or_none()

    if not content_area:
        raise HTTPException(status_code=404, detail="Content area not found")

    return cast(ContentAreaResponse, content_area)
