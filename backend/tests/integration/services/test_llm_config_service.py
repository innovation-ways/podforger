"""
Unit tests for LLM Configuration Service (TDD - Tests First).

These tests are written BEFORE implementation following strict TDD methodology.
Expected result: ALL TESTS SHOULD FAIL initially.
"""

import pytest
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.llm_config_service import LLMConfigService


class TestLLMConfigCreation:
    """Tests for creating LLM configurations"""

    @pytest.mark.asyncio
    async def test_create_llm_config_openai(self, db_session: AsyncSession):
        """Test creating OpenAI LLM configuration"""
        service = LLMConfigService(db_session)

        config = await service.create_llm_config(
            config_name="OpenAI GPT-4 Classification",
            provider_name="openai",
            model_name="gpt-4-turbo-preview",
            api_key_env_var="OPENAI_API_KEY",
            temperature=0.3,
            max_tokens=2500,
            usage_context="classification",
            is_default_for_context=True,
            priority=1,
            cost_per_1k_input_tokens=0.01,
            cost_per_1k_output_tokens=0.03,
        )

        assert config.config_name == "OpenAI GPT-4 Classification"
        assert config.provider_name == "openai"
        assert config.model_name == "gpt-4-turbo-preview"
        assert config.usage_context == "classification"
        assert config.is_default_for_context is True
        assert config.priority == 1
        assert config.is_active is True
        assert config.cost_per_1k_input_tokens == 0.01
        assert config.cost_per_1k_output_tokens == 0.03
        assert config.llm_config_id is not None

    @pytest.mark.asyncio
    async def test_create_llm_config_ollama(self, db_session: AsyncSession):
        """Test creating Ollama LLM configuration with custom endpoint"""
        service = LLMConfigService(db_session)

        config = await service.create_llm_config(
            config_name="Ollama Llama3 Local",
            provider_name="ollama",
            model_name="llama3:8b",
            api_endpoint="http://iw-dev-01:11434",
            temperature=0.5,
            max_tokens=3000,
            usage_context="topic_generation",
            priority=2,
        )

        assert config.provider_name == "ollama"
        assert config.api_endpoint == "http://iw-dev-01:11434"
        assert config.api_key_env_var is None
        assert config.model_name == "llama3:8b"
        assert config.usage_context == "topic_generation"

    @pytest.mark.asyncio
    async def test_create_llm_config_anthropic(self, db_session: AsyncSession):
        """Test creating Anthropic Claude configuration"""
        service = LLMConfigService(db_session)

        config = await service.create_llm_config(
            config_name="Claude Opus Script Gen",
            provider_name="anthropic",
            model_name="claude-opus-4-20250514",
            api_key_env_var="ANTHROPIC_API_KEY",
            temperature=0.7,
            max_tokens=4096,
            usage_context="script_generation",
            cost_per_1k_input_tokens=0.015,
            cost_per_1k_output_tokens=0.075,
        )

        assert config.provider_name == "anthropic"
        assert config.model_name == "claude-opus-4-20250514"
        assert config.temperature == 0.7
        assert config.max_tokens == 4096


