"""
Classification models.

Represents article classification jobs and results.
"""

from datetime import datetime

from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY as PG_ARRAY
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class ClassificationJob(Base):
    """Article classification job tracking."""

    __tablename__ = "classification_jobs"

    # Primary Key
    job_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )
    llm_config_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("llm_configurations.llm_config_id", ondelete="SET NULL"),
        nullable=True,
    )

    # Job Configuration
    job_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)

    # Progress Tracking
    total_articles: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    articles_processed: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    articles_classified_relevant: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )
    articles_failed: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    # Timing
    started_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)

    # Error Handling
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "job_type IN ('scheduled', 'manual', 'backfill')",
            name="ck_classification_job_type",
        ),
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed')",
            name="ck_classification_job_status",
        ),
    )

    def __repr__(self) -> str:
        return f"<ClassificationJob(id={self.job_id}, podcast_id={self.podcast_id}, status={self.status})>"


class RSSArticleClassification(Base):
    """Article classification results per podcast."""

    __tablename__ = "rss_article_classifications"

    # Primary Key
    classification_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    article_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rss_articles.article_id", ondelete="CASCADE"), nullable=False
    )
    podcast_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )
    llm_config_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("llm_configurations.llm_config_id", ondelete="SET NULL"),
        nullable=True,
    )

    # Classification Results
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    is_relevant: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    confidence_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reasoning_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)

    # LLM Tracking
    llm_model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    llm_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_input: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_output: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_eur: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Langfuse Integration
    langfuse_trace_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Extracted Data
    extracted_topics: Mapped[list[str] | None] = mapped_column(PG_ARRAY(String), nullable=True)

    # F103: Article Summary for script generation
    article_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="F103: LLM-generated summary tailored to podcast context",
    )

    # Timestamps
    classified_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("article_id", "podcast_id", name="uq_article_podcast_classification"),
        CheckConstraint(
            "status IN ('pending', 'completed', 'failed', 'error')",
            name="ck_rss_article_classifications_ck_classification_status",
        ),
    )

    def __repr__(self) -> str:
        return f"<RSSArticleClassification(id={self.classification_id}, article_id={self.article_id}, relevant={self.is_relevant})>"
