"""
Caster Reference model (DD-17 Phase 1).

Represents global caster templates browsable by all users.
"""

from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP
from sqlalchemy.sql import func

from app.core.database import Base


class CasterReference(Base):
    """
    Global caster template for voice generation.

    CasterReference stores reusable caster profiles that users can
    browse and select when creating podcast-specific casters.
    """

    __tablename__ = "casters_reference"

    # Primary Key
    caster_ref_id = Column(Integer, primary_key=True, autoincrement=True)

    # Core Fields
    caster_name = Column(String(100), nullable=False)
    voice_provider = Column(String(50), nullable=False)
    voice_model = Column(String(100), nullable=True)
    voice_filename = Column(String(255), nullable=True)

    # Profile Information
    personality_traits = Column(Text, nullable=True)
    speaking_style = Column(Text, nullable=True)
    bio = Column(Text, nullable=True)

    # Demographics
    gender = Column(String(20), nullable=True)
    age_range = Column(String(20), nullable=True)
    accent = Column(String(50), nullable=True)
    language = Column(String(10), nullable=False)

    # Status
    is_active = Column(Boolean, nullable=False, server_default="true")

    # Timestamps
    created_at = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<CasterReference(id={self.caster_ref_id}, name='{self.caster_name}', provider={self.voice_provider})>"
