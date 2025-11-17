"""
Content area schemas for API requests and responses.
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime


class ContentAreaBase(BaseModel):
    """Base schema for content areas."""

    name: str = Field(..., max_length=100)
    slug: str = Field(..., max_length=100)
    description: Optional[str] = None

    icon_name: Optional[str] = Field(
        None,
        max_length=50,
        alias="iconName"
    )

    display_order: int = Field(
        default=0,
        alias="displayOrder"
    )

    is_active: bool = Field(
        default=True,
        alias="isActive"
    )

    model_config = ConfigDict(populate_by_name=True)


class ContentAreaResponse(ContentAreaBase):
    """Response schema for content areas."""

    content_area_id: int = Field(..., alias="contentAreaId")
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )