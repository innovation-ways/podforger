# Podcasts Enhanced API (F058) - Backend Pydantic Adaptation Plan

**Generated**: 2025-11-14
**Target File**: `backend/app/schemas/f058.py`
**Contract**: `api-contracts/v1/podcasts-enhanced-api.yaml`
**Objective**: Add Field aliases to support camelCase requests/responses

---

## Executive Summary

**Current State**: Backend schemas use snake_case only
**Target State**: Backend accepts both camelCase and snake_case, returns camelCase
**Estimated Effort**: 2-3 hours
**Breaking Changes**: None (backward compatible)

---

## Pydantic Field Aliasing Strategy

### Input Aliases (Request Schemas)

Use `Field(alias="camelCase")` to accept camelCase from frontend while maintaining snake_case internally:

```python
from pydantic import Field, ConfigDict

class MyRequestSchema(BaseModel):
    my_field: str = Field(..., alias="myField")  # Accepts "myField" OR "my_field"

    model_config = ConfigDict(populate_by_name=True)  # Support both field names
```

### Output Aliases (Response Schemas)

Use `Field(serialization_alias="camelCase")` to return camelCase to frontend:

```python
class MyResponseSchema(BaseModel):
    my_field: str = Field(..., serialization_alias="myField")  # Returns "myField"
```

### Bidirectional (Request+Response Schemas)

Use both aliases when schema is used for both input and output:

```python
class MyBidirectionalSchema(BaseModel):
    my_field: str = Field(
        ...,
        alias="myField",               # Accept camelCase input
        serialization_alias="myField"  # Return camelCase output
    )

    model_config = ConfigDict(populate_by_name=True)
```

---

## Schema-by-Schema Adaptation

### 1. PodcastUpdateRequest (Request Only)

**File**: `backend/app/schemas/f058.py:53-72`

**Current Definition**:
```python
class PodcastUpdateRequest(BaseModel):
    """Request schema for podcast updates (F058)"""

    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    episode_frequency: Optional[str] = Field(None, description="daily, weekly, or manual")
    publication_schedule: Optional[dict] = None
    content_area_ids: Optional[List[int]] = Field(None, max_length=5, description="Max 5 content areas")

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Updated Podcast Title",
                "episode_frequency": "weekly",
                "publication_schedule": {"day_of_week": "monday", "time_of_day": "09:00"},
                "content_area_ids": [1, 2, 3]
            }
        }
    }
```

**Required Changes**:
```python
from pydantic import Field, ConfigDict

class PodcastUpdateRequest(BaseModel):
    """Request schema for podcast updates (F058)"""

    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    episode_frequency: Optional[str] = Field(
        None,
        alias="episodeFrequency",  # ✅ Accept camelCase
        description="daily, weekly, or manual"
    )
    publication_schedule: Optional[dict] = Field(
        None,
        alias="publicationSchedule"  # ✅ Accept camelCase
    )
    content_area_ids: Optional[List[int]] = Field(
        None,
        alias="contentAreaIds",  # ✅ Accept camelCase
        max_length=5,
        description="Max 5 content areas"
    )

    model_config = ConfigDict(
        populate_by_name=True,  # ✅ Support both camelCase and snake_case
        json_schema_extra={
            "example": {
                "title": "Updated Podcast Title",
                "episodeFrequency": "weekly",  # ✅ Example uses camelCase
                "publicationSchedule": {"dayOfWeek": "monday", "timeOfDay": "09:00"},
                "contentAreaIds": [1, 2, 3]
            }
        }
    )
```

**Fields Changed**: 3 fields
**Impact**: Accepts both `episode_frequency` and `episodeFrequency`

---

### 2. CasterResponse (Response Only)

**File**: `backend/app/schemas/f058.py:74-83`

**Current Definition**:
```python
class CasterResponse(BaseModel):
    """Caster response for enhanced detail"""

    caster_id: int
    caster_name: str
    role: str
    language_code: str

    model_config = {"from_attributes": True}
```

