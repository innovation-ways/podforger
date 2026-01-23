"""
Content area schemas for API requests and responses.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ContentAreaBase(BaseModel):
    """Base schema for content areas."""

    name: str = Field(..., max_length=100)
    slug: str = Field(..., max_length=100)
    description: str | None = None

    icon_name: str | None = Field(None, max_length=50, alias="iconName")

    display_order: int = Field(default=0, alias="displayOrder")

    is_active: bool = Field(default=True, alias="isActive")

    default_cover_filename: str | None = Field(
        default=None, alias="defaultCoverFilename"
    )  # F113: Default podcast cover

    model_config = ConfigDict(populate_by_name=True)


class ContentAreaResponse(ContentAreaBase):
    """Response schema for content areas."""

    content_area_id: int = Field(..., alias="contentAreaId")
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
