# Podcasts Core API - Backend Pydantic Updates

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/podcasts-core-api.yaml`
**Purpose**: Enable backend to accept camelCase requests from frontend while maintaining backward compatibility

---

## Overview

This document provides **exact code changes** required to update Pydantic schemas to accept camelCase field names from frontend while maintaining backward compatibility with existing snake_case usage.

**Key Strategy**: Use `Field(alias="camelCase")` + `ConfigDict(populate_by_name=True)` to accept **both** camelCase and snake_case.

---

## Files Requiring Updates

| File | Schemas | Fields | Priority | Estimated Time |
|------|---------|--------|----------|----------------|
| `backend/app/schemas/podcast.py` | 5 | ~35 | 🔴 CRITICAL | 2-4 hours |
| `backend/app/schemas/user_podcast.py` | 7 | ~30 | 🟠 HIGH | 2-3 hours |
| `backend/app/schemas/public_podcast.py` | 3 | ~25 | 🟠 HIGH | 1-2 hours |
| `backend/app/schemas/content_area.py` | 1 | ~8 | 🟡 MEDIUM | 30 min |
| **TOTAL** | **16** | **~98** | - | **6-10 hours** |

---

## Phase 1: CRITICAL Updates (backend/app/schemas/podcast.py)

**File**: `backend/app/schemas/podcast.py`
**Priority**: 🔴 **CRITICAL** - Blocks contract compliance
**Schemas to Update**: 5

---

### 1.1 PodcastCreate (Request Schema)

**Current Code** (lines 15-46):
```python
class PodcastCreate(BaseModel):
    """Schema for creating a new podcast."""

    title: str = Field(..., min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=1000, description="Podcast description")
    language_code: str = Field(
        default="en", pattern="^[a-z]{2}$", description="ISO 639-1 language code"
    )
    target_duration_minutes: int = Field(
        default=15, ge=5, le=120, description="Target episode duration (5-120 minutes)"
    )
    topic_focus: str | None = Field(None, max_length=500, description="Topic focus description")
    eligible_host_casters: list[int] | None = Field(
        default=None, description="List of eligible host caster IDs"
    )
    eligible_guest_casters: list[int] | None = Field(
        default=None, description="List of eligible guest caster IDs"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Tech News Daily",
                "description": "Daily technology news podcast",
                "language_code": "en",
                "target_duration_minutes": 20,
                "topic_focus": "Technology, startups, AI",
                "eligible_host_casters": [1, 2],
                "eligible_guest_casters": [3, 4],
            }
        }
    }
```

**Updated Code**:
```python
from pydantic import Field, ConfigDict  # ✅ Add ConfigDict import

class PodcastCreate(BaseModel):
    """Schema for creating a new podcast."""

    title: str = Field(..., min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=1000, description="Podcast description")

    # ✅ Add alias="languageCode" to accept camelCase from frontend
    language_code: str = Field(
        default="en",
        pattern="^[a-z]{2}$",
        description="ISO 639-1 language code",
        alias="languageCode"  # ✅ NEW
    )

    # ✅ Add alias="targetDurationMinutes"
    target_duration_minutes: int = Field(
        default=15,
        ge=5,
        le=120,
        description="Target episode duration (5-120 minutes)",
        alias="targetDurationMinutes"  # ✅ NEW
    )

    # ✅ Add alias="topicFocus"
    topic_focus: str | None = Field(
        None,
        max_length=500,
        description="Topic focus description",
        alias="topicFocus"  # ✅ NEW
    )

    # ✅ Add alias="eligibleHostCasters"
    eligible_host_casters: list[int] | None = Field(
        default=None,
        description="List of eligible host caster IDs",
        alias="eligibleHostCasters"  # ✅ NEW
    )

    # ✅ Add alias="eligibleGuestCasters"
    eligible_guest_casters: list[int] | None = Field(
        default=None,
        description="List of eligible guest caster IDs",
        alias="eligibleGuestCasters"  # ✅ NEW
    )

    # ✅ Replace dict-based config with ConfigDict + populate_by_name
    model_config = ConfigDict(
        populate_by_name=True,  # ✅ CRITICAL: Accept both camelCase AND snake_case
        json_schema_extra={
            "example": {
                "title": "Tech News Daily",
                "description": "Daily technology news podcast",
                "languageCode": "en",  # ✅ Update example to camelCase
                "targetDurationMinutes": 20,
                "topicFocus": "Technology, startups, AI",
                "eligibleHostCasters": [1, 2],
                "eligibleGuestCasters": [3, 4],
            }
        }
    )
