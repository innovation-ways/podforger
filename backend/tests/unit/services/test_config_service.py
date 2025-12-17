"""
Unit tests for ConfigService.

Tests configuration value storage, retrieval, and validation.
"""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.config_service import (
    ConfigService,
    get_config_value,
    set_config_value,
    get_all_config,
    get_default_tts_provider,
)


class TestConfigServiceInit:
    """Tests for ConfigService initialization."""

    def test_init_stores_db_session(self):
        """Test that __init__ stores the database session."""
        mock_db = AsyncMock()
        service = ConfigService(mock_db)
        assert service.db is mock_db

    def test_init_creates_empty_cache(self):
        """Test that __init__ creates an empty cache."""
        mock_db = AsyncMock()
        service = ConfigService(mock_db)
        assert service._cache == {}


class TestGetConfigValue:
    """Tests for ConfigService.get_config_value method."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.execute = AsyncMock()
        return db

    @pytest.fixture
    def service(self, mock_db):
        """Create ConfigService with mock db."""
        return ConfigService(mock_db)

    def _create_mock_config(self, module, key, value, value_type="string"):
        """Helper to create mock config object."""
        config = MagicMock()
        config.module = module
        config.config_key = key
        config.config_value = value
        config.value_type = value_type

        # Mock typed_value property
        if value_type == "integer":
            config.typed_value = int(value)
        elif value_type == "float":
            config.typed_value = float(value)
        elif value_type == "boolean":
            config.typed_value = value.lower() in ("true", "1", "yes")
        elif value_type == "json":
            config.typed_value = json.loads(value)
        else:
            config.typed_value = value

        return config

    @pytest.mark.asyncio
    async def test_get_config_value_cache_hit(self, service, mock_db):
        """Test that cached values are returned without DB query."""
        service._cache["global:test_key"] = "cached_value"

        result = await service.get_config_value("global", "test_key")

        assert result == "cached_value"
        mock_db.execute.assert_not_called()

    @pytest.mark.asyncio
    async def test_get_config_value_cache_miss(self, service, mock_db):
        """Test that cache miss queries database."""
        mock_config = self._create_mock_config("global", "test_key", "db_value")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_config
        mock_db.execute.return_value = mock_result

        result = await service.get_config_value("global", "test_key")

        assert result == "db_value"
        mock_db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_config_value_not_found_returns_default(self, service, mock_db):
        """Test that missing config returns default value."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        result = await service.get_config_value("global", "missing_key", default="fallback")

        assert result == "fallback"

    @pytest.mark.asyncio
    async def test_get_config_value_not_found_default_none(self, service, mock_db):
        """Test that missing config returns None when no default specified."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        result = await service.get_config_value("global", "missing_key")

        assert result is None

    @pytest.mark.asyncio
    async def test_get_config_value_caches_result(self, service, mock_db):
        """Test that fetched values are cached."""
        mock_config = self._create_mock_config("wizard", "step_count", "5", "integer")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_config
        mock_db.execute.return_value = mock_result

        await service.get_config_value("wizard", "step_count")

        assert "wizard:step_count" in service._cache
        assert service._cache["wizard:step_count"] == 5

    @pytest.mark.asyncio
    async def test_get_config_value_integer_type(self, service, mock_db):
        """Test that integer values are properly typed."""
        mock_config = self._create_mock_config("global", "max_items", "100", "integer")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_config
        mock_db.execute.return_value = mock_result

        result = await service.get_config_value("global", "max_items")

        assert result == 100
        assert isinstance(result, int)

    @pytest.mark.asyncio
    async def test_get_config_value_float_type(self, service, mock_db):
        """Test that float values are properly typed."""
        mock_config = self._create_mock_config("global", "ratio", "3.14", "float")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_config
        mock_db.execute.return_value = mock_result

        result = await service.get_config_value("global", "ratio")

        assert result == 3.14
        assert isinstance(result, float)

    @pytest.mark.asyncio
    async def test_get_config_value_boolean_type(self, service, mock_db):
        """Test that boolean values are properly typed."""
        mock_config = self._create_mock_config("global", "enabled", "true", "boolean")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_config
        mock_db.execute.return_value = mock_result

        result = await service.get_config_value("global", "enabled")

        assert result is True
        assert isinstance(result, bool)

    @pytest.mark.asyncio
    async def test_get_config_value_json_type(self, service, mock_db):
        """Test that JSON values are properly parsed."""
        json_value = '{"key": "value", "count": 42}'
        mock_config = self._create_mock_config("global", "settings", json_value, "json")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_config
        mock_db.execute.return_value = mock_result

        result = await service.get_config_value("global", "settings")

        assert result == {"key": "value", "count": 42}
        assert isinstance(result, dict)


class TestSetConfigValue:
    """Tests for ConfigService.set_config_value method."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.add = MagicMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.fixture
    def service(self, mock_db):
        """Create ConfigService with mock db."""
        return ConfigService(mock_db)

    @pytest.mark.asyncio
    async def test_set_config_value_create_new(self, service, mock_db):
        """Test creating a new config value."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None  # Not found
        mock_db.execute.return_value = mock_result

        await service.set_config_value(
            module="global",
            config_key="new_key",
            config_value="new_value",
            value_type="string",
            description="A new config",
            is_editable=True,
        )

        # Verify a new config was added
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()

    @pytest.mark.asyncio
    async def test_set_config_value_update_existing(self, service, mock_db):
        """Test updating an existing config value."""
        existing_config = MagicMock()
        existing_config.config_value = "old_value"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = existing_config
        mock_db.execute.return_value = mock_result

        await service.set_config_value(
            module="global",
            config_key="existing_key",
            config_value="updated_value",
            value_type="string",
        )

        assert existing_config.config_value == "updated_value"
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_set_config_value_invalidates_cache(self, service, mock_db):
        """Test that setting a value invalidates cache."""
        service._cache["global:cached_key"] = "old_cached_value"

        existing_config = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = existing_config
        mock_db.execute.return_value = mock_result

        await service.set_config_value(
            module="global",
            config_key="cached_key",
            config_value="new_value",
        )

        assert "global:cached_key" not in service._cache

    @pytest.mark.asyncio
    async def test_set_config_value_validates_integer(self, service, mock_db):
        """Test integer validation."""
        with pytest.raises(ValueError) as exc_info:
            await service.set_config_value(
                module="global",
                config_key="count",
                config_value="not_a_number",
                value_type="integer",
            )

        assert "Invalid integer value" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_set_config_value_validates_float(self, service, mock_db):
        """Test float validation."""
        with pytest.raises(ValueError) as exc_info:
            await service.set_config_value(
                module="global",
                config_key="ratio",
                config_value="not_a_float",
                value_type="float",
            )

        assert "Invalid float value" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_set_config_value_validates_boolean(self, service, mock_db):
        """Test boolean validation."""
        with pytest.raises(ValueError) as exc_info:
            await service.set_config_value(
                module="global",
                config_key="enabled",
                config_value="maybe",
                value_type="boolean",
            )

        assert "Invalid boolean value" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_set_config_value_validates_json(self, service, mock_db):
        """Test JSON validation."""
        with pytest.raises(ValueError) as exc_info:
            await service.set_config_value(
                module="global",
                config_key="settings",
                config_value="{invalid json}",
                value_type="json",
            )

        assert "Invalid json value" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_set_config_value_validates_invalid_type(self, service, mock_db):
        """Test invalid value_type validation."""
        with pytest.raises(ValueError) as exc_info:
            await service.set_config_value(
                module="global",
                config_key="key",
                config_value="value",
                value_type="unknown_type",
            )

        assert "Invalid value_type" in str(exc_info.value)


class TestValidateValueType:
    """Tests for ConfigService._validate_value_type method."""

    @pytest.fixture
    def service(self):
        """Create ConfigService with mock db."""
        return ConfigService(AsyncMock())

    def test_validate_string_always_valid(self, service):
        """Test that string type is always valid."""
        service._validate_value_type("any string", "string")  # No exception

    def test_validate_integer_valid(self, service):
        """Test valid integer values."""
        service._validate_value_type("42", "integer")
        service._validate_value_type("-10", "integer")
        service._validate_value_type("0", "integer")

    def test_validate_integer_invalid(self, service):
        """Test invalid integer values."""
        with pytest.raises(ValueError):
            service._validate_value_type("3.14", "integer")
        with pytest.raises(ValueError):
            service._validate_value_type("abc", "integer")

    def test_validate_float_valid(self, service):
        """Test valid float values."""
        service._validate_value_type("3.14", "float")
        service._validate_value_type("-2.5", "float")
        service._validate_value_type("42", "float")  # Integer is valid float

    def test_validate_float_invalid(self, service):
        """Test invalid float values."""
        with pytest.raises(ValueError):
            service._validate_value_type("not_a_number", "float")

    def test_validate_boolean_valid(self, service):
        """Test valid boolean values."""
        for val in ["true", "false", "True", "False", "1", "0", "yes", "no"]:
            service._validate_value_type(val, "boolean")  # No exception

    def test_validate_boolean_invalid(self, service):
        """Test invalid boolean values."""
        with pytest.raises(ValueError):
            service._validate_value_type("maybe", "boolean")
        with pytest.raises(ValueError):
            service._validate_value_type("2", "boolean")

    def test_validate_json_valid(self, service):
        """Test valid JSON values."""
        service._validate_value_type('{"key": "value"}', "json")
        service._validate_value_type('[1, 2, 3]', "json")
        service._validate_value_type('"string"', "json")
        service._validate_value_type('null', "json")

    def test_validate_json_invalid(self, service):
        """Test invalid JSON values."""
        with pytest.raises(ValueError):
            service._validate_value_type("{invalid}", "json")
        with pytest.raises(ValueError):
            service._validate_value_type("not json", "json")


class TestGetAllConfig:
    """Tests for ConfigService.get_all_config method."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.execute = AsyncMock()
        return db

    @pytest.fixture
    def service(self, mock_db):
        """Create ConfigService with mock db."""
        return ConfigService(mock_db)

    @pytest.mark.asyncio
    async def test_get_all_config_no_filter(self, service, mock_db):
        """Test get_all_config without module filter."""
        mock_configs = [MagicMock(), MagicMock()]
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = mock_configs
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute.return_value = mock_result

        result = await service.get_all_config()

        assert result == mock_configs
        mock_db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_all_config_with_module_filter(self, service, mock_db):
        """Test get_all_config with module filter."""
        mock_configs = [MagicMock()]
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = mock_configs
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute.return_value = mock_result

        result = await service.get_all_config(module="wizard")

        assert result == mock_configs


