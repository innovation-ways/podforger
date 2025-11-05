# Design Document: LLM Configuration Management API

**Document ID**: `DD-10-LLM-Configuration-Management-API`
**Task/Issue ID**: `1.8.3`
**Author**: AI Agent
**Created**: 2025-10-25
**Last Updated**: 2025-10-25
**Status**: `COMPLETE`

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1 | 2025-10-25 | AI Agent | Initial stub created |
| 1.0 | 2025-10-25 | AI Agent | Complete design specification |

---

## Tasks Covered

This design document covers the following Phase 1 tasks:

| Task ID | Task Name | Complexity |
|---------|-----------|------------|
| 1.8.3 | LLM Configuration CRUD | M |

**Total Complexity**: Medium (M)
**Priority**: 🟢 MEDIUM (admin features)
**Estimated Time**: 18 hours

---

## 1. Overview and Context

### 1.1 Purpose

The LLM Configuration Management API provides admin endpoints for managing multi-provider LLM configurations with context-specific assignments, priority-based fallback logic, and cost tracking.

### 1.2 Background

PodForger uses LLMs for multiple purposes:
- **Classification**: Article relevance assessment
- **Topic Generation**: Discovering topics from articles
- **Script Generation**: Creating episode scripts
- **Content Extraction**: Extracting full article content

Each usage context may require different LLM configurations (provider, model, parameters). The system supports:
- **Multiple Providers**: Ollama (self-hosted), OpenAI, Anthropic
- **Context Assignment**: Different models for different tasks
- **Priority Fallback**: If primary model fails, try secondary
- **Cost Tracking**: Monitor EUR costs per 1K tokens
- **Global Defaults**: System-wide default configurations

### 1.3 Scope

**In Scope**:
- LLM configuration CRUD operations
- Multi-provider support (Ollama, OpenAI, Anthropic)
- Usage context assignment (classification, topic_generation, script_generation, content_extraction)
- Priority-based fallback configuration
- Cost tracking per configuration
- Default configuration per context
- Active/inactive status management
- Validation (provider, model, temperature, max_tokens)
- Pagination and filtering

**Out of Scope**:
- Actual LLM API calls (handled by DD-05 Classification System)
- Langfuse integration (DD-05)
- Prompt management (future enhancement)
- Token usage reporting (future enhancement)

### 1.4 Success Criteria

- Admins can manage LLM configurations via REST API
- Support for 3 providers (Ollama, OpenAI, Anthropic)
- Context-specific configuration assignment
- Priority-based fallback logic validated
- One default per context enforced
- Cost tracking per configuration
- 80%+ test coverage
- Complete TDD implementation

---

## 2. Goals and Success Criteria

### 2.1 Business Goals

1. **Multi-Provider Flexibility**: Support self-hosted (Ollama) and cloud (OpenAI, Anthropic) LLMs
2. **Cost Control**: Track and optimize LLM costs per usage context
3. **Reliability**: Priority-based fallback if primary LLM fails
4. **Configurability**: Admin-managed LLM settings without code changes

### 2.2 Technical Goals

1. **CRUD Operations**: Complete create, read, update, delete for LLM configs
2. **Validation**: Provider-specific parameter validation
3. **Context Assignment**: Assign configs to specific usage contexts
4. **Priority Logic**: Support 1-N priority levels per context
5. **Default Enforcement**: One default per context via database constraint
6. **Cost Tracking**: EUR costs per 1K input/output tokens

### 2.3 Success Metrics

- 100% CRUD operations implemented
- 3 providers supported (Ollama, OpenAI, Anthropic)
- Priority fallback logic validated
- Default enforcement via unique constraint
- 18 test cases passing (80%+ coverage)
- < 100ms API response time

---

## 3. Database Schema Validation

### 3.1 Existing Schema

From `docs/db_datamodel.md`, the `llm_configurations` table already exists:

```sql
CREATE TABLE llm_configurations (
    llm_config_id INTEGER PRIMARY KEY,
    config_name VARCHAR(100) NOT NULL UNIQUE,
    provider_name VARCHAR(50) NOT NULL,  -- openai, anthropic, ollama
    model_name VARCHAR(100) NOT NULL,
    api_endpoint VARCHAR(255) NULL,       -- For Ollama
    api_key_env_var VARCHAR(100) NULL,    -- Env var name
    temperature FLOAT NOT NULL DEFAULT 0.3,
    max_tokens INTEGER NOT NULL DEFAULT 2500,
    additional_parameters JSONB NULL,
    usage_context VARCHAR(100) NOT NULL DEFAULT 'default',
    is_default_for_context BOOLEAN NOT NULL DEFAULT false,
    priority INTEGER NOT NULL DEFAULT 1,
    cost_per_1k_input_tokens FLOAT NOT NULL DEFAULT 0.0,
    cost_per_1k_output_tokens FLOAT NOT NULL DEFAULT 0.0,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_date TIMESTAMP WITH TIME ZONE NULL
);

-- Indexes
CREATE UNIQUE INDEX ON llm_configurations (config_name);
CREATE INDEX ON llm_configurations (provider_name, is_active);
CREATE INDEX ON llm_configurations (usage_context, is_active, priority);
CREATE UNIQUE INDEX ON llm_configurations (usage_context)
    WHERE is_default_for_context = true AND is_active = true;

-- Constraints
CHECK (priority >= 1);
```

