"""
Unit tests for ConfigService (DD-F004 Phase 2).

Tests configuration storage, retrieval, and type conversion.
"""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.config_service import (
    ConfigService,
    get_config_value,
    set_config_value,
    get_all_config,
)
from app.models.podforger_config import PodforgerConfig


class TestConfigService:
    """Test suite for ConfigService"""

    @pytest.fixture
    async def service(self, db_session: AsyncSession):
        """Create service instance with db session"""
        return ConfigService(db_session)

    @pytest.fixture
    async def seed_config(self, db_session: AsyncSession):
        """Seed test configuration values"""
        configs = [
            PodforgerConfig(
                module="global",
                config_key="test_integer",
                config_value="42",
                value_type="integer"
            ),
            PodforgerConfig(
                module="global",
                config_key="test_string",
                config_value="hello",
                value_type="string"
            ),
            PodforgerConfig(
                module="global",
                config_key="test_boolean",
                config_value="true",
                value_type="boolean"
            ),
            PodforgerConfig(
                module="global",
                config_key="test_json",
                config_value='["item1", "item2"]',
                value_type="json"
            ),
        ]
        for config in configs:
            db_session.add(config)
        await db_session.commit()

    @pytest.mark.asyncio
    async def test_get_config_value_integer(self, service, seed_config):
        """Should retrieve integer config value"""
        value = await service.get_config_value("global", "test_integer", 0)

        assert value == 42
        assert isinstance(value, int)

    @pytest.mark.asyncio
    async def test_get_config_value_string(self, service, seed_config):
        """Should retrieve string config value"""
        value = await service.get_config_value("global", "test_string", "")

        assert value == "hello"
        assert isinstance(value, str)

    @pytest.mark.asyncio
    async def test_get_config_value_boolean(self, service, seed_config):
        """Should retrieve boolean config value"""
        value = await service.get_config_value("global", "test_boolean", False)

        assert value is True
        assert isinstance(value, bool)

    @pytest.mark.asyncio
    async def test_get_config_value_json(self, service, seed_config):
        """Should retrieve and parse JSON config value"""
        value = await service.get_config_value("global", "test_json", [])

        assert value == ["item1", "item2"]
        assert isinstance(value, list)

    @pytest.mark.asyncio
    async def test_get_config_value_missing_returns_default(self, service):
        """Should return default when config key not found"""
        value = await service.get_config_value("global", "nonexistent", 999)

        assert value == 999

    @pytest.mark.asyncio
    async def test_set_config_value_new(self, service, db_session):
        """Should create new config value"""
        await service.set_config_value(
            module="test_module",
            config_key="new_key",
            config_value="new_value",
            value_type="string"
        )

        # Verify created
        value = await service.get_config_value("test_module", "new_key", None)
        assert value == "new_value"

    @pytest.mark.asyncio
    async def test_set_config_value_update_existing(self, service, seed_config):
        """Should update existing config value"""
        # Update existing integer
        await service.set_config_value(
            module="global",
            config_key="test_integer",
            config_value="100",
            value_type="integer"
        )

        # Verify updated
        value = await service.get_config_value("global", "test_integer", 0)
        assert value == 100

    @pytest.mark.asyncio
    async def test_get_all_config_by_module(self, service, seed_config):
        """Should retrieve all config for a module"""
        configs = await service.get_all_config(module="global")

        assert len(configs) >= 4
        config_keys = [c.config_key for c in configs]
        assert "test_integer" in config_keys
        assert "test_string" in config_keys

    @pytest.mark.asyncio
    async def test_delete_config_value(self, service, seed_config):
        """Should delete config value"""
        await service.delete_config_value("global", "test_string")

        # Verify deleted
        value = await service.get_config_value("global", "test_string", None)
        assert value is None

    @pytest.mark.asyncio
    async def test_config_value_type_conversion(self, service, db_session):
        """Should handle type conversion correctly"""
        # Float
        await service.set_config_value("test", "float_val", "3.14", "float")
        float_val = await service.get_config_value("test", "float_val", 0.0)
        assert float_val == 3.14
        assert isinstance(float_val, float)

        # Boolean variations
        await service.set_config_value("test", "bool_val", "1", "boolean")
        bool_val = await service.get_config_value("test", "bool_val", False)
        assert bool_val is True

        await service.set_config_value("test", "bool_val2", "yes", "boolean")
        bool_val2 = await service.get_config_value("test", "bool_val2", False)
        assert bool_val2 is True