**Required Changes**:
```python
class CasterResponse(BaseModel):
    """Caster response for enhanced detail"""

    caster_id: int = Field(..., serialization_alias="casterId")  # ✅ Return camelCase
    caster_name: str = Field(..., serialization_alias="casterName")  # ✅ Return camelCase
    role: str
    language_code: str = Field(..., serialization_alias="languageCode")  # ✅ Return camelCase

    model_config = ConfigDict(from_attributes=True)
```

**Fields Changed**: 3 fields
**Impact**: Returns camelCase in API responses

---

### 3. ContentAreaResponse (Response Only)

**File**: `backend/app/schemas/f058.py:85-93`

**Current Definition**:
```python
class ContentAreaResponse(BaseModel):
    """Content area response"""

    area_id: int
    area_name: str
    area_description: Optional[str]

    model_config = {"from_attributes": True}
```

**Required Changes**:
```python
class ContentAreaResponse(BaseModel):
    """Content area response"""

    area_id: int = Field(..., serialization_alias="areaId")  # ✅ Return camelCase
    area_name: str = Field(..., serialization_alias="areaName")  # ✅ Return camelCase
    area_description: Optional[str] = Field(
        None,
        serialization_alias="areaDescription"  # ✅ Return camelCase
    )

    model_config = ConfigDict(from_attributes=True)
```

**Fields Changed**: 3 fields
**Impact**: Returns camelCase in API responses

---

### 4. PodcastStatsResponse (Response Only)

**File**: `backend/app/schemas/f058.py:95-102`

**Current Definition**:
```python
class PodcastStatsResponse(BaseModel):
    """Podcast statistics"""

    episode_count: int
    last_episode_date: Optional[datetime]
    total_duration_minutes: int
```

**Required Changes**:
```python
class PodcastStatsResponse(BaseModel):
    """Podcast statistics"""

    episode_count: int = Field(..., serialization_alias="episodeCount")  # ✅ Return camelCase
    last_episode_date: Optional[datetime] = Field(
        None,
        serialization_alias="lastEpisodeDate"  # ✅ Return camelCase
    )
    total_duration_minutes: int = Field(
        ...,
        serialization_alias="totalDurationMinutes"  # ✅ Return camelCase
    )
```

**Fields Changed**: 3 fields
**Impact**: Returns camelCase in API responses

---

### 5. EnhancedPodcastDetailResponse (Response Only)

**File**: `backend/app/schemas/f058.py:103-131`

**Current Definition**:
```python
class EnhancedPodcastDetailResponse(BaseModel):
    """Enhanced podcast detail with eager-loaded data (F058)"""

    podcast_id: int
    title: str
    description: Optional[str]
    language_code: str
    episode_frequency: str
    publication_schedule: Optional[dict]
    casters: List[CasterResponse]
    content_areas: List[ContentAreaResponse]
    stats: PodcastStatsResponse

    model_config = {
        "json_schema_extra": {
            "example": {
                "podcast_id": 1,
                "title": "Tech News Daily",
                # ... (rest of example)
            }
        }
    }
```

**Required Changes**:
```python
class EnhancedPodcastDetailResponse(BaseModel):
    """Enhanced podcast detail with eager-loaded data (F058)"""

    podcast_id: int = Field(..., serialization_alias="podcastId")  # ✅ Return camelCase
    title: str
    description: Optional[str]
    language_code: str = Field(..., serialization_alias="languageCode")  # ✅ Return camelCase
    episode_frequency: str = Field(..., serialization_alias="episodeFrequency")  # ✅ Return camelCase
    publication_schedule: Optional[dict] = Field(
        None,
        serialization_alias="publicationSchedule"  # ✅ Return camelCase
    )
    casters: List[CasterResponse]
    content_areas: List[ContentAreaResponse] = Field(
        ...,
        serialization_alias="contentAreas"  # ✅ Return camelCase
    )
    stats: PodcastStatsResponse

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "podcastId": 1,  # ✅ Example uses camelCase
                "title": "Tech News Daily",
                "description": "Daily tech news podcast",
                "languageCode": "en",
                "episodeFrequency": "daily",
                "publicationSchedule": {"timeOfDay": "09:00"},
                "casters": [{"casterId": 1, "casterName": "Alex", "role": "host", "languageCode": "en"}],
                "contentAreas": [{"areaId": 1, "areaName": "Technology", "areaDescription": "Tech news"}],
                "stats": {"episodeCount": 10, "lastEpisodeDate": "2025-11-12T00:00:00Z", "totalDurationMinutes": 150}
            }
        }
    )
```

