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
    icon_name: Optional[str] = Field(None, max_length=50, serialization_alias="iconName")
    display_order: int = Field(default=0, serialization_alias="displayOrder")
    is_active: bool = Field(default=True, serialization_alias="isActive")


class ContentAreaResponse(ContentAreaBase):
    """Response schema for content areas."""
    content_area_id: int = Field(..., serialization_alias="contentAreaId")
    created_at: datetime = Field(..., serialization_alias="createdAt")
    updated_at: datetime = Field(..., serialization_alias="updatedAt")

    model_config = ConfigDict(from_attributes=True)