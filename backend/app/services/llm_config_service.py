"""
LLM Configuration Service.

Provides CRUD operations and validation for LLM configurations with:
- Multi-provider support (OpenAI, Anthropic, Ollama)
- Usage context assignment
- Priority-based fallback
- Default enforcement
- Cost tracking
"""

from datetime import UTC, datetime
from typing import Any

import structlog
from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.llm import LLMConfiguration

logger = structlog.get_logger()


class LLMConfigService:
    """
    Service for LLM configuration management.

    Features:
    - CRUD operations with comprehensive validation
    - Multi-provider support (openai, anthropic, ollama)
    - Usage context assignment
    - Priority-based fallback logic
    - Default enforcement (one per context)
    - Cost tracking in EUR
    - Soft delete (is_active flag)
    """

    VALID_PROVIDERS = {"openai", "anthropic", "ollama"}
    VALID_CONTEXTS = {
        "classification",
        "topic_generation",
        "script_generation",
        "content_extraction",
        "default",
    }

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_llm_config(
        self,
        config_name: str,
        provider_name: str,
        model_name: str,
        api_endpoint: str | None = None,
        api_key_env_var: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 2500,
        additional_parameters: dict | None = None,
        usage_context: str = "default",
        is_default_for_context: bool = False,
        priority: int = 1,
        cost_per_1k_input_tokens: float = 0.0,
        cost_per_1k_output_tokens: float = 0.0,
    ) -> LLMConfiguration:
        """
        Create LLM configuration with validation.

        Args:
            config_name: Unique configuration name
            provider_name: openai, anthropic, or ollama
            model_name: Model identifier
            api_endpoint: API endpoint (required for ollama)
            api_key_env_var: Environment variable for API key
            temperature: Temperature (0.0-2.0)
            max_tokens: Max tokens (1-100000)
            additional_parameters: Additional model parameters (JSON)
            usage_context: Usage context (classification, etc.)
            is_default_for_context: Whether this is default for context
            priority: Selection priority (1=highest)
            cost_per_1k_input_tokens: Cost per 1K input tokens (EUR)
            cost_per_1k_output_tokens: Cost per 1K output tokens (EUR)

        Returns:
            Created LLMConfiguration

        Raises:
            ValueError: Invalid parameters
        """
        # Validate provider
        if provider_name not in self.VALID_PROVIDERS:
            logger.warning(
                "invalid_provider",
                provider_name=provider_name,
                config_name=config_name,
            )
            raise ValueError(
                f"Invalid provider: {provider_name}. " f"Must be one of {self.VALID_PROVIDERS}"
            )

        # Validate usage context
        if usage_context not in self.VALID_CONTEXTS:
            logger.warning(
                "invalid_usage_context",
                usage_context=usage_context,
                config_name=config_name,
            )
            raise ValueError(
                f"Invalid usage_context: {usage_context}. " f"Must be one of {self.VALID_CONTEXTS}"
            )

        # Validate temperature
        if not (0.0 <= temperature <= 2.0):
            logger.warning("invalid_temperature", temperature=temperature, config_name=config_name)
            raise ValueError("Temperature must be between 0.0 and 2.0")

        # Validate max_tokens
        if not (1 <= max_tokens <= 100000):
            logger.warning("invalid_max_tokens", max_tokens=max_tokens, config_name=config_name)
            raise ValueError("max_tokens must be between 1 and 100000")

        # Validate priority
        if priority < 1:
            logger.warning("invalid_priority", priority=priority, config_name=config_name)
            raise ValueError("Priority must be >= 1")

        # Create configuration
        # Note: We rely on database partial unique index constraint for
        # atomic duplicate default enforcement rather than application-level checks
        # to prevent race conditions in concurrent requests
        config = LLMConfiguration(
            config_name=config_name,
            provider_name=provider_name,
            model_name=model_name,
            api_endpoint=api_endpoint,
            api_key_env_var=api_key_env_var,
            temperature=temperature,
            max_tokens=max_tokens,
            additional_parameters=additional_parameters or {},
            usage_context=usage_context,
            is_default_for_context=is_default_for_context,
            priority=priority,
            cost_per_1k_input_tokens=cost_per_1k_input_tokens,
            cost_per_1k_output_tokens=cost_per_1k_output_tokens,
            is_active=True,
        )

        self.session.add(config)

        try:
            await self.session.commit()
            await self.session.refresh(config)
        except IntegrityError as e:
            # Rollback to clear the error state and allow the session to be used again
            await self.session.rollback()

            # Check if it's a duplicate default constraint violation
            if is_default_for_context and "idx_llm_config_unique_default" in str(e):
                # Get the existing default to provide a helpful error message
                existing_default = await self.get_default_for_context(usage_context)
                existing_name = existing_default.config_name if existing_default else "Unknown"

                logger.warning(
                    "duplicate_default_for_context",
                    usage_context=usage_context,
                    new_config=config_name,
                    existing_default=existing_name,
                )
                raise ValueError(
                    f"A default configuration already exists for context '{usage_context}'. "
                    f"Existing default: '{existing_name}'"
                ) from e

            # Re-raise other integrity errors (e.g., unique config_name violation)
            logger.error("llm_config_creation_integrity_error", error=str(e))
            raise ValueError(f"Database constraint violation: {e}") from e

        logger.info(
            "llm_config_created",
            llm_config_id=config.llm_config_id,
            config_name=config_name,
            provider_name=provider_name,
            usage_context=usage_context,
        )

        return config

    async def get_llm_config(self, llm_config_id: int) -> LLMConfiguration | None:
        """Get LLM configuration by ID."""
        result = await self.session.execute(
            select(LLMConfiguration).where(LLMConfiguration.llm_config_id == llm_config_id)
        )
        config: LLMConfiguration | None = result.scalar_one_or_none()
        return config

    async def get_configs_by_context(
        self, usage_context: str, is_active: bool = True
    ) -> list[LLMConfiguration]:
        """
        Get all configurations for a usage context, ordered by priority.

        Args:
            usage_context: Usage context to filter by
            is_active: Whether to filter by active status

        Returns:
            List of configurations ordered by priority (1=highest)
        """
        query = select(LLMConfiguration).where(LLMConfiguration.usage_context == usage_context)

        if is_active:
            query = query.where(LLMConfiguration.is_active == True)  # noqa: E712

        query = query.order_by(LLMConfiguration.priority.asc())

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_default_for_context(self, usage_context: str) -> LLMConfiguration | None:
        """Get default configuration for a usage context."""
        result = await self.session.execute(
            select(LLMConfiguration).where(
                and_(
                    LLMConfiguration.usage_context == usage_context,
                    LLMConfiguration.is_default_for_context == True,  # noqa: E712
                    LLMConfiguration.is_active == True,  # noqa: E712
                )
            )
        )
        config: LLMConfiguration | None = result.scalar_one_or_none()
        return config

    async def update_llm_config(
        self,
        llm_config_id: int,
        config_name: str | None = None,
        provider_name: str | None = None,
        model_name: str | None = None,
        api_endpoint: str | None = None,
        api_key_env_var: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        additional_parameters: dict | None = None,
        usage_context: str | None = None,
        is_default_for_context: bool | None = None,
        priority: int | None = None,
        cost_per_1k_input_tokens: float | None = None,
        cost_per_1k_output_tokens: float | None = None,
    ) -> LLMConfiguration:
        """
        Update LLM configuration with validation.

        Raises:
            ValueError: Config not found or invalid parameters
        """
        config = await self.get_llm_config(llm_config_id)
        if not config:
            raise ValueError(f"LLM configuration {llm_config_id} not found")

        # Update fields with validation
        if config_name is not None:
            config.config_name = config_name

        if provider_name is not None:
            if provider_name not in self.VALID_PROVIDERS:
                raise ValueError(
                    f"Invalid provider: {provider_name}. " f"Must be one of {self.VALID_PROVIDERS}"
                )
            config.provider_name = provider_name

        if model_name is not None:
            config.model_name = model_name

        if api_endpoint is not None:
            config.api_endpoint = api_endpoint

        if api_key_env_var is not None:
            config.api_key_env_var = api_key_env_var

        if temperature is not None:
            if not (0.0 <= temperature <= 2.0):
                raise ValueError("Temperature must be between 0.0 and 2.0")
            config.temperature = temperature

        if max_tokens is not None:
            if not (1 <= max_tokens <= 100000):
                raise ValueError("max_tokens must be between 1 and 100000")
            config.max_tokens = max_tokens

        if additional_parameters is not None:
            config.additional_parameters = additional_parameters

        if usage_context is not None:
            if usage_context not in self.VALID_CONTEXTS:
                raise ValueError(
                    f"Invalid usage_context: {usage_context}. "
                    f"Must be one of {self.VALID_CONTEXTS}"
                )
            config.usage_context = usage_context

        if is_default_for_context is not None:
            config.is_default_for_context = is_default_for_context

        if priority is not None:
            if priority < 1:
                raise ValueError("Priority must be >= 1")
            config.priority = priority

        if cost_per_1k_input_tokens is not None:
            config.cost_per_1k_input_tokens = cost_per_1k_input_tokens

        if cost_per_1k_output_tokens is not None:
            config.cost_per_1k_output_tokens = cost_per_1k_output_tokens

        config.updated_date = datetime.now(UTC)

        # Capture usage_context before commit to avoid lazy-load issues in exception handler
        current_usage_context = config.usage_context

        try:
            await self.session.commit()
            await self.session.refresh(config)
        except IntegrityError as e:
            # Rollback to clear the error state and allow the session to be used again
            await self.session.rollback()

            # Check if it's a duplicate default constraint violation
            if (
                is_default_for_context
                and is_default_for_context is True
                and "idx_llm_config_unique_default" in str(e)
            ):
                logger.warning(
                    "duplicate_default_for_context_on_update",
                    usage_context=current_usage_context,
                    updated_config_id=llm_config_id,
                    error=str(e),
                )
                raise ValueError(
                    f"A default configuration already exists for context "
                    f"'{current_usage_context}'"
                ) from e

            # Re-raise other integrity errors
            logger.error("llm_config_update_integrity_error", error=str(e))
            raise ValueError(f"Database constraint violation: {e}") from e

        logger.info("llm_config_updated", llm_config_id=llm_config_id)
        return config

    async def delete_llm_config(self, llm_config_id: int) -> None:
        """
        Soft delete LLM configuration (set is_active=false).

        Raises:
            ValueError: Config not found
        """
        config = await self.get_llm_config(llm_config_id)
        if not config:
            raise ValueError(f"LLM configuration {llm_config_id} not found")

        config.is_active = False
        config.updated_date = datetime.now(UTC)
        await self.session.commit()

        logger.info("llm_config_deleted", llm_config_id=llm_config_id)

    async def list_llm_configs(
        self,
        page: int = 1,
        page_size: int = 20,
        is_active: bool | None = None,
        provider_name: str | None = None,
        usage_context: str | None = None,
    ) -> dict[str, Any]:
        """
        List LLM configurations with pagination and filtering.

        Returns:
            {
                "items": [LLMConfiguration],
                "total_count": int,
                "page": int,
                "page_size": int
            }
        """
        # Build query
        query = select(LLMConfiguration)
        filters = []

        # Filter by active status
        if is_active is not None:
            filters.append(LLMConfiguration.is_active == is_active)

        # Filter by provider
        if provider_name is not None:
            if provider_name not in self.VALID_PROVIDERS:
                raise ValueError(
                    f"Invalid provider: {provider_name}. " f"Must be one of {self.VALID_PROVIDERS}"
                )
            filters.append(LLMConfiguration.provider_name == provider_name)

        # Filter by usage context
        if usage_context is not None:
            if usage_context not in self.VALID_CONTEXTS:
                raise ValueError(
                    f"Invalid usage_context: {usage_context}. "
                    f"Must be one of {self.VALID_CONTEXTS}"
                )
            filters.append(LLMConfiguration.usage_context == usage_context)

        if filters:
            query = query.where(and_(*filters))

        # Get total count
        count_query = select(func.count()).select_from(LLMConfiguration)
        if filters:
            count_query = count_query.where(and_(*filters))

        total_count_result = await self.session.execute(count_query)
        total_count = total_count_result.scalar()

        # Apply pagination
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        # Order by usage_context, then priority
        query = query.order_by(
            LLMConfiguration.usage_context.asc(), LLMConfiguration.priority.asc()
        )

        # Execute query
        result = await self.session.execute(query)
        items = list(result.scalars().all())

        logger.info(
            "llm_configs_listed",
            page=page,
            page_size=page_size,
            total_count=total_count,
            is_active=is_active,
            provider_name=provider_name,
            usage_context=usage_context,
        )

        return {
            "items": items,
            "total_count": total_count,
            "page": page,
            "page_size": page_size,
        }
