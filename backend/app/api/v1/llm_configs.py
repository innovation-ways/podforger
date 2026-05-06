"""
LLM Configuration API endpoints.

Provides REST API for managing LLM configurations with authentication and authorization.
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, require_admin_or_owner
from app.core.database import get_db
from app.models.user import User
from app.schemas.llm_config import (
    LLMConfigCreate,
    LLMConfigList,
    LLMConfigResponse,
    LLMConfigUpdate,
)
from app.services.llm_config_service import LLMConfigService

logger = structlog.get_logger()

router = APIRouter(prefix="/llm-configs", tags=["llm-configs"])


@router.post(
    "",
    response_model=LLMConfigResponse,
    response_model_by_alias=False,
    status_code=status.HTTP_201_CREATED,
    summary="Create LLM configuration",
    description="Create a new LLM configuration. Requires admin or podcast owner role.",
)
async def create_llm_config(
    config_data: LLMConfigCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin_or_owner),
) -> LLMConfigResponse:
    """
    Create a new LLM configuration.

    **Authorization**: Requires admin or podcast_owner role.

    **Validation**:
    - provider_name: openai, anthropic, or ollama
    - temperature: 0.0 - 2.0
    - max_tokens: 1 - 100000
    - priority: >= 1
    - Only one default per context allowed
    """
    service = LLMConfigService(db)

    try:
        config = await service.create_llm_config(
            config_name=config_data.config_name,
            provider_name=config_data.provider_name,
            model_name=config_data.model_name,
            api_endpoint=config_data.api_endpoint,
            api_key_env_var=config_data.api_key_env_var,
            temperature=config_data.temperature,
            max_tokens=config_data.max_tokens,
            additional_parameters=config_data.additional_parameters,
            usage_context=config_data.usage_context,
            is_default_for_context=config_data.is_default_for_context,
            priority=config_data.priority,
            cost_per_1k_input_tokens=config_data.cost_per_1k_input_tokens,
            cost_per_1k_output_tokens=config_data.cost_per_1k_output_tokens,
        )
        return LLMConfigResponse.model_validate(config)
    except ValueError as e:
        logger.warning("llm_config_creation_failed", error=str(e))
        # Check if it's a duplicate default error
        if "already exists" in str(e).lower() and "default" in str(e).lower():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from e


@router.get(
    "/{llm_config_id}",
    response_model=LLMConfigResponse,
    response_model_by_alias=False,
    summary="Get LLM configuration",
    description="Retrieve an LLM configuration by ID.",
)
async def get_llm_config(
    llm_config_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LLMConfigResponse:
    """
    Get LLM configuration by ID.

    **Authorization**: Requires authentication.
    """
    service = LLMConfigService(db)
    config = await service.get_llm_config(llm_config_id)

    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"LLM configuration {llm_config_id} not found",
        )

    return LLMConfigResponse.model_validate(config)


@router.put(
    "/{llm_config_id}",
    response_model=LLMConfigResponse,
    response_model_by_alias=False,
    summary="Update LLM configuration",
    description="Update an existing LLM configuration. Requires admin or podcast owner role.",
)
async def update_llm_config(
    llm_config_id: int,
    update_data: LLMConfigUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin_or_owner),
) -> LLMConfigResponse:
    """
    Update LLM configuration.

    **Authorization**: Requires admin or podcast_owner role.

    **Validation**: Same as create, applied to non-null fields.
    """
    service = LLMConfigService(db)

    try:
        config = await service.update_llm_config(
            llm_config_id,
            config_name=update_data.config_name,
            provider_name=update_data.provider_name,
            model_name=update_data.model_name,
            api_endpoint=update_data.api_endpoint,
            api_key_env_var=update_data.api_key_env_var,
            temperature=update_data.temperature,
            max_tokens=update_data.max_tokens,
            additional_parameters=update_data.additional_parameters,
            usage_context=update_data.usage_context,
            is_default_for_context=update_data.is_default_for_context,
            priority=update_data.priority,
            cost_per_1k_input_tokens=update_data.cost_per_1k_input_tokens,
            cost_per_1k_output_tokens=update_data.cost_per_1k_output_tokens,
        )
        return LLMConfigResponse.model_validate(config)
    except ValueError as e:
        logger.warning("llm_config_update_failed", llm_config_id=llm_config_id, error=str(e))
        if "not found" in str(e).lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
        if "already exists" in str(e).lower() and "default" in str(e).lower():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from e


@router.delete(
    "/{llm_config_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete LLM configuration",
    description="Soft delete an LLM configuration (sets is_active=false). Requires admin or podcast owner role.",
)
async def delete_llm_config(
    llm_config_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin_or_owner),
) -> None:
    """
    Soft delete LLM configuration.

    **Authorization**: Requires admin or podcast_owner role.

    **Note**: This is a soft delete - the configuration is marked inactive but not removed.
    """
    service = LLMConfigService(db)

    try:
        await service.delete_llm_config(llm_config_id)
        return None
    except ValueError as e:
        logger.warning("llm_config_deletion_failed", llm_config_id=llm_config_id, error=str(e))
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


@router.get(
    "",
    response_model=LLMConfigList,
    response_model_by_alias=False,
    summary="List LLM configurations",
    description="List LLM configurations with pagination and filtering.",
)
async def list_llm_configs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    is_active: bool | None = Query(None),
    provider_name: str | None = Query(None),
    usage_context: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LLMConfigList:
    """
    List LLM configurations with pagination and filtering.

    **Authorization**: Requires authentication.

    **Query Parameters**:
    - page: Page number (default: 1)
    - page_size: Items per page (default: 20, max: 100)
    - is_active: Filter by active status
    - provider_name: Filter by provider (openai, anthropic, ollama)
    - usage_context: Filter by usage context

    **Ordering**: Results are ordered by usage_context ASC, priority ASC
    """
    service = LLMConfigService(db)

    try:
        result = await service.list_llm_configs(
            page=page,
            page_size=page_size,
            is_active=is_active,
            provider_name=provider_name,
            usage_context=usage_context,
        )
        return LLMConfigList(**result)
    except ValueError as e:
        logger.warning("llm_config_listing_failed", error=str(e))
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from e


@router.get(
    "/by-context/{usage_context}",
    response_model=LLMConfigList,
    response_model_by_alias=False,
    summary="Get configs by context",
    description="Get all LLM configurations for a usage context, ordered by priority.",
)
async def get_configs_by_context(
    usage_context: str,
    is_active: bool = Query(True),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LLMConfigList:
    """
    Get all configurations for a usage context.

    **Authorization**: Requires authentication.

    **Parameters**:
    - usage_context: classification, topic_generation, script_generation, content_extraction, default
    - is_active: Filter by active status (default: true)

    **Ordering**: Results are ordered by priority ASC (1=highest priority)
    """
    service = LLMConfigService(db)
    items = await service.get_configs_by_context(usage_context, is_active=is_active)

    return LLMConfigList(items=items, total_count=len(items), page=1, page_size=len(items))


@router.get(
    "/default/{usage_context}",
    response_model=LLMConfigResponse,
    response_model_by_alias=False,
    summary="Get default config for context",
    description="Get the default LLM configuration for a usage context.",
)
async def get_default_for_context(
    usage_context: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LLMConfigResponse:
    """
    Get default configuration for a usage context.

    **Authorization**: Requires authentication.

    **Parameters**:
    - usage_context: classification, topic_generation, script_generation, content_extraction, default
    """
    service = LLMConfigService(db)
    config = await service.get_default_for_context(usage_context)

    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No default configuration found for context '{usage_context}'",
        )

    return LLMConfigResponse.model_validate(config)
