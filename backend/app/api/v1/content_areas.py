"""
Content areas API endpoints.

Provides endpoints for listing and retrieving content areas.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.core.database import get_db
from app.models.content_area import ContentArea
from app.schemas.content_area import ContentAreaResponse
from sqlalchemy import select

router = APIRouter(
    prefix="/content-areas",
    tags=["content-areas"],
    responses={404: {"description": "Not found"}},
)


@router.get("", response_model=List[ContentAreaResponse])
async def get_content_areas(
    db: AsyncSession = Depends(get_db)
):
    """
    Get all active content areas ordered by display_order.

    Returns only active content areas for user selection.
    """
    stmt = (
        select(ContentArea)
        .where(ContentArea.is_active == True)
        .order_by(ContentArea.display_order, ContentArea.name)
    )

    result = await db.execute(stmt)
    content_areas = result.scalars().all()

    return content_areas


@router.get("/{content_area_id}", response_model=ContentAreaResponse)
async def get_content_area(
    content_area_id: int,
    db: AsyncSession = Depends(get_db)
):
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

    return content_area