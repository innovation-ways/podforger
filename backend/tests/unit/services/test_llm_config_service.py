"""
Unit tests for LLM Configuration Service.

Pure unit tests using mocked database - NO real database access.
Tests business logic, validation, and error handling in isolation.
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, Mock
from sqlalchemy.exc import IntegrityError

from app.services.llm_config_service import LLMConfigService
from app.models.llm import LLMConfiguration


# ============================================================================
# Test Fixtures
# ============================================================================


@pytest.fixture
def mock_db_session():
    """Mock database session for unit tests."""
    session = AsyncMock()
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.refresh = AsyncMock()
    session.execute = AsyncMock()
    return session


@pytest.fixture
def llm_config_factory():
    """Factory for creating test LLM configurations."""
    def _create_config(**kwargs):
        defaults = {
            "llm_config_id": 1,
            "config_name": "Test Config",
            "provider_name": "openai",
            "model_name": "gpt-4",
            "api_endpoint": None,
            "api_key_env_var": "OPENAI_API_KEY",
            "temperature": 0.3,
            "max_tokens": 2500,
            "additional_parameters": {},
            "usage_context": "default",
            "is_default_for_context": False,
            "priority": 1,
            "cost_per_1k_input_tokens": 0.0,
            "cost_per_1k_output_tokens": 0.0,
            "is_active": True,
            "created_date": datetime.now(timezone.utc),
            "updated_date": None,
        }
        defaults.update(kwargs)

        # Create mock object with attributes
        config = Mock(spec=LLMConfiguration)
        for key, value in defaults.items():
            setattr(config, key, value)

        return config

    return _create_config


# ============================================================================
# Test Create LLM Configuration
# ============================================================================


class TestCreateLLMConfig:
    """Tests for create_llm_config method."""

    @pytest.mark.asyncio
    async def test_create_llm_config_success_openai(self, mock_db_session):
        """Test successful creation of OpenAI configuration."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        # Mock the session.add to capture the config
        created_config = None
        def capture_config(config):
            nonlocal created_config
            created_config = config
            config.llm_config_id = 1  # Simulate DB auto-increment

        mock_db_session.add.side_effect = capture_config

        # Act
        result = await service.create_llm_config(
            config_name="OpenAI GPT-4",
            provider_name="openai",
            model_name="gpt-4-turbo",
            api_key_env_var="OPENAI_API_KEY",
            temperature=0.5,
            max_tokens=3000,
            usage_context="classification",
            is_default_for_context=True,
            priority=1,
            cost_per_1k_input_tokens=0.01,
            cost_per_1k_output_tokens=0.03,
        )

        # Assert
        assert result.config_name == "OpenAI GPT-4"
        assert result.provider_name == "openai"
        assert result.model_name == "gpt-4-turbo"
        assert result.temperature == 0.5
        assert result.max_tokens == 3000
        assert result.usage_context == "classification"
        assert result.is_default_for_context is True
        assert result.priority == 1
        assert result.is_active is True
        assert result.cost_per_1k_input_tokens == 0.01
        assert result.cost_per_1k_output_tokens == 0.03

        mock_db_session.add.assert_called_once()
        mock_db_session.commit.assert_called_once()
        mock_db_session.refresh.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_llm_config_success_ollama(self, mock_db_session):
        """Test successful creation of Ollama configuration."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        created_config = None
        def capture_config(config):
            nonlocal created_config
            created_config = config
            config.llm_config_id = 2

        mock_db_session.add.side_effect = capture_config

        # Act
        result = await service.create_llm_config(
            config_name="Ollama Llama3",
            provider_name="ollama",
            model_name="llama3:8b",
            api_endpoint="http://localhost:11434",
            temperature=0.3,
            max_tokens=2500,
            usage_context="topic_generation",
        )

        # Assert
        assert result.provider_name == "ollama"
        assert result.model_name == "llama3:8b"
        assert result.api_endpoint == "http://localhost:11434"
        assert result.usage_context == "topic_generation"

    @pytest.mark.asyncio
    async def test_create_llm_config_success_anthropic(self, mock_db_session):
        """Test successful creation of Anthropic configuration."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        created_config = None
        def capture_config(config):
            nonlocal created_config
            created_config = config
            config.llm_config_id = 3

        mock_db_session.add.side_effect = capture_config

        # Act
        result = await service.create_llm_config(
            config_name="Claude Opus",
            provider_name="anthropic",
            model_name="claude-opus-4",
            api_key_env_var="ANTHROPIC_API_KEY",
            usage_context="script_generation",
            cost_per_1k_input_tokens=0.015,
            cost_per_1k_output_tokens=0.075,
        )

        # Assert
        assert result.provider_name == "anthropic"
        assert result.model_name == "claude-opus-4"
        assert result.api_key_env_var == "ANTHROPIC_API_KEY"

    @pytest.mark.asyncio
    async def test_create_llm_config_with_additional_parameters(self, mock_db_session):
        """Test creation with additional parameters."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        created_config = None
        def capture_config(config):
            nonlocal created_config
            created_config = config
            config.llm_config_id = 4

        mock_db_session.add.side_effect = capture_config

        # Act
        additional_params = {"top_p": 0.9, "frequency_penalty": 0.5}
        result = await service.create_llm_config(
            config_name="Custom Config",
            provider_name="openai",
            model_name="gpt-4",
            additional_parameters=additional_params,
        )

        # Assert
        assert result.additional_parameters == additional_params


# ============================================================================
# Test Validation Logic
# ============================================================================


class TestCreateValidation:
    """Tests for validation logic in create_llm_config."""

    @pytest.mark.asyncio
    async def test_create_invalid_provider(self, mock_db_session):
        """Test creation with invalid provider raises ValueError."""
        service = LLMConfigService(mock_db_session)

        with pytest.raises(ValueError, match="Invalid provider"):
            await service.create_llm_config(
                config_name="Bad Provider",
                provider_name="invalid_provider",
                model_name="some-model",
            )

        # Should not attempt to add to session
        mock_db_session.add.assert_not_called()

    @pytest.mark.asyncio
    async def test_create_invalid_usage_context(self, mock_db_session):
        """Test creation with invalid usage context raises ValueError."""
        service = LLMConfigService(mock_db_session)

        with pytest.raises(ValueError, match="Invalid usage_context"):
            await service.create_llm_config(
                config_name="Bad Context",
                provider_name="openai",
                model_name="gpt-4",
                usage_context="invalid_context",
            )

        mock_db_session.add.assert_not_called()

    @pytest.mark.asyncio
    async def test_create_temperature_too_low(self, mock_db_session):
        """Test creation with temperature < 0.0 raises ValueError."""
        service = LLMConfigService(mock_db_session)

        with pytest.raises(ValueError, match="Temperature must be between 0.0 and 2.0"):
            await service.create_llm_config(
                config_name="Bad Temp Low",
                provider_name="openai",
                model_name="gpt-4",
                temperature=-0.1,
            )

    @pytest.mark.asyncio
    async def test_create_temperature_too_high(self, mock_db_session):
        """Test creation with temperature > 2.0 raises ValueError."""
        service = LLMConfigService(mock_db_session)

        with pytest.raises(ValueError, match="Temperature must be between 0.0 and 2.0"):
            await service.create_llm_config(
                config_name="Bad Temp High",
                provider_name="openai",
                model_name="gpt-4",
                temperature=2.1,
            )

    @pytest.mark.asyncio
    async def test_create_temperature_boundary_values(self, mock_db_session):
        """Test creation with boundary temperature values (0.0 and 2.0)."""
        service = LLMConfigService(mock_db_session)

        created_config = None
        def capture_config(config):
            nonlocal created_config
            created_config = config
            config.llm_config_id = 1

        mock_db_session.add.side_effect = capture_config

        # Test temperature = 0.0 (valid)
        result = await service.create_llm_config(
            config_name="Temp Zero",
            provider_name="openai",
            model_name="gpt-4",
            temperature=0.0,
        )
        assert result.temperature == 0.0

        # Reset mock
        mock_db_session.reset_mock()
        mock_db_session.add.side_effect = capture_config

        # Test temperature = 2.0 (valid)
        result = await service.create_llm_config(
            config_name="Temp Two",
            provider_name="openai",
            model_name="gpt-4",
            temperature=2.0,
        )
        assert result.temperature == 2.0

    @pytest.mark.asyncio
    async def test_create_max_tokens_too_low(self, mock_db_session):
        """Test creation with max_tokens < 1 raises ValueError."""
        service = LLMConfigService(mock_db_session)

        with pytest.raises(ValueError, match="max_tokens must be between 1 and 100000"):
            await service.create_llm_config(
                config_name="Bad Tokens",
                provider_name="openai",
                model_name="gpt-4",
                max_tokens=0,
            )

    @pytest.mark.asyncio
    async def test_create_max_tokens_too_high(self, mock_db_session):
        """Test creation with max_tokens > 100000 raises ValueError."""
        service = LLMConfigService(mock_db_session)

        with pytest.raises(ValueError, match="max_tokens must be between 1 and 100000"):
            await service.create_llm_config(
                config_name="Bad Tokens High",
                provider_name="openai",
                model_name="gpt-4",
                max_tokens=100001,
            )

    @pytest.mark.asyncio
    async def test_create_max_tokens_boundary_values(self, mock_db_session):
        """Test creation with boundary max_tokens values (1 and 100000)."""
        service = LLMConfigService(mock_db_session)

        created_config = None
        def capture_config(config):
            nonlocal created_config
            created_config = config
            config.llm_config_id = 1

        mock_db_session.add.side_effect = capture_config

        # Test max_tokens = 1 (valid)
        result = await service.create_llm_config(
            config_name="Min Tokens",
            provider_name="openai",
            model_name="gpt-4",
            max_tokens=1,
        )
        assert result.max_tokens == 1

        # Reset mock
        mock_db_session.reset_mock()
        mock_db_session.add.side_effect = capture_config

        # Test max_tokens = 100000 (valid)
        result = await service.create_llm_config(
            config_name="Max Tokens",
            provider_name="openai",
            model_name="gpt-4",
            max_tokens=100000,
        )
        assert result.max_tokens == 100000

    @pytest.mark.asyncio
    async def test_create_priority_zero(self, mock_db_session):
        """Test creation with priority = 0 raises ValueError."""
        service = LLMConfigService(mock_db_session)

        with pytest.raises(ValueError, match="Priority must be >= 1"):
            await service.create_llm_config(
                config_name="Bad Priority",
                provider_name="openai",
                model_name="gpt-4",
                priority=0,
            )

    @pytest.mark.asyncio
    async def test_create_priority_negative(self, mock_db_session):
        """Test creation with negative priority raises ValueError."""
        service = LLMConfigService(mock_db_session)

        with pytest.raises(ValueError, match="Priority must be >= 1"):
            await service.create_llm_config(
                config_name="Negative Priority",
                provider_name="openai",
                model_name="gpt-4",
                priority=-5,
            )

    @pytest.mark.asyncio
    async def test_create_priority_boundary_value(self, mock_db_session):
        """Test creation with priority = 1 (minimum valid)."""
        service = LLMConfigService(mock_db_session)

        created_config = None
        def capture_config(config):
            nonlocal created_config
            created_config = config
            config.llm_config_id = 1

        mock_db_session.add.side_effect = capture_config

        result = await service.create_llm_config(
            config_name="Priority One",
            provider_name="openai",
            model_name="gpt-4",
            priority=1,
        )
        assert result.priority == 1


# ============================================================================
# Test Duplicate Default Constraint
# ============================================================================


class TestDuplicateDefaultConstraint:
    """Tests for duplicate default configuration constraint."""

    @pytest.mark.asyncio
    async def test_create_duplicate_default_raises_error(self, mock_db_session, llm_config_factory):
        """Test that creating duplicate default for same context raises ValueError."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        # Simulate IntegrityError on commit (duplicate default constraint)
        mock_db_session.commit.side_effect = IntegrityError(
            "duplicate key",
            "params",
            "orig",
            connection_invalidated=False
        )

        # Mock get_default_for_context to return existing default
        existing_default = llm_config_factory(
            config_name="Existing Default",
            usage_context="classification",
            is_default_for_context=True
        )

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = existing_default
        mock_db_session.execute.return_value = mock_result

        # Make the IntegrityError message contain the constraint name
        error = IntegrityError(
            "duplicate key value violates unique constraint \"idx_llm_config_unique_default\"",
            "params",
            "orig",
            connection_invalidated=False
        )
        mock_db_session.commit.side_effect = error

        # Act & Assert
        with pytest.raises(ValueError, match="default.*already exists.*classification.*Existing Default"):
            await service.create_llm_config(
                config_name="New Default",
                provider_name="openai",
                model_name="gpt-4",
                usage_context="classification",
                is_default_for_context=True,
            )

        mock_db_session.rollback.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_other_integrity_error_raised(self, mock_db_session):
        """Test that non-duplicate-default IntegrityErrors are re-raised."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        # Simulate different IntegrityError (e.g., unique config_name violation)
        error = IntegrityError(
            "duplicate key value violates unique constraint \"llm_configurations_config_name_key\"",
            "params",
            "orig",
            connection_invalidated=False
        )
        mock_db_session.commit.side_effect = error

        # Act & Assert
        with pytest.raises(ValueError, match="Database constraint violation"):
            await service.create_llm_config(
                config_name="Duplicate Name",
                provider_name="openai",
                model_name="gpt-4",
            )

        mock_db_session.rollback.assert_called_once()


# ============================================================================
# Test Get LLM Configuration
# ============================================================================


class TestGetLLMConfig:
    """Tests for get_llm_config method."""

    @pytest.mark.asyncio
    async def test_get_llm_config_found(self, mock_db_session, llm_config_factory):
        """Test retrieving existing config by ID."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory(llm_config_id=42, config_name="Test Config")

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.get_llm_config(42)

        # Assert
        assert result is not None
        assert result.llm_config_id == 42
        assert result.config_name == "Test Config"
        mock_db_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_llm_config_not_found(self, mock_db_session):
        """Test retrieving non-existent config returns None."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.get_llm_config(99999)

        # Assert
        assert result is None


# ============================================================================
# Test Get Configs By Context
# ============================================================================


class TestGetConfigsByContext:
    """Tests for get_configs_by_context method."""

    @pytest.mark.asyncio
    async def test_get_configs_by_context_ordered_by_priority(
        self, mock_db_session, llm_config_factory
    ):
        """Test configs returned in priority order (1=highest)."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        configs = [
            llm_config_factory(priority=1, config_name="Priority 1"),
            llm_config_factory(priority=2, config_name="Priority 2"),
            llm_config_factory(priority=3, config_name="Priority 3"),
        ]

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalars.return_value.all.return_value = configs
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.get_configs_by_context("classification")

        # Assert
        assert len(result) == 3
        assert result[0].priority == 1
        assert result[1].priority == 2
        assert result[2].priority == 3

    @pytest.mark.asyncio
    async def test_get_configs_by_context_filters_active(
        self, mock_db_session, llm_config_factory
    ):
        """Test that is_active filter works correctly."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        active_configs = [
            llm_config_factory(is_active=True, config_name="Active 1"),
            llm_config_factory(is_active=True, config_name="Active 2"),
        ]

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalars.return_value.all.return_value = active_configs
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.get_configs_by_context("classification", is_active=True)

        # Assert
        assert len(result) == 2
        assert all(c.is_active for c in result)

    @pytest.mark.asyncio
    async def test_get_configs_by_context_empty_result(self, mock_db_session):
        """Test empty list returned when no configs found."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalars.return_value.all.return_value = []
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.get_configs_by_context("nonexistent_context")

        # Assert
        assert result == []


