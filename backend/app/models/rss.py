"""
RSS-related models.

Represents RSS sources, articles, and fetch jobs.
"""

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Boolean,
    TIMESTAMP,
    ForeignKey,
    UniqueConstraint,
    ARRAY,
    CheckConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class RSSSource(Base):
    """RSS feed source configuration."""

    __tablename__ = "rss_sources"

    # Primary Key
    rss_id = Column(Integer, primary_key=True, autoincrement=True)

    # Core Fields
    rss_name = Column(String(200), nullable=False)
    rss_areas = Column(ARRAY(Text), nullable=True)
    feed_url = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(100), nullable=True)
    fetch_interval_minutes = Column(Integer, nullable=False, server_default="60")

    # Status
    is_active = Column(Boolean, nullable=False, server_default="true")

    # Timestamps
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    last_fetched_date = Column(TIMESTAMP(timezone=True), nullable=True)

    # Relationships
    articles = relationship(
        "RSSArticle", back_populates="source", cascade="all, delete-orphan"
    )
    # New relationship for DD-F004
    content_areas = relationship(
        "ContentArea",
        secondary="content_area_rss_sources",
        back_populates="rss_sources"
    )

    def __repr__(self) -> str:
        return f"<RSSSource(id={self.rss_id}, name='{self.rss_name}')>"


class RSSArticle(Base):
    """Fetched RSS article with full content."""

    __tablename__ = "rss_articles"

    # Primary Key
    article_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    source_id = Column(
        Integer, ForeignKey("rss_sources.rss_id", ondelete="CASCADE"), nullable=False
    )

    # Core Fields
    title = Column(Text, nullable=False)
    url = Column(Text, nullable=False)
    summary = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    content = Column(Text, nullable=True)
    author = Column(String(200), nullable=True)

    # Timestamps
    published_date = Column(TIMESTAMP(timezone=True), nullable=False)
    fetched_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("source_id", "url", name="uq_rss_article_source_url"),
    )

    # Relationships
    source = relationship("RSSSource", back_populates="articles")

    def __repr__(self) -> str:
        return f"<RSSArticle(id={self.article_id}, title='{self.title[:50]}...')>"


class RSSFetchJob(Base):
    """RSS fetch job tracking and monitoring."""

    __tablename__ = "rss_fetch_jobs"

    # Primary Key
    job_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    source_id = Column(
        Integer, ForeignKey("rss_sources.rss_id", ondelete="SET NULL"), nullable=True
    )

    # Status
    status = Column(String(20), nullable=False)

    # Timing
    started_at = Column(TIMESTAMP(timezone=True), nullable=False)
    completed_at = Column(TIMESTAMP(timezone=True), nullable=True)

    # Results
    articles_fetched = Column(Integer, nullable=False, server_default="0")
    articles_new = Column(Integer, nullable=False, server_default="0")
    articles_duplicate = Column(Integer, nullable=False, server_default="0")
    articles_error = Column(Integer, nullable=False, server_default="0")

    # Error Handling
    error_message = Column(Text, nullable=True)

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed')",
            name="ck_fetch_job_status",
        ),
    )

    # Relationships
    source = relationship("RSSSource", foreign_keys=[source_id])

    def __repr__(self) -> str:
        return f"<RSSFetchJob(id={self.job_id}, status={self.status})>"
