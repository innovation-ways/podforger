# AI Agent Prompt: Update Topics API Pydantic Models

**Contract**: `api-contracts/v1/topics-api.yaml`
**Target File**: `backend/app/schemas/topic.py`
**Task**: Add camelCase aliases to 2 Pydantic models (~9 fields)
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the Topics API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` to snake_case fields
- ✅ Add `model_config = ConfigDict(populate_by_name=True)` to all models
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic
- ✅ Update model_config dictionary syntax to ConfigDict
- ✅ Maintain all existing imports and dependencies

---

## Files to Update

### File 1: `backend/app/schemas/topic.py` (2 models, 9 fields)

---

## Import Requirements

Ensure these imports are present at the top of the file:

```python
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime, date
```

---

## File: backend/app/schemas/topic.py

**Location**: `/home/user/podforger/backend/app/schemas/topic.py`

### Model 1: TopicCreate (No Changes Needed)

**Status**: ✅ OK - No snake_case fields present

**Current Code**:
```python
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
```

**Action**: No changes required - already compatible with camelCase contract.

---

### Model 2: TopicUpdate (No Changes Needed)

**Status**: ✅ OK - No snake_case fields present

**Current Code**:
```python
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
```

**Action**: No changes required - already compatible with camelCase contract.

---

### Model 3: TopicDiscoverRequest (Not Used in API Endpoints)

**Status**: ⚠️ NOT USED - Internal/background service only

**Current Code**:
```python
class TopicDiscoverRequest(BaseModel):
    """Schema for topic discovery request."""

    podcast_id: int = Field(..., description="Podcast ID")
    target_date: date = Field(..., description="Target date for article selection")
    target_count: int = Field(3, ge=1, le=10, description="Number of topics to discover")
```

**Optional Update** (if this will be exposed as an API endpoint):
```python
class TopicDiscoverRequest(BaseModel):
    """Schema for topic discovery request."""

    podcast_id: int = Field(..., alias="podcastId", description="Podcast ID")
    target_date: date = Field(..., alias="targetDate", description="Target date for article selection")
    target_count: int = Field(3, ge=1, le=10, alias="targetCount", description="Number of topics to discover")

    model_config = ConfigDict(populate_by_name=True)
```

**Action**: Skip for now (not used in current API endpoints).

---

### Model 4: TopicResponse (8 Fields Need Aliases)

**Changes Required**: Add aliases to 8 fields

**Current Code**:
```python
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
```

**Updated Code**:
```python
class TopicResponse(BaseModel):
    """Schema for topic response."""

    # Primary Keys - Add camelCase aliases
    topic_id: int = Field(..., alias="topicId", description="Unique topic identifier")
    podcast_id: int = Field(..., alias="podcastId", description="Parent podcast ID")

    # Basic Info - Keep existing aliases (they work with populate_by_name)
    title: str = Field(..., description="Topic title", alias="topic_title")
    description: Optional[str] = Field(None, alias="topic_description", description="Topic description")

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
                "title": "AI in Healthcare",
                "description": "Recent breakthroughs in medical AI",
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
```

**Fields Updated**: 8
- `topic_id` → `topicId`
- `podcast_id` → `podcastId`
- `topic_source` → `topicSource`
- `is_used` → `isUsed`
- `used_in_episode_id` → `usedInEpisodeId`
- `relevance_score` → `relevanceScore`
- `source_article_count` → `sourceArticleCount`
- `created_date` → `createdDate`

**Note**: `title` and `description` already have aliases (`topic_title`, `topic_description`) which work with `populate_by_name=True`.

---

### Model 5: TopicListResponse (1 Field Needs Alias)

**Changes Required**: Add alias to 1 field

**Current Code**:
```python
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
```

**Updated Code**:
```python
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
```

**Fields Updated**: 1
- `page_size` → `pageSize`

---

## Testing Requirements

After making the changes, verify that:

### 1. Import Check
```bash
cd /home/user/podforger/backend
python -c "from app.schemas.topic import TopicCreate, TopicUpdate, TopicResponse, TopicListResponse; print('All imports successful')"
```

### 2. CamelCase Acceptance Test
```python
from app.schemas.topic import TopicResponse, TopicListResponse
from datetime import datetime