```

**Changes Summary**:
- ✅ Added `alias="camelCase"` to 5 fields (language_code, target_duration_minutes, etc.)
- ✅ Added `ConfigDict(populate_by_name=True)` to accept both naming conventions
- ✅ Updated example to use camelCase
- ✅ Maintains backward compatibility (still accepts snake_case)

---

### 1.2 PodcastUpdate (Request Schema)

**Current Code** (lines 49-76):
```python
class PodcastUpdate(BaseModel):
    """Schema for updating an existing podcast (partial update)."""

    title: str | None = Field(None, min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=1000, description="Podcast description")
    language_code: str | None = Field(
        None, pattern="^[a-z]{2}$", description="ISO 639-1 language code"
    )
    target_duration_minutes: int | None = Field(
        None, ge=5, le=120, description="Target episode duration"
    )
    topic_focus: str | None = Field(None, max_length=500, description="Topic focus description")
    eligible_host_casters: list[int] | None = Field(
        None, description="List of eligible host caster IDs"
    )
    eligible_guest_casters: list[int] | None = Field(
        None, description="List of eligible guest caster IDs"
    )
    content_area_ids: List[int] | None = Field(
        None, max_length=5, description="List of content area IDs (max 5)"
    )

    model_config = {
        "json_schema_extra": {
            "example": {"title": "Updated Podcast Title", "target_duration_minutes": 30}
        }
    }
```

**Updated Code**:
```python
class PodcastUpdate(BaseModel):
    """Schema for updating an existing podcast (partial update)."""

    title: str | None = Field(None, min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=1000, description="Podcast description")

    # ✅ Add aliases for all snake_case fields
    language_code: str | None = Field(
        None,
        pattern="^[a-z]{2}$",
        description="ISO 639-1 language code",
        alias="languageCode"  # ✅ NEW
    )

    target_duration_minutes: int | None = Field(
        None,
        ge=5,
        le=120,
        description="Target episode duration",
        alias="targetDurationMinutes"  # ✅ NEW
    )

    topic_focus: str | None = Field(
        None,
        max_length=500,
        description="Topic focus description",
        alias="topicFocus"  # ✅ NEW
    )

    eligible_host_casters: list[int] | None = Field(
        None,
        description="List of eligible host caster IDs",
        alias="eligibleHostCasters"  # ✅ NEW
    )

    eligible_guest_casters: list[int] | None = Field(
        None,
        description="List of eligible guest caster IDs",
        alias="eligibleGuestCasters"  # ✅ NEW
    )

    content_area_ids: List[int] | None = Field(
        None,
        max_length=5,
        description="List of content area IDs (max 5)",
        alias="contentAreaIds"  # ✅ NEW
    )

    model_config = ConfigDict(
        populate_by_name=True,  # ✅ NEW
        json_schema_extra={
            "example": {
                "title": "Updated Podcast Title",
                "targetDurationMinutes": 30  # ✅ camelCase
            }
        }
    )
```

**Changes Summary**:
- ✅ Added `alias="camelCase"` to 6 fields
- ✅ Added `ConfigDict(populate_by_name=True)`
- ✅ Updated example to camelCase

---

### 1.3 PodcastList (Response Schema)

**Current Code** (lines 139-170):
```python
class PodcastList(BaseModel):
    """Schema for paginated podcast list response."""

    items: list[PodcastResponse] = Field(..., description="List of podcasts")
    total_count: int = Field(..., description="Total number of podcasts matching filter")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")

    model_config = {
        "json_schema_extra": {
            "example": {
                "items": [...],
                "total_count": 1,
                "page": 1,
                "page_size": 20,
            }
        }
    }
