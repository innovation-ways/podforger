"""
Extended LLM models.

Represents LLM usage logs, prompt templates, and topic research.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, NUMERIC, TIMESTAMP, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class LLMUsageLog(Base):
    """LLM API call tracking for cost and monitoring."""

    __tablename__ = "llm_usage_logs"

    # Primary Key
    log_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    llm_config_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("llm_configurations.llm_config_id", ondelete="SET NULL"),
        nullable=True,
    )

    # Request Details
    operation_type: Mapped[str] = mapped_column(String(100), nullable=False)
    model_used: Mapped[str] = mapped_column(String(200), nullable=False)
    provider: Mapped[str] = mapped_column(String(50), nullable=False)

    # Token Usage
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, nullable=False)

    # Cost
    cost_usd: Mapped[Decimal] = mapped_column(NUMERIC(10, 4), nullable=False)

    # Performance
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Context
    request_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )

    # Timestamp
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<LLMUsageLog(id={self.log_id}, model='{self.model_used}', tokens={self.total_tokens})>"


class PromptTemplate(Base):
    """Reusable LLM prompt templates."""

    __tablename__ = "prompt_templates"

    # Primary Key
    template_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Template Identification
    template_name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    template_type: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Template Content
    system_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_prompt_template: Mapped[str] = mapped_column(Text, nullable=False)

    # Configuration
    variables: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    suggested_llm_config_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("llm_configurations.llm_config_id", ondelete="SET NULL"),
        nullable=True,
    )

    # Versioning
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    def __repr__(self) -> str:
        return f"<PromptTemplate(id={self.template_id}, name='{self.template_name}')>"


class TopicResearchJob(Base):
    """Topic research tracking for web search enrichment."""

    __tablename__ = "topic_research_jobs"

    # Primary Key
    job_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    topic_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("topics.topic_id", ondelete="CASCADE"), nullable=False
    )
    llm_config_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("llm_configurations.llm_config_id", ondelete="SET NULL"),
        nullable=True,
    )

    # Job Status
    status: Mapped[str] = mapped_column(String(20), nullable=False)

    # Results
    search_queries_generated: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )
    search_results_fetched: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    research_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timing
    started_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)

    # Error Handling
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return (
            f"<TopicResearchJob(id={self.job_id}, topic_id={self.topic_id}, status={self.status})>"
        )


class TopicSearchResult(Base):
    """Web search results for topics."""

    __tablename__ = "topic_search_results"

    # Primary Key
    result_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    topic_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("topics.topic_id", ondelete="CASCADE"), nullable=False
    )

    # Search Result
    search_query: Mapped[str] = mapped_column(String(500), nullable=False)
    search_provider: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default="tavily"
    )  # F086
    result_title: Mapped[str] = mapped_column(String(500), nullable=False)
    result_url: Mapped[str] = mapped_column(Text, nullable=False)
    result_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_summary: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )  # F086: LLM-generated summary

    # Relevance
    relevance_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    position: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )  # F086: Position in search results

    # Timestamp
    fetched_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<TopicSearchResult(id={self.result_id}, topic_id={self.topic_id})>"