**Usage Contexts**:
- `classification` - Article relevance classification
- `topic_generation` - Topic discovery from articles
- `script_generation` - Episode script generation
- `content_extraction` - Full article content extraction
- `default` - General-purpose LLM usage

### 3.2 Schema Validation

✅ **No migrations required** - Schema is complete and supports all requirements:
- Multi-provider support (provider_name field)
- Context assignment (usage_context field)
- Priority fallback (priority field with index)
- Default enforcement (unique constraint on usage_context where is_default_for_context=true)
- Cost tracking (cost_per_1k_input_tokens, cost_per_1k_output_tokens)
- Active status (is_active field)

---

## 4. Test-First Design (TDD)

### 4.1 TDD Approach

Following strict TDD methodology:
1. Write all tests FIRST (Phase 2)
2. Run tests → FAIL (expected)
3. Implement service layer (Phase 3)
4. Run tests → PASS
5. Implement API layer (Phase 4)
6. Run tests → PASS
7. Refactor and verify coverage

### 4.2 Test Specifications

**LLM Configuration Service Tests** (18 tests):

```python
# tests/unit/services/test_llm_config_service.py

import pytest
from backend.services.llm_config_service import LLMConfigService

class TestLLMConfigCreation:
    @pytest.mark.asyncio
    async def test_create_llm_config_openai(self, db_session):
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
            cost_per_1k_output_tokens=0.03
        )

        assert config.config_name == "OpenAI GPT-4 Classification"
        assert config.provider_name == "openai"
        assert config.model_name == "gpt-4-turbo-preview"
        assert config.usage_context == "classification"
        assert config.is_default_for_context is True
        assert config.priority == 1
        assert config.is_active is True

    @pytest.mark.asyncio
    async def test_create_llm_config_ollama(self, db_session):
        """Test creating Ollama LLM configuration with custom endpoint"""
        service = LLMConfigService(db_session)

        config = await service.create_llm_config(
            config_name="Ollama Llama3 Local",
            provider_name="ollama",
            model_name="llama3:8b",
            api_endpoint="http://localhost:11434",
            temperature=0.5,
            max_tokens=3000,
            usage_context="topic_generation",
            priority=2
        )

        assert config.provider_name == "ollama"
        assert config.api_endpoint == "http://localhost:11434"
        assert config.api_key_env_var is None  # Ollama doesn't need API key

    @pytest.mark.asyncio
    async def test_create_llm_config_anthropic(self, db_session):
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
            cost_per_1k_output_tokens=0.075
        )

        assert config.provider_name == "anthropic"
        assert config.model_name == "claude-opus-4-20250514"

class TestLLMConfigValidation:
    @pytest.mark.asyncio
    async def test_create_invalid_provider(self, db_session):
        """Test creating config with invalid provider"""
        service = LLMConfigService(db_session)

        with pytest.raises(ValueError, match="Invalid provider"):
            await service.create_llm_config(
                config_name="Invalid Provider",
                provider_name="invalid_provider",
                model_name="some-model"
            )

    @pytest.mark.asyncio
    async def test_create_invalid_temperature(self, db_session):
        """Test creating config with invalid temperature"""
        service = LLMConfigService(db_session)

        with pytest.raises(ValueError, match="Temperature must be between 0.0 and 2.0"):
            await service.create_llm_config(
                config_name="Bad Temp",
                provider_name="openai",
                model_name="gpt-4",
                temperature=3.0  # Invalid
            )

    @pytest.mark.asyncio
    async def test_create_invalid_max_tokens(self, db_session):
        """Test creating config with invalid max_tokens"""
        service = LLMConfigService(db_session)

        with pytest.raises(ValueError, match="max_tokens must be between 1 and 100000"):
            await service.create_llm_config(
                config_name="Bad Tokens",
                provider_name="openai",
                model_name="gpt-4",
                max_tokens=0  # Invalid
            )

    @pytest.mark.asyncio
    async def test_create_invalid_priority(self, db_session):
        """Test creating config with invalid priority"""
        service = LLMConfigService(db_session)

        with pytest.raises(ValueError, match="Priority must be >= 1"):
            await service.create_llm_config(
                config_name="Bad Priority",
                provider_name="openai",
                model_name="gpt-4",
                priority=0  # Invalid
            )

    @pytest.mark.asyncio
    async def test_duplicate_default_per_context(self, db_session):
        """Test that only one default per context is allowed"""
        service = LLMConfigService(db_session)

        # Create first default for classification
        await service.create_llm_config(
            config_name="Default 1",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="classification",
            is_default_for_context=True
        )

        # Try to create second default for same context (should fail)
        with pytest.raises(ValueError, match="already exists.*default"):
            await service.create_llm_config(
                config_name="Default 2",
                provider_name="anthropic",
                model_name="claude-opus",
                usage_context="classification",
                is_default_for_context=True
            )

class TestLLMConfigRetrieval:
    @pytest.mark.asyncio
    async def test_get_llm_config(self, db_session):
        """Test retrieving LLM config by ID"""
        service = LLMConfigService(db_session)

        created = await service.create_llm_config(
            config_name="Test Config",
            provider_name="openai",
            model_name="gpt-4"
        )

        retrieved = await service.get_llm_config(created.llm_config_id)
        assert retrieved.llm_config_id == created.llm_config_id
        assert retrieved.config_name == "Test Config"

    @pytest.mark.asyncio
    async def test_get_nonexistent_config(self, db_session):
        """Test retrieving non-existent config returns None"""
        service = LLMConfigService(db_session)
        result = await service.get_llm_config(99999)
        assert result is None

    @pytest.mark.asyncio
    async def test_get_configs_by_context(self, db_session):
        """Test retrieving configs by usage context with priority order"""
        service = LLMConfigService(db_session)

        # Create multiple configs for same context
        await service.create_llm_config(
            config_name="Priority 1",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="classification",
            priority=1
        )
        await service.create_llm_config(
            config_name="Priority 2",
            provider_name="anthropic",
            model_name="claude",
            usage_context="classification",
            priority=2
        )

        configs = await service.get_configs_by_context("classification")
        assert len(configs) == 2
        assert configs[0].priority == 1  # Ordered by priority
        assert configs[1].priority == 2

    @pytest.mark.asyncio
    async def test_get_default_for_context(self, db_session):
        """Test retrieving default config for context"""
        service = LLMConfigService(db_session)

        await service.create_llm_config(
            config_name="Non-Default",
            provider_name="openai",
            model_name="gpt-3.5",
            usage_context="classification",
            is_default_for_context=False
        )

        default = await service.create_llm_config(
            config_name="Default",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="classification",
            is_default_for_context=True
        )

        result = await service.get_default_for_context("classification")
        assert result.llm_config_id == default.llm_config_id
        assert result.is_default_for_context is True

class TestLLMConfigUpdate:
    @pytest.mark.asyncio
    async def test_update_llm_config(self, db_session):
        """Test updating LLM config fields"""
        service = LLMConfigService(db_session)

        config = await service.create_llm_config(
            config_name="Original",
            provider_name="openai",
            model_name="gpt-4",
            temperature=0.3
        )

        updated = await service.update_llm_config(
            config.llm_config_id,
            config_name="Updated",
            temperature=0.5,
            max_tokens=3000
        )

        assert updated.config_name == "Updated"
        assert updated.temperature == 0.5
        assert updated.max_tokens == 3000
        assert updated.provider_name == "openai"  # Unchanged

    @pytest.mark.asyncio
    async def test_update_make_default(self, db_session):
        """Test updating config to make it default for context"""
        service = LLMConfigService(db_session)

        config = await service.create_llm_config(
            config_name="Non-Default",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="classification",
            is_default_for_context=False
        )

        updated = await service.update_llm_config(
            config.llm_config_id,
            is_default_for_context=True
        )

        assert updated.is_default_for_context is True

class TestLLMConfigDeletion:
    @pytest.mark.asyncio
    async def test_delete_llm_config_soft(self, db_session):
        """Test soft delete (set is_active=false)"""
        service = LLMConfigService(db_session)

        config = await service.create_llm_config(
            config_name="To Delete",
            provider_name="openai",
            model_name="gpt-4"
        )

        await service.delete_llm_config(config.llm_config_id)

        # Config still exists but is inactive
        deleted = await service.get_llm_config(config.llm_config_id)
        assert deleted.is_active is False

    @pytest.mark.asyncio
    async def test_delete_nonexistent_config(self, db_session):
        """Test deleting non-existent config raises error"""
        service = LLMConfigService(db_session)

        with pytest.raises(ValueError, match="not found"):
            await service.delete_llm_config(99999)

class TestLLMConfigListing:
    @pytest.mark.asyncio
    async def test_list_llm_configs_pagination(self, db_session):
        """Test listing configs with pagination"""
        service = LLMConfigService(db_session)

        # Create 25 configs
        for i in range(25):
            await service.create_llm_config(
                config_name=f"Config {i}",
                provider_name="openai",
                model_name="gpt-4"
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
    async def test_list_filter_by_provider(self, db_session):
        """Test listing configs filtered by provider"""
        service = LLMConfigService(db_session)

        await service.create_llm_config(
            config_name="OpenAI",
            provider_name="openai",
            model_name="gpt-4"
        )
        await service.create_llm_config(
            config_name="Anthropic",
            provider_name="anthropic",
            model_name="claude"
        )

        result = await service.list_llm_configs(provider_name="openai")
        assert len(result["items"]) == 1
        assert result["items"][0].provider_name == "openai"

    @pytest.mark.asyncio
    async def test_list_filter_by_context(self, db_session):
        """Test listing configs filtered by usage context"""
        service = LLMConfigService(db_session)

        await service.create_llm_config(
            config_name="Classification",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="classification"
        )
        await service.create_llm_config(
            config_name="Script Gen",
            provider_name="anthropic",
            model_name="claude",
            usage_context="script_generation"
        )

        result = await service.list_llm_configs(usage_context="classification")
        assert len(result["items"]) == 1
        assert result["items"][0].usage_context == "classification"

    @pytest.mark.asyncio
    async def test_list_filter_active_only(self, db_session):
        """Test listing only active configs"""
        service = LLMConfigService(db_session)

        config1 = await service.create_llm_config(
            config_name="Active",
            provider_name="openai",
            model_name="gpt-4"
        )
        config2 = await service.create_llm_config(
            config_name="Inactive",
            provider_name="anthropic",
            model_name="claude"
        )

        # Soft delete config2
        await service.delete_llm_config(config2.llm_config_id)

        # List active only
        result = await service.list_llm_configs(is_active=True)
        assert len(result["items"]) == 1
        assert result["items"][0].config_name == "Active"
```

