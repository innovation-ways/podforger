"""
Podcast model.

Represents podcast configuration and metadata.
"""

from sqlalchemy import (
    ARRAY,
    TIMESTAMP,
    Boolean,
    Column,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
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
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)

    # Core Fields
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    # F095: LLM Generation Instructions (private, not visible to public)
    description_llm = Column(
        Text,
        nullable=True,
        comment="F095: Private AI generation instructions for content generation",
    )
    language_code = Column(String(10), nullable=False, server_default="en")
    target_duration_minutes = Column(Integer, nullable=False, server_default="15")
    topic_focus = Column(Text, nullable=True)

    # Cover Image (DD-F004 Wizard - stored as BYTEA)
    cover_image = Column(LargeBinary, nullable=True)
    cover_image_content_type = Column(String(50), nullable=True)

    # Status Management (DD-F004 Wizard)
    status = Column(String(20), nullable=False, server_default="active")
    is_public = Column(Boolean, nullable=False, server_default="false")
    archived_at = Column(TIMESTAMP(timezone=True), nullable=True)

    # F048: Tier enforcement - Read-only flag for downgraded users
    read_only = Column(Boolean, nullable=False, server_default="false")
    """
    Read-only flag set when user downgrades and exceeds tier limits.
    When True:
    - User can view podcast and episodes
    - User CANNOT edit podcast or generate new episodes
    - Public podcasts are auto-unpublished
    Set by DowngradeService when user's podcast count exceeds Free tier limit.
    """

    # Segment Configuration (DD-F004 Wizard)
    segment_mix = Column(JSONB, nullable=True)

    # Episode Scheduling (DD-F004 Wizard)
    episode_frequency = Column(String(20), nullable=False, server_default="manual")
    publication_schedule = Column(JSONB, nullable=True)

    # TTS Configuration (F085: Multiple TTS Provider Support)
    tts_provider = Column(
        String(50),
        nullable=False,
        default="vibevoice",
        server_default="vibevoice",
        comment="F085: TTS provider for this podcast",
    )

    # Caster Configuration
    eligible_host_casters = Column(ARRAY(Integer), nullable=True)
    eligible_guest_casters = Column(ARRAY(Integer), nullable=True)

    # Status
    is_active = Column(Boolean, nullable=False, server_default="true")

    # F083: Public Library Stats (denormalized for performance)
    subscriber_count = Column(
        Integer,
        nullable=False,
        server_default="0",
        comment="Number of users subscribed to this podcast",
    )
    total_play_count = Column(
        Integer,
        nullable=False,
        server_default="0",
        comment="Total plays across all episodes",
    )

    # F091: Landing Page Eligibility
    landing_page_eligible = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        comment="F091: Whether podcast appears on public landing page",
    )

    # Timestamps
    created_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    episodes = relationship("Episode", back_populates="podcast", cascade="all, delete-orphan")
    topics = relationship("Topic", back_populates="podcast", cascade="all, delete-orphan")
    # New relationship for DD-F004
    content_areas = relationship(
        "ContentArea", secondary="podcast_content_areas", back_populates="podcasts"
    )

    # F083: Public Library Subscription relationships
    subscribers = relationship(
        "UserPodcastSubscription",
        back_populates="podcast",
        cascade="all, delete-orphan",
    )
    episode_views = relationship(
        "UserEpisodeView",
        back_populates="podcast",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Podcast(id={self.podcast_id}, title='{self.title}', status={self.status})>"

    @property
    def cover_image_url(self) -> str | None:
        """
        Generate cover image URL if cover image exists.

        Returns the API endpoint URL for retrieving the podcast's cover image.
        Frontend will use this URL which goes through the authentication proxy.
        """
        if self.cover_image:
            return f"/api/podcasts/{self.podcast_id}/cover"
        return None

    def get_calculated_duration_minutes(self) -> int:
        """
        Calculate the actual episode duration from segment_mix configuration.

        Handles multiple segment_mix formats:
        - Format A (Database/API): {"segments": {"intro": {"included": true, "targetMinutes": 2}, ...}}
        - Format B (Frontend): {"segments": {"introSegment": {"enabled": true, "targetDuration": 2}, ...}}

        Returns:
            Calculated total duration in minutes based on enabled segments.
            Falls back to target_duration_minutes if segment_mix is invalid/missing.
        """
        if not self.segment_mix:
            return self.target_duration_minutes or 20

        segments = self.segment_mix.get("segments", {})
        if not segments:
            return self.target_duration_minutes or 20

        total_duration = 0

        # Detect format
        is_format_a = any(key in segments for key in ["intro", "news", "topics", "outro"])
        is_format_b = any(
            key in segments
            for key in ["introSegment", "newsSegment", "topicSegments", "outroSegment"]
        )

        if is_format_a:
            # Format A (Database/API format)
            for segment_key in ["intro", "news", "topics", "outro"]:
                segment = segments.get(segment_key, {})
                if segment.get("included", False):
                    # Use 'or 0' to handle None values (not just missing keys)
                    total_duration += segment.get("targetMinutes") or 0
        elif is_format_b:
            # Format B (Frontend format)
            for segment_key in ["introSegment", "newsSegment", "outroSegment"]:
                segment = segments.get(segment_key, {})
                if segment.get("enabled", False):
                    # Use 'or 0' to handle None values (not just missing keys)
                    total_duration += segment.get("targetDuration") or 0
            # Handle topic segments (array format)
            topic_segments = segments.get("topicSegments", [])
            for topic in topic_segments:
                if topic.get("enabled", False):
                    # Use 'or 0' to handle None values (not just missing keys)
                    total_duration += topic.get("targetDuration") or 0

        # If no duration calculated (all segments disabled or invalid), use fallback
        if total_duration <= 0:
            return self.target_duration_minutes or 20

        # Round up to nearest integer
        import math

        return math.ceil(total_duration)
