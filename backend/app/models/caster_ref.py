"""
CasterRef model (DD-F004 Phase 1).

Master caster templates browsable by users during podcast creation.
Different from CasterReference (DD-17) which is a broader system.
"""

from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class CasterRef(Base):
    """
    Master caster template for podcast wizard.

    CasterRef stores pre-defined caster profiles with avatars and voice samples
    that users can select when creating podcasts. Each caster is associated with
    a specific content area to help users find appropriate voices for their topic.

    Attributes:
        caster_ref_id: Primary key
        content_area_slug: Foreign key to content_areas.slug
        caster_name: Display name (e.g., "Alex Thompson")
        caster_bio: Short biography describing the caster
        personality_traits: Text description of personality
        expertise_areas: Array of expertise topics
        voice_filename: Voice reference file for TTS
        language_code: ISO language code (default: 'en')
        avatar: Binary image data (JPEG/PNG/WebP)
        avatar_content_type: MIME type for avatar
        voice_sample: Binary audio data (MP3/WAV/OGG)
        voice_sample_content_type: MIME type for voice sample
        is_active: Whether caster is available for selection
    """

    __tablename__ = "casters_ref"

    # Primary Key
    caster_ref_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key
    content_area_slug = Column(
        String(50),
        ForeignKey("content_areas.slug", ondelete="CASCADE"),
        nullable=False
    )

    # Core Fields
    caster_name = Column(String(100), nullable=False)
    caster_bio = Column(Text, nullable=False)

    # Profile Information
    personality_traits = Column(Text, nullable=True)
    expertise_areas = Column(ARRAY(Text), nullable=True)

    # Voice Configuration
    voice_filename = Column(String(255), nullable=False)
    language_code = Column(String(10), nullable=False, server_default="en")

    # Binary Media Storage
    avatar = Column(LargeBinary, nullable=True)
    avatar_content_type = Column(String(50), nullable=True)
    voice_sample = Column(LargeBinary, nullable=True)
    voice_sample_content_type = Column(String(50), nullable=True)

    # Status
    is_active = Column(Boolean, nullable=False, server_default="true")

    # Timestamps
    created_date = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    updated_date = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )

    # Relationships
    content_area = relationship("ContentArea", back_populates="caster_refs")
    casters = relationship(
        "Caster",
        back_populates="caster_ref",
        foreign_keys="Caster.caster_ref_id"
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint(
            "content_area_slug", "caster_name",
            name="uq_casters_ref_area_name"
        ),
        CheckConstraint(
            "avatar_content_type IN ('image/jpeg', 'image/png', 'image/webp') OR avatar_content_type IS NULL",
            name="ck_casters_ref_avatar_content_type"
        ),
        CheckConstraint(
            "voice_sample_content_type IN ('audio/mpeg', 'audio/wav', 'audio/ogg') OR voice_sample_content_type IS NULL",
            name="ck_casters_ref_voice_sample_content_type"
        ),
    )

    @property
    def has_avatar(self) -> bool:
        """Check if caster has an avatar image"""
        return self.avatar is not None

    @property
    def has_voice_sample(self) -> bool:
        """Check if caster has a voice sample"""
        return self.voice_sample is not None

    def __repr__(self) -> str:
        return f"<CasterRef(id={self.caster_ref_id}, name='{self.caster_name}', area='{self.content_area_slug}')>"
