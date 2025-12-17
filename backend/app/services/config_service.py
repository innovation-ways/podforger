"""
Configuration Service (DD-F004 Phase 2).

Manages PodForger configuration storage and retrieval.
"""

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.podforger_config import PodforgerConfig


class ConfigService:
    """Service for managing configuration values"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self._cache = {}

    async def get_config_value(
        self,
        module: str,
        config_key: str,
        default: Any = None
    ) -> Any:
        """
        Get configuration value with type conversion.

        Args:
            module: Configuration module (e.g., 'global', 'wizard')
            config_key: Configuration key
            default: Default value if not found

        Returns:
            Configuration value converted to appropriate type
        """
        # Check cache first
        cache_key = f"{module}:{config_key}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        # Query database
        result = await self.db.execute(
            select(PodforgerConfig).where(
                PodforgerConfig.module == module,
                PodforgerConfig.config_key == config_key
            )
        )
        config = result.scalar_one_or_none()

        if config is None:
            return default

        # Get typed value
        typed_value = config.typed_value

        # Cache it
        self._cache[cache_key] = typed_value

        return typed_value

    async def set_config_value(
        self,
        module: str,
        config_key: str,
        config_value: str,
        value_type: str = "string",
        description: str | None = None,
        is_editable: bool = True
    ) -> PodforgerConfig:
        """
        Set configuration value (create or update).

        Args:
            module: Configuration module
            config_key: Configuration key
            config_value: Configuration value as string
            value_type: Type ('string', 'integer', 'float', 'boolean', 'json')
            description: Optional description
            is_editable: Whether value is editable

        Returns:
            PodforgerConfig instance

        Raises:
            ValueError: If value cannot be converted to specified type
        """
        # Validate value can be converted to type
        self._validate_value_type(config_value, value_type)

        # Check if exists
        result = await self.db.execute(
            select(PodforgerConfig).where(
                PodforgerConfig.module == module,
                PodforgerConfig.config_key == config_key
            )
        )
        config = result.scalar_one_or_none()

        if config:
            # Update existing
            config.config_value = config_value
            config.value_type = value_type
            if description:
                config.description = description
            config.is_editable = is_editable
        else:
            # Create new
            config = PodforgerConfig(
                module=module,
                config_key=config_key,
                config_value=config_value,
                value_type=value_type,
                description=description,
                is_editable=is_editable
            )
            self.db.add(config)

        await self.db.commit()
        await self.db.refresh(config)

        # Invalidate cache
        cache_key = f"{module}:{config_key}"
        if cache_key in self._cache:
            del self._cache[cache_key]

        return config

    async def get_all_config(self, module: str | None = None) -> list[PodforgerConfig]:
        """
        Get all configuration values.

        Args:
            module: Optional module filter

        Returns:
            List of PodforgerConfig instances
        """
        query = select(PodforgerConfig)

        if module:
            query = query.where(PodforgerConfig.module == module)

        query = query.order_by(PodforgerConfig.module, PodforgerConfig.config_key)

        result = await self.db.execute(query)
        return result.scalars().all()

    async def delete_config_value(self, module: str, config_key: str) -> bool:
        """
        Delete configuration value.

        Args:
            module: Configuration module
            config_key: Configuration key

        Returns:
            True if deleted, False if not found
        """
        result = await self.db.execute(
            select(PodforgerConfig).where(
                PodforgerConfig.module == module,
                PodforgerConfig.config_key == config_key
            )
        )
        config = result.scalar_one_or_none()

        if not config:
            return False

        await self.db.delete(config)
        await self.db.commit()

        # Invalidate cache
        cache_key = f"{module}:{config_key}"
        if cache_key in self._cache:
            del self._cache[cache_key]

        return True

    def _validate_value_type(self, value: str, value_type: str) -> None:
        """
        Validate value can be converted to specified type.

        Raises:
            ValueError: If validation fails
        """
        try:
            if value_type == "integer":
                int(value)
            elif value_type == "float":
                float(value)
            elif value_type == "boolean":
                # Boolean accepts: true/false, 1/0, yes/no
                if value.lower() not in ("true", "false", "1", "0", "yes", "no"):
                    raise ValueError("Invalid boolean value")
            elif value_type == "json":
                json.loads(value)
            elif value_type == "string":
                pass  # Always valid
            else:
                raise ValueError(f"Invalid value_type: {value_type}")
        except (ValueError, json.JSONDecodeError) as e:
            raise ValueError(f"Invalid {value_type} value '{value}': {str(e)}")


# Standalone helper functions
async def get_config_value(
    db: AsyncSession,
    module: str,
    config_key: str,
    default: Any = None
) -> Any:
    """
    Standalone function to get config value.

    Args:
        db: Database session
        module: Configuration module
        config_key: Configuration key
        default: Default value if not found

    Returns:
        Configuration value
    """
    service = ConfigService(db)
    return await service.get_config_value(module, config_key, default)


async def set_config_value(
    db: AsyncSession,
    module: str,
    config_key: str,
    config_value: str,
    value_type: str = "string",
    description: str | None = None,
    is_editable: bool = True
) -> PodforgerConfig:
    """
    Standalone function to set config value.

    Args:
        db: Database session
        module: Configuration module
        config_key: Configuration key
        config_value: Configuration value as string
        value_type: Type ('string', 'integer', 'float', 'boolean', 'json')
        description: Optional description
        is_editable: Whether value is editable

    Returns:
        PodforgerConfig instance
    """
    service = ConfigService(db)
    return await service.set_config_value(
        module, config_key, config_value, value_type, description, is_editable
    )


async def get_all_config(
    db: AsyncSession,
    module: str | None = None
) -> list[PodforgerConfig]:
    """
    Standalone function to get all config values.

    Args:
        db: Database session
        module: Optional module filter

    Returns:
        List of PodforgerConfig instances
    """
    service = ConfigService(db)
    return await service.get_all_config(module)


async def get_default_tts_provider(db: AsyncSession) -> str:
    """
    Get the default TTS provider from configuration.

    Reads from podforger_config table where module='tts' and config_key='default_provider'.
    Falls back to 'chatterbox' if not configured.

    Args:
        db: Database session

    Returns:
        Default TTS provider name (e.g., 'chatterbox', 'vibevoice')
    """
    return await get_config_value(db, "tts", "default_provider", "chatterbox")