**Expected Test Results**:
- Phase 2 (TDD): All 18 tests FAIL (services not implemented)
- Phase 3 (Service): All 18 tests PASS
- Phase 4 (API): Additional integration tests PASS

---

## 5. Detailed Implementation Design

### 5.1 LLM Configuration Service

**File**: `backend/services/llm_config_service.py`

```python
from typing import List, Optional, Dict, Any
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
import structlog

from backend.models import LLMConfiguration

logger = structlog.get_logger()

class LLMConfigService:
    """
    Service for LLM configuration management

    Features:
    - CRUD operations with validation
    - Multi-provider support (openai, anthropic, ollama)
    - Usage context assignment
    - Priority-based fallback
    - Default enforcement (one per context)
    - Cost tracking
    - Soft delete (is_active flag)
    """

    VALID_PROVIDERS = {"openai", "anthropic", "ollama"}
    VALID_CONTEXTS = {
        "classification",
        "topic_generation",
        "script_generation",
        "content_extraction",
        "default"
    }

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_llm_config(
        self,
        config_name: str,
        provider_name: str,
        model_name: str,
        api_endpoint: Optional[str] = None,
        api_key_env_var: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 2500,
        additional_parameters: Optional[dict] = None,
        usage_context: str = "default",
        is_default_for_context: bool = False,
        priority: int = 1,
        cost_per_1k_input_tokens: float = 0.0,
        cost_per_1k_output_tokens: float = 0.0
    ) -> LLMConfiguration:
        """
        Create LLM configuration with validation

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
                config_name=config_name
            )
            raise ValueError(
                f"Invalid provider: {provider_name}. "
                f"Must be one of {self.VALID_PROVIDERS}"
            )

        # Validate usage context
        if usage_context not in self.VALID_CONTEXTS:
            logger.warning(
                "invalid_usage_context",
                usage_context=usage_context,
                config_name=config_name
            )
            raise ValueError(
                f"Invalid usage_context: {usage_context}. "
                f"Must be one of {self.VALID_CONTEXTS}"
            )

        # Validate temperature
        if not (0.0 <= temperature <= 2.0):
            logger.warning(
                "invalid_temperature",
                temperature=temperature,
                config_name=config_name
            )
            raise ValueError("Temperature must be between 0.0 and 2.0")

        # Validate max_tokens
        if not (1 <= max_tokens <= 100000):
            logger.warning(
                "invalid_max_tokens",
                max_tokens=max_tokens,
                config_name=config_name
            )
            raise ValueError("max_tokens must be between 1 and 100000")

        # Validate priority
        if priority < 1:
            logger.warning(
                "invalid_priority",
                priority=priority,
                config_name=config_name
            )
            raise ValueError("Priority must be >= 1")

        # Check if default already exists for this context
        if is_default_for_context:
            existing_default = await self.get_default_for_context(usage_context)
            if existing_default:
                logger.warning(
                    "duplicate_default_for_context",
                    usage_context=usage_context,
                    existing_config=existing_default.config_name,
                    new_config=config_name
                )
                raise ValueError(
                    f"A default configuration already exists for context "
                    f"'{usage_context}': {existing_default.config_name}"
                )

        # Create configuration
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
            is_active=True
        )

        self.session.add(config)
        await self.session.commit()
        await self.session.refresh(config)

        logger.info(
            "llm_config_created",
            llm_config_id=config.llm_config_id,
            config_name=config_name,
            provider_name=provider_name,
            usage_context=usage_context
        )

        return config

    async def get_llm_config(self, llm_config_id: int) -> Optional[LLMConfiguration]:
        """Get LLM configuration by ID"""
        result = await self.session.execute(
            select(LLMConfiguration).where(
                LLMConfiguration.llm_config_id == llm_config_id
            )
        )
        return result.scalar_one_or_none()

    async def get_configs_by_context(
        self,
        usage_context: str,
        is_active: bool = True
    ) -> List[LLMConfiguration]:
        """
        Get all configurations for a usage context, ordered by priority

        Args:
            usage_context: Usage context to filter by
            is_active: Whether to filter by active status

        Returns:
            List of configurations ordered by priority (1=highest)
        """
        query = select(LLMConfiguration).where(
            LLMConfiguration.usage_context == usage_context
        )

        if is_active:
            query = query.where(LLMConfiguration.is_active == True)

        query = query.order_by(LLMConfiguration.priority.asc())

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_default_for_context(
        self,
        usage_context: str
    ) -> Optional[LLMConfiguration]:
        """Get default configuration for a usage context"""
        result = await self.session.execute(
            select(LLMConfiguration).where(
                and_(
                    LLMConfiguration.usage_context == usage_context,
                    LLMConfiguration.is_default_for_context == True,
                    LLMConfiguration.is_active == True
                )
            )
        )
        return result.scalar_one_or_none()

    async def update_llm_config(
        self,
        llm_config_id: int,
        config_name: Optional[str] = None,
        provider_name: Optional[str] = None,
        model_name: Optional[str] = None,
        api_endpoint: Optional[str] = None,
        api_key_env_var: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        additional_parameters: Optional[dict] = None,
        usage_context: Optional[str] = None,
        is_default_for_context: Optional[bool] = None,
        priority: Optional[int] = None,
        cost_per_1k_input_tokens: Optional[float] = None,
        cost_per_1k_output_tokens: Optional[float] = None
    ) -> LLMConfiguration:
        """
        Update LLM configuration with validation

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
                    f"Invalid provider: {provider_name}. "
                    f"Must be one of {self.VALID_PROVIDERS}"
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
            # Check if making this default would violate constraint
            if is_default_for_context:
                existing_default = await self.get_default_for_context(
                    config.usage_context
                )
                if existing_default and existing_default.llm_config_id != llm_config_id:
                    raise ValueError(
                        f"A default configuration already exists for context "
                        f"'{config.usage_context}': {existing_default.config_name}"
                    )
            config.is_default_for_context = is_default_for_context

        if priority is not None:
            if priority < 1:
                raise ValueError("Priority must be >= 1")
            config.priority = priority

        if cost_per_1k_input_tokens is not None:
            config.cost_per_1k_input_tokens = cost_per_1k_input_tokens

        if cost_per_1k_output_tokens is not None:
            config.cost_per_1k_output_tokens = cost_per_1k_output_tokens

        config.updated_date = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(config)

        logger.info("llm_config_updated", llm_config_id=llm_config_id)
        return config

    async def delete_llm_config(self, llm_config_id: int) -> None:
        """
        Soft delete LLM configuration (set is_active=false)

        Raises:
            ValueError: Config not found
        """
        config = await self.get_llm_config(llm_config_id)
        if not config:
            raise ValueError(f"LLM configuration {llm_config_id} not found")

        config.is_active = False
        config.updated_date = datetime.utcnow()
        await self.session.commit()

        logger.info("llm_config_deleted", llm_config_id=llm_config_id)

    async def list_llm_configs(
        self,
        page: int = 1,
        page_size: int = 20,
        is_active: Optional[bool] = None,
        provider_name: Optional[str] = None,
        usage_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        List LLM configurations with pagination and filtering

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
                    f"Invalid provider: {provider_name}. "
                    f"Must be one of {self.VALID_PROVIDERS}"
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
            LLMConfiguration.usage_context.asc(),
            LLMConfiguration.priority.asc()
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
            usage_context=usage_context
        )

        return {
            "items": items,
            "total_count": total_count,
            "page": page,
            "page_size": page_size
        }
```