# Test TopicResponse accepts camelCase
topic_data = {
    "topicId": 456,
    "podcastId": 123,
    "title": "AI in Healthcare",
    "description": "Recent breakthroughs in medical AI",
    "topicSource": "manual",
    "isUsed": False,
    "usedInEpisodeId": None,
    "status": "active",
    "relevanceScore": 100,
    "sourceArticleCount": 0,
    "createdDate": "2025-11-14T10:30:00Z",
}
topic = TopicResponse(**topic_data)
assert topic.topic_id == 456
assert topic.topic_source == "manual"
print("✅ TopicResponse camelCase acceptance works")

# Test TopicListResponse accepts camelCase
list_data = {
    "topics": [topic_data],
    "total": 25,
    "page": 1,
    "pageSize": 20,
}
topic_list = TopicListResponse(**list_data)
assert topic_list.page_size == 20
print("✅ TopicListResponse camelCase acceptance works")
```

### 3. Serialization Test
```python
# Test camelCase serialization
serialized = topic.model_dump(by_alias=True)
assert "topicId" in serialized
assert "podcastId" in serialized
assert "topicSource" in serialized
assert "isUsed" in serialized
assert "usedInEpisodeId" in serialized
assert "relevanceScore" in serialized
assert "sourceArticleCount" in serialized
assert "createdDate" in serialized
assert "topic_id" not in serialized  # snake_case should NOT appear
print("✅ CamelCase serialization works")
```

---

## Critical Rules

**DO NOT**:
- ❌ Remove or modify existing field validators
- ❌ Change field types or constraints
- ❌ Remove existing methods
- ❌ Modify database field names
- ❌ Change default values
- ❌ Remove backward compatibility (populate_by_name=True is required)

**DO**:
- ✅ Only add `alias="camelCase"` parameters to Field()
- ✅ Only update `model_config` syntax from dict to ConfigDict
- ✅ Preserve all existing validation logic
- ✅ Keep all existing imports
- ✅ Maintain exact field order
- ✅ Update JSON examples to use camelCase

---

## Summary of Changes

| Model | Fields Updated | Status |
|-------|---------------|--------|
| TopicCreate | 0 | ✅ OK (no changes) |
| TopicUpdate | 0 | ✅ OK (no changes) |
| TopicDiscoverRequest | 0 | ⚠️ Skip (not in API) |
| TopicResponse | 8 | 🔴 UPDATE REQUIRED |
| TopicListResponse | 1 | 🔴 UPDATE REQUIRED |
| **TOTAL** | **9 fields** | **2 models** |

---

## Expected Outcome

After applying these changes:

1. ✅ Backend accepts camelCase requests from frontend
2. ✅ Backend returns camelCase responses to frontend
3. ✅ Backend still accepts snake_case (backward compatibility)
4. ✅ Internal code still uses snake_case (database compatibility)
5. ✅ OpenAPI contract matches actual API behavior
6. ✅ TypeScript type generation will produce correct types
7. ✅ No breaking changes (dual support during migration)

---

## Validation Command

After making changes, run:
```bash
cd /home/user/podforger/backend
python -m pytest tests/unit/schemas/ -v -k topic
python -m pytest tests/integration/api/v1/test_topics.py -v
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/topics-api.yaml`
- **Backend Update Spec**: `docs/reports/contract-extraction/topics-backend-updates.md`
- **Frontend Mismatches**: `docs/reports/contract-extraction/topics-frontend-mismatches.md`

---

**Agent Instructions**: Read this entire document, then update `backend/app/schemas/topic.py` with the exact changes specified above. Update only the 2 models that need changes (TopicResponse and TopicListResponse). Preserve all existing code except where explicitly instructed to modify.
