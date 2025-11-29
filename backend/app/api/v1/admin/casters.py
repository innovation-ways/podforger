"""
Admin API endpoints for Caster management.
React-Admin CRUD interface for podcast casters (hosts/guests).
"""

from typing import Optional
import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_

from app.core.database import get_db
from app.models.user import User
from app.models.caster import Caster
from app.auth.permissions import require_admin
from app.services.prompt_injection_validator import PromptInjectionValidator
# Import schemas from existing casters API
from app.api.v1.casters import CasterResponse
from app.schemas.caster import CasterCreateRequest, CasterUpdateRequest

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/admin/casters",
    tags=["admin-casters"],
    dependencies=[Depends(require_admin)]
)


def camel_to_snake(name: str) -> str:
    """Convert camelCase to snake_case."""
    import re
    name = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', name).lower()


@router.get("", response_model=dict)
@router.get("/", response_model=dict)
async def list_casters(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    # Accept both camelCase and snake_case for sorting
    sortField: Optional[str] = Query(None, alias="sortField"),
    sort_field: Optional[str] = Query(None),
    sortOrder: Optional[str] = Query(None, alias="sortOrder"),
    sort_order: Optional[str] = Query(None),
    q: Optional[str] = Query(None, description="Search query"),
    role: Optional[str] = Query(None),
    # Accept both camelCase and snake_case for filters
    isActive: Optional[str] = Query(None, alias="isActive"),
    is_active: Optional[bool] = Query(None),
    voiceFilename: Optional[str] = Query(None, alias="voiceFilename"),
    voice_filename: Optional[str] = Query(None),
    languageCode: Optional[str] = Query(None, alias="languageCode"),
    language_code: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """List casters with pagination, sorting, and filtering."""

    # Normalize sort parameters (prefer camelCase from react-admin)
    actual_sort_field = sortField or sort_field or "caster_name"
    actual_sort_order = sortOrder or sort_order or "ASC"

    # Convert camelCase to snake_case for database field lookup
    actual_sort_field = camel_to_snake(actual_sort_field)

    # Normalize is_active filter (handle string "true"/"false" from react-admin)
    actual_is_active = None
    if isActive is not None:
        actual_is_active = isActive.lower() == "true"
    elif is_active is not None:
        actual_is_active = is_active

    # Normalize other filters
    actual_voice_filename = voiceFilename or voice_filename
    actual_language_code = languageCode or language_code

    # Base query
    query = select(Caster)

    # Apply search filter
    if q:
        query = query.where(
            or_(
                Caster.caster_name.ilike(f"%{q}%"),
                Caster.voice_filename.ilike(f"%{q}%"),
                Caster.caster_bio.ilike(f"%{q}%")
            )
        )

    # Apply role filter
    if role:
        query = query.where(Caster.role == role)

    # Apply is_active filter
    if actual_is_active is not None:
        query = query.where(Caster.is_active == actual_is_active)

    # Apply voice_filename filter
    if actual_voice_filename:
        query = query.where(Caster.voice_filename.ilike(f"%{actual_voice_filename}%"))

    # Apply language_code filter
    if actual_language_code:
        query = query.where(Caster.language_code == actual_language_code)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    sort_column = getattr(Caster, actual_sort_field, Caster.caster_name)
    if actual_sort_order.upper() == "DESC":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)

    result = await session.execute(query)
    casters = result.scalars().all()

    return {
        "items": [CasterResponse.model_validate(caster).model_dump(by_alias=True) for caster in casters],
        "total": total,
    }


@router.get("/{caster_id}", response_model=dict)
async def get_caster(
    caster_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Get single caster by ID."""
    result = await session.execute(
        select(Caster).where(Caster.caster_id == caster_id)
    )
    caster = result.scalar_one_or_none()

    if not caster:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Caster {caster_id} not found"
        )

    return CasterResponse.model_validate(caster).model_dump(by_alias=True)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=dict)
@router.post("/", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_caster(
    data: CasterCreateRequest,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Create new caster."""

    # Sanitize XSS from text fields
    validator = PromptInjectionValidator()
    caster_data = data.model_dump()
    if caster_data.get("caster_name"):
        caster_data["caster_name"] = validator.sanitize_content(caster_data["caster_name"], max_length=200)
    if caster_data.get("caster_bio"):
        caster_data["caster_bio"] = validator.sanitize_content(caster_data["caster_bio"], max_length=1000)

    caster = Caster(**caster_data)
    session.add(caster)
    await session.commit()
    await session.refresh(caster)

    logger.info(
        "admin_caster_created",
        caster_id=caster.caster_id,
        admin_id=admin.id,
        name=caster.caster_name
    )

    return CasterResponse.model_validate(caster).model_dump(by_alias=True)


@router.put("/{caster_id}", response_model=dict)
async def update_caster(
    caster_id: int,
    data: CasterUpdateRequest,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Update caster with validated fields."""
    result = await session.execute(
        select(Caster).where(Caster.caster_id == caster_id)
    )
    caster = result.scalar_one_or_none()

    if not caster:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Caster {caster_id} not found"
        )

    # Update only fields that were provided (exclude None values)
    update_data = data.model_dump(exclude_unset=True)

    logger.debug(
        "admin_caster_update_received",
        caster_id=caster_id,
        fields_to_update=list(update_data.keys()),
        admin_id=admin.id
    )

    for field, value in update_data.items():
        if hasattr(caster, field):
            setattr(caster, field, value)

    # Explicitly flush to ensure changes are sent to database
    await session.flush()
    await session.commit()
    await session.refresh(caster)

    logger.info(
        "admin_caster_updated",
        caster_id=caster_id,
        admin_id=admin.id,
        updated_fields=list(update_data.keys())
    )

    return CasterResponse.model_validate(caster).model_dump(by_alias=True)


@router.delete("/{caster_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_caster(
    caster_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Delete caster."""
    result = await session.execute(
        select(Caster).where(Caster.caster_id == caster_id)
    )
    caster = result.scalar_one_or_none()

    if not caster:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Caster {caster_id} not found"
        )

    await session.delete(caster)
    await session.commit()

    logger.info(
        "admin_caster_deleted",
        caster_id=caster_id,
        admin_id=admin.id
    )
