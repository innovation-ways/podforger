# Podcasts Core API - Backend Pydantic Update Plan

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/podcasts-core-api.yaml`
**Backend Schemas**: `backend/app/schemas/`

---

## Overview

This document provides step-by-step instructions to update backend Pydantic schemas to accept **camelCase** input from frontend while maintaining **snake_case** internal field names.

**Goal**: Enable bidirectional camelCase support:
- ✅ **Input (Request)**: Accept camelCase from frontend via `alias="camelCase"`
- ✅ **Output (Response)**: Return camelCase to frontend via `serialization_alias="camelCase"`
- ✅ **Internal**: Keep snake_case for Python code consistency
- ✅ **Backward Compatible**: Still accept snake_case input via `populate_by_name=True`

---

## Files Requiring Updates

### Summary

| File | Schemas to Update | Total Fields | Estimated Time |
|------|-------------------|--------------|----------------|
| `backend/app/schemas/podcast.py` | 3 schemas | ~15 fields | 30 mins |
| `backend/app/schemas/user_podcast.py` | 7 schemas | ~25 fields | 45 mins |
| `backend/app/schemas/public_podcast.py` | 3 schemas | ~20 fields | 30 mins |
| **Total** | **13 schemas** | **~60 fields** | **~1.5 hours** |

---

## Part 1: backend/app/schemas/podcast.py

### Schema 1: PodcastCreate (Lines 15-46)

**Status**: ❌ Missing input aliases
**Impact**: POST /api/v1/podcasts rejects camelCase requests

**Current Code**:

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

**Updated Code** (with camelCase input support):

```python
from pydantic import BaseModel, Field, ConfigDict

class PodcastCreate(BaseModel):
    """Schema for creating a new podcast."""

    title: str = Field(..., min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=1000, description="Podcast description")

    # ✅ ADDED: alias for camelCase input
    language_code: str = Field(
        default="en",
        pattern="^[a-z]{2}$",
        description="ISO 639-1 language code",
        alias="languageCode"  # ← NEW: Accept camelCase from frontend
    )

    # ✅ ADDED: alias for camelCase input
    target_duration_minutes: int = Field(
        default=15,
        ge=5,
        le=120,
        description="Target episode duration (5-120 minutes)",
        alias="targetDurationMinutes"  # ← NEW: Accept camelCase from frontend
    )

    # ✅ ADDED: alias for camelCase input
    topic_focus: str | None = Field(
        None,
        max_length=500,
        description="Topic focus description",
        alias="topicFocus"  # ← NEW: Accept camelCase from frontend
    )

    # ✅ ADDED: alias for camelCase input
    eligible_host_casters: list[int] | None = Field(
        default=None,
        description="List of eligible host caster IDs",
        alias="eligibleHostCasters"  # ← NEW: Accept camelCase from frontend
    )

    # ✅ ADDED: alias for camelCase input
    eligible_guest_casters: list[int] | None = Field(
        default=None,
        description="List of eligible guest caster IDs",
        alias="eligibleGuestCasters"  # ← NEW: Accept camelCase from frontend
    )

    # ✅ UPDATED: Use ConfigDict for populate_by_name
    model_config = ConfigDict(
        populate_by_name=True,  # ← NEW: Accept both snake_case and camelCase
        json_schema_extra={
            "example": {
                # ✅ UPDATED: Examples now use camelCase (matches frontend)
                "title": "Tech News Daily",
                "description": "Daily technology news podcast",
                "languageCode": "en",  # ← CHANGED from language_code
                "targetDurationMinutes": 20,  # ← CHANGED from target_duration_minutes
                "topicFocus": "Technology, startups, AI",  # ← CHANGED from topic_focus
                "eligibleHostCasters": [1, 2],  # ← CHANGED from eligible_host_casters
                "eligibleGuestCasters": [3, 4],  # ← CHANGED from eligible_guest_casters
            }
        }
    )
