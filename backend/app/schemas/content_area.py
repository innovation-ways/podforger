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
    icon_name: Optional[str] = Field(None, max_length=50)
    display_order: int = Field(default=0)
    is_active: bool = Field(default=True)


class ContentAreaResponse(ContentAreaBase):
    """Response schema for content areas."""
    content_area_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)