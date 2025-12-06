"""
Prompt Template Service.

Service for loading and caching LLM prompt templates from the database.
Implements in-memory caching per service instance to avoid repeated queries.
"""

from dataclasses import dataclass
from typing import Any

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.llm_extended import PromptTemplate

logger = structlog.get_logger(__name__)


@dataclass
class CachedTemplate:
    """
    Plain Python object for caching template data.

    Avoids SQLAlchemy lazy-loading issues when cached templates
    are accessed outside the original async session context.
    """
    template_id: int
    template_name: str
    system_prompt: str | None
    user_prompt_template: str
    variables: dict[str, Any] | None
    version: int
    is_active: int


class PromptTemplateService:
    """
    Service for loading and caching LLM prompt templates.

    Implements in-memory caching per service instance to avoid
    repeated database queries. Templates are loaded once on first
    use and cached for the lifetime of the service instance.

    Usage:
        service = PromptTemplateService(db_session)
        prompt = await service.get_prompt(
            "article_classification",
            {
                "podcast_title": "Tech News",
                "article_title": "AI Breakthrough",
                # ... more variables
            }
        )
    """

    def __init__(self, db_session: AsyncSession):
        """
        Initialize service with database session.

        Args:
            db_session: SQLAlchemy async session
        """
        self.db = db_session
        self._cache: dict[str, CachedTemplate] = {}
        self._cache_hits = 0
        self._cache_misses = 0

    async def get_prompt(
        self,
        template_name: str,
        variables: dict[str, Any],
        include_system_prompt: bool = False,
    ) -> str:
        """
        Load prompt template and substitute variables.

        Uses in-memory cache to avoid database queries on subsequent calls.

        Args:
            template_name: Unique template identifier
            variables: Dictionary of variables to substitute
            include_system_prompt: Whether to include system_prompt in output

        Returns:
            Rendered prompt text with variables substituted

        Raises:
            ValueError: If template not found or variables missing

        Example:
            >>> service = PromptTemplateService(db_session)
            >>> prompt = await service.get_prompt(
            ...     "article_classification",
            ...     {"podcast_title": "Tech News", "article_title": "AI News"}
            ... )
            >>> print(prompt)
            "You are an article classification system...
            Podcast: Tech News
            Article: AI News
            ..."
        """
        # Check cache first
        if template_name in self._cache:
            template = self._cache[template_name]
            self._cache_hits += 1
            logger.debug(
                "prompt_cache_hit",
                template_name=template_name,
                cache_hits=self._cache_hits,
            )
        else:
            # Load from database
            template = await self._load_template(template_name)
            self._cache[template_name] = template
            self._cache_misses += 1
            logger.info(
                "prompt_loaded_from_db",
                template_name=template_name,
                cache_misses=self._cache_misses,
            )

        # Validate template is active
        if template.is_active != 1:
            raise ValueError(
                f"Template '{template_name}' is not active (is_active={template.is_active})"
            )

        # Validate required variables
        required_vars = set(template.variables.keys()) if template.variables else set()
        provided_vars = set(variables.keys())
        missing_vars = required_vars - provided_vars

        if missing_vars:
            raise ValueError(
                f"Missing required variables for template '{template_name}': {missing_vars}"
            )

        # Build prompt text
        prompt_parts = []

        if include_system_prompt and template.system_prompt:
            prompt_parts.append(template.system_prompt)

        # Substitute variables in user prompt template
        try:
            user_prompt = template.user_prompt_template.format(**variables)
            prompt_parts.append(user_prompt)
        except KeyError as e:
            raise ValueError(
                f"Variable substitution failed for template '{template_name}': {e}"
            )

        return "\n\n".join(prompt_parts)

    async def _load_template(self, template_name: str) -> CachedTemplate:
        """
        Load template from database and convert to cacheable object.

        Args:
            template_name: Unique template identifier

        Returns:
            CachedTemplate instance (plain Python dataclass)

        Raises:
            ValueError: If template not found
        """
        result = await self.db.execute(
            select(PromptTemplate).where(PromptTemplate.template_name == template_name)
        )
        template = result.scalar_one_or_none()

        if not template:
            raise ValueError(
                f"Template '{template_name}' not found in database. "
                "Run migrations to seed default templates."
            )

        logger.debug(
            "template_loaded",
            template_name=template_name,
            template_id=template.template_id,
            version=template.version,
        )

        # Convert SQLAlchemy model to plain dataclass to avoid
        # lazy-loading issues when accessed from cache later
        return CachedTemplate(
            template_id=template.template_id,
            template_name=template.template_name,
            system_prompt=template.system_prompt,
            user_prompt_template=template.user_prompt_template,
            variables=template.variables,
            version=template.version,
            is_active=template.is_active,
        )

    def clear_cache(self) -> None:
        """
        Clear in-memory template cache.

        Useful for testing or forcing reload of updated templates.
        """
        cache_size = len(self._cache)
        self._cache.clear()
        self._cache_hits = 0
        self._cache_misses = 0
        logger.info("prompt_cache_cleared", templates_cleared=cache_size)

    def get_cache_stats(self) -> dict[str, int]:
        """
        Get cache statistics.

        Returns:
            Dictionary with hits, misses, and size
        """
        return {
            "cache_hits": self._cache_hits,
            "cache_misses": self._cache_misses,
            "cache_size": len(self._cache),
        }