```

**Changes Made**:
1. ✅ Added `alias="camelCase"` to 5 fields
2. ✅ Changed `model_config` from dict to `ConfigDict(populate_by_name=True)`
3. ✅ Updated examples to use camelCase
4. ✅ Added import: `from pydantic import ConfigDict`

**Testing**:

```python
# Test 1: camelCase input (frontend format)
data_camel = {
    "title": "Test Podcast",
    "languageCode": "en",  # ✅ Now accepted
    "targetDurationMinutes": 20,  # ✅ Now accepted
}
podcast = PodcastCreate(**data_camel)
assert podcast.language_code == "en"  # ✅ Internal field is snake_case
assert podcast.target_duration_minutes == 20

# Test 2: snake_case input (backward compatible)
data_snake = {
    "title": "Test Podcast",
    "language_code": "en",  # ✅ Still works
    "target_duration_minutes": 20,  # ✅ Still works
}
podcast = PodcastCreate(**data_snake)
assert podcast.language_code == "en"
```

---

### Schema 2: PodcastUpdate (Lines 49-75)

**Status**: ❌ Missing input aliases
**Impact**: PUT /api/v1/podcasts/{id} rejects camelCase requests

**Current Code**:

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
from typing import List
from pydantic import BaseModel, Field, ConfigDict

class PodcastUpdate(BaseModel):
    """Schema for updating an existing podcast (partial update)."""

    title: str | None = Field(None, min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=1000, description="Podcast description")

    # ✅ ADDED: alias for camelCase input
    language_code: str | None = Field(
        None,
        pattern="^[a-z]{2}$",
        description="ISO 639-1 language code",
        alias="languageCode"
    )

    # ✅ ADDED: alias for camelCase input
    target_duration_minutes: int | None = Field(
        None,
        ge=5,
        le=120,
        description="Target episode duration",
        alias="targetDurationMinutes"
    )

    # ✅ ADDED: alias for camelCase input
    topic_focus: str | None = Field(
        None,
        max_length=500,
        description="Topic focus description",
        alias="topicFocus"
    )

    # ✅ ADDED: alias for camelCase input
    eligible_host_casters: list[int] | None = Field(
        None,
        description="List of eligible host caster IDs",
        alias="eligibleHostCasters"
    )

    # ✅ ADDED: alias for camelCase input
    eligible_guest_casters: list[int] | None = Field(
        None,
        description="List of eligible guest caster IDs",
        alias="eligibleGuestCasters"
    )

    # ✅ ADDED: alias for camelCase input
    content_area_ids: List[int] | None = Field(
        None,
        max_length=5,
        description="List of content area IDs (max 5)",
        alias="contentAreaIds"
    )

    # ✅ UPDATED: Use ConfigDict
    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "title": "Updated Podcast Title",
                "targetDurationMinutes": 30  # ← CHANGED to camelCase
            }
        }
    )
```

**Changes Made**:
1. ✅ Added `alias="camelCase"` to 6 fields
2. ✅ Changed `model_config` to `ConfigDict(populate_by_name=True)`
3. ✅ Updated example to use camelCase

---

### Schema 3: PodcastResponse (Lines 78-137)

**Status**: ✅ Already has `serialization_alias` - **NO CHANGES NEEDED**

```python
class PodcastResponse(BaseModel):
    """Schema for podcast response."""

    podcast_id: int = Field(..., description="Podcast ID", serialization_alias="podcastId")  # ✅ Already correct
    # ... rest of fields already have serialization_alias
```

**Action**: ✅ **SKIP** - This schema is already compliant

---

### Schema 4: UserPodcastCreate (Lines 192-208)

**Status**: ❌ Missing input alias for user_id
**Impact**: POST /api/v1/podcasts/{id}/users rejects camelCase

**Current Code**:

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
from pydantic import BaseModel, Field, field_validator, ConfigDict