# ============================================================================
# Test Get Default For Context
# ============================================================================


class TestGetDefaultForContext:
    """Tests for get_default_for_context method."""

    @pytest.mark.asyncio
    async def test_get_default_for_context_found(
        self, mock_db_session, llm_config_factory
    ):
        """Test retrieving default config for context."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        default_config = llm_config_factory(
            config_name="Default Config",
            usage_context="classification",
            is_default_for_context=True,
            is_active=True,
        )

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = default_config
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.get_default_for_context("classification")

        # Assert
        assert result is not None
        assert result.is_default_for_context is True
        assert result.usage_context == "classification"

    @pytest.mark.asyncio
    async def test_get_default_for_context_not_found(self, mock_db_session):
        """Test None returned when no default exists for context."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.get_default_for_context("nonexistent_context")

        # Assert
        assert result is None


# ============================================================================
# Test Update LLM Configuration
# ============================================================================


class TestUpdateLLMConfig:
    """Tests for update_llm_config method."""

    @pytest.mark.asyncio
    async def test_update_config_name(self, mock_db_session, llm_config_factory):
        """Test updating config name."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory(
            llm_config_id=1,
            config_name="Original Name"
        )

        # Mock get_llm_config - scalar_one_or_none is NOT async
        mock_result = Mock()  # NOT AsyncMock
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.update_llm_config(1, config_name="Updated Name")

        # Assert
        assert result.config_name == "Updated Name"
        assert result.updated_date is not None
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_provider_name(self, mock_db_session, llm_config_factory):
        """Test updating provider name."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory(provider_name="openai")

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.update_llm_config(1, provider_name="anthropic")

        # Assert
        assert result.provider_name == "anthropic"

    @pytest.mark.asyncio
    async def test_update_invalid_provider_raises_error(
        self, mock_db_session, llm_config_factory
    ):
        """Test updating to invalid provider raises ValueError."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory()

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid provider"):
            await service.update_llm_config(1, provider_name="invalid_provider")

    @pytest.mark.asyncio
    async def test_update_temperature(self, mock_db_session, llm_config_factory):
        """Test updating temperature."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory(temperature=0.3)

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.update_llm_config(1, temperature=0.7)

        # Assert
        assert result.temperature == 0.7

    @pytest.mark.asyncio
    async def test_update_invalid_temperature_raises_error(
        self, mock_db_session, llm_config_factory
    ):
        """Test updating to invalid temperature raises ValueError."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory()

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Temperature must be between 0.0 and 2.0"):
            await service.update_llm_config(1, temperature=3.0)

    @pytest.mark.asyncio
    async def test_update_max_tokens(self, mock_db_session, llm_config_factory):
        """Test updating max_tokens."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory(max_tokens=2500)

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.update_llm_config(1, max_tokens=4000)

        # Assert
        assert result.max_tokens == 4000

    @pytest.mark.asyncio
    async def test_update_invalid_max_tokens_raises_error(
        self, mock_db_session, llm_config_factory
    ):
        """Test updating to invalid max_tokens raises ValueError."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory()

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="max_tokens must be between 1 and 100000"):
            await service.update_llm_config(1, max_tokens=0)

    @pytest.mark.asyncio
    async def test_update_usage_context(self, mock_db_session, llm_config_factory):
        """Test updating usage context."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory(usage_context="classification")

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.update_llm_config(1, usage_context="topic_generation")

        # Assert
        assert result.usage_context == "topic_generation"

    @pytest.mark.asyncio
    async def test_update_invalid_usage_context_raises_error(
        self, mock_db_session, llm_config_factory
    ):
        """Test updating to invalid usage context raises ValueError."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory()

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid usage_context"):
            await service.update_llm_config(1, usage_context="invalid_context")

    @pytest.mark.asyncio
    async def test_update_priority(self, mock_db_session, llm_config_factory):
        """Test updating priority."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory(priority=1)

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.update_llm_config(1, priority=5)

        # Assert
        assert result.priority == 5

    @pytest.mark.asyncio
    async def test_update_invalid_priority_raises_error(
        self, mock_db_session, llm_config_factory
    ):
        """Test updating to invalid priority raises ValueError."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory()

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Priority must be >= 1"):
            await service.update_llm_config(1, priority=0)

    @pytest.mark.asyncio
    async def test_update_nonexistent_config_raises_error(self, mock_db_session):
        """Test updating non-existent config raises ValueError."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="not found"):
            await service.update_llm_config(99999, config_name="New Name")

    @pytest.mark.asyncio
    async def test_update_duplicate_default_raises_error(
        self, mock_db_session, llm_config_factory
    ):
        """Test updating to duplicate default raises ValueError."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory(
            usage_context="classification",
            is_default_for_context=False
        )

        # Mock get_llm_config
        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Simulate IntegrityError on commit
        error = IntegrityError(
            "duplicate key value violates unique constraint \"idx_llm_config_unique_default\"",
            "params",
            "orig",
            connection_invalidated=False
        )
        mock_db_session.commit.side_effect = error

        # Act & Assert
        with pytest.raises(ValueError, match="default.*already exists.*classification"):
            await service.update_llm_config(1, is_default_for_context=True)

        mock_db_session.rollback.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_multiple_fields(self, mock_db_session, llm_config_factory):
        """Test updating multiple fields at once."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory(
            config_name="Original",
            temperature=0.3,
            max_tokens=2500,
            priority=1
        )

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act
        result = await service.update_llm_config(
            1,
            config_name="Updated",
            temperature=0.7,
            max_tokens=4000,
            priority=2
        )

        # Assert
        assert result.config_name == "Updated"
        assert result.temperature == 0.7
        assert result.max_tokens == 4000
        assert result.priority == 2