**Key Features**:
- Provider validation (openai, anthropic, ollama)
- Temperature validation (0.0-2.0)
- Max tokens validation (1-100000)
- Priority validation (>= 1)
- Default enforcement (check before creation/update)
- Context-based retrieval with priority ordering
- Pagination and filtering
- Soft delete pattern

---

## 6. API Design

### 6.1 REST Endpoints

**Base Path**: `/api/v1/llm-configs`

**Authentication**: JWT required for all endpoints
**Authorization**: system_admin and podcast_owner only (403 for viewers)

#### 6.1.1 Create LLM Configuration

```http
POST /api/v1/llm-configs
Content-Type: application/json
Authorization: Bearer {jwt_token}

Request Body:
{
  "config_name": "OpenAI GPT-4 Classification",
  "provider_name": "openai",
  "model_name": "gpt-4-turbo-preview",
  "api_key_env_var": "OPENAI_API_KEY",
  "temperature": 0.3,
  "max_tokens": 2500,
  "additional_parameters": {},
  "usage_context": "classification",
  "is_default_for_context": true,
  "priority": 1,
  "cost_per_1k_input_tokens": 0.01,
  "cost_per_1k_output_tokens": 0.03
}

Response (201 Created):
{
  "llm_config_id": 1,
  "config_name": "OpenAI GPT-4 Classification",
  "provider_name": "openai",
  "model_name": "gpt-4-turbo-preview",
  "api_endpoint": null,
  "api_key_env_var": "OPENAI_API_KEY",
  "temperature": 0.3,
  "max_tokens": 2500,
  "additional_parameters": {},
  "usage_context": "classification",
  "is_default_for_context": true,
  "priority": 1,
  "cost_per_1k_input_tokens": 0.01,
  "cost_per_1k_output_tokens": 0.03,
  "is_active": true,
  "created_date": "2025-10-25T10:00:00Z",
  "updated_date": null
}

Error Responses:
422 Unprocessable Entity - Invalid parameters
403 Forbidden - Not authorized
409 Conflict - Duplicate default for context
```

