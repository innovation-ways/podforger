"""
Caster Reference Browsing API endpoints (DD-17 Phase 7).

Public endpoints for browsing and discovering caster references.
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.caster_reference import (
    CasterReferenceListResponse,
    CasterReferenceStatistics,
    CasterReferenceSummary,
)
from app.services.caster_reference_service import CasterReferenceService

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1/casters/references", tags=["caster-references"])


@router.get(
    "",
    response_model=CasterReferenceListResponse,
    summary="List caster references",
    description="Get paginated list of caster references with optional filtering",
)
async def list_caster_references(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    language: str | None = Query(None, description="Filter by language code (e.g., 'en')"),
    voice_provider: str | None = Query(None, description="Filter by voice provider (e.g., 'edge-tts')"),
    gender: str | None = Query(None, description="Filter by gender"),
    accent: str | None = Query(None, description="Filter by accent"),
    active_only: bool = Query(False, description="Filter to only active casters"),
    search: str | None = Query(None, description="Search by caster name (case insensitive)"),
    session: AsyncSession = Depends(get_db),
) -> CasterReferenceListResponse:
    """List caster references with optional filters."""
    service = CasterReferenceService(session)

    try:
        # Handle search separately
        if search:
            items = await service.search_caster_references(search)
            return CasterReferenceListResponse(
                items=[CasterReferenceSummary.model_validate(c) for c in items],
                total=len(items),
            )

        # Standard filtering
        result = await service.list_caster_references(
            limit=limit,
            offset=offset,
            active_only=active_only,
            language=language,
            voice_provider=voice_provider,
            gender=gender,
            accent=accent,
        )
        return CasterReferenceListResponse(
            items=[CasterReferenceSummary.model_validate(c) for c in result["items"]],
            total=result["total"],
        )
    except Exception as e:
        logger.error("list_caster_references_error", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to list caster references")


@router.get(
    "/statistics",
    response_model=CasterReferenceStatistics,
    summary="Get caster statistics",
    description="Get aggregated statistics about caster references",
)
async def get_caster_statistics(
    session: AsyncSession = Depends(get_db),
) -> CasterReferenceStatistics:
    """Get caster reference statistics."""
    service = CasterReferenceService(session)

    try:
        stats = await service.get_caster_statistics()
        return CasterReferenceStatistics.model_validate(stats)
    except Exception as e:
        logger.error("get_caster_statistics_error", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get caster statistics")


@router.get(
    "/{caster_ref_id}",
    response_model=CasterReferenceSummary,
    summary="Get caster reference",
    description="Get single caster reference by ID",
)
async def get_caster_reference(
    caster_ref_id: int,
    session: AsyncSession = Depends(get_db),
) -> CasterReferenceSummary:
    """Get single caster reference by ID."""
    service = CasterReferenceService(session)

    caster = await service.get_caster_reference(caster_ref_id=caster_ref_id)

    if not caster:
        raise HTTPException(status_code=404, detail="Caster reference not found")

    return CasterReferenceSummary.model_validate(caster)
