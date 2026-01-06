"""
Caster model.

Represents podcast hosts and guests with voice profiles.

F105: Refactored to use profile_pic (filename) instead of binary avatar storage.
"""

import enum
from typing import Any

from sqlalchemy import (
    ARRAY,
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class CasterRole(str, enum.Enum):
    """Caster role enum."""

    HOST = "host"
    GUEST = "guest"


class Caster(Base):
    """
    Podcast host or guest with voice configuration.

    Casters have distinct personalities, expertise areas, and voice profiles
    for text-to-speech synthesis.

    F105: Profile pictures are now stored as filenames in profile_pic column,
    with actual files in frontend/public/assets/caster_pics/.
    """

    __tablename__ = "casters"

    # Primary Key
    caster_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id = Column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=True
    )
    caster_ref_id = Column(
        Integer,
        ForeignKey("casters_ref.caster_ref_id", ondelete="SET NULL"),
        nullable=True,
        comment="Reference to master caster template (DD-F004)",
    )

    # Core Fields
    caster_name = Column(String(200), nullable=False)
    caster_bio = Column(Text, nullable=False)
    role = Column(String(50), nullable=False)
    personality_traits = Column(JSONB, nullable=True)
    expertise_areas = Column(ARRAY(Text), nullable=True)

    # Voice Configuration
    voice_provider = Column(String(50), nullable=True)  # TTS provider (VibeVoice, etc.)
    voice_filename = Column(String(200), nullable=True)  # Voice reference file name
    voice_speed = Column(Integer, nullable=False, server_default="100")
    voice_pitch = Column(Integer, nullable=False, server_default="100")

    # F105: Profile Picture (filename only, stored in frontend/public/assets/caster_pics/)
    profile_pic = Column(
        String(255),
        nullable=True,
        comment="Profile picture filename (stored in frontend/public/assets/caster_pics/)",
    )

    # Settings
    language_code = Column(String(10), nullable=False, server_default="en")
    is_active = Column(Boolean, nullable=False, server_default="true")

    # Timestamps
    created_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    # Relationships
    caster_ref = relationship("CasterRef", back_populates="casters", foreign_keys=[caster_ref_id])

    # Constraints (F105: Removed ck_casters_avatar_content_type)
    __table_args__ = (CheckConstraint("role IN ('host', 'guest')", name="ck_caster_role"),)

    @property
    def has_profile_pic(self) -> bool:
        """
        Check if caster has a profile picture filename set.

        F105: This property replaces the removed has_avatar check.

        Returns:
            True if profile_pic is set and non-empty, False otherwise
        """
        return self.profile_pic is not None and len(self.profile_pic) > 0

    @property
    def personality_traits_dict(self) -> dict[str, Any]:
        """
        Get personality traits as dictionary.

        The personality_traits column is JSONB, so it's already a dict.
        This property provides backwards compatibility and null handling.

        Returns:
            Dictionary with personality traits, empty dict if None
        """
        if self.personality_traits is None:
            return {}

        # JSONB column is already a dict
        if isinstance(self.personality_traits, dict):
            return self.personality_traits

        # Fallback for unexpected types (shouldn't happen with JSONB)
        return {}

    def __repr__(self) -> str:
        return f"<Caster(id={self.caster_id}, name='{self.caster_name}', role={self.role})>"