#### 6.1.2 Get LLM Configuration

```http
GET /api/v1/llm-configs/{llm_config_id}
Authorization: Bearer {jwt_token}

Response (200 OK):
{
  "llm_config_id": 1,
  "config_name": "OpenAI GPT-4 Classification",
  ...
}

Error Responses:
404 Not Found - Config not found
403 Forbidden - Not authorized
```

#### 6.1.3 Update LLM Configuration

```http
PUT /api/v1/llm-configs/{llm_config_id}
Content-Type: application/json
Authorization: Bearer {jwt_token}

Request Body:
{
  "temperature": 0.5,
  "max_tokens": 3000,
  "priority": 2
}

Response (200 OK):
{
  "llm_config_id": 1,
  "config_name": "OpenAI GPT-4 Classification",
  "temperature": 0.5,
  "max_tokens": 3000,
  "priority": 2,
  ...
}

Error Responses:
404 Not Found - Config not found
422 Unprocessable Entity - Invalid parameters
403 Forbidden - Not authorized
```

#### 6.1.4 Delete LLM Configuration

```http
DELETE /api/v1/llm-configs/{llm_config_id}
Authorization: Bearer {jwt_token}

Response (204 No Content)

Error Responses:
404 Not Found - Config not found
403 Forbidden - Not authorized
```

