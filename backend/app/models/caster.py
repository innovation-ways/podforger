"""
Caster model.

Represents podcast hosts and guests with voice profiles.
"""

import ast
import enum
from typing import Dict, Any
from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP, ARRAY, CheckConstraint, ForeignKey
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
    """

    __tablename__ = "casters"

    # Primary Key
    caster_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id = Column(Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=True)

    # Core Fields
    caster_name = Column(String(200), nullable=False)
    caster_bio = Column(Text, nullable=False)
    role = Column(String(50), nullable=False)
    personality_traits = Column(Text, nullable=True)
    expertise_areas = Column(ARRAY(Text), nullable=True)

    # Voice Configuration
    voice_provider = Column(String(50), nullable=False)  # TTS provider (VibeVoice, etc.)
    voice_filename = Column(String(200), nullable=False)  # Voice reference file name
    voice_speed = Column(Integer, nullable=False, server_default="100")
    voice_pitch = Column(Integer, nullable=False, server_default="100")

    # Settings
    language_code = Column(String(10), nullable=False, server_default="en")
    is_active = Column(Boolean, nullable=False, server_default="true")

    # Timestamps
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (
        CheckConstraint("role IN ('host', 'guest')", name="ck_caster_role"),
    )

    @property
    def personality_traits_dict(self) -> Dict[str, Any]:
        """
        Get personality traits as dictionary.

        The personality_traits column stores JSON as a Text string.
        This property deserializes it back to a dictionary.

        Supports two formats:
        1. JSON dict string: '{"traits": ["enthusiastic", "analytical"]}'
        2. Plain text description: 'Enthusiastic, analytical...' (returns empty dict)

        Returns:
            Dictionary with personality traits, empty dict if None or invalid
        """
        if not self.personality_traits:
            return {}

        # Handle if it's already a dict (shouldn't happen, but defensive)
        if isinstance(self.personality_traits, dict):
            return self.personality_traits

        # Try to parse as Python dict string (e.g., from str(dict))
        if self.personality_traits.strip().startswith('{'):
            try:
                return ast.literal_eval(self.personality_traits)
            except (ValueError, SyntaxError):
                pass

        # Plain text description format - return empty dict to avoid errors
        # The plain text is available via the personality_traits column directly
        return {}

    def __repr__(self) -> str:
        return f"<Caster(id={self.caster_id}, name='{self.caster_name}', role={self.role})>"