class TestStandaloneConfigFunctions:
    """Test standalone config functions"""

    @pytest.mark.asyncio
    async def test_get_config_value_function(self, db_session: AsyncSession):
        """Should work with standalone function"""
        # Seed config
        config = PodforgerConfig(
            module="global",
            config_key="standalone_test",
            config_value="42",
            value_type="integer"
        )
        db_session.add(config)
        await db_session.commit()

        # Retrieve using standalone function
        value = await get_config_value(db_session, "global", "standalone_test", 0)
        assert value == 42

    @pytest.mark.asyncio
    async def test_set_config_value_function(self, db_session: AsyncSession):
        """Should set config using standalone function"""
        await set_config_value(
            db_session,
            module="test",
            config_key="func_test",
            config_value="test_value",
            value_type="string"
        )

        # Verify
        value = await get_config_value(db_session, "test", "func_test", None)
        assert value == "test_value"

    @pytest.mark.asyncio
    async def test_get_all_config_function(self, db_session: AsyncSession):
        """Should get all config using standalone function"""
        # Seed multiple configs
        for i in range(3):
            config = PodforgerConfig(
                module="test_module",
                config_key=f"key_{i}",
                config_value=str(i),
                value_type="integer"
            )
            db_session.add(config)
        await db_session.commit()

        # Retrieve all
        configs = await get_all_config(db_session, module="test_module")
        assert len(configs) == 3


class TestConfigCaching:
    """Test configuration caching behavior"""

    @pytest.mark.asyncio
    async def test_config_cache_performance(self, service, seed_config):
        """Should cache frequently accessed config values"""
        # First access (cache miss)
        value1 = await service.get_config_value("global", "test_integer", 0)

        # Second access (should be from cache)
        value2 = await service.get_config_value("global", "test_integer", 0)

        assert value1 == value2 == 42

    @pytest.mark.asyncio
    async def test_cache_invalidation_on_update(self, service, seed_config):
        """Should invalidate cache when config is updated"""
        # Get initial value (cache it)
        value1 = await service.get_config_value("global", "test_integer", 0)
        assert value1 == 42

        # Update value
        await service.set_config_value("global", "test_integer", "100", "integer")

        # Get updated value (cache should be invalidated)
        value2 = await service.get_config_value("global", "test_integer", 0)
        assert value2 == 100


class TestConfigValidation:
    """Test configuration validation"""

    @pytest.mark.asyncio
    async def test_validate_json_config(self, service):
        """Should validate JSON config values"""
        # Valid JSON
        await service.set_config_value("test", "valid_json", '{"key": "value"}', "json")

        # Invalid JSON should raise
        with pytest.raises(ValueError, match="Invalid JSON"):
            await service.set_config_value("test", "invalid_json", "{not valid json}", "json")

    @pytest.mark.asyncio
    async def test_validate_integer_config(self, service):
        """Should validate integer config values"""
        # Valid integer
        await service.set_config_value("test", "valid_int", "123", "integer")

        # Invalid integer should raise
        with pytest.raises(ValueError, match="Invalid integer"):
            await service.set_config_value("test", "invalid_int", "not_a_number", "integer")

    @pytest.mark.asyncio
    async def test_validate_float_config(self, service):
        """Should validate float config values"""
        # Valid float
        await service.set_config_value("test", "valid_float", "3.14", "float")

        # Invalid float should raise
        with pytest.raises(ValueError, match="Invalid float"):
            await service.set_config_value("test", "invalid_float", "not_a_float", "float")