#### 6.1.5 List LLM Configurations

```http
GET /api/v1/llm-configs?page=1&page_size=20&is_active=true&provider_name=openai&usage_context=classification
Authorization: Bearer {jwt_token}

Response (200 OK):
{
  "items": [
    {
      "llm_config_id": 1,
      "config_name": "OpenAI GPT-4 Classification",
      ...
    }
  ],
  "total_count": 15,
  "page": 1,
  "page_size": 20
}

Query Parameters:
- page (default: 1)
- page_size (default: 20)
- is_active (optional: true/false)
- provider_name (optional: openai/anthropic/ollama)
- usage_context (optional: classification/topic_generation/etc.)

Error Responses:
422 Unprocessable Entity - Invalid filter parameters
403 Forbidden - Not authorized
```

#### 6.1.6 Get Configs by Context

```http
GET /api/v1/llm-configs/by-context/{usage_context}?is_active=true
Authorization: Bearer {jwt_token}

Response (200 OK):
{
  "items": [
    {
      "llm_config_id": 1,
      "config_name": "OpenAI GPT-4 Classification",
      "priority": 1,
      ...
    },
    {
      "llm_config_id": 2,
      "config_name": "Claude Opus Fallback",
      "priority": 2,
      ...
    }
  ]
}

Note: Results ordered by priority (1=highest)

Error Responses:
404 Not Found - Invalid usage context
403 Forbidden - Not authorized
```

#### 6.1.7 Get Default for Context

```http
GET /api/v1/llm-configs/default/{usage_context}
Authorization: Bearer {jwt_token}

Response (200 OK):
{
  "llm_config_id": 1,
  "config_name": "OpenAI GPT-4 Classification",
  "is_default_for_context": true,
  ...
}

Error Responses:
404 Not Found - No default for context
403 Forbidden - Not authorized
```

### 6.2 Pydantic Models

```python
from pydantic import BaseModel, Field
from typing import Optional, Dict
from datetime import datetime

class LLMConfigCreate(BaseModel):
    config_name: str = Field(..., min_length=1, max_length=100)
    provider_name: str = Field(..., pattern="^(openai|anthropic|ollama)$")
    model_name: str = Field(..., min_length=1, max_length=100)
    api_endpoint: Optional[str] = Field(None, max_length=255)
    api_key_env_var: Optional[str] = Field(None, max_length=100)
    temperature: float = Field(default=0.3, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2500, ge=1, le=100000)
    additional_parameters: Optional[Dict] = None
    usage_context: str = Field(default="default", max_length=100)
    is_default_for_context: bool = Field(default=False)
    priority: int = Field(default=1, ge=1)
    cost_per_1k_input_tokens: float = Field(default=0.0, ge=0.0)
    cost_per_1k_output_tokens: float = Field(default=0.0, ge=0.0)

class LLMConfigUpdate(BaseModel):
    config_name: Optional[str] = Field(None, min_length=1, max_length=100)
    provider_name: Optional[str] = Field(None, pattern="^(openai|anthropic|ollama)$")
    model_name: Optional[str] = Field(None, min_length=1, max_length=100)
    api_endpoint: Optional[str] = Field(None, max_length=255)
    api_key_env_var: Optional[str] = Field(None, max_length=100)
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(None, ge=1, le=100000)
    additional_parameters: Optional[Dict] = None
    usage_context: Optional[str] = Field(None, max_length=100)
    is_default_for_context: Optional[bool] = None
    priority: Optional[int] = Field(None, ge=1)
    cost_per_1k_input_tokens: Optional[float] = Field(None, ge=0.0)
    cost_per_1k_output_tokens: Optional[float] = Field(None, ge=0.0)

class LLMConfigResponse(BaseModel):
    llm_config_id: int
    config_name: str
    provider_name: str
    model_name: str
    api_endpoint: Optional[str]
    api_key_env_var: Optional[str]
    temperature: float
    max_tokens: int
    additional_parameters: Dict
    usage_context: str
    is_default_for_context: bool
    priority: int
    cost_per_1k_input_tokens: float
    cost_per_1k_output_tokens: float
    is_active: bool
    created_date: datetime
    updated_date: Optional[datetime]

    class Config:
        from_attributes = True

class LLMConfigList(BaseModel):
    items: List[LLMConfigResponse]
    total_count: int
    page: int
    page_size: int
```

---

## 7. Observability & Monitoring

### 7.1 Structured Logging

All service operations log events:
```python
logger.info("llm_config_created", llm_config_id=1, provider_name="openai")
logger.warning("invalid_provider", provider_name="unknown")
logger.error("duplicate_default", usage_context="classification")
```

### 7.2 Prometheus Metrics

