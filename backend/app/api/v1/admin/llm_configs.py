"""
Admin API endpoints for LLM Configuration management.
React-Admin CRUD interface for LLM provider configurations.
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.permissions import require_admin
from app.core.database import get_db
from app.models.llm import LLMConfiguration
from app.models.user import User
from app.schemas.llm_config import LLMConfigCreate, LLMConfigResponse, LLMConfigUpdate

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/admin/llm-configs",
    tags=["admin-llm-configs"],
    dependencies=[Depends(require_admin)],
)


@router.get("", response_model=dict)
@router.get("/", response_model=dict)
async def list_llm_configs(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_field: str = Query("priority"),
    sort_order: str = Query("DESC"),
    provider: str | None = Query(None),
    enabled: bool | None = Query(None),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict[str, list[dict[str, object]] | int]:
    """List LLM configurations with pagination, sorting, and filtering."""

    # Base query
    query = select(LLMConfiguration)

    # Apply provider filter
    if provider:
        query = query.where(LLMConfiguration.provider_name == provider)

    # Apply enabled filter
    if enabled is not None:
        query = query.where(LLMConfiguration.is_active == enabled)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    sort_column = getattr(LLMConfiguration, sort_field, LLMConfiguration.priority)
    if sort_order.upper() == "DESC":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)

    result = await session.execute(query)
    configs = result.scalars().all()

    return {
        "items": [
            LLMConfigResponse.model_validate(config).model_dump(by_alias=True) for config in configs
        ],
        "total": total,
    }


@router.get("/{config_id}", response_model=dict)
async def get_llm_config(
    config_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict[str, object]:
    """Get single LLM configuration by ID."""
    result = await session.execute(
        select(LLMConfiguration).where(LLMConfiguration.llm_config_id == config_id)
    )
    config = result.scalar_one_or_none()

    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"LLM Configuration {config_id} not found"
        )

    return LLMConfigResponse.model_validate(config).model_dump(by_alias=True)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=dict)
@router.post("/", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_llm_config(
    data: LLMConfigCreate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict[str, object]:
    """Create new LLM configuration."""

    config = LLMConfiguration(**data.model_dump())
    session.add(config)
    await session.commit()
    await session.refresh(config)

    logger.info(
        "admin_llm_config_created",
        config_id=config.llm_config_id,
        admin_id=admin.id,
        provider=config.provider_name,
        model=config.model_name,
    )

    return LLMConfigResponse.model_validate(config).model_dump(by_alias=True)


@router.put("/{config_id}", response_model=dict)
async def update_llm_config(
    config_id: int,
    data: LLMConfigUpdate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict[str, object]:
    """Update LLM configuration."""
    result = await session.execute(
        select(LLMConfiguration).where(LLMConfiguration.llm_config_id == config_id)
    )
    config = result.scalar_one_or_none()

    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"LLM Configuration {config_id} not found"
        )

    # Update fields
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(config, field, value)

    await session.commit()
    await session.refresh(config)

    logger.info("admin_llm_config_updated", config_id=config_id, admin_id=admin.id)

    return LLMConfigResponse.model_validate(config).model_dump(by_alias=True)


@router.delete("/{config_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_llm_config(
    config_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> None:
    """Delete LLM configuration."""
    result = await session.execute(
        select(LLMConfiguration).where(LLMConfiguration.llm_config_id == config_id)
    )
    config = result.scalar_one_or_none()

    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"LLM Configuration {config_id} not found"
        )

    await session.delete(config)
    await session.commit()

    logger.info("admin_llm_config_deleted", config_id=config_id, admin_id=admin.id)