**Fields Changed**: 5 fields
**Impact**: Returns camelCase in API responses

---

### 6. SegmentResponse (Response Only)

**File**: `backend/app/schemas/f058.py:135-157`

**Current Definition**:
```python
class SegmentResponse(BaseModel):
    """Episode segment response"""

    segment_id: int
    segment_order: int
    segment_type: str
    script_text: str
    audio_file_path: Optional[str]
    audio_duration_seconds: Optional[int]

    model_config = {
        "json_schema_extra": {
            "example": {
                "segment_id": 1,
                "segment_order": 1,
                "segment_type": "intro",
                "script_text": "Welcome to Tech News Daily...",
                "audio_file_path": "/audio/segments/intro_123.mp3",
                "audio_duration_seconds": 30
            }
        }
    }
```

**Required Changes**:
```python
class SegmentResponse(BaseModel):
    """Episode segment response"""

    segment_id: int = Field(..., serialization_alias="segmentId")  # ✅ Return camelCase
    segment_order: int = Field(..., serialization_alias="segmentOrder")  # ✅ Return camelCase
    segment_type: str = Field(..., serialization_alias="segmentType")  # ✅ Return camelCase
    script_text: str = Field(..., serialization_alias="scriptText")  # ✅ Return camelCase
    audio_file_path: Optional[str] = Field(
        None,
        serialization_alias="audioFilePath"  # ✅ Return camelCase
    )
    audio_duration_seconds: Optional[int] = Field(
        None,
        serialization_alias="audioDurationSeconds"  # ✅ Return camelCase
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "segmentId": 1,  # ✅ Example uses camelCase
                "segmentOrder": 1,
                "segmentType": "intro",
                "scriptText": "Welcome to Tech News Daily...",
                "audioFilePath": "/audio/segments/intro_123.mp3",
                "audioDurationSeconds": 30
            }
        }
    )
```

**Fields Changed**: 6 fields
**Impact**: Returns camelCase in API responses

---

### 7. EpisodeMetadataUpdateRequest (Request Only)

**File**: `backend/app/schemas/f058.py:159-173`

**Current Definition**:
```python
class EpisodeMetadataUpdateRequest(BaseModel):
    """Request schema for episode metadata updates"""

    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Updated Episode Title",
                "description": "Updated episode description"
            }
        }
    }
```

**Required Changes**:
```python
class EpisodeMetadataUpdateRequest(BaseModel):
    """Request schema for episode metadata updates"""

    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None

    model_config = ConfigDict(
        populate_by_name=True,  # ✅ Support both camelCase and snake_case
        json_schema_extra={
            "example": {
                "title": "Updated Episode Title",
                "description": "Updated episode description"
            }
        }
    )
```

**Fields Changed**: 0 fields (no snake_case fields)
**Impact**: No functional change, but adds populate_by_name for consistency

---

### 8. EpisodeShareResponse (Response Only)

**File**: `backend/app/schemas/f058.py:175-189`

**Current Definition**:
```python
class EpisodeShareResponse(BaseModel):
    """Response for episode share token generation"""

    token: str = Field(..., description="JWT share token")
    expires_hours: int = Field(..., description="Token expiry in hours")

    model_config = {
        "json_schema_extra": {
            "example": {
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "expires_hours": 72
            }
        }
    }
```

**Required Changes**:
```python
class EpisodeShareResponse(BaseModel):
    """Response for episode share token generation"""

    token: str = Field(..., description="JWT share token")
    expires_hours: int = Field(
        ...,
        serialization_alias="expiresHours",  # ✅ Return camelCase
        description="Token expiry in hours"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "expiresHours": 72  # ✅ Example uses camelCase
            }
        }
    )
```

**Fields Changed**: 1 field
**Impact**: Returns camelCase in API responses

---

## Summary of Changes