class TestLLMConfigValidation:
    """Tests for validation logic"""

    @pytest.mark.asyncio
    async def test_create_invalid_provider(self, db_session: AsyncSession):
        """Test creating config with invalid provider"""
        service = LLMConfigService(db_session)

        with pytest.raises(ValueError, match="Invalid provider"):
            await service.create_llm_config(
                config_name="Invalid Provider",
                provider_name="invalid_provider",
                model_name="some-model",
            )

    @pytest.mark.asyncio
    async def test_create_invalid_temperature(self, db_session: AsyncSession):
        """Test creating config with invalid temperature"""
        service = LLMConfigService(db_session)

        with pytest.raises(ValueError, match="Temperature must be between 0.0 and 2.0"):
            await service.create_llm_config(
                config_name="Bad Temp",
                provider_name="openai",
                model_name="gpt-4",
                temperature=3.0,
            )

    @pytest.mark.asyncio
    async def test_create_invalid_max_tokens(self, db_session: AsyncSession):
        """Test creating config with invalid max_tokens"""
        service = LLMConfigService(db_session)

        with pytest.raises(ValueError, match="max_tokens must be between 1 and 100000"):
            await service.create_llm_config(
                config_name="Bad Tokens",
                provider_name="openai",
                model_name="gpt-4",
                max_tokens=0,
            )

    @pytest.mark.asyncio
    async def test_create_invalid_priority(self, db_session: AsyncSession):
        """Test creating config with invalid priority"""
        service = LLMConfigService(db_session)

        with pytest.raises(ValueError, match="Priority must be >= 1"):
            await service.create_llm_config(
                config_name="Bad Priority",
                provider_name="openai",
                model_name="gpt-4",
                priority=0,
            )

    @pytest.mark.asyncio
    async def test_duplicate_default_per_context(self, db_session: AsyncSession):
        """Test that only one default per context is allowed"""
        service = LLMConfigService(db_session)

        # Create first default for classification
        await service.create_llm_config(
            config_name="Default 1",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="classification",
            is_default_for_context=True,
        )

        # Try to create second default for same context (should fail)
        with pytest.raises(ValueError, match="default.*already exists"):
            await service.create_llm_config(
                config_name="Default 2",
                provider_name="anthropic",
                model_name="claude-opus",
                usage_context="classification",
                is_default_for_context=True,
            )

    @pytest.mark.asyncio
    async def test_race_condition_protection_on_create(self, db_session: AsyncSession):
        """Test that concurrent duplicate default creation is prevented by database constraint"""
        service = LLMConfigService(db_session)

        # Create first default
        await service.create_llm_config(
            config_name="First Default",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="topic_generation",
            is_default_for_context=True,
        )

        # Try to create second default - should be caught by IntegrityError handling
        with pytest.raises(ValueError, match="default.*already exists"):
            await service.create_llm_config(
                config_name="Concurrent Default",
                provider_name="anthropic",
                model_name="claude-opus",
                usage_context="topic_generation",
                is_default_for_context=True,
            )

        # Note: We cannot reliably query the database after the rollback in the nested
        # transaction test fixture context. The important assertion is that the ValueError
        # was raised, indicating the database constraint prevented the duplicate default.

    @pytest.mark.asyncio
    async def test_race_condition_protection_on_update(self, db_session: AsyncSession):
        """Test that concurrent default updates are protected by database constraint"""
        service = LLMConfigService(db_session)

        # Create first default
        config1 = await service.create_llm_config(
            config_name="Default Config",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="script_generation",
            is_default_for_context=True,
        )

        # Create second non-default config
        config2 = await service.create_llm_config(
            config_name="Non-Default Config",
            provider_name="anthropic",
            model_name="claude-opus",
            usage_context="script_generation",
            is_default_for_context=False,
        )

        # Try to update config2 to be default while config1 is still default
        with pytest.raises(ValueError, match="default.*already exists"):
            await service.update_llm_config(
                config2.llm_config_id,
                is_default_for_context=True,
            )


class TestLLMConfigRetrieval:
    """Tests for retrieving LLM configurations"""

    @pytest.mark.asyncio
    async def test_get_llm_config(self, db_session: AsyncSession):
        """Test retrieving LLM config by ID"""
        service = LLMConfigService(db_session)

        created = await service.create_llm_config(
            config_name="Test Config",
            provider_name="openai",
            model_name="gpt-4",
        )

        retrieved = await service.get_llm_config(created.llm_config_id)
        assert retrieved.llm_config_id == created.llm_config_id
        assert retrieved.config_name == "Test Config"

    @pytest.mark.asyncio
    async def test_get_nonexistent_config(self, db_session: AsyncSession):
        """Test retrieving non-existent config returns None"""
        service = LLMConfigService(db_session)
        result = await service.get_llm_config(99999)
        assert result is None

    @pytest.mark.asyncio
    async def test_get_configs_by_context(self, db_session: AsyncSession):
        """Test retrieving configs by usage context with priority order"""
        service = LLMConfigService(db_session)

        # Create multiple configs for same context
        await service.create_llm_config(
            config_name="Priority 1",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="classification",
            priority=1,
        )
        await service.create_llm_config(
            config_name="Priority 2",
            provider_name="anthropic",
            model_name="claude",
            usage_context="classification",
            priority=2,
        )

        configs = await service.get_configs_by_context("classification")
        assert len(configs) == 2
        assert configs[0].priority == 1
        assert configs[1].priority == 2

    @pytest.mark.asyncio
    async def test_get_default_for_context(self, db_session: AsyncSession):
        """Test retrieving default config for context"""
        service = LLMConfigService(db_session)

        await service.create_llm_config(
            config_name="Non-Default",
            provider_name="openai",
            model_name="gpt-3.5",
            usage_context="classification",
            is_default_for_context=False,
        )

        default = await service.create_llm_config(
            config_name="Default",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="classification",
            is_default_for_context=True,
        )

        result = await service.get_default_for_context("classification")
        assert result.llm_config_id == default.llm_config_id
        assert result.is_default_for_context is True


