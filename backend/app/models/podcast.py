"""
Podcast model.

Represents podcast configuration and metadata.
"""

from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP, ARRAY, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class Podcast(Base):
    """
    Podcast configuration and metadata.

    A podcast is the top-level container for episodes, RSS sources,
    casters, and configuration settings.
    """

    __tablename__ = "podcasts"

    # Primary Key
    podcast_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=True)

    # Core Fields
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    language_code = Column(String(10), nullable=False, server_default="en")
    target_duration_minutes = Column(Integer, nullable=False, server_default="15")
    topic_focus = Column(Text, nullable=True)

    # New fields for DD-F004
    cover_image_url = Column(String(500))
    status = Column(String(20), default='active')
    archived_at = Column(TIMESTAMP(timezone=True))

    # Caster Configuration
    eligible_host_casters = Column(ARRAY(Integer), nullable=True)
    eligible_guest_casters = Column(ARRAY(Integer), nullable=True)

    # Status
    is_active = Column(Boolean, nullable=False, server_default="true")

    # Timestamps
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Relationships
    episodes = relationship(
        "Episode", back_populates="podcast", cascade="all, delete-orphan", passive_deletes=True
    )
    topics = relationship(
        "Topic", back_populates="podcast", cascade="all, delete-orphan", passive_deletes=True
    )
    # New relationship for DD-F004
    content_areas = relationship(
        "ContentArea",
        secondary="podcast_content_areas",
        back_populates="podcasts"
    )

    def __repr__(self) -> str:
        return f"<Podcast(id={self.podcast_id}, title='{self.title}', status={self.status})>"