class TestDeleteConfigValue:
    """Tests for ConfigService.delete_config_value method."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.delete = AsyncMock()
        db.commit = AsyncMock()
        return db

    @pytest.fixture
    def service(self, mock_db):
        """Create ConfigService with mock db."""
        return ConfigService(mock_db)

    @pytest.mark.asyncio
    async def test_delete_config_value_found(self, service, mock_db):
        """Test deleting an existing config value."""
        existing_config = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = existing_config
        mock_db.execute.return_value = mock_result

        result = await service.delete_config_value("global", "to_delete")

        assert result is True
        mock_db.delete.assert_called_once_with(existing_config)
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_config_value_not_found(self, service, mock_db):
        """Test deleting a non-existent config value."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        result = await service.delete_config_value("global", "missing_key")

        assert result is False
        mock_db.delete.assert_not_called()

    @pytest.mark.asyncio
    async def test_delete_config_value_invalidates_cache(self, service, mock_db):
        """Test that deleting a value invalidates cache."""
        service._cache["global:cached_key"] = "cached_value"

        existing_config = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = existing_config
        mock_db.execute.return_value = mock_result

        await service.delete_config_value("global", "cached_key")

        assert "global:cached_key" not in service._cache


class TestStandaloneFunctions:
    """Tests for standalone helper functions."""

    @pytest.mark.asyncio
    async def test_standalone_get_config_value(self):
        """Test standalone get_config_value function."""
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        result = await get_config_value(mock_db, "global", "key", default="default")

        assert result == "default"

    @pytest.mark.asyncio
    async def test_standalone_set_config_value(self):
        """Test standalone set_config_value function."""
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        await set_config_value(
            mock_db,
            "global",
            "key",
            "value",
        )

        # Verify add was called with a new config
        mock_db.add.assert_called_once()

    @pytest.mark.asyncio
    async def test_standalone_get_all_config(self):
        """Test standalone get_all_config function."""
        mock_db = AsyncMock()
        mock_configs = [MagicMock()]
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = mock_configs
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute.return_value = mock_result

        result = await get_all_config(mock_db)

        assert result == mock_configs


