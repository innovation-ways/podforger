"""
LLM configuration models.

Represents LLM configurations and usage logging.
"""

import enum
from datetime import datetime

from sqlalchemy import (
    JSON,
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    Float,
    Index,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class LLMProvider(enum.StrEnum):
    """LLM provider types."""

    OLLAMA = "ollama"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OPENAI_COMPATIBLE = "openai_compatible"  # F110: Generic OpenAI-compatible providers


class LLMUsageContext(enum.StrEnum):
    """LLM usage contexts."""

    CLASSIFICATION = "classification"
    TOPIC_GENERATION = "topic_generation"
    SCRIPT_GENERATION = "script_generation"
    CONTENT_EXTRACTION = "content_extraction"
    DEFAULT = "default"


class LLMConfiguration(Base):
    """
    LLM configuration for multi-provider support.

    Supports Ollama (local), OpenAI, and Anthropic with
    context-specific configurations and fallback chains.
    """

    __tablename__ = "llm_configurations"

    # Primary Key
    llm_config_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Configuration
    config_name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    provider_name: Mapped[str] = mapped_column(String(50), nullable=False)
    model_name: Mapped[str] = mapped_column(String(200), nullable=False)
    usage_context: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # API Configuration
    api_endpoint: Mapped[str | None] = mapped_column(String(500), nullable=True)
    api_key_env_var: Mapped[str | None] = mapped_column(String(200), nullable=True)
    additional_parameters: Mapped[dict | None] = mapped_column(
        JSON, nullable=True, server_default="{}"
    )

    # Model Parameters
    temperature: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    top_p: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Cost Tracking
    cost_per_1k_input_tokens: Mapped[float] = mapped_column(
        Float, nullable=False, server_default="0.0"
    )
    cost_per_1k_output_tokens: Mapped[float] = mapped_column(
        Float, nullable=False, server_default="0.0"
    )

    # Priority & Status
    priority: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    is_default_for_context: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_date: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True, onupdate=func.now()
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "provider_name IN ('ollama', 'openai', 'anthropic', 'openai_compatible')",
            name="ck_llm_configurations_ck_llm_provider",
        ),
        CheckConstraint(
            "usage_context IS NULL OR usage_context IN ('classification', 'topic_generation', 'script_generation', 'content_extraction', 'default')",
            name="ck_llm_configurations_ck_llm_usage_context",
        ),
        # Unique constraint: only one default per context
        Index(
            "idx_llm_config_unique_default",
            "usage_context",
            unique=True,
            postgresql_where=(is_default_for_context),
        ),
    )

    def __repr__(self) -> str:
        return f"<LLMConfiguration(id={self.llm_config_id}, provider={self.provider_name}, model='{self.model_name}', context={self.usage_context})>"