```

**Updated Code**:
```python
class PodcastList(BaseModel):
    """Schema for paginated podcast list response."""

    items: list[PodcastResponse] = Field(..., description="List of podcasts")

    # ✅ Add aliases for pagination fields
    total_count: int = Field(
        ...,
        description="Total number of podcasts matching filter",
        serialization_alias="totalCount"  # ✅ NEW (output only)
    )

    page: int = Field(..., description="Current page number")

    page_size: int = Field(
        ...,
        description="Items per page",
        serialization_alias="pageSize"  # ✅ NEW (output only)
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "totalCount": 1,  # ✅ camelCase
                "page": 1,
                "pageSize": 20,  # ✅ camelCase
            }
        }
    )
```

**Changes Summary**:
- ✅ Added `serialization_alias="totalCount"` (response only)
- ✅ Added `serialization_alias="pageSize"` (response only)
- ✅ PodcastList is response-only, so NO `populate_by_name` needed

---

### 1.4 PodcastStats (Response Schema)

**Current Code** (lines 172-190):
```python
class PodcastStats(BaseModel):
    """Schema for podcast statistics response."""

    episode_count: int = Field(..., description="Total number of episodes")
    last_episode_date: datetime | None = Field(None, description="Date of last episode")
    total_duration_minutes: int = Field(
        ..., description="Total duration of all episodes in minutes"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "episode_count": 15,
                "last_episode_date": "2025-10-24T14:00:00Z",
                "total_duration_minutes": 450,
            }
        }
    }
```

**Updated Code**:
```python
class PodcastStats(BaseModel):
    """Schema for podcast statistics response."""

    # ✅ Add serialization_alias for all snake_case fields
    episode_count: int = Field(
        ...,
        description="Total number of episodes",
        serialization_alias="episodeCount"  # ✅ NEW
    )

    last_episode_date: datetime | None = Field(
        None,
        description="Date of last episode",
        serialization_alias="lastEpisodeDate"  # ✅ NEW
    )

    total_duration_minutes: int = Field(
        ...,
        description="Total duration of all episodes in minutes",
        serialization_alias="totalDurationMinutes"  # ✅ NEW
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "episodeCount": 15,  # ✅ camelCase
                "lastEpisodeDate": "2025-10-24T14:00:00Z",
                "totalDurationMinutes": 450,
            }
        }
    )
```

**Changes Summary**:
- ✅ Added `serialization_alias="camelCase"` to 3 fields (response only)

---

### 1.5 UserPodcastCreate (Request Schema)

**Current Code** (lines 192-209):
```python
class UserPodcastCreate(BaseModel):
    """Schema for adding user to podcast (collaboration)."""

    user_id: int = Field(..., gt=0, description="User ID to add")
    role: str = Field(
        ..., pattern="^(owner|editor|viewer)$", description="User role (owner/editor/viewer)"
    )

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        """Validate role is one of allowed values."""
        if v not in ("owner", "editor", "viewer"):
            raise ValueError("Role must be owner, editor, or viewer")
        return v

    model_config = {"json_schema_extra": {"example": {"user_id": 2, "role": "editor"}}}
```

**Updated Code**:
```python
class UserPodcastCreate(BaseModel):
    """Schema for adding user to podcast (collaboration)."""

    # ✅ Add alias="userId"
    user_id: int = Field(
        ...,
        gt=0,
        description="User ID to add",
        alias="userId"  # ✅ NEW
    )

    role: str = Field(
        ...,
        pattern="^(owner|editor|viewer)$",
        description="User role (owner/editor/viewer)"
    )

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        """Validate role is one of allowed values."""
        if v not in ("owner", "editor", "viewer"):
            raise ValueError("Role must be owner, editor, or viewer")
        return v

    model_config = ConfigDict(
        populate_by_name=True,  # ✅ NEW
        json_schema_extra={
            "example": {
                "userId": 2,  # ✅ camelCase
                "role": "editor"
            }
        }
    )
```

**Changes Summary**:
- ✅ Added `alias="userId"` to user_id field
- ✅ Added `ConfigDict(populate_by_name=True)`
- ✅ Updated example to camelCase

---

### 1.6 UserPodcastResponse (Response Schema)

**Current Code** (lines 211-232):
```python
class UserPodcastResponse(BaseModel):
    """Schema for user-podcast relationship response."""

    id: int = Field(..., description="Relationship ID")
    user_id: int = Field(..., description="User ID")
    podcast_id: int = Field(..., description="Podcast ID")
    role: str = Field(..., description="User role (owner/editor/viewer)")
    created_date: datetime = Field(..., description="Creation timestamp")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": 1,
                "user_id": 2,
                "podcast_id": 1,
                "role": "editor",
                "created_date": "2025-10-25T10:00:00Z",
            }
        },
    }
