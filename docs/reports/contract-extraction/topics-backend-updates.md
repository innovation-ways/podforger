# Topics API - Backend Pydantic Updates

**File**: `backend/app/schemas/topic.py`
**Required Changes**: Add Field(alias="...") to 4 models
**Estimated Effort**: 1-2 hours
**Priority**: 🔴 CRITICAL (Required for frontend integration)

---

## Overview

The backend Pydantic models currently use snake_case field names internally, which is correct for Python conventions. However, to support the camelCase OpenAPI contract and frontend compatibility, we need to add Field aliases that allow the API to accept and return camelCase field names while maintaining snake_case internally.

**Key Benefits**:
- ✅ Backend continues using Pythonic snake_case internally
- ✅ API accepts camelCase from frontend: `{ "topicId": 123 }`
- ✅ API returns camelCase to frontend: `{ "topicId": 123 }`
- ✅ OpenAPI contract uses camelCase: `topicId`
- ✅ TypeScript types match contract: `topicId: number`
- ✅ No breaking changes to existing backend code

---

## Models Requiring Updates

### Summary
| Model | Current Fields | Fields Needing Aliases | Priority |
|-------|----------------|------------------------|----------|
| TopicCreate | 2 | 0 | ✅ OK (no snake_case fields) |
| TopicUpdate | 3 | 0 | ✅ OK (no snake_case fields) |
| TopicResponse | 11 | 8 | 🔴 CRITICAL |
| TopicListResponse | 4 | 1 | 🔴 CRITICAL |

---

## Model 1: TopicCreate (No Changes Needed)

### Current Implementation
```python
class TopicCreate(BaseModel):
    """Schema for creating a manual topic."""

    title: str = Field(..., min_length=5, max_length=300, description="Topic title")
    description: Optional[str] = Field(None, max_length=2000, description="Topic description")
```

### Status: ✅ OK
**Reason**: No snake_case fields present. Already compatible with camelCase contract.

---

## Model 2: TopicUpdate (No Changes Needed)

### Current Implementation
```python
class TopicUpdate(BaseModel):
    """Schema for updating a topic."""

    title: Optional[str] = Field(None, min_length=5, max_length=300, description="Topic title")
    description: Optional[str] = Field(None, max_length=2000, description="Topic description")
    status: Optional[str] = Field(None, description="Topic status: 'active', 'used', or 'archived'")
```

### Status: ✅ OK
**Reason**: No snake_case fields present. Already compatible with camelCase contract.

---

## Model 3: TopicResponse (8 Fields Need Aliases)

### Current Implementation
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
        "json_schema_extra": { ... }
    }
```

### Required Updates

**Fields Needing Aliases**:
1. `topic_id` → `topicId`
2. `podcast_id` → `podcastId`
3. `topic_source` → `topicSource`
4. `is_used` → `isUsed`
5. `used_in_episode_id` → `usedInEpisodeId`
6. `relevance_score` → `relevanceScore`
7. `source_article_count` → `sourceArticleCount`
8. `created_date` → `createdDate`

**Note**: `title` and `description` already have aliases for `topic_title` and `topic_description`, so they work correctly with `populate_by_name=True`.

### Updated Implementation

```python
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime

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
                "topicId": 123,              # ✅ camelCase in examples
                "podcastId": 1,              # ✅ camelCase
                "title": "AI in Healthcare",
                "description": "Recent breakthroughs in medical AI",
                "topicSource": "manual",     # ✅ camelCase
                "isUsed": False,             # ✅ camelCase
                "usedInEpisodeId": None,     # ✅ camelCase
                "status": "active",
                "relevanceScore": 85,        # ✅ camelCase
                "sourceArticleCount": 0,     # ✅ camelCase
                "createdDate": "2025-10-28T10:30:00Z"  # ✅ camelCase
            }
        }
    )
```

### Behavior After Update

**Input (Pydantic model creation from ORM)**:
```python
# From database query (snake_case attributes)
topic = Topic(
    topic_id=123,
    podcast_id=1,
    topic_title="AI in Healthcare",
    topic_description="Recent breakthroughs",
    topic_source="manual",
    is_used=False,
    used_in_episode_id=None,
    status="active",
    relevance_score=85,
    source_article_count=0,
    created_date=datetime.now()
)

# Convert to response model
response = TopicResponse.model_validate(topic)
```

**Output (JSON response with camelCase)**:
```json
{
  "topicId": 123,
  "podcastId": 1,
  "title": "AI in Healthcare",
  "description": "Recent breakthroughs",
  "topicSource": "manual",
  "isUsed": false,
  "usedInEpisodeId": null,
  "status": "active",
  "relevanceScore": 85,
  "sourceArticleCount": 0,
  "createdDate": "2025-10-28T10:30:00Z"
}
```

---

## Model 4: TopicListResponse (1 Field Needs Alias)

### Current Implementation
```python
class TopicListResponse(BaseModel):
    """Schema for paginated list of topics."""

    topics: list[TopicResponse]
    total: int
    page: int
    page_size: int
```

### Required Updates

**Field Needing Alias**:
1. `page_size` → `pageSize`

### Updated Implementation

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
                "total": 10,
                "page": 1,
                "pageSize": 20  # ✅ camelCase in example
            }
        }
    )
```

---

## Model 5: TopicDiscoverRequest (Not Used in API)

### Current Implementation
```python
class TopicDiscoverRequest(BaseModel):
    """Schema for topic discovery request."""

    podcast_id: int = Field(..., description="Podcast ID")
    target_date: date = Field(..., description="Target date for article selection")
    target_count: int = Field(3, ge=1, le=10, description="Number of topics to discover")
```

### Status: ⚠️ NOT USED
**Reason**: This schema is not used in any of the 5 API endpoints. It appears to be for a background service or future endpoint.

