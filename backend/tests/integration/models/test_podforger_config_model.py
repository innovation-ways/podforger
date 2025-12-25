"""
Unit tests for PodforgerConfig model (DD-F004 Phase 1).

Tests configuration storage and retrieval.
"""
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.podforger_config import PodforgerConfig
from tests.utils.factories import TestDataFactory


class TestPodforgerConfigModel:
    """Test suite for PodforgerConfig model"""

    @pytest.mark.asyncio
    async def test_create_config_entry(self, db_session: AsyncSession):
        """Should create a new configuration entry"""
        config = PodforgerConfig(
            module="global",
            config_key="test_key",
            config_value="test_value",
            value_type="string",
            description="Test configuration",
            is_editable=True
        )
        db_session.add(config)
        await db_session.commit()
        await db_session.refresh(config)

        assert config.config_id is not None
        assert config.module == "global"
        assert config.config_key == "test_key"
        assert config.config_value == "test_value"
        assert config.value_type == "string"
        assert config.is_editable is True

    @pytest.mark.asyncio
    async def test_unique_constraint_module_key(self, db_session: AsyncSession):
        """Should enforce unique constraint on (module, config_key)"""
        # Create first config
        config1 = PodforgerConfig(
            module="global",
            config_key="duplicate_key",
            config_value="value1",
            value_type="string"
        )
        db_session.add(config1)
        await db_session.commit()

        # Try to create duplicate
        config2 = PodforgerConfig(
            module="global",
            config_key="duplicate_key",  # Same module + key
            config_value="value2",
            value_type="string"
        )
        db_session.add(config2)

        with pytest.raises(Exception):  # Should raise IntegrityError
            await db_session.flush()  # Use flush() to trigger constraint check

    @pytest.mark.asyncio
    async def test_query_by_module_and_key(self, db_session: AsyncSession):
        """Should query configuration by module and key"""
        # Create test config
        config = PodforgerConfig(
            module="episodes",
            config_key="max_duration",
            config_value="60",
            value_type="integer"
        )
        db_session.add(config)
        await db_session.commit()

        # Query it back
        result = await db_session.execute(
            select(PodforgerConfig).where(
                PodforgerConfig.module == "episodes",
                PodforgerConfig.config_key == "max_duration"
            )
        )
        found_config = result.scalar_one_or_none()

        assert found_config is not None
        assert found_config.config_value == "60"
        assert found_config.value_type == "integer"

    @pytest.mark.asyncio
    async def test_default_values(self, db_session: AsyncSession):
        """Should apply default values correctly"""
        config = PodforgerConfig(
            module="test",
            config_key="test",
            config_value="value",
            value_type="string"
        )
        db_session.add(config)
        await db_session.commit()
        await db_session.refresh(config)

        # Default: is_editable = True
        assert config.is_editable is True
        # Timestamps should be set
        assert config.created_date is not None
        assert config.updated_date is not None

    @pytest.mark.asyncio
    async def test_repr_method(self, db_session: AsyncSession):
        """Should have a readable string representation"""
        config = PodforgerConfig(
            module="global",
            config_key="test_key",
            config_value="test_value",
            value_type="string"
        )

        repr_str = repr(config)
        assert "PodforgerConfig" in repr_str
        assert "global" in repr_str
        assert "test_key" in repr_str