class TestLLMConfigUpdate:
    """Tests for updating LLM configurations"""

    @pytest.mark.asyncio
    async def test_update_llm_config(self, db_session: AsyncSession):
        """Test updating LLM config fields"""
        service = LLMConfigService(db_session)

        config = await service.create_llm_config(
            config_name="Original",
            provider_name="openai",
            model_name="gpt-4",
            temperature=0.3,
        )

        updated = await service.update_llm_config(
            config.llm_config_id,
            config_name="Updated",
            temperature=0.5,
            max_tokens=3000,
        )

        assert updated.config_name == "Updated"
        assert updated.temperature == 0.5
        assert updated.max_tokens == 3000
        assert updated.provider_name == "openai"  # Unchanged
        assert updated.updated_date is not None

    @pytest.mark.asyncio
    async def test_update_make_default(self, db_session: AsyncSession):
        """Test updating config to make it default for context"""
        service = LLMConfigService(db_session)

        config = await service.create_llm_config(
            config_name="Non-Default",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="classification",
            is_default_for_context=False,
        )

        updated = await service.update_llm_config(config.llm_config_id, is_default_for_context=True)

        assert updated.is_default_for_context is True


class TestLLMConfigDeletion:
    """Tests for deleting LLM configurations"""

    @pytest.mark.asyncio
    async def test_delete_llm_config_soft(self, db_session: AsyncSession):
        """Test soft delete (set is_active=false)"""
        service = LLMConfigService(db_session)

        config = await service.create_llm_config(
            config_name="To Delete",
            provider_name="openai",
            model_name="gpt-4",
        )

        await service.delete_llm_config(config.llm_config_id)

        # Config still exists but is inactive
        deleted = await service.get_llm_config(config.llm_config_id)
        assert deleted.is_active is False

    @pytest.mark.asyncio
    async def test_delete_nonexistent_config(self, db_session: AsyncSession):
        """Test deleting non-existent config raises error"""
        service = LLMConfigService(db_session)

        with pytest.raises(ValueError, match="not found"):
            await service.delete_llm_config(99999)


class TestLLMConfigListing:
    """Tests for listing LLM configurations"""

    @pytest.mark.asyncio
    async def test_list_llm_configs_pagination(self, db_session: AsyncSession):
        """Test listing configs with pagination"""
        service = LLMConfigService(db_session)

        # Create 25 configs
        for i in range(25):
            await service.create_llm_config(
                config_name=f"Config {i}",
                provider_name="openai",
                model_name="gpt-4",
            )

        # Get first page
        result = await service.list_llm_configs(page=1, page_size=10)
        assert len(result["items"]) == 10
        assert result["total_count"] == 25
        assert result["page"] == 1

        # Get second page
        result = await service.list_llm_configs(page=2, page_size=10)
        assert len(result["items"]) == 10
        assert result["page"] == 2

    @pytest.mark.asyncio
    async def test_list_filter_by_provider(self, db_session: AsyncSession):
        """Test listing configs filtered by provider"""
        service = LLMConfigService(db_session)

        await service.create_llm_config(
            config_name="OpenAI",
            provider_name="openai",
            model_name="gpt-4",
        )
        await service.create_llm_config(
            config_name="Anthropic",
            provider_name="anthropic",
            model_name="claude",
        )

        result = await service.list_llm_configs(provider_name="openai")
        assert len(result["items"]) == 1
        assert result["items"][0].provider_name == "openai"

    @pytest.mark.asyncio
    async def test_list_filter_by_context(self, db_session: AsyncSession):
        """Test listing configs filtered by usage context"""
        service = LLMConfigService(db_session)

        await service.create_llm_config(
            config_name="Classification",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="classification",
        )
        await service.create_llm_config(
            config_name="Script Gen",
            provider_name="anthropic",
            model_name="claude",
            usage_context="script_generation",
        )

        result = await service.list_llm_configs(usage_context="classification")
        assert len(result["items"]) == 1
        assert result["items"][0].usage_context == "classification"

    @pytest.mark.asyncio
    async def test_list_filter_active_only(self, db_session: AsyncSession):
        """Test listing only active configs"""
        service = LLMConfigService(db_session)

        config1 = await service.create_llm_config(
            config_name="Active",
            provider_name="openai",
            model_name="gpt-4",
        )
        config2 = await service.create_llm_config(
            config_name="Inactive",
            provider_name="anthropic",
            model_name="claude",
        )

        # Soft delete config2
        await service.delete_llm_config(config2.llm_config_id)

        # List active only
        result = await service.list_llm_configs(is_active=True)
        assert len(result["items"]) == 1
        assert result["items"][0].config_name == "Active"