class UserPodcastCreate(BaseModel):
    """Schema for adding user to podcast (collaboration)."""

    # ✅ ADDED: alias for camelCase input
    user_id: int = Field(..., gt=0, description="User ID to add", alias="userId")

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

    # ✅ UPDATED: Use ConfigDict and camelCase example
    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={"example": {"userId": 2, "role": "editor"}}  # ← CHANGED to camelCase
    )
```

**Changes Made**:
1. ✅ Added `alias="userId"` to user_id field
2. ✅ Changed `model_config` to `ConfigDict(populate_by_name=True)`
3. ✅ Updated example to use camelCase
4. ✅ Added import: `from pydantic import ConfigDict`

---

## Part 2: backend/app/schemas/user_podcast.py

### Schema 5: UserPodcastSummary (Lines 13-26)

**Status**: ❌ Missing serialization aliases for output
**Impact**: GET /api/v1/users/me/podcasts returns snake_case

**Current Code**:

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

**Updated Code**:

```python
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Literal

class UserPodcastSummary(BaseModel):
    """Schema for user's podcast in list view."""

    # ✅ ADDED: serialization_alias for camelCase output
    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    description: str | None

    # ✅ ADDED: serialization_alias for camelCase output
    language_code: str = Field(..., serialization_alias="languageCode")

    # ✅ ADDED: serialization_alias for camelCase output
    target_duration_minutes: int = Field(..., serialization_alias="targetDurationMinutes")

    # ✅ ADDED: serialization_alias for camelCase output
    topic_focus: str | None = Field(None, serialization_alias="topicFocus")

    # ✅ ADDED: serialization_alias for camelCase output
    is_public: bool = Field(..., serialization_alias="isPublic")

    # ✅ ADDED: serialization_alias for camelCase output
    user_role: Literal["owner", "editor", "viewer"] = Field(..., serialization_alias="userRole")

    # ✅ ADDED: serialization_alias for camelCase output
    created_at: datetime = Field(..., serialization_alias="createdAt")

    model_config = {"from_attributes": True}
```

**Changes Made**:
1. ✅ Added `serialization_alias="camelCase"` to 7 fields
2. ✅ Wrapped all fields with `Field(...)`
3. ✅ Added import: `from pydantic import Field`

---

### Schema 6: PodcastPrivacyUpdate (Lines 36-39)

**Status**: ❌ Missing input alias
**Impact**: PATCH /api/v1/users/me/podcasts/{id}/privacy rejects camelCase

**Current Code**:

```python
class PodcastPrivacyUpdate(BaseModel):
    """Schema for updating podcast privacy."""

    is_public: bool = Field(..., description="Public visibility setting")
```

**Updated Code**:

```python
from pydantic import BaseModel, Field, ConfigDict

class PodcastPrivacyUpdate(BaseModel):
    """Schema for updating podcast privacy."""

    # ✅ ADDED: alias for camelCase input
    is_public: bool = Field(
        ...,
        description="Public visibility setting",
        alias="isPublic"
    )

    # ✅ ADDED: ConfigDict for populate_by_name
    model_config = ConfigDict(populate_by_name=True)
```

**Changes Made**:
1. ✅ Added `alias="isPublic"` to is_public field
2. ✅ Added `model_config = ConfigDict(populate_by_name=True)`

---

### Schema 7: CollaboratorAdd (Lines 42-46)

**Status**: ❌ Missing input alias for user_id
**Impact**: POST /api/v1/users/me/podcasts/{id}/collaborators rejects camelCase

**Current Code**:

```python
class CollaboratorAdd(BaseModel):
    """Schema for adding collaborator."""

    user_id: int = Field(..., description="User ID to add as collaborator")
    role: Literal["owner", "editor", "viewer"] = Field(..., description="Collaborator role")
```

**Updated Code**:

```python
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal

class CollaboratorAdd(BaseModel):
    """Schema for adding collaborator."""

    # ✅ ADDED: alias for camelCase input
    user_id: int = Field(
        ...,
        description="User ID to add as collaborator",
        alias="userId"
    )

    role: Literal["owner", "editor", "viewer"] = Field(..., description="Collaborator role")

    # ✅ ADDED: ConfigDict for populate_by_name
    model_config = ConfigDict(populate_by_name=True)
```

**Changes Made**:
1. ✅ Added `alias="userId"` to user_id field
2. ✅ Added `model_config = ConfigDict(populate_by_name=True)`

---

### Schema 8: Collaborator (Lines 55-61)

**Status**: ❌ Missing serialization alias for user_id
**Impact**: GET /api/v1/users/me/podcasts/{id}/collaborators returns snake_case

**Current Code**:

```python
class Collaborator(BaseModel):
    """Schema for collaborator information."""

    user_id: int
    username: str
    role: Literal["owner", "editor", "viewer"]
```

**Updated Code**:

```python
from pydantic import BaseModel, Field
from typing import Literal

class Collaborator(BaseModel):
    """Schema for collaborator information."""

    # ✅ ADDED: serialization_alias for camelCase output
    user_id: int = Field(..., serialization_alias="userId")
    username: str
    role: Literal["owner", "editor", "viewer"]
```

**Changes Made**:
1. ✅ Added `serialization_alias="userId"` to user_id field
2. ✅ Added import: `from pydantic import Field`

---

### Schema 9: PodcastStats (Lines 63-70)

**Status**: ❌ Missing serialization aliases
**Impact**: GET /api/v1/users/me/podcasts/{id}/stats returns snake_case

**Current Code**:

```python
class PodcastStats(BaseModel):
    """Schema for podcast statistics."""

    episode_count: int
    total_duration_minutes: int
    last_episode_date: datetime | None
    subscriber_count: int
```

**Updated Code**:

```python
from pydantic import BaseModel, Field
from datetime import datetime

class PodcastStats(BaseModel):
    """Schema for podcast statistics."""

    # ✅ ADDED: serialization_alias for camelCase output
    episode_count: int = Field(..., serialization_alias="episodeCount")

    # ✅ ADDED: serialization_alias for camelCase output
    total_duration_minutes: int = Field(..., serialization_alias="totalDurationMinutes")

    # ✅ ADDED: serialization_alias for camelCase output
    last_episode_date: datetime | None = Field(None, serialization_alias="lastEpisodeDate")

    # ✅ ADDED: serialization_alias for camelCase output
    subscriber_count: int = Field(..., serialization_alias="subscriberCount")
```

**Changes Made**:
1. ✅ Added `serialization_alias="camelCase"` to 4 fields

---

### Schema 10: UserDashboard (Lines 72-79)

**Status**: ❌ Missing serialization aliases
**Impact**: GET /api/v1/users/me/dashboard returns snake_case

**Current Code**:

```python
class UserDashboard(BaseModel):
    """Schema for user dashboard summary."""

    total_podcasts: int
    public_podcasts: int
    total_episodes: int
    recent_episodes: list[dict]
```

**Updated Code**:

```python
from pydantic import BaseModel, Field

class UserDashboard(BaseModel):
    """Schema for user dashboard summary."""

    # ✅ ADDED: serialization_alias for camelCase output
    total_podcasts: int = Field(..., serialization_alias="totalPodcasts")

    # ✅ ADDED: serialization_alias for camelCase output
    public_podcasts: int = Field(..., serialization_alias="publicPodcasts")

    # ✅ ADDED: serialization_alias for camelCase output
    total_episodes: int = Field(..., serialization_alias="totalEpisodes")

    # ✅ ADDED: serialization_alias for camelCase output
    recent_episodes: list[dict] = Field(..., serialization_alias="recentEpisodes")