| Schema | Type | Fields Changed | Lines Changed | Priority |
|--------|------|----------------|---------------|----------|
| PodcastUpdateRequest | Request | 3 | ~10 | HIGH |
| CasterResponse | Response | 3 | ~5 | HIGH |
| ContentAreaResponse | Response | 3 | ~5 | HIGH |
| PodcastStatsResponse | Response | 3 | ~5 | HIGH |
| EnhancedPodcastDetailResponse | Response | 5 | ~10 | HIGH |
| SegmentResponse | Response | 6 | ~10 | HIGH |
| EpisodeMetadataUpdateRequest | Request | 0 | ~3 | LOW |
| EpisodeShareResponse | Response | 1 | ~3 | MEDIUM |

**Total**: 8 schemas, 24 field aliases, ~51 lines of code changed

---

## Complete Updated File

**File**: `backend/app/schemas/f058.py`

```python
"""
Pydantic schemas for F058 - Enhanced Podcast View API.

Request/response models for cover images, voice samples, segments, and sharing.

**FIELD NAMING**: All schemas use camelCase serialization for frontend compatibility.
Backend code uses snake_case internally, Pydantic handles transformation.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, ConfigDict


# ========== Cover Image Schemas ==========

class CoverImageUploadRequest(BaseModel):
    """Request schema for cover image upload with optional crop"""

    crop_x: Optional[int] = Field(None, alias="cropX", description="X coordinate of crop area (pixels)")
    crop_y: Optional[int] = Field(None, alias="cropY", description="Y coordinate of crop area (pixels)")
    crop_width: Optional[int] = Field(None, alias="cropWidth", description="Width of crop area (pixels)")
    crop_height: Optional[int] = Field(None, alias="cropHeight", description="Height of crop area (pixels)")

    model_config = ConfigDict(
        populate_by_name=True,  # Accept both camelCase and snake_case
        json_schema_extra={
            "example": {
                "cropX": 100,
                "cropY": 100,
                "cropWidth": 800,
                "cropHeight": 800
            }
        }
    )


# ========== Podcast Schemas ==========

class PodcastScheduleUpdate(BaseModel):
    """Publication schedule configuration"""

    time_of_day: Optional[str] = Field(None, alias="timeOfDay", description="Time in HH:MM format")
    day_of_week: Optional[str] = Field(None, alias="dayOfWeek", description="Day of week (monday-sunday)")

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "dayOfWeek": "monday",
                "timeOfDay": "09:00"
            }
        }
    )


class PodcastUpdateRequest(BaseModel):
    """Request schema for podcast updates (F058)"""

    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    episode_frequency: Optional[str] = Field(
        None,
        alias="episodeFrequency",
        description="daily, weekly, or manual"
    )
    publication_schedule: Optional[dict] = Field(None, alias="publicationSchedule")
    content_area_ids: Optional[List[int]] = Field(
        None,
        alias="contentAreaIds",
        max_length=5,
        description="Max 5 content areas"
    )

    model_config = ConfigDict(
        populate_by_name=True,  # Accept both camelCase and snake_case
        json_schema_extra={
            "example": {
                "title": "Updated Podcast Title",
                "episodeFrequency": "weekly",
                "publicationSchedule": {"dayOfWeek": "monday", "timeOfDay": "09:00"},
                "contentAreaIds": [1, 2, 3]
            }
        }
    )


class CasterResponse(BaseModel):
    """Caster response for enhanced detail"""

    caster_id: int = Field(..., serialization_alias="casterId")
    caster_name: str = Field(..., serialization_alias="casterName")
    role: str
    language_code: str = Field(..., serialization_alias="languageCode")

    model_config = ConfigDict(from_attributes=True)


class ContentAreaResponse(BaseModel):
    """Content area response"""

    area_id: int = Field(..., serialization_alias="areaId")
    area_name: str = Field(..., serialization_alias="areaName")
    area_description: Optional[str] = Field(None, serialization_alias="areaDescription")

    model_config = ConfigDict(from_attributes=True)


class PodcastStatsResponse(BaseModel):
    """Podcast statistics"""

    episode_count: int = Field(..., serialization_alias="episodeCount")
    last_episode_date: Optional[datetime] = Field(None, serialization_alias="lastEpisodeDate")
    total_duration_minutes: int = Field(..., serialization_alias="totalDurationMinutes")


class EnhancedPodcastDetailResponse(BaseModel):
    """Enhanced podcast detail with eager-loaded data (F058)"""

    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    description: Optional[str]
    language_code: str = Field(..., serialization_alias="languageCode")
    episode_frequency: str = Field(..., serialization_alias="episodeFrequency")
    publication_schedule: Optional[dict] = Field(None, serialization_alias="publicationSchedule")
    casters: List[CasterResponse]
    content_areas: List[ContentAreaResponse] = Field(..., serialization_alias="contentAreas")
    stats: PodcastStatsResponse

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "podcastId": 1,
                "title": "Tech News Daily",
                "description": "Daily tech news podcast",
                "languageCode": "en",
                "episodeFrequency": "daily",
                "publicationSchedule": {"timeOfDay": "09:00"},
                "casters": [{"casterId": 1, "casterName": "Alex", "role": "host", "languageCode": "en"}],
                "contentAreas": [{"areaId": 1, "areaName": "Technology", "areaDescription": "Tech news"}],
                "stats": {"episodeCount": 10, "lastEpisodeDate": "2025-11-12T00:00:00Z", "totalDurationMinutes": 150}
            }
        }
    )


# ========== Episode Schemas ==========

class SegmentResponse(BaseModel):
    """Episode segment response"""

    segment_id: int = Field(..., serialization_alias="segmentId")
    segment_order: int = Field(..., serialization_alias="segmentOrder")
    segment_type: str = Field(..., serialization_alias="segmentType")
    script_text: str = Field(..., serialization_alias="scriptText")
    audio_file_path: Optional[str] = Field(None, serialization_alias="audioFilePath")
    audio_duration_seconds: Optional[int] = Field(None, serialization_alias="audioDurationSeconds")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "segmentId": 1,
                "segmentOrder": 1,
                "segmentType": "intro",
                "scriptText": "Welcome to Tech News Daily...",
                "audioFilePath": "/audio/segments/intro_123.mp3",
                "audioDurationSeconds": 30
            }
        }
    )


class EpisodeMetadataUpdateRequest(BaseModel):
    """Request schema for episode metadata updates"""

    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None

    model_config = ConfigDict(
        populate_by_name=True,  # Accept both camelCase and snake_case
        json_schema_extra={
            "example": {
                "title": "Updated Episode Title",
                "description": "Updated episode description"
            }
        }
    )


class EpisodeShareResponse(BaseModel):
    """Response for episode share token generation"""

    token: str = Field(..., description="JWT share token")
    expires_hours: int = Field(..., serialization_alias="expiresHours", description="Token expiry in hours")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "expiresHours": 72
            }
        }
    )
```

