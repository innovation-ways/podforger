"""
CasterRef model (DD-F004 Phase 1).

Master caster templates browsable by users during podcast creation.
Different from CasterReference (DD-17) which is a broader system.

F105: Refactored to use profile_pic (filename) instead of binary avatar/voice_sample storage.
"""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.caster import Caster
    from app.models.content_area import ContentArea


class CasterRef(Base):
    """
    Master caster template for podcast wizard.

    CasterRef stores pre-defined caster profiles that users can select when
    creating podcasts. Each caster is associated with a specific content area
    to help users find appropriate voices for their topic.

    F105: Profile pictures are now stored as filenames in profile_pic column,
    with actual files in frontend/public/assets/caster_pics/.
    Voice samples are accessed via voice_filename pointing to TTS voice files.

    Attributes:
        caster_ref_id: Primary key
        content_area_slug: Foreign key to content_areas.slug
        caster_name: Display name (e.g., "Alex Thompson")
        caster_bio: Short biography describing the caster
        personality_traits: Text description of personality
        expertise_areas: Array of expertise topics
        voice_filename: Voice reference file for TTS
        language_code: ISO language code (default: 'en')
        profile_pic: Profile picture filename (F105)
        is_active: Whether caster is available for selection
    """

    __tablename__ = "casters_ref"

    # Primary Key
    caster_ref_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key
    content_area_slug: Mapped[str] = mapped_column(
        String(50), ForeignKey("content_areas.slug", ondelete="CASCADE"), nullable=False
    )

    # Core Fields
    caster_name: Mapped[str] = mapped_column(String(100), nullable=False)
    caster_bio: Mapped[str] = mapped_column(Text, nullable=False)

    # Profile Information
    personality_traits: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    expertise_areas: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)

    # Voice Configuration
    voice_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    language_code: Mapped[str] = mapped_column(String(10), nullable=False, server_default="en")

    # F105: Profile Picture (filename only, stored in frontend/public/assets/caster_pics/)
    profile_pic: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Profile picture filename (stored in frontend/public/assets/caster_pics/)",
    )

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    content_area: Mapped["ContentArea"] = relationship("ContentArea", back_populates="caster_refs")
    casters: Mapped[list["Caster"]] = relationship(
        "Caster", back_populates="caster_ref", foreign_keys="Caster.caster_ref_id"
    )

    # Constraints (F105: Removed avatar and voice_sample content type constraints)
    __table_args__ = (
        UniqueConstraint("content_area_slug", "caster_name", name="uq_casters_ref_area_name"),
    )

    @property
    def has_avatar(self) -> bool:
        """
        Check if caster has a profile picture (for API compatibility).

        F105: Now checks profile_pic filename instead of binary avatar data.

        Returns:
            True if profile_pic is set and non-empty, False otherwise
        """
        return self.profile_pic is not None and len(self.profile_pic) > 0

    @property
    def has_profile_pic(self) -> bool:
        """
        Alias for has_avatar - checks if profile_pic is set.

        F105: Added for clearer semantics.

        Returns:
            True if profile_pic is set and non-empty, False otherwise
        """
        return self.has_avatar

    @property
    def has_voice_sample(self) -> bool:
        """
        Check if voice sample file exists on disk.

        F105: Now checks voice_filename + file existence instead of binary data.

        Returns:
            True if voice_filename is set and file exists, False otherwise
        """
        from app.services.caster_reference_service import has_voice_sample_file

        return has_voice_sample_file(self.voice_filename)

    def __repr__(self) -> str:
        return f"<CasterRef(id={self.caster_ref_id}, name='{self.caster_name}', area='{self.content_area_slug}')>"