# ============================================================================
# Test Delete LLM Configuration
# ============================================================================


class TestDeleteLLMConfig:
    """Tests for delete_llm_config method (soft delete)."""

    @pytest.mark.asyncio
    async def test_delete_sets_inactive(self, mock_db_session, llm_config_factory):
        """Test delete sets is_active to False."""
        # Arrange
        service = LLMConfigService(mock_db_session)
        config = llm_config_factory(is_active=True)

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = config
        mock_db_session.execute.return_value = mock_result

        # Act
        await service.delete_llm_config(1)

        # Assert
        assert config.is_active is False
        assert config.updated_date is not None
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_nonexistent_config_raises_error(self, mock_db_session):
        """Test deleting non-existent config raises ValueError."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        mock_result = Mock()  # scalar_one_or_none is NOT async
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="not found"):
            await service.delete_llm_config(99999)


# ============================================================================
# Test List LLM Configurations
# ============================================================================


class TestListLLMConfigs:
    """Tests for list_llm_configs method with pagination and filtering."""

    @pytest.mark.asyncio
    async def test_list_configs_pagination(self, mock_db_session, llm_config_factory):
        """Test listing with pagination."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        configs = [llm_config_factory(config_name=f"Config {i}") for i in range(10)]

        # Mock count query
        mock_count_result = Mock()  # scalar is NOT async
        mock_count_result.scalar.return_value = 25

        # Mock items query
        mock_items_result = Mock()  # scalars().all() are NOT async
        mock_items_result.scalars.return_value.all.return_value = configs

        # Setup execute to return different results based on call order
        mock_db_session.execute.side_effect = [mock_count_result, mock_items_result]

        # Act
        result = await service.list_llm_configs(page=1, page_size=10)

        # Assert
        assert len(result["items"]) == 10
        assert result["total_count"] == 25
        assert result["page"] == 1
        assert result["page_size"] == 10

    @pytest.mark.asyncio
    async def test_list_filter_by_active_status(
        self, mock_db_session, llm_config_factory
    ):
        """Test filtering by is_active status."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        active_configs = [
            llm_config_factory(config_name=f"Active {i}", is_active=True)
            for i in range(3)
        ]

        mock_count_result = Mock()  # scalar is NOT async
        mock_count_result.scalar.return_value = 3

        mock_items_result = Mock()  # scalars().all() are NOT async
        mock_items_result.scalars.return_value.all.return_value = active_configs

        mock_db_session.execute.side_effect = [mock_count_result, mock_items_result]

        # Act
        result = await service.list_llm_configs(is_active=True)

        # Assert
        assert len(result["items"]) == 3
        assert all(c.is_active for c in result["items"])

    @pytest.mark.asyncio
    async def test_list_filter_by_provider(self, mock_db_session, llm_config_factory):
        """Test filtering by provider name."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        openai_configs = [
            llm_config_factory(provider_name="openai", config_name=f"OpenAI {i}")
            for i in range(2)
        ]

        mock_count_result = Mock()  # scalar is NOT async
        mock_count_result.scalar.return_value = 2

        mock_items_result = Mock()  # scalars().all() are NOT async
        mock_items_result.scalars.return_value.all.return_value = openai_configs

        mock_db_session.execute.side_effect = [mock_count_result, mock_items_result]

        # Act
        result = await service.list_llm_configs(provider_name="openai")

        # Assert
        assert len(result["items"]) == 2
        assert all(c.provider_name == "openai" for c in result["items"])

    @pytest.mark.asyncio
    async def test_list_filter_invalid_provider_raises_error(self, mock_db_session):
        """Test filtering with invalid provider raises ValueError."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid provider"):
            await service.list_llm_configs(provider_name="invalid_provider")

    @pytest.mark.asyncio
    async def test_list_filter_by_usage_context(
        self, mock_db_session, llm_config_factory
    ):
        """Test filtering by usage context."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        classification_configs = [
            llm_config_factory(
                usage_context="classification",
                config_name=f"Classification {i}"
            )
            for i in range(3)
        ]

        mock_count_result = Mock()  # scalar is NOT async
        mock_count_result.scalar.return_value = 3

        mock_items_result = Mock()  # scalars().all() are NOT async
        mock_items_result.scalars.return_value.all.return_value = classification_configs

        mock_db_session.execute.side_effect = [mock_count_result, mock_items_result]

        # Act
        result = await service.list_llm_configs(usage_context="classification")

        # Assert
        assert len(result["items"]) == 3
        assert all(c.usage_context == "classification" for c in result["items"])

    @pytest.mark.asyncio
    async def test_list_filter_invalid_usage_context_raises_error(self, mock_db_session):
        """Test filtering with invalid usage context raises ValueError."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid usage_context"):
            await service.list_llm_configs(usage_context="invalid_context")

    @pytest.mark.asyncio
    async def test_list_multiple_filters(self, mock_db_session, llm_config_factory):
        """Test listing with multiple filters combined."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        configs = [
            llm_config_factory(
                provider_name="openai",
                usage_context="classification",
                is_active=True,
                config_name="OpenAI Classification Active"
            )
        ]

        mock_count_result = Mock()  # scalar is NOT async
        mock_count_result.scalar.return_value = 1

        mock_items_result = Mock()  # scalars().all() are NOT async
        mock_items_result.scalars.return_value.all.return_value = configs

        mock_db_session.execute.side_effect = [mock_count_result, mock_items_result]

        # Act
        result = await service.list_llm_configs(
            provider_name="openai",
            usage_context="classification",
            is_active=True
        )

        # Assert
        assert len(result["items"]) == 1
        assert result["items"][0].provider_name == "openai"
        assert result["items"][0].usage_context == "classification"
        assert result["items"][0].is_active is True

    @pytest.mark.asyncio
    async def test_list_empty_result(self, mock_db_session):
        """Test listing returns empty list when no configs match."""
        # Arrange
        service = LLMConfigService(mock_db_session)

        mock_count_result = Mock()  # scalar is NOT async
        mock_count_result.scalar.return_value = 0

        mock_items_result = Mock()  # scalars().all() are NOT async
        mock_items_result.scalars.return_value.all.return_value = []

        mock_db_session.execute.side_effect = [mock_count_result, mock_items_result]

        # Act
        result = await service.list_llm_configs()

        # Assert
        assert result["items"] == []
        assert result["total_count"] == 0


# ============================================================================
# Test Service Constants
# ============================================================================


class TestServiceConstants:
    """Tests for service class constants."""

    def test_valid_providers_constant(self):
        """Test VALID_PROVIDERS contains expected providers."""
        assert LLMConfigService.VALID_PROVIDERS == {"openai", "anthropic", "ollama"}

    def test_valid_contexts_constant(self):
        """Test VALID_CONTEXTS contains expected contexts."""
        expected_contexts = {
            "classification",
            "topic_generation",
            "script_generation",
            "content_extraction",
            "default",
        }
        assert LLMConfigService.VALID_CONTEXTS == expected_contexts