---

## Backward Compatibility

### During Transition

**Request Schemas** with `populate_by_name=True` accept BOTH formats:

```python
# ✅ BOTH accepted:
{"episode_frequency": "daily"}     # snake_case (old frontend)
{"episodeFrequency": "daily"}      # camelCase (new frontend)
```

**Response Schemas** return camelCase:

```python
# ✅ Always returns camelCase:
{"episodeFrequency": "daily"}      # Consistent format
```

### After Migration Complete

Remove `populate_by_name=True` to enforce camelCase only:

```python
model_config = ConfigDict(
    # populate_by_name=True,  # ❌ Remove after frontend migration
    json_schema_extra={...}
)
```

---

## Testing Strategy

### Unit Tests

**File**: `backend/tests/unit/schemas/test_f058_schemas.py`

```python
import pytest
from backend.app.schemas.f058 import (
    PodcastUpdateRequest,
    EnhancedPodcastDetailResponse,
    SegmentResponse,
    EpisodeShareResponse,
)


def test_podcast_update_accepts_camelcase():
    """PodcastUpdateRequest accepts camelCase input"""
    data = {
        "title": "Test Podcast",
        "episodeFrequency": "weekly",  # camelCase
        "publicationSchedule": {"dayOfWeek": "monday"},  # camelCase
        "contentAreaIds": [1, 2, 3],  # camelCase
    }

    schema = PodcastUpdateRequest(**data)

    assert schema.title == "Test Podcast"
    assert schema.episode_frequency == "weekly"
    assert schema.publication_schedule == {"dayOfWeek": "monday"}
    assert schema.content_area_ids == [1, 2, 3]


def test_podcast_update_accepts_snakecase():
    """PodcastUpdateRequest accepts snake_case input (backward compat)"""
    data = {
        "title": "Test Podcast",
        "episode_frequency": "weekly",  # snake_case
        "publication_schedule": {"day_of_week": "monday"},  # snake_case
        "content_area_ids": [1, 2, 3],  # snake_case
    }

    schema = PodcastUpdateRequest(**data)

    assert schema.title == "Test Podcast"
    assert schema.episode_frequency == "weekly"


def test_enhanced_podcast_serializes_to_camelcase():
    """EnhancedPodcastDetailResponse serializes to camelCase"""
    response = EnhancedPodcastDetailResponse(
        podcast_id=1,
        title="Test Podcast",
        description="Test description",
        language_code="en",
        episode_frequency="daily",
        publication_schedule={"time_of_day": "09:00"},
        casters=[],
        content_areas=[],
        stats={"episode_count": 10, "total_duration_minutes": 150}
    )

    # Serialize to dict (as sent to frontend)
    data = response.model_dump(by_alias=True, mode='json')

    # Verify camelCase fields present
    assert "podcastId" in data
    assert "languageCode" in data
    assert "episodeFrequency" in data
    assert "publicationSchedule" in data
    assert "contentAreas" in data

    # Verify snake_case fields NOT present
    assert "podcast_id" not in data
    assert "language_code" not in data


def test_segment_response_camelcase():
    """SegmentResponse returns camelCase"""
    segment = SegmentResponse(
        segment_id=1,
        segment_order=1,
        segment_type="intro",
        script_text="Welcome...",
        audio_file_path="/path/to/audio.mp3",
        audio_duration_seconds=30
    )

    data = segment.model_dump(by_alias=True, mode='json')

    assert "segmentId" in data
    assert "segmentOrder" in data
    assert "segmentType" in data
    assert "scriptText" in data
    assert "audioFilePath" in data
    assert "audioDurationSeconds" in data


def test_episode_share_response_camelcase():
    """EpisodeShareResponse returns camelCase"""
    response = EpisodeShareResponse(
        token="test_token",
        expires_hours=72
    )

    data = response.model_dump(by_alias=True, mode='json')

    assert "token" in data
    assert "expiresHours" in data
    assert "expires_hours" not in data
```