```

**Updated Code**:
```python
class UserPodcastResponse(BaseModel):
    """Schema for user-podcast relationship response."""

    id: int = Field(..., description="Relationship ID")

    # ✅ Add serialization_alias for all snake_case fields
    user_id: int = Field(
        ...,
        description="User ID",
        serialization_alias="userId"  # ✅ NEW
    )

    podcast_id: int = Field(
        ...,
        description="Podcast ID",
        serialization_alias="podcastId"  # ✅ NEW
    )

    role: str = Field(..., description="User role (owner/editor/viewer)")

    created_date: datetime = Field(
        ...,
        description="Creation timestamp",
        serialization_alias="createdDate"  # ✅ NEW
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "userId": 2,  # ✅ camelCase
                "podcastId": 1,
                "role": "editor",
                "createdDate": "2025-10-25T10:00:00Z",
            }
        }
    )
```

**Changes Summary**:
- ✅ Added `serialization_alias="camelCase"` to 3 fields (response only)

---

## Phase 2: HIGH Priority Updates

### 2.1 backend/app/schemas/user_podcast.py (7 schemas)

**Affected Schemas**:
1. `UserPodcastSummary` - 9 fields needing aliases
2. `PodcastPrivacyUpdate` - 1 field (is_public → isPublic)
3. `CollaboratorAdd` - 1 field (user_id → userId)
4. `Collaborator` - 1 field (user_id → userId)
5. `PodcastStats` - 3 fields
6. `UserDashboard` - 4 fields
7. `UserPodcastListResponse` - nested schema

**Example Update (UserPodcastSummary)**:

**Current**:
```python
class UserPodcastSummary(BaseModel):
    """Schema for user's podcast in list view."""

    podcast_id: int
    title: str
    description: str | None
    language_code: str
    target_duration_minutes: int
    topic_focus: str | None
    is_public: bool
    user_role: Literal["owner", "editor", "viewer"]
    created_at: datetime

    model_config = {"from_attributes": True}
```

**Updated**:
```python
class UserPodcastSummary(BaseModel):
    """Schema for user's podcast in list view."""

    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    description: str | None
    language_code: str = Field(..., serialization_alias="languageCode")
    target_duration_minutes: int = Field(..., serialization_alias="targetDurationMinutes")
    topic_focus: str | None = Field(None, serialization_alias="topicFocus")
    is_public: bool = Field(..., serialization_alias="isPublic")
    user_role: Literal["owner", "editor", "viewer"] = Field(..., serialization_alias="userRole")
    created_at: datetime = Field(..., serialization_alias="createdAt")

    model_config = ConfigDict(from_attributes=True)
```

**Pattern**: Add `serialization_alias="camelCase"` to all snake_case fields in response schemas.

---

### 2.2 backend/app/schemas/public_podcast.py (3 schemas)

**Affected Schemas**:
1. `PublicPodcastSummary` - 9 fields
2. `PublicPodcastDetail` - 11 fields
3. `PublicPodcastListResponse` - 4 fields

**Example Update (PublicPodcastSummary)**:

**Current**:
```python
class PublicPodcastSummary(BaseModel):
    podcast_id: int = Field(..., description="Podcast ID")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    language_code: str = Field(..., description="ISO 639-1 language code")
    topic_keywords: list[str] = Field(default_factory=list, description="Topic keywords")
    owner_username: str = Field(..., description="Owner username")
    episode_count: int = Field(..., description="Total published episode count")
    created_at: datetime = Field(..., description="Creation timestamp")
    is_public: bool = Field(..., description="Public visibility status")
