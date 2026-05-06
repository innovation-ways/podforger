"""
RSS-related models.

Represents RSS sources, articles, and fetch jobs.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    ARRAY,
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.content_area import ContentArea


class RSSSource(Base):
    """RSS feed source configuration."""

    __tablename__ = "rss_sources"

    # Primary Key
    rss_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Core Fields
    rss_name: Mapped[str] = mapped_column(String(200), nullable=False)
    rss_areas: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    feed_url: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fetch_interval_minutes: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="60"
    )

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    last_fetched_date: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True
    )

    # Relationships
    articles: Mapped[list["RSSArticle"]] = relationship(
        "RSSArticle", back_populates="source", cascade="all, delete-orphan"
    )
    # New relationship for DD-F004
    content_areas: Mapped[list["ContentArea"]] = relationship(
        "ContentArea", secondary="content_area_rss_sources", back_populates="rss_sources"
    )

    def __repr__(self) -> str:
        return f"<RSSSource(id={self.rss_id}, name='{self.rss_name}')>"


class RSSArticle(Base):
    """Fetched RSS article with full content."""

    __tablename__ = "rss_articles"

    # Primary Key
    article_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    source_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rss_sources.rss_id", ondelete="CASCADE"), nullable=False
    )

    # Core Fields
    title: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    author: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # Timestamps
    published_date: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    fetched_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (UniqueConstraint("source_id", "url", name="uq_rss_article_source_url"),)

    # Relationships
    source: Mapped["RSSSource"] = relationship("RSSSource", back_populates="articles")

    def __repr__(self) -> str:
        return f"<RSSArticle(id={self.article_id}, title='{self.title[:50]}...')>"


class RSSFetchJob(Base):
    """RSS fetch job tracking and monitoring."""

    __tablename__ = "rss_fetch_jobs"

    # Primary Key
    job_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    source_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rss_sources.rss_id", ondelete="SET NULL"), nullable=True
    )

    # Status
    status: Mapped[str] = mapped_column(String(20), nullable=False)

    # Timing
    started_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)

    # Results
    articles_fetched: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    articles_new: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    articles_duplicate: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    articles_error: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    # Error Handling
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed')",
            name="ck_fetch_job_status",
        ),
    )

    # Relationships
    source: Mapped["RSSSource | None"] = relationship("RSSSource", foreign_keys=[source_id])

    def __repr__(self) -> str:
        return f"<RSSFetchJob(id={self.job_id}, status={self.status})>"
