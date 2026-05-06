"""
Content area model for user-facing topic selection.

Content areas provide a user-friendly abstraction over RSS sources,
allowing users to select broad topic areas for their podcasts.
"""

from datetime import datetime
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy import TIMESTAMP, Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.caster_ref import CasterRef
    from app.models.podcast import Podcast
    from app.models.rss import RSSSource


class ContentArea(Base):
    """
    Content area model for user-facing topic selection.

    Content areas represent broad topics that users can choose for their
    podcasts, abstracting away the complexity of individual RSS sources.
    """

    __tablename__ = "content_areas"

    # Primary Key
    content_area_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Core Fields
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    icon_name: Mapped[str | None] = mapped_column(String(50))
    display_order: Mapped[int | None] = mapped_column(Integer, default=0)
    is_active: Mapped[bool | None] = mapped_column(Boolean, default=True)
    default_cover_filename: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )  # F113: Default podcast cover

    # Timestamps
    created_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    podcasts: Mapped[list["Podcast"]] = relationship(
        "Podcast", secondary="podcast_content_areas", back_populates="content_areas"
    )
    rss_sources: Mapped[list["RSSSource"]] = relationship(
        "RSSSource", secondary="content_area_rss_sources", back_populates="content_areas"
    )
    caster_refs: Mapped[list["CasterRef"]] = relationship(
        "CasterRef",
        back_populates="content_area",
        foreign_keys="CasterRef.content_area_slug",
        primaryjoin="ContentArea.slug == foreign(CasterRef.content_area_slug)",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<ContentArea(id={self.content_area_id}, name='{self.name}')>"


class PodcastContentArea(Base):
    """Junction table for many-to-many relationship between podcasts and content areas."""

    __tablename__ = "podcast_content_areas"

    podcast_content_area_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    podcast_id: Mapped[int] = mapped_column(
        Integer, sa.ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )
    content_area_id: Mapped[int] = mapped_column(
        Integer, sa.ForeignKey("content_areas.content_area_id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        sa.UniqueConstraint("podcast_id", "content_area_id", name="uq_podcast_content_area"),
    )


class ContentAreaRSSSource(Base):
    """Junction table for many-to-many relationship between content areas and RSS sources."""

    __tablename__ = "content_area_rss_sources"

    content_area_rss_source_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    content_area_id: Mapped[int] = mapped_column(
        Integer, sa.ForeignKey("content_areas.content_area_id", ondelete="CASCADE"), nullable=False
    )
    rss_source_id: Mapped[int] = mapped_column(
        Integer, sa.ForeignKey("rss_sources.rss_id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        sa.UniqueConstraint("content_area_id", "rss_source_id", name="uq_content_area_rss_source"),
    )
