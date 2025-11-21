"""
Topic Pydantic schemas for API request/response validation.
"""

from pydantic import BaseModel, Field, ConfigDict, AliasChoices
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

    # Primary Keys - Add camelCase aliases
    topic_id: int = Field(..., alias="topicId", description="Unique topic identifier")
    podcast_id: int = Field(..., alias="podcastId", description="Parent podcast ID")

    # Basic Info - Separate validation (from ORM) and serialization (to API) aliases
    title: str = Field(
        ...,
        validation_alias=AliasChoices("title", "topic_title"),
        serialization_alias="topicTitle",
        description="Topic title"
    )
    description: Optional[str] = Field(
        None,
        validation_alias=AliasChoices("description", "topic_description"),
        serialization_alias="topicDescription",
        description="Topic description"
    )

    # Metadata - Add camelCase aliases
    topic_source: str = Field(
        ...,
        alias="topicSource",
        description="Source: 'manual', 'llm', or 'search'"
    )
    is_used: bool = Field(
        ...,
        alias="isUsed",
        description="Whether topic has been used in an episode"
    )
    used_in_episode_id: Optional[int] = Field(
        None,
        alias="usedInEpisodeId",
        description="Episode ID if used"
    )
    status: str = Field(..., description="Status: 'active', 'used', or 'archived'")

    # Stats - Add camelCase aliases
    relevance_score: Optional[int] = Field(
        None,
        alias="relevanceScore",
        description="Relevance score (0-100)"
    )
    source_article_count: int = Field(
        0,
        alias="sourceArticleCount",
        description="Number of source articles"
    )

    # Timestamps - Add camelCase alias
    created_date: datetime = Field(
        ...,
        alias="createdDate",
        description="Creation timestamp"
    )

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,  # CRITICAL: Accept both snake_case and camelCase
        json_schema_extra={
            "example": {
                "topicId": 456,              # ✅ camelCase in examples
                "podcastId": 123,            # ✅ camelCase
                "topicTitle": "AI in Healthcare",  # ✅ camelCase (fixed)
                "topicDescription": "Recent breakthroughs in medical AI",  # ✅ camelCase (fixed)
                "topicSource": "manual",     # ✅ camelCase
                "isUsed": False,             # ✅ camelCase
                "usedInEpisodeId": None,     # ✅ camelCase
                "status": "active",
                "relevanceScore": 100,       # ✅ camelCase
                "sourceArticleCount": 0,     # ✅ camelCase
                "createdDate": "2025-11-14T10:30:00Z"  # ✅ camelCase
            }
        }
    )


class TopicListResponse(BaseModel):
    """Schema for paginated list of topics."""

    topics: list[TopicResponse]
    total: int
    page: int
    page_size: int = Field(..., alias="pageSize", description="Items per page")

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "topics": [],
                "total": 25,
                "page": 1,
                "pageSize": 20  # ✅ camelCase in example
            }
        }
    )
