"""
Topic Pydantic schemas for API request/response validation.
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date


class TopicCreate(BaseModel):
    """Schema for creating a manual topic.

    Manual topics are created by users and have highest priority when selecting
    topics for episode generation.
    """

    title: str = Field(..., min_length=5, max_length=300, description="Topic title")
    description: Optional[str] = Field(None, max_length=2000, description="Topic description")

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "The Future of AI in Healthcare",
                "description": "Exploring recent breakthroughs in AI-powered medical diagnosis and treatment planning"
            }
        }
    }


class TopicDiscoverRequest(BaseModel):
    """Schema for topic discovery request."""

    podcast_id: int = Field(..., description="Podcast ID")
    target_date: date = Field(..., description="Target date for article selection")
    target_count: int = Field(3, ge=1, le=10, description="Number of topics to discover")


class TopicUpdate(BaseModel):
    """Schema for updating a topic.

    Can update title, description, or status. Used to archive topics or modify details.
    """

    title: Optional[str] = Field(None, min_length=5, max_length=300, description="Topic title")
    description: Optional[str] = Field(None, max_length=2000, description="Topic description")
    status: Optional[str] = Field(None, description="Topic status: 'active', 'used', or 'archived'")

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Updated Topic Title",
                "status": "archived"
            }
        }
    }


class TopicResponse(BaseModel):
    """Schema for topic response."""

    topic_id: int
    podcast_id: int
    title: str = Field(..., description="Topic title", alias="topic_title")
    description: Optional[str] = Field(None, alias="topic_description")
    topic_source: str = Field(..., description="Source: 'manual', 'llm', or 'search'")
    is_used: bool = Field(..., description="Whether topic has been used in an episode")
    used_in_episode_id: Optional[int] = Field(None, description="Episode ID if used")
    status: str = Field(..., description="Status: 'active', 'used', or 'archived'")
    relevance_score: Optional[int] = Field(None, description="Relevance score (0-100)")
    source_article_count: int = Field(0, description="Number of source articles")
    created_date: datetime = Field(..., description="Creation timestamp")

    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
        "json_schema_extra": {
            "example": {
                "topic_id": 123,
                "podcast_id": 1,
                "title": "AI in Healthcare",
                "description": "Recent breakthroughs in medical AI",
                "topic_source": "manual",
                "is_used": False,
                "used_in_episode_id": None,
                "status": "active",
                "relevance_score": 85,
                "source_article_count": 0,
                "created_date": "2025-10-28T10:30:00Z"
            }
        }
    }


class TopicListResponse(BaseModel):
    """Schema for paginated list of topics."""

    topics: list[TopicResponse]
    total: int
    page: int
    page_size: int

    model_config = {
        "json_schema_extra": {
            "example": {
                "topics": [],
                "total": 10,
                "page": 1,
                "page_size": 20
            }
        }
    }