```

**Updated**:
```python
class PublicPodcastSummary(BaseModel):
    podcast_id: int = Field(..., description="Podcast ID", serialization_alias="podcastId")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    language_code: str = Field(..., description="ISO 639-1 language code", serialization_alias="languageCode")
    topic_keywords: list[str] = Field(default_factory=list, description="Topic keywords", serialization_alias="topicKeywords")
    owner_username: str = Field(..., description="Owner username", serialization_alias="ownerUsername")
    episode_count: int = Field(..., description="Total published episode count", serialization_alias="episodeCount")
    created_at: datetime = Field(..., description="Creation timestamp", serialization_alias="createdAt")
    is_public: bool = Field(..., description="Public visibility status", serialization_alias="isPublic")
```

---

### 2.3 backend/app/schemas/content_area.py (1 schema)

**Affected Schema**: `ContentAreaResponse` - 8 fields

**Current**:
```python
class ContentAreaResponse(ContentAreaBase):
    """Response schema for content areas."""
    content_area_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
```

**Updated**:
```python
class ContentAreaResponse(ContentAreaBase):
    """Response schema for content areas."""
    content_area_id: int = Field(..., serialization_alias="contentAreaId")
    created_at: datetime = Field(..., serialization_alias="createdAt")
    updated_at: datetime = Field(..., serialization_alias="updatedAt")

    model_config = ConfigDict(from_attributes=True)
```

---

## Testing Changes

### Unit Tests for Alias Support

**File**: `tests/unit/schemas/test_podcast_schemas.py`

```python
"""Test Pydantic schemas accept both camelCase and snake_case."""

import pytest
from pydantic import ValidationError

from app.schemas.podcast import PodcastCreate, PodcastUpdate


def test_podcast_create_accepts_camelCase():
    """Test PodcastCreate accepts camelCase field names."""
    data = {
        "title": "Test Podcast",
        "languageCode": "en",  # ✅ camelCase
        "targetDurationMinutes": 20,
        "topicFocus": "Technology",
        "eligibleHostCasters": [1, 2],
        "eligibleGuestCasters": [3],
    }

    podcast = PodcastCreate(**data)

    assert podcast.title == "Test Podcast"
    assert podcast.language_code == "en"  # ✅ Internal field is snake_case
    assert podcast.target_duration_minutes == 20
    assert podcast.topic_focus == "Technology"
    assert podcast.eligible_host_casters == [1, 2]
    assert podcast.eligible_guest_casters == [3]


def test_podcast_create_accepts_snake_case():
    """Test PodcastCreate still accepts snake_case (backward compatibility)."""
    data = {
        "title": "Test Podcast",
        "language_code": "en",  # ✅ snake_case (legacy)
        "target_duration_minutes": 20,
        "topic_focus": "Technology",
        "eligible_host_casters": [1, 2],
        "eligible_guest_casters": [3],
    }

    podcast = PodcastCreate(**data)

    assert podcast.title == "Test Podcast"
    assert podcast.language_code == "en"
    assert podcast.target_duration_minutes == 20


def test_podcast_create_mixed_casing():
    """Test PodcastCreate accepts mixed camelCase and snake_case."""
    data = {
        "title": "Test Podcast",
        "languageCode": "en",  # camelCase
        "target_duration_minutes": 20,  # snake_case
    }

    podcast = PodcastCreate(**data)

    assert podcast.language_code == "en"
    assert podcast.target_duration_minutes == 20


def test_podcast_response_serializes_to_camelCase():
    """Test PodcastResponse serializes to camelCase in JSON output."""
    from app.schemas.podcast import PodcastResponse
    from datetime import datetime

    podcast_data = {
        "podcast_id": 1,
        "title": "Test Podcast",
        "description": "Description",
        "language_code": "en",
        "target_duration_minutes": 20,
        "topic_focus": "Tech",
        "eligible_host_casters": [1],
        "eligible_guest_casters": [2],
        "content_areas": [],
        "content_area_ids": [],
        "is_active": True,
        "created_date": datetime.now(),
    }

    response = PodcastResponse(**podcast_data)
    json_output = response.model_dump(by_alias=True)

    # ✅ Verify serialization uses camelCase
    assert "podcastId" in json_output
    assert "languageCode" in json_output
    assert "targetDurationMinutes" in json_output
    assert "topicFocus" in json_output
    assert "eligibleHostCasters" in json_output
    assert "eligibleGuestCasters" in json_output
    assert "contentAreas" in json_output
    assert "contentAreaIds" in json_output
    assert "isActive" in json_output
    assert "createdDate" in json_output

    # ✅ Verify snake_case NOT in output
    assert "podcast_id" not in json_output
    assert "language_code" not in json_output
