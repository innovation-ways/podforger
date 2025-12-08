"""
Unit tests for LLM Configuration Selector.

Tests the usage_context-based LLM configuration selection with priority ordering.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.llm import LLMConfiguration
from app.services.llm_config_selector import LLMConfigSelector


class TestLLMConfigSelector:
    """Test suite for LLMConfigSelector service."""

    @pytest.mark.asyncio
    async def test_select_config_returns_highest_priority(
        self, async_session: AsyncSession
    ) -> None:
        """Test that config selection returns highest priority active config."""
        # Arrange - Create 3 classification configs with different priorities
        configs = [
            LLMConfiguration(
                config_name="Ollama Classification Low",
                provider_name="ollama",
                model_name="llama3.2",
                usage_context="classification",
                priority=3,
                is_active=True,
            ),
            LLMConfiguration(
                config_name="OpenAI Classification High",
                provider_name="openai",
                model_name="gpt-4o-mini",
                usage_context="classification",
                priority=1,  # Highest priority
                is_active=True,
                cost_per_1k_input_tokens=0.15,
                cost_per_1k_output_tokens=0.60,
            ),
            LLMConfiguration(
                config_name="Anthropic Classification Medium",
                provider_name="anthropic",
                model_name="claude-3-haiku",
                usage_context="classification",
                priority=2,
                is_active=True,
            ),
        ]
        for config in configs:
            async_session.add(config)
        await async_session.commit()

        # Act
        selector = LLMConfigSelector(async_session)
        selected = await selector.select_config(usage_context="classification")

        # Assert
        assert selected is not None
        assert selected.config_name == "OpenAI Classification High"
        assert selected.priority == 1
        assert selected.provider_name == "openai"

    @pytest.mark.asyncio
    async def test_select_config_skips_inactive_configs(
        self, async_session: AsyncSession
    ) -> None:
        """Test that inactive configs are skipped even if higher priority."""
        # Arrange
        inactive_high = LLMConfiguration(
            config_name="Inactive High Priority",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="classification",
            priority=1,
            is_active=False,  # Inactive
        )
        active_low = LLMConfiguration(
            config_name="Active Low Priority",
            provider_name="ollama",
            model_name="llama3.2",
            usage_context="classification",
            priority=2,
            is_active=True,
        )
        async_session.add_all([inactive_high, active_low])
        await async_session.commit()

        # Act
        selector = LLMConfigSelector(async_session)
        selected = await selector.select_config(usage_context="classification")

        # Assert
        assert selected is not None
        assert selected.config_name == "Active Low Priority"
        assert selected.is_active is True

    @pytest.mark.asyncio
    async def test_select_config_fallback_to_default(
        self, async_session: AsyncSession
    ) -> None:
        """Test fallback to 'default' usage_context when specific context not found."""
        # Arrange - Only default config exists
        default_config = LLMConfiguration(
            config_name="Default Config",
            provider_name="ollama",
            model_name="llama3.2",
            usage_context="default",
            priority=1,
            is_active=True,
        )
        async_session.add(default_config)
        await async_session.commit()

        # Act - Request classification config (doesn't exist, should fallback to default)
        selector = LLMConfigSelector(async_session)
        selected = await selector.select_config(
            usage_context="classification", fallback_to_default=True
        )

        # Assert
        assert selected is not None
        assert selected.config_name == "Default Config"
        assert selected.usage_context == "default"

    @pytest.mark.asyncio
    async def test_select_config_no_fallback_returns_none(
        self, async_session: AsyncSession
    ) -> None:
        """Test that None is returned when config not found and fallback disabled."""
        # Arrange - Only default config exists
        default_config = LLMConfiguration(
            config_name="Default Config",
            provider_name="ollama",
            model_name="llama3.2",
            usage_context="default",
            priority=1,
            is_active=True,
        )
        async_session.add(default_config)
        await async_session.commit()

        # Act - Request classification config with fallback disabled
        selector = LLMConfigSelector(async_session)
        selected = await selector.select_config(
            usage_context="classification", fallback_to_default=False
        )

        # Assert
        assert selected is None
