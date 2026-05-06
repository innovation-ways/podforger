"""
Pydantic schemas for Caster API requests and responses.

Provides validation and serialization for caster CRUD operations.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from app.schemas.constants import (
    MAX_BIO_LENGTH,
    MAX_CASTER_NAME_LENGTH,
    MAX_LANGUAGE_CODE_LENGTH,
    MAX_ROLE_LENGTH,
    MAX_VOICE_FILENAME_LENGTH,
    MAX_VOICE_PROVIDER_LENGTH,
)


class CasterBase(BaseModel):
    """Base schema with common caster fields."""

    caster_name: str = Field(
        ..., min_length=1, max_length=MAX_CASTER_NAME_LENGTH, description="Caster display name"
    )
    caster_bio: str = Field(
        ..., min_length=1, max_length=MAX_BIO_LENGTH, description="Caster biography"
    )
    role: str = Field(
        ...,
        pattern="^(host|guest)$",
        max_length=MAX_ROLE_LENGTH,
        description="Role: 'host' or 'guest'",
    )
    personality_traits: dict[str, Any] | None = Field(
        None, description="Personality traits (JSONB)"
    )
    expertise_areas: list[str] | None = Field(None, description="Array of expertise areas")
    voice_provider: str = Field(
        ..., min_length=1, max_length=MAX_VOICE_PROVIDER_LENGTH, description="Voice provider"
    )
    voice_filename: str = Field(
        ..., min_length=1, max_length=MAX_VOICE_FILENAME_LENGTH, description="Voice filename"
    )
    voice_speed: int = Field(
        default=100, ge=50, le=200, description="Voice speed (50-200, 100=normal)"
    )
    voice_pitch: int = Field(
        default=100, ge=50, le=200, description="Voice pitch (50-200, 100=normal)"
    )
    language_code: str = Field(
        default="en", min_length=2, max_length=MAX_LANGUAGE_CODE_LENGTH, description="Language code"
    )
    is_active: bool = Field(default=True, description="Active status")

    model_config = ConfigDict(populate_by_name=True, alias_generator=to_camel)


class CasterCreateRequest(CasterBase):
    """Schema for creating a new caster."""

    # podcast_id is optional for admin-created casters (can be standalone)
    podcast_id: int | None = Field(None, description="Podcast ID this caster belongs to")


class CasterUpdateRequest(BaseModel):
    """
    Schema for updating a caster.

    All fields are optional to support partial updates.
    Only provided fields will be updated.
    Accepts both camelCase and snake_case field names.
    """

    caster_name: str | None = Field(None, min_length=1, max_length=MAX_CASTER_NAME_LENGTH)
    caster_bio: str | None = Field(None, min_length=1, max_length=MAX_BIO_LENGTH)
    role: str | None = Field(None, pattern="^(host|guest)$", max_length=MAX_ROLE_LENGTH)
    personality_traits: dict[str, Any] | None = None
    expertise_areas: list[str] | None = None
    voice_provider: str | None = Field(None, min_length=1, max_length=MAX_VOICE_PROVIDER_LENGTH)
    voice_filename: str | None = Field(None, min_length=1, max_length=MAX_VOICE_FILENAME_LENGTH)
    voice_speed: int | None = Field(None, ge=50, le=200)
    voice_pitch: int | None = Field(None, ge=50, le=200)
    language_code: str | None = Field(None, min_length=2, max_length=MAX_LANGUAGE_CODE_LENGTH)
    is_active: bool | None = None
    podcast_id: int | None = None

    model_config = ConfigDict(
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={"example": {"isActive": False, "voicePitch": 85}},
    )