```

**Changes Made**:
1. ✅ Added `serialization_alias="camelCase"` to 4 fields

---

## Part 3: backend/app/schemas/public_podcast.py

### Schema 11: PublicPodcastSummary (Lines 13-41)

**Status**: ❌ Missing serialization aliases
**Impact**: GET /api/v1/public/podcasts returns snake_case

**Current Code**:

```python
class PublicPodcastSummary(BaseModel):
    """Schema for public podcast summary in list view."""

    podcast_id: int = Field(..., description="Podcast ID")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    language_code: str = Field(..., description="ISO 639-1 language code")
    topic_keywords: list[str] = Field(default_factory=list, description="Topic keywords")
    owner_username: str = Field(..., description="Owner username")
    episode_count: int = Field(..., description="Total published episode count")
    created_at: datetime = Field(..., description="Creation timestamp")
    is_public: bool = Field(..., description="Public visibility status (always True in this context)")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "podcast_id": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast covering AI, startups, and innovation",
                "language_code": "en",
                "topic_keywords": ["technology", "AI", "startups"],
                "owner_username": "techhost",
                "episode_count": 45,
                "created_at": "2025-01-15T10:00:00Z",
                "is_public": True,
            }
        },
    }
```

**Updated Code**:

```python
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime

class PublicPodcastSummary(BaseModel):
    """Schema for public podcast summary in list view."""

    # ✅ ADDED: serialization_alias for camelCase output
    podcast_id: int = Field(..., description="Podcast ID", serialization_alias="podcastId")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")

    # ✅ ADDED: serialization_alias for camelCase output
    language_code: str = Field(..., description="ISO 639-1 language code", serialization_alias="languageCode")

    # ✅ ADDED: serialization_alias for camelCase output
    topic_keywords: list[str] = Field(default_factory=list, description="Topic keywords", serialization_alias="topicKeywords")

    # ✅ ADDED: serialization_alias for camelCase output
    owner_username: str = Field(..., description="Owner username", serialization_alias="ownerUsername")

    # ✅ ADDED: serialization_alias for camelCase output
    episode_count: int = Field(..., description="Total published episode count", serialization_alias="episodeCount")

    # ✅ ADDED: serialization_alias for camelCase output
    created_at: datetime = Field(..., description="Creation timestamp", serialization_alias="createdAt")

    # ✅ ADDED: serialization_alias for camelCase output
    is_public: bool = Field(..., description="Public visibility status (always True)", serialization_alias="isPublic")

    # ✅ UPDATED: Use ConfigDict and camelCase example
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "podcastId": 1,  # ← CHANGED to camelCase
                "title": "Tech News Daily",
                "description": "Daily technology news podcast covering AI, startups, and innovation",
                "languageCode": "en",  # ← CHANGED to camelCase
                "topicKeywords": ["technology", "AI", "startups"],  # ← CHANGED to camelCase
                "ownerUsername": "techhost",  # ← CHANGED to camelCase
                "episodeCount": 45,  # ← CHANGED to camelCase
                "createdAt": "2025-01-15T10:00:00Z",  # ← CHANGED to camelCase
                "isPublic": True,  # ← CHANGED to camelCase
            }
        },
    )
```

**Changes Made**:
1. ✅ Added `serialization_alias="camelCase"` to 7 fields
2. ✅ Changed `model_config` from dict to `ConfigDict`
3. ✅ Updated example to use camelCase

---

### Schema 12: PublicPodcastDetail (Lines 44-78)

**Status**: ❌ Missing serialization aliases
**Impact**: GET /api/v1/public/podcasts/{id} returns snake_case

**Current Code**:

```python
class PublicPodcastDetail(BaseModel):
    """Schema for public podcast detail view."""

    podcast_id: int = Field(..., description="Podcast ID")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    language_code: str = Field(..., description="ISO 639-1 language code")
    target_duration_minutes: int = Field(..., description="Target episode duration in minutes")
    topic_focus: str | None = Field(None, description="Topic focus description")
    topic_keywords: list[str] = Field(default_factory=list, description="Topic keywords")
    owner_username: str = Field(..., description="Owner username")
    episode_count: int = Field(..., description="Total published episode count")
    created_at: datetime = Field(..., description="Creation timestamp")
    last_episode_date: datetime | None = Field(None, description="Date of most recent episode")
    is_public: bool = Field(..., description="Public visibility status (always True)")
    # ... rest of config
