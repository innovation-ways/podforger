"""
Pydantic schemas for Caster Reference API (DD-17 Phase 7).

Request/response schemas for caster reference browsing operations.
"""

from datetime import datetime

from pydantic import BaseModel, Field


class CasterReferenceSummary(BaseModel):
    """Schema for caster reference in list view."""

    caster_ref_id: int
    caster_name: str
    voice_provider: str
    voice_model: str | None
    voice_filename: str | None
    personality_traits: str | None
    speaking_style: str | None
    bio: str | None
    gender: str | None
    age_range: str | None
    accent: str | None
    language: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CasterReferenceListResponse(BaseModel):
    """Schema for paginated caster reference list."""

    items: list[CasterReferenceSummary]
    total: int


class CasterReferenceStatistics(BaseModel):
    """Schema for caster reference statistics."""

    total_casters: int = Field(..., description="Total number of caster references")
    active_casters: int = Field(..., description="Number of active casters")
    languages: list[str] = Field(..., description="Available languages")
    voice_providers: list[str] = Field(..., description="Available voice providers")