```python
from prometheus_client import Counter, Gauge, Histogram

# LLM config operations
llm_config_operations_total = Counter(
    "llm_config_operations_total",
    "Total LLM config operations",
    ["operation"]  # create, update, delete, list
)

# Active configs by provider
llm_configs_active = Gauge(
    "llm_configs_active",
    "Active LLM configurations",
    ["provider_name", "usage_context"]
)

# API response time
llm_config_api_duration_seconds = Histogram(
    "llm_config_api_duration_seconds",
    "LLM config API response time",
    ["endpoint", "method"]
)
```

### 7.3 Health Checks

No specific health checks (database connectivity via DD-01)

---

## 8. AI-First Development Practices

### 8.1 TDD Workflow

1. **Phase 2**: Write all 18 tests FIRST
2. Run tests → FAIL (expected)
3. **Phase 3**: Implement LLMConfigService
4. Run tests → PASS
5. **Phase 4**: Implement API endpoints
6. Run tests → PASS
7. Verify 80%+ coverage

### 8.2 Code Quality Gates

**Stage 1-2 (Automated)**:
- Ruff linting: `ruff check backend/`
- Black formatting: `black --check backend/`
- Pytest: `pytest tests/ -v --cov=backend`
- Coverage: `--cov-report=term-missing` (80%+ required)

**Stage 3 (AI Review)**:
- Architecture: Service layer separation
- Security: Input validation, RBAC enforcement
- Performance: Query optimization, pagination

**Stage 4 (Human Approval)**:
- Risk: Low (admin utility endpoints)
- Approval: Auto-approve

### 8.3 Observability Requirements

- Structured logging (structlog)
- Prometheus metrics (operations, active configs)
- API response time tracking

---

## 9. Dependencies

### 9.1 External Dependencies

- **DD-02**: Authentication & RBAC (JWT, require_role)
- **DD-01**: Database foundation (llm_configurations model)

### 9.2 Python Packages

No new packages required:
- `sqlalchemy` (existing)
- `fastapi` (existing)
- `pydantic` (existing)
- `structlog` (existing)
- `prometheus_client` (existing)

---

## 10. Risks and Mitigation

### 10.1 Risk Assessment

| Risk | Probability | Impact | Severity | Mitigation |
|------|-------------|--------|----------|------------|
| Duplicate defaults for context | Medium | High | 🟡 Medium | Unique constraint + application validation |
| Invalid provider configuration | Medium | Medium | 🟢 Low | Enum validation + tests |
| Cost tracking inaccuracies | Low | Medium | 🟢 Low | Manual admin input, validated in DD-05 |
| Performance with large config lists | Low | Low | 🟢 Low | Pagination + indexes |

### 10.2 Mitigation Strategies

1. **Duplicate Defaults**: Database unique constraint + service layer check
2. **Invalid Configs**: Strict validation with enums and ranges
3. **Cost Tracking**: Admin responsibility, actual costs tracked in DD-05
4. **Performance**: Pagination (20 per page), indexed queries

---

## 11. Testing Strategy

### 11.1 Unit Tests (18 tests)

- **Creation**: 3 tests (OpenAI, Ollama, Anthropic)
- **Validation**: 5 tests (provider, temperature, max_tokens, priority, duplicate default)
- **Retrieval**: 4 tests (by ID, by context, default, nonexistent)
- **Update**: 2 tests (fields, make default)
- **Deletion**: 2 tests (soft delete, nonexistent)
- **Listing**: 4 tests (pagination, filter by provider, filter by context, active only)

### 11.2 Integration Tests

```python
@pytest.mark.asyncio
async def test_llm_config_api_workflow(client, admin_token):
    """Test complete LLM config CRUD workflow"""
    # Create
    response = await client.post(
        "/api/v1/llm-configs",
        json={
            "config_name": "Test Config",
            "provider_name": "openai",
            "model_name": "gpt-4",
            "usage_context": "classification",
            "is_default_for_context": True
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 201
    config_id = response.json()["llm_config_id"]

    # Get
    response = await client.get(
        f"/api/v1/llm-configs/{config_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200

    # Update
    response = await client.put(
        f"/api/v1/llm-configs/{config_id}",
        json={"temperature": 0.5},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    assert response.json()["temperature"] == 0.5

    # Delete
    response = await client.delete(
        f"/api/v1/llm-configs/{config_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 204
```

### 11.3 Coverage Requirements

- **Target**: 80%+ overall coverage
- **Critical paths**: 100% coverage for validation logic
- **Service layer**: 90%+ coverage
- **API layer**: 85%+ coverage

---

## 12. Migration and Rollout

### 12.1 Database Migrations

**No migrations required** - `llm_configurations` table exists from DD-01

### 12.2 Rollout Plan

**Phase 1: Development** (Week 1)
- Implement service layer with TDD
- Implement API endpoints
- Integration tests

**Phase 2: Testing** (Week 1)
- Verify 80%+ coverage
- Security testing (RBAC)
- Performance testing

**Phase 3: Deployment** (Week 2)
- Deploy to staging
- Admin verification
- Production deployment

### 12.3 Rollback Plan

**Rollback Trigger**: Critical bugs, security issues

**Rollback Steps**:
1. Revert API endpoints (remove routes)
2. Keep database schema (no migrations to rollback)
3. Restore previous codebase version

---