```

**Updated Code**:

```python
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime

class PublicPodcastDetail(BaseModel):
    """Schema for public podcast detail view."""

    # ✅ ADDED: serialization_alias for all fields
    podcast_id: int = Field(..., description="Podcast ID", serialization_alias="podcastId")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    language_code: str = Field(..., description="ISO 639-1 language code", serialization_alias="languageCode")
    target_duration_minutes: int = Field(..., description="Target episode duration in minutes", serialization_alias="targetDurationMinutes")
    topic_focus: str | None = Field(None, description="Topic focus description", serialization_alias="topicFocus")
    topic_keywords: list[str] = Field(default_factory=list, description="Topic keywords", serialization_alias="topicKeywords")
    owner_username: str = Field(..., description="Owner username", serialization_alias="ownerUsername")
    episode_count: int = Field(..., description="Total published episode count", serialization_alias="episodeCount")
    created_at: datetime = Field(..., description="Creation timestamp", serialization_alias="createdAt")
    last_episode_date: datetime | None = Field(None, description="Date of most recent episode", serialization_alias="lastEpisodeDate")
    is_public: bool = Field(..., description="Public visibility status (always True)", serialization_alias="isPublic")

    # ✅ UPDATED: ConfigDict with camelCase examples
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "podcastId": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast covering AI, startups, and innovation",
                "languageCode": "en",
                "targetDurationMinutes": 20,
                "topicFocus": "Technology trends, AI developments, startup ecosystem",
                "topicKeywords": ["technology", "AI", "startups", "innovation"],
                "ownerUsername": "techhost",
                "episodeCount": 45,
                "createdAt": "2025-01-15T10:00:00Z",
                "lastEpisodeDate": "2025-10-30T08:00:00Z",
                "isPublic": True,
            }
        },
    )
```

**Changes Made**:
1. ✅ Added `serialization_alias="camelCase"` to 10 fields
2. ✅ Changed `model_config` to `ConfigDict`
3. ✅ Updated examples to camelCase

---

## Testing & Validation

### Unit Tests

Add tests to verify both camelCase and snake_case work:

```python
# tests/test_schemas.py
import pytest
from backend.app.schemas.podcast import PodcastCreate, PodcastResponse

def test_podcast_create_accepts_camelcase():
    """Test that PodcastCreate accepts camelCase input."""
    data = {
        "title": "Test Podcast",
        "languageCode": "en",  # camelCase
        "targetDurationMinutes": 20,  # camelCase
        "topicFocus": "Technology",  # camelCase
    }
    podcast = PodcastCreate(**data)

    # Internal fields are snake_case
    assert podcast.language_code == "en"
    assert podcast.target_duration_minutes == 20
    assert podcast.topic_focus == "Technology"

def test_podcast_create_accepts_snake_case():
    """Test backward compatibility with snake_case input."""
    data = {
        "title": "Test Podcast",
        "language_code": "en",  # snake_case
        "target_duration_minutes": 20,  # snake_case
        "topic_focus": "Technology",  # snake_case
    }
    podcast = PodcastCreate(**data)

    assert podcast.language_code == "en"
    assert podcast.target_duration_minutes == 20

def test_podcast_response_outputs_camelcase():
    """Test that PodcastResponse outputs camelCase."""
    from backend.app.models.podcast import Podcast
    from datetime import datetime

    # Create model instance
    podcast_model = Podcast(
        podcast_id=1,
        title="Test",
        language_code="en",
        target_duration_minutes=20,
        is_active=True,
        created_date=datetime.now()
    )

    # Convert to response schema
    response = PodcastResponse.model_validate(podcast_model)

    # Serialize to dict (JSON format)
    output = response.model_dump(by_alias=True)

    # Verify camelCase output
    assert "podcastId" in output
    assert "languageCode" in output
    assert "targetDurationMinutes" in output
    assert "isActive" in output
    assert "createdDate" in output

    # Verify snake_case NOT in output
    assert "podcast_id" not in output
    assert "language_code" not in output
