"""
PodforgerConfig model (DD-F004 Phase 1).

Stores system-wide configuration settings for the podcast wizard.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class PodforgerConfig(Base):
    """
    System configuration storage for podcast wizard.

    Stores key-value configuration pairs organized by module with type information.
    Configuration values are stored as text and converted to appropriate types
    based on the value_type field.

    Examples:
        - ('global', 'episode_launch_minutes_before', '30', 'integer')
        - ('global', 'max_cover_image_size_mb', '4', 'integer')
        - ('wizard', 'default_segment_overhead_minutes', '3', 'integer')
    """

    __tablename__ = "podforger_config"

    # Primary Key
    config_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Configuration Key
    module: Mapped[str] = mapped_column(String(50), nullable=False)
    config_key: Mapped[str] = mapped_column(String(100), nullable=False)

    # Configuration Value
    config_value: Mapped[str] = mapped_column(Text, nullable=False)
    value_type: Mapped[str] = mapped_column(String(20), nullable=False, server_default="string")

    # Metadata
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_editable: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("module", "config_key", name="uq_podforger_config_module_key"),
        CheckConstraint(
            "value_type IN ('string', 'integer', 'float', 'boolean', 'json')",
            name="ck_podforger_config_value_type",
        ),
    )

    @property
    def typed_value(self) -> int | float | bool | dict | list | str:
        """
        Get configuration value converted to its proper type.

        Returns:
            Value converted based on value_type field.

        Examples:
            >>> config = PodforgerConfig(config_value="30", value_type="integer")
            >>> config.typed_value
            30

            >>> config = PodforgerConfig(config_value="true", value_type="boolean")
            >>> config.typed_value
            True
        """
        import json

        if self.value_type == "integer":
            return int(self.config_value)
        elif self.value_type == "float":
            return float(self.config_value)
        elif self.value_type == "boolean":
            return self.config_value.lower() in ("true", "1", "yes")
        elif self.value_type == "json":
            result: dict[Any, Any] | list[Any] = json.loads(str(self.config_value))
            return result
        else:  # string
            return str(self.config_value)

    def __repr__(self) -> str:
        return f"<PodforgerConfig(module='{self.module}', key='{self.config_key}', value='{self.config_value}')>"