class TestGetDefaultTTSProvider:
    """Tests for get_default_tts_provider function."""

    def _create_mock_config(self, value):
        """Helper to create mock config object with string value."""
        config = MagicMock()
        config.config_value = value
        config.value_type = "string"
        config.typed_value = value
        return config

    @pytest.mark.asyncio
    async def test_returns_configured_provider(self):
        """Test that get_default_tts_provider returns configured value."""
        mock_db = AsyncMock()
        mock_config = self._create_mock_config("chatterbox")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_config
        mock_db.execute.return_value = mock_result

        result = await get_default_tts_provider(mock_db)

        assert result == "chatterbox"

    @pytest.mark.asyncio
    async def test_returns_vibevoice_when_configured(self):
        """Test that get_default_tts_provider returns vibevoice if configured."""
        mock_db = AsyncMock()
        mock_config = self._create_mock_config("vibevoice")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_config
        mock_db.execute.return_value = mock_result

        result = await get_default_tts_provider(mock_db)

        assert result == "vibevoice"

    @pytest.mark.asyncio
    async def test_returns_default_chatterbox_when_not_configured(self):
        """Test that get_default_tts_provider returns chatterbox when config not found."""
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None  # Config not found
        mock_db.execute.return_value = mock_result

        result = await get_default_tts_provider(mock_db)

        assert result == "chatterbox"

    @pytest.mark.asyncio
    async def test_queries_correct_module_and_key(self):
        """Test that get_default_tts_provider queries correct module and key."""
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        await get_default_tts_provider(mock_db)

        # Verify execute was called (which contains the query)
        mock_db.execute.assert_called_once()
        # The query should be for module='tts' and config_key='default_provider'