```

### Integration Tests

Test full request/response cycle:

```python
# tests/integration/test_podcast_api.py
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_create_podcast_with_camelcase():
    """Test POST /api/v1/podcasts with camelCase request."""
    response = client.post(
        "/api/v1/podcasts",
        json={
            "title": "Integration Test Podcast",
            "description": "Test description",
            "languageCode": "en",  # camelCase
            "targetDurationMinutes": 25,  # camelCase
            "topicFocus": "Testing",  # camelCase
            "eligibleHostCasters": [1],  # camelCase
        },
        headers={"Authorization": f"Bearer {test_token}"}
    )

    assert response.status_code == 201
    data = response.json()

    # Verify response is camelCase
    assert "podcastId" in data
    assert "languageCode" in data
    assert "targetDurationMinutes" in data
    assert data["languageCode"] == "en"
    assert data["targetDurationMinutes"] == 25

def test_update_podcast_with_camelcase():
    """Test PUT /api/v1/podcasts/{id} with camelCase request."""
    response = client.put(
        "/api/v1/podcasts/1",
        json={
            "title": "Updated Title",
            "targetDurationMinutes": 30,  # camelCase
            "contentAreaIds": [1, 2],  # camelCase
        },
        headers={"Authorization": f"Bearer {test_token}"}
    )

    assert response.status_code == 200
    data = response.json()

    assert data["title"] == "Updated Title"
    assert data["targetDurationMinutes"] == 30
```

---

## Deployment Checklist

### Pre-Deployment

- [ ] Update all 13 schemas in 3 files
- [ ] Add `from pydantic import ConfigDict` import where needed
- [ ] Run unit tests: `pytest tests/test_schemas.py`
- [ ] Run integration tests: `pytest tests/integration/test_podcast_api.py`
- [ ] Validate OpenAPI spec: `openapi-spec-validator api-contracts/v1/podcasts-core-api.yaml`
- [ ] Check backend starts without errors: `uvicorn app.main:app --reload`
- [ ] Verify FastAPI auto-docs show camelCase: http://localhost:8000/docs

### Post-Deployment

- [ ] Test frontend podcast creation form
- [ ] Test frontend podcast edit form
- [ ] Verify collaborator management works
- [ ] Check privacy settings work
- [ ] Test public podcast discovery
- [ ] Verify dashboard loads correctly
- [ ] Monitor error logs for validation failures
- [ ] Check API analytics for 422 errors (should decrease)

---

## Rollback Plan

If issues arise, revert changes with:

```bash
# Rollback to previous commit
git revert <commit-hash>

# Or reset to before changes
git reset --hard <commit-before-changes>
git push --force origin <branch>
```

**Safety**: `populate_by_name=True` ensures backward compatibility. Both formats accepted during transition.

---

## Summary

### Total Changes

- **Files Modified**: 3
- **Schemas Updated**: 13
- **Fields Modified**: ~60
- **New Imports**: `from pydantic import ConfigDict`
- **Estimated Time**: 1.5-2 hours

### Benefits After Update

✅ Frontend sends camelCase → Backend accepts ✅
✅ Backend responds with camelCase → Frontend receives ✅
✅ Backward compatible with snake_case ✅
✅ Contract is single source of truth ✅
✅ TypeScript type generation ready ✅
✅ Consistent API naming across stack ✅

### Next Steps

1. Apply all schema updates
2. Run test suite
3. Deploy to staging
4. Verify frontend integration
5. Deploy to production
6. Monitor for issues

---

**Document Status**: COMPLETE
**Ready for Implementation**: ✅ YES
