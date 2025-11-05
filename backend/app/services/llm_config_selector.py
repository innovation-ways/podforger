"""
LLM Configuration Selector.

Selects LLM configuration based on usage context and priority.
"""

import structlog
from typing import Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.llm import LLMConfiguration

logger = structlog.get_logger(__name__)


class LLMConfigSelector:
    """Select LLM configuration based on usage context and priority."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def select_config(
        self, usage_context: str, fallback_to_default: bool = True
    ) -> Optional[LLMConfiguration]:
        """
        Select LLM configuration by usage context.

        Priority order:
        1. Active configs matching usage_context, ordered by priority (1=highest)
        2. If fallback_to_default=True, fall back to 'default' usage_context

        Args:
            usage_context: The usage context to filter by (e.g., 'classification')
            fallback_to_default: Whether to fallback to 'default' context if not found

        Returns:
            LLMConfiguration if found, None otherwise
        """
        # Try to get config for specific usage context
        query = (
            select(LLMConfiguration)
            .where(
                and_(
                    LLMConfiguration.usage_context == usage_context,
                    LLMConfiguration.is_active == True,  # noqa: E712
                )
            )
            .order_by(LLMConfiguration.priority.asc())  # 1 = highest priority
            .limit(1)
        )

        result = await self.session.execute(query)
        config = result.scalar_one_or_none()

        if config:
            logger.info(
                "llm_config_selected",
                config_name=config.config_name,
                provider=config.provider_name,
                usage_context=usage_context,
                priority=config.priority,
            )
            return config

        # Fallback to default if not found
        if fallback_to_default and usage_context != "default":
            logger.warning(
                "llm_config_not_found_fallback_to_default", usage_context=usage_context
            )
            return await self.select_config("default", fallback_to_default=False)

        logger.error("no_llm_config_found", usage_context=usage_context)
        return None