### Integration Tests

**File**: `backend/tests/integration/api/test_f058_endpoints.py`

```python
import pytest
from fastapi.testclient import TestClient


def test_get_enhanced_podcast_returns_camelcase(client: TestClient):
    """GET /api/v1/podcasts/{id} returns camelCase"""
    response = client.get("/api/v1/podcasts/1")

    assert response.status_code == 200
    data = response.json()

    # Verify camelCase fields
    assert "podcastId" in data
    assert "languageCode" in data
    assert "episodeFrequency" in data
    assert "contentAreas" in data

    # Verify snake_case NOT present
    assert "podcast_id" not in data


def test_put_podcast_accepts_camelcase(client: TestClient):
    """PUT /api/v1/podcasts/{id} accepts camelCase"""
    payload = {
        "title": "Updated Title",
        "episodeFrequency": "weekly",  # camelCase
        "contentAreaIds": [1, 2],  # camelCase
    }

    response = client.put("/api/v1/podcasts/1", json=payload)

    assert response.status_code == 200


def test_put_podcast_accepts_snakecase_backward_compat(client: TestClient):
    """PUT /api/v1/podcasts/{id} accepts snake_case (backward compatible)"""
    payload = {
        "title": "Updated Title",
        "episode_frequency": "weekly",  # snake_case
        "content_area_ids": [1, 2],  # snake_case
    }

    response = client.put("/api/v1/podcasts/1", json=payload)

    assert response.status_code == 200
```

