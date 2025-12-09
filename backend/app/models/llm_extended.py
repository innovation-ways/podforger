"""
Extended LLM models.

Represents LLM usage logs, prompt templates, and topic research.
"""

from sqlalchemy import JSON, NUMERIC, TIMESTAMP, Column, ForeignKey, Integer, String, Text
from sqlalchemy.sql import func

from app.core.database import Base


class LLMUsageLog(Base):
    """LLM API call tracking for cost and monitoring."""

    __tablename__ = "llm_usage_logs"

    # Primary Key
    log_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    llm_config_id = Column(
        Integer,
        ForeignKey("llm_configurations.llm_config_id", ondelete="SET NULL"),
        nullable=True,
    )

    # Request Details
    operation_type = Column(String(100), nullable=False)
    model_used = Column(String(200), nullable=False)
    provider = Column(String(50), nullable=False)

    # Token Usage
    input_tokens = Column(Integer, nullable=False)
    output_tokens = Column(Integer, nullable=False)
    total_tokens = Column(Integer, nullable=False)

    # Cost
    cost_usd = Column(NUMERIC(10, 4), nullable=False)

    # Performance
    latency_ms = Column(Integer, nullable=True)

    # Context
    request_id = Column(String(100), nullable=True)
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )

    # Timestamp
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<LLMUsageLog(id={self.log_id}, model='{self.model_used}', tokens={self.total_tokens})>"


class PromptTemplate(Base):
    """Reusable LLM prompt templates."""

    __tablename__ = "prompt_templates"

    # Primary Key
    template_id = Column(Integer, primary_key=True, autoincrement=True)

    # Template Identification
    template_name = Column(String(200), nullable=False, unique=True)
    template_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)

    # Template Content
    system_prompt = Column(Text, nullable=True)
    user_prompt_template = Column(Text, nullable=False)

    # Configuration
    variables = Column(JSON, nullable=True)
    suggested_llm_config_id = Column(
        Integer,
        ForeignKey("llm_configurations.llm_config_id", ondelete="SET NULL"),
        nullable=True,
    )

    # Versioning
    version = Column(Integer, nullable=False, server_default="1")
    is_active = Column(Integer, nullable=False, server_default="1")

    # Timestamps
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_date = Column(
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
    job_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    topic_id = Column(
        Integer, ForeignKey("topics.topic_id", ondelete="CASCADE"), nullable=False
    )
    llm_config_id = Column(
        Integer,
        ForeignKey("llm_configurations.llm_config_id", ondelete="SET NULL"),
        nullable=True,
    )

    # Job Status
    status = Column(String(20), nullable=False)

    # Results
    search_queries_generated = Column(Integer, nullable=False, server_default="0")
    search_results_fetched = Column(Integer, nullable=False, server_default="0")
    research_summary = Column(Text, nullable=True)

    # Timing
    started_at = Column(TIMESTAMP(timezone=True), nullable=True)
    completed_at = Column(TIMESTAMP(timezone=True), nullable=True)

    # Error Handling
    error_message = Column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<TopicResearchJob(id={self.job_id}, topic_id={self.topic_id}, status={self.status})>"


class TopicSearchResult(Base):
    """Web search results for topics."""

    __tablename__ = "topic_search_results"

    # Primary Key
    result_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    topic_id = Column(
        Integer, ForeignKey("topics.topic_id", ondelete="CASCADE"), nullable=False
    )

    # Search Result
    search_query = Column(String(500), nullable=False)
    search_provider = Column(String(50), nullable=False, server_default="tavily")  # F086
    result_title = Column(String(500), nullable=False)
    result_url = Column(Text, nullable=False)
    result_snippet = Column(Text, nullable=True)
    result_content = Column(Text, nullable=True)
    result_summary = Column(Text, nullable=True)  # F086: LLM-generated summary

    # Relevance
    relevance_score = Column(Integer, nullable=True)
    position = Column(Integer, nullable=True)  # F086: Position in search results

    # Timestamp
    fetched_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<TopicSearchResult(id={self.result_id}, topic_id={self.topic_id})>"
