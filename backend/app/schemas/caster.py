"""
Pydantic schemas for Caster API requests and responses.

Provides validation and serialization for caster CRUD operations.
"""

from typing import Optional
from pydantic import BaseModel, Field, ConfigDict
from pydantic.alias_generators import to_camel


class CasterBase(BaseModel):
    """Base schema with common caster fields."""

    caster_name: str = Field(..., min_length=1, max_length=200, description="Caster display name")
    caster_bio: str = Field(..., min_length=1, description="Caster biography")
    role: str = Field(..., pattern="^(host|guest)$", description="Role: 'host' or 'guest'")
    personality_traits: Optional[str] = Field(None, description="Personality description")
    expertise_areas: Optional[list[str]] = Field(None, description="Array of expertise areas")
    voice_provider: str = Field(..., min_length=1, max_length=50, description="Voice provider")
    voice_filename: str = Field(..., min_length=1, max_length=200, description="Voice filename")
    voice_speed: int = Field(default=100, ge=50, le=200, description="Voice speed (50-200, 100=normal)")
    voice_pitch: int = Field(default=100, ge=50, le=200, description="Voice pitch (50-200, 100=normal)")
    language_code: str = Field(default="en", min_length=2, max_length=10, description="Language code")
    is_active: bool = Field(default=True, description="Active status")

    model_config = ConfigDict(
        populate_by_name=True,
        alias_generator=to_camel
    )


class CasterCreateRequest(CasterBase):
    """Schema for creating a new caster."""

    # podcast_id is optional for admin-created casters (can be standalone)
    podcast_id: Optional[int] = Field(None, description="Podcast ID this caster belongs to")


class CasterUpdateRequest(BaseModel):
    """
    Schema for updating a caster.

    All fields are optional to support partial updates.
    Only provided fields will be updated.
    Accepts both camelCase and snake_case field names.
    """

    caster_name: Optional[str] = Field(None, min_length=1, max_length=200)
    caster_bio: Optional[str] = Field(None, min_length=1)
    role: Optional[str] = Field(None, pattern="^(host|guest)$")
    personality_traits: Optional[str] = None
    expertise_areas: Optional[list[str]] = None
    voice_provider: Optional[str] = Field(None, min_length=1, max_length=50)
    voice_filename: Optional[str] = Field(None, min_length=1, max_length=200)
    voice_speed: Optional[int] = Field(None, ge=50, le=200)
    voice_pitch: Optional[int] = Field(None, ge=50, le=200)
    language_code: Optional[str] = Field(None, min_length=2, max_length=10)
    is_active: Optional[bool] = None
    podcast_id: Optional[int] = None

    model_config = ConfigDict(
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "isActive": False,
                "voicePitch": 85
            }
        }
    )