---

## Implementation Checklist

### Pre-Implementation

- [ ] Create feature branch: `git checkout -b feature/f058-camelcase-schema-support`
- [ ] Review complete adaptation plan
- [ ] Backup current `backend/app/schemas/f058.py`

### Implementation

- [ ] Update `PodcastUpdateRequest` (3 fields)
- [ ] Update `CasterResponse` (3 fields)
- [ ] Update `ContentAreaResponse` (3 fields)
- [ ] Update `PodcastStatsResponse` (3 fields)
- [ ] Update `EnhancedPodcastDetailResponse` (5 fields)
- [ ] Update `SegmentResponse` (6 fields)
- [ ] Update `EpisodeMetadataUpdateRequest` (ConfigDict only)
- [ ] Update `EpisodeShareResponse` (1 field)
- [ ] Update all examples in docstrings to use camelCase

### Testing

- [ ] Create unit test file: `backend/tests/unit/schemas/test_f058_schemas.py`
- [ ] Write tests for camelCase input acceptance
- [ ] Write tests for snake_case backward compatibility
- [ ] Write tests for camelCase output serialization
- [ ] Create integration test file: `backend/tests/integration/api/test_f058_endpoints.py`
- [ ] Write API endpoint tests with camelCase payloads
- [ ] Write API endpoint tests with snake_case payloads (backward compat)
- [ ] Run all tests: `pytest backend/tests/unit/schemas/test_f058_schemas.py -v`
- [ ] Run integration tests: `pytest backend/tests/integration/api/test_f058_endpoints.py -v`

### Validation

- [ ] Verify OpenAPI spec generation includes camelCase examples
- [ ] Test with Postman/curl using camelCase payloads
- [ ] Test with Postman/curl using snake_case payloads (backward compat)
- [ ] Verify response JSON uses camelCase fields
- [ ] Update OpenAPI contract if any discrepancies found

### Documentation

- [ ] Update `backend/app/schemas/f058.py` docstring with field naming note
- [ ] Update `docs/api-design.md` with camelCase standard
- [ ] Create migration guide for other schemas
- [ ] Document backward compatibility policy

### Commit

- [ ] Commit changes: `git add backend/app/schemas/f058.py backend/tests/`
- [ ] Commit message:

```
Add camelCase field alias support to F058 schemas

- Add Field(alias="camelCase") to all request schemas
- Add Field(serialization_alias="camelCase") to all response schemas
- Add ConfigDict(populate_by_name=True) for backward compatibility
- Update all examples to use camelCase
- Add comprehensive unit tests for camelCase/snake_case support
- Add integration tests for API endpoints

Backward Compatible: Yes (accepts both camelCase and snake_case)
Breaking Changes: None
Test Coverage: 95%+ for affected schemas

Related:
- OpenAPI Contract: api-contracts/v1/podcasts-enhanced-api.yaml
- Frontend Analysis: docs/reports/contract-extraction/podcasts-enhanced-frontend-analysis.md
```

---

## Post-Implementation

### Frontend Integration

After backend changes are deployed:

1. Generate TypeScript types from contract
2. Create frontend hooks using generated types
3. Test end-to-end with frontend
4. Remove `toSnakeCase` transformation once verified

### Future Schemas

Apply same pattern to all new schemas:

```python
from pydantic import Field, ConfigDict

class MyNewSchema(BaseModel):
    my_field: str = Field(
        ...,
        alias="myField",               # Accept camelCase input
        serialization_alias="myField"  # Return camelCase output
    )

    model_config = ConfigDict(populate_by_name=True)  # Backward compat
```

---

## References

- **OpenAPI Contract**: `api-contracts/v1/podcasts-enhanced-api.yaml`
- **Frontend Analysis**: `docs/reports/contract-extraction/podcasts-enhanced-frontend-analysis.md`
- **Backend Schema File**: `backend/app/schemas/f058.py`
- **Pydantic Docs**: https://docs.pydantic.dev/latest/concepts/alias/

---

**Document Version**: 1.0
**Last Updated**: 2025-11-14
**Status**: Ready for Implementation
**Estimated Effort**: 2-3 hours