```

### Integration Tests

**File**: `tests/integration/test_podcast_api_camelCase.py`

```python
"""Test API endpoints accept camelCase requests and return camelCase responses."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_podcast_camelCase_request(
    client: AsyncClient,
    auth_headers: dict
):
    """Test POST /api/v1/podcasts accepts camelCase request."""
    request_data = {
        "title": "Test Podcast",
        "description": "Test Description",
        "languageCode": "en",  # ✅ camelCase
        "targetDurationMinutes": 20,
        "topicFocus": "Technology",
        "eligibleHostCasters": [1, 2],
        "eligibleGuestCasters": [3],
    }

    response = await client.post(
        "/api/v1/podcasts",
        json=request_data,
        headers=auth_headers,
    )

    assert response.status_code == 201

    data = response.json()

    # ✅ Verify response uses camelCase
    assert "podcastId" in data
    assert "languageCode" in data
    assert data["languageCode"] == "en"
    assert "targetDurationMinutes" in data
    assert data["targetDurationMinutes"] == 20
    assert "topicFocus" in data
    assert "eligibleHostCasters" in data
    assert "createdDate" in data


@pytest.mark.asyncio
async def test_create_podcast_snake_case_request(
    client: AsyncClient,
    auth_headers: dict
):
    """Test POST /api/v1/podcasts still accepts snake_case (backward compatibility)."""
    request_data = {
        "title": "Test Podcast",
        "language_code": "en",  # ✅ snake_case (legacy)
        "target_duration_minutes": 20,
    }

    response = await client.post(
        "/api/v1/podcasts",
        json=request_data,
        headers=auth_headers,
    )

    # ✅ Should still work
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_update_podcast_camelCase_request(
    client: AsyncClient,
    auth_headers: dict,
    test_podcast_id: int
):
    """Test PUT /api/v1/podcasts/{id} accepts camelCase request."""
    request_data = {
        "title": "Updated Title",
        "targetDurationMinutes": 30,  # ✅ camelCase
        "contentAreaIds": [1, 2],  # ✅ camelCase
    }

    response = await client.put(
        f"/api/v1/podcasts/{test_podcast_id}",
        json=request_data,
        headers=auth_headers,
    )

    assert response.status_code == 200

    data = response.json()
    assert data["title"] == "Updated Title"
    assert data["targetDurationMinutes"] == 30
```

---

## Deployment Strategy

### Step 1: Update Backend Schemas (No Breaking Changes)

1. **Apply Phase 1 changes** (podcast.py) - ~2-4 hours
2. **Run tests**: `pytest tests/unit/schemas/test_podcast_schemas.py`
3. **Deploy to dev**: Verify existing snake_case API clients still work
4. **Test camelCase**: Send camelCase requests, verify acceptance

### Step 2: Apply Phase 2 Changes

1. **Update user_podcast.py** - ~2-3 hours
2. **Update public_podcast.py** - ~1-2 hours
3. **Update content_area.py** - ~30 min
4. **Run full test suite**: `pytest tests/`

### Step 3: Validate Contract

```bash
pip install openapi-spec-validator
openapi-spec-validator api-contracts/v1/podcasts-core-api.yaml
```

### Step 4: Generate TypeScript Types

```bash
npm install -g openapi-typescript
openapi-typescript api-contracts/v1/podcasts-core-api.yaml \
  --output frontend/src/types/api/podcasts.generated.ts
```

---

## Summary

### Changes Required

- **Files**: 4 Python schema files
- **Schemas**: 16 Pydantic models
- **Fields**: ~98 field alias additions
- **Estimated Time**: 6-10 hours
- **Breaking Changes**: **NONE** (backward compatible)

### Benefits After Update

✅ Backend accepts **both** camelCase and snake_case requests
✅ Backend returns camelCase responses (contract compliant)
✅ TypeScript type generation enabled
✅ Zero downtime migration (backward compatible)
✅ Frontend can use auto-generated types
✅ Contract-first development workflow established

---

**Document Status**: COMPLETE
**Version**: 1.0
**Last Updated**: 2025-11-14
**Ready For**: Implementation