## 13. Future Enhancements

### 13.1 Phase 2 Features

1. **Prompt Templates**: Manage LLM prompts via API
2. **Token Usage Reporting**: Aggregate token usage per config
3. **Cost Alerts**: Notify admins when costs exceed thresholds
4. **Model Testing**: Test LLM configs before activation
5. **Batch Configuration**: Import/export configs via JSON

### 13.2 Advanced Features

1. **A/B Testing**: Compare performance of different configs
2. **Auto-Fallback**: Automatic provider switching on failures
3. **Cost Optimization**: Recommend cost-effective configs
4. **Usage Analytics**: Track which configs are most used

---

## 14. Success Metrics

### 14.1 Development Metrics

- ✅ 18 unit tests passing
- ✅ 80%+ code coverage
- ✅ 3 integration tests passing
- ✅ Zero security vulnerabilities

### 14.2 Operational Metrics

- API response time < 100ms (p95)
- Zero downtime during deployment
- 100% CRUD operations functional
- RBAC enforcement (403 for viewers)

### 14.3 Business Metrics

- Admins can manage 3 providers (Ollama, OpenAI, Anthropic)
- Context-specific configs operational
- Priority fallback logic validated
- Cost tracking per config available

---

## 15. Security Considerations

### 15.1 Authentication & Authorization

- **JWT Required**: All endpoints require valid JWT
- **RBAC**: system_admin and podcast_owner only (403 for viewers)
- **Token Validation**: Via DD-02 authentication system

### 15.2 Input Validation

- **Provider**: Enum validation (openai, anthropic, ollama)
- **Temperature**: Range validation (0.0-2.0)
- **Max Tokens**: Range validation (1-100000)
- **Priority**: Minimum value validation (>= 1)
- **Usage Context**: Enum validation (classification, etc.)

### 15.3 Data Protection

- **API Keys**: Store env var names only, not actual keys
- **Soft Delete**: Preserve configs with is_active=false
- **Audit Trail**: created_date and updated_date tracked

### 15.4 Security Testing

```python
@pytest.mark.asyncio
async def test_viewer_cannot_create_llm_config(client, viewer_token):
    """Test that viewers get 403 when trying to create configs"""
    response = await client.post(
        "/api/v1/llm-configs",
        json={
            "config_name": "Test",
            "provider_name": "openai",
            "model_name": "gpt-4"
        },
        headers={"Authorization": f"Bearer {viewer_token}"}
    )
    assert response.status_code == 403
```

---

## 16. Documentation

### 16.1 API Documentation

- OpenAPI/Swagger: Auto-generated from FastAPI
- Endpoint descriptions: Docstrings on all routes
- Request/response examples: Provided in OpenAPI schema

### 16.2 Developer Documentation

- **Service Layer**: Docstrings on all public methods
- **Validation Logic**: Comments explaining constraints
- **Database Schema**: Reference to `docs/db_datamodel.md`

### 16.3 Admin Guide

**Creating LLM Configurations**:
1. Choose provider (openai, anthropic, ollama)
2. Set usage context (classification, topic_generation, etc.)
3. Configure parameters (temperature, max_tokens)
4. Set priority for fallback (1=highest)
5. Mark as default if primary for context
6. Track costs (EUR per 1K tokens)

**Priority-Based Fallback**:
- Priority 1: Primary LLM (tried first)
- Priority 2: Secondary LLM (fallback if primary fails)
- Priority 3+: Additional fallbacks

**Cost Tracking**:
- Input costs: EUR per 1K input tokens
- Output costs: EUR per 1K output tokens
- Actual usage tracked in DD-05 classification system

---

## Appendix A: Example Configurations

### A.1 OpenAI Configuration

```json
{
  "config_name": "OpenAI GPT-4 Classification",
  "provider_name": "openai",
  "model_name": "gpt-4-turbo-preview",
  "api_key_env_var": "OPENAI_API_KEY",
  "temperature": 0.3,
  "max_tokens": 2500,
  "usage_context": "classification",
  "is_default_for_context": true,
  "priority": 1,
  "cost_per_1k_input_tokens": 0.01,
  "cost_per_1k_output_tokens": 0.03
}
```

### A.2 Ollama Configuration

```json
{
  "config_name": "Ollama Llama3 Local",
  "provider_name": "ollama",
  "model_name": "llama3:8b",
  "api_endpoint": "http://localhost:11434",
  "temperature": 0.5,
  "max_tokens": 3000,
  "usage_context": "topic_generation",
  "is_default_for_context": false,
  "priority": 2,
  "cost_per_1k_input_tokens": 0.0,
  "cost_per_1k_output_tokens": 0.0
}
```

### A.3 Anthropic Configuration

```json
{
  "config_name": "Claude Opus Script Generation",
  "provider_name": "anthropic",
  "model_name": "claude-opus-4-20250514",
  "api_key_env_var": "ANTHROPIC_API_KEY",
  "temperature": 0.7,
  "max_tokens": 4096,
  "usage_context": "script_generation",
  "is_default_for_context": true,
  "priority": 1,
  "cost_per_1k_input_tokens": 0.015,
  "cost_per_1k_output_tokens": 0.075
}
```

---

**Document Status**: COMPLETE
**Next Steps**: Create DD-10 implementation prompt, proceed to DD-11 design document