**Recommendation**: If this will be used in an API endpoint, add aliases:
```python
class TopicDiscoverRequest(BaseModel):
    podcast_id: int = Field(..., alias="podcastId", description="Podcast ID")
    target_date: date = Field(..., alias="targetDate", description="Target date")
    target_count: int = Field(3, ge=1, le=10, alias="targetCount", description="Number of topics")

    model_config = ConfigDict(populate_by_name=True)
```

---

## Implementation Steps

### Step 1: Update Imports

Add `ConfigDict` to imports at the top of the file:

```python
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime, date
```

### Step 2: Update TopicResponse

Replace the entire `TopicResponse` class with the updated version above (lines 58-92 in current file).

**Changes**:
- Add `alias="camelCase"` to 8 fields
- Replace `model_config = { ... }` with `model_config = ConfigDict(...)`
- Update JSON example to use camelCase

### Step 3: Update TopicListResponse

Replace the entire `TopicListResponse` class with the updated version above (lines 94-111 in current file).

**Changes**:
- Add `alias="pageSize"` to `page_size` field
- Add `model_config = ConfigDict(populate_by_name=True)`
- Update JSON example to use camelCase

### Step 4: No Changes to TopicCreate or TopicUpdate

These models are already compatible. No changes needed.

---

## Testing the Changes

### Test 1: API Returns camelCase

**Request**:
```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/v1/podcasts/123/topics/456
```

**Expected Response**:
```json
{
  "topicId": 456,
  "podcastId": 123,
  "title": "AI in Healthcare",
  "description": "Recent breakthroughs in medical AI",
  "topicSource": "manual",
  "isUsed": false,
  "usedInEpisodeId": null,
  "status": "active",
  "relevanceScore": 100,
  "sourceArticleCount": 0,
  "createdDate": "2025-11-14T10:30:00Z"
}
```

**Verify**: All field names are camelCase (not snake_case).

---

### Test 2: API Accepts camelCase in Query Parameters

**Request**:
```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/v1/podcasts/123/topics?page=1&pageSize=20"
```

**Expected**: API accepts `pageSize` parameter (camelCase).

---

### Test 3: Backend Code Still Uses snake_case

**In Endpoint Handler**:
```python
@router.get("/{podcast_id}/topics/{topic_id}")
async def get_topic(...) -> TopicResponse:
    # Get from database (snake_case attributes)
    result = await session.execute(
        select(Topic).where(Topic.topic_id == topic_id)
    )
    topic = result.scalar_one_or_none()

    # Access attributes with snake_case (unchanged)
    print(f"Topic ID: {topic.topic_id}")  # ✅ Still works
    print(f"Podcast ID: {topic.podcast_id}")  # ✅ Still works
    print(f"Source: {topic.topic_source}")  # ✅ Still works

    # Convert to response model (automatic camelCase conversion)
    return TopicResponse.model_validate(topic)
```

**Verify**: All backend code continues to use snake_case without modification.

---

### Test 4: Frontend Receives camelCase

**In Frontend**:
```typescript
const response = await fetch('/api/v1/podcasts/123/topics/456', {
  headers: { 'Authorization': `Bearer ${token}` }
});

const topic: TopicResponse = await response.json();

console.log(topic.topicId);  // ✅ 456 (camelCase)
console.log(topic.topicSource);  // ✅ "manual" (camelCase)
console.log(topic.isUsed);  // ✅ false (camelCase)
```

**Verify**: Frontend receives camelCase field names.

---

## Rollback Procedure

If issues occur, rollback is simple:

```bash
# Revert the file
git checkout HEAD -- backend/app/schemas/topic.py

# Restart backend
docker-compose restart backend
```

**Impact of Rollback**:
- API will return snake_case field names again
- Frontend will not work with contract-generated types
- OpenAPI contract will not match API responses

---

## Migration Checklist

- [ ] Update `backend/app/schemas/topic.py`:
  - [ ] Add `ConfigDict` import
  - [ ] Update `TopicResponse` with 8 aliases
  - [ ] Update `TopicListResponse` with 1 alias
  - [ ] Update JSON examples to camelCase

- [ ] Test backend changes:
  - [ ] Start backend: `docker-compose up backend`
  - [ ] Test GET endpoint returns camelCase
  - [ ] Test POST endpoint with camelCase
  - [ ] Test query parameter `pageSize`
  - [ ] Verify backend code still uses snake_case

- [ ] Update documentation:
  - [ ] Mark backend adaptation as complete
  - [ ] Proceed to frontend type generation
  - [ ] Update README with camelCase standard

---

## Related Files

**Backend**:
- `backend/app/schemas/topic.py` - **UPDATE THIS FILE**
- `backend/app/api/v1/topics.py` - No changes needed (uses Pydantic models)
- `backend/app/models/topic.py` - No changes needed (ORM model stays snake_case)

**Contracts**:
- `api-contracts/v1/topics-api.yaml` - Already uses camelCase

**Frontend**:
- Will be updated after backend changes complete
- See `docs/reports/contract-extraction/topics-frontend-mismatches.md`

---

## Next Steps

After completing backend updates:

1. ✅ **Restart backend** and verify API returns camelCase
2. ✅ **Validate OpenAPI contract**: `openapi-spec-validator api-contracts/v1/topics-api.yaml`
3. ✅ **Generate TypeScript types**: `./scripts/validate-and-generate-types.sh`
4. ✅ **Update frontend** with generated types
5. ✅ **Test end-to-end** integration

---

**Document Status**: COMPLETE
**Version**: 1.0
**Last Updated**: 2025-11-14
**Estimated Implementation Time**: 1-2 hours
**Risk Level**: Low (backwards compatible with `populate_by_name=True`)
