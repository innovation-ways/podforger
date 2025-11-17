# AI Agent Prompt: Update Podcasts Enhanced API Backend Pydantic Models

**Contract**: `api-contracts/v1/podcasts-enhanced-api.yaml`
**Target File**: `backend/app/schemas/f058.py`
**Task**: Add camelCase aliases to 8 Pydantic models (~35 fields)
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the Podcasts Enhanced API (F058) Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` to request schema fields
- ✅ Add `Field(serialization_alias="camelCase")` to response schema fields
- ✅ Add `model_config = ConfigDict(populate_by_name=True)` to request schemas
- ✅ Add `model_config = ConfigDict(from_attributes=True)` to response schemas
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic
- ✅ Update model_config dictionary syntax to ConfigDict
- ✅ Update examples to use camelCase

---

## Important Distinction: Request vs Response Schemas

### Request Schemas (POST/PUT/PATCH bodies)
Use `alias="camelCase"` with `populate_by_name=True`:
```python
class PodcastUpdateRequest(BaseModel):
    episode_frequency: Optional[str] = Field(None, alias="episodeFrequency")
    model_config = ConfigDict(populate_by_name=True)  # Accepts BOTH camelCase AND snake_case
```

### Response Schemas (GET responses)
Use `serialization_alias="camelCase"` only (one-way, output only):
```python
class CasterResponse(BaseModel):
    caster_id: int = Field(..., serialization_alias="casterId")
    model_config = ConfigDict(from_attributes=True)  # NOT populate_by_name
```

---

## Import Requirements

Ensure these imports are present in the file:

```python
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
```

---

## Models to Update

### Summary
- **8 Pydantic models** across 1 file
- **~35 fields** requiring aliases
- **3 request schemas** (use `alias`)
- **5 response schemas** (use `serialization_alias`)
- **Estimated time**: 2-3 hours

---

## Model 1: CoverImageUploadRequest (Request Schema)

**Location**: `backend/app/schemas/f058.py:15-33`

**Purpose**: Request schema for cover image upload with optional crop parameters

**Status**: ❌ **NEEDS UPDATES** (4 fields)

### Current Code:
```python
class CoverImageUploadRequest(BaseModel):
    """Request schema for cover image upload with optional crop"""

    crop_x: Optional[int] = Field(None, description="X coordinate of crop area (pixels)")
    crop_y: Optional[int] = Field(None, description="Y coordinate of crop area (pixels)")
    crop_width: Optional[int] = Field(None, description="Width of crop area (pixels)")
    crop_height: Optional[int] = Field(None, description="Height of crop area (pixels)")

    model_config = {
        "json_schema_extra": {
            "example": {
                "crop_x": 100,
                "crop_y": 100,
                "crop_width": 800,
                "crop_height": 800
            }
        }
    }
```

### Required Fix:
```python
from pydantic import Field, ConfigDict

class CoverImageUploadRequest(BaseModel):
    """Request schema for cover image upload with optional crop"""

    # ✅ Add alias="cropX"
    crop_x: Optional[int] = Field(
        None,
        alias="cropX",  # ✅ NEW
        description="X coordinate of crop area (pixels)"
    )

    # ✅ Add alias="cropY"
    crop_y: Optional[int] = Field(
        None,
        alias="cropY",  # ✅ NEW
        description="Y coordinate of crop area (pixels)"
    )

    # ✅ Add alias="cropWidth"
    crop_width: Optional[int] = Field(
        None,
        alias="cropWidth",  # ✅ NEW
        description="Width of crop area (pixels)"
    )

    # ✅ Add alias="cropHeight"
    crop_height: Optional[int] = Field(
        None,
        alias="cropHeight",  # ✅ NEW
        description="Height of crop area (pixels)"
    )

    model_config = ConfigDict(
        populate_by_name=True,  # ✅ NEW - Accept both camelCase and snake_case
        json_schema_extra={
            "example": {
                "cropX": 100,  # ✅ Update to camelCase
                "cropY": 100,
                "cropWidth": 800,
                "cropHeight": 800
            }
        }
    )
```

**Fields Updated**: 4
- `crop_x` → `cropX`
- `crop_y` → `cropY`
- `crop_width` → `cropWidth`
- `crop_height` → `cropHeight`

---

## Model 2: PodcastScheduleUpdate (Request/Response Schema)

**Location**: `backend/app/schemas/f058.py:37-51`

**Purpose**: Publication schedule configuration

**Status**: ❌ **NEEDS UPDATES** (2 fields)

### Current Code:
```python
class PodcastScheduleUpdate(BaseModel):
    """Publication schedule configuration"""

    time_of_day: Optional[str] = Field(None, description="Time in HH:MM format")
    day_of_week: Optional[str] = Field(None, description="Day of week (monday-sunday)")

    model_config = {
        "json_schema_extra": {
            "example": {
                "day_of_week": "monday",
                "time_of_day": "09:00"
            }
        }
    }
```

### Required Fix:
```python
class PodcastScheduleUpdate(BaseModel):
    """Publication schedule configuration"""

    # ✅ Add alias="timeOfDay"
    time_of_day: Optional[str] = Field(
        None,
        alias="timeOfDay",  # ✅ NEW
        description="Time in HH:MM format"
    )

    # ✅ Add alias="dayOfWeek"
    day_of_week: Optional[str] = Field(
        None,
        alias="dayOfWeek",  # ✅ NEW
        description="Day of week (monday-sunday)"
    )

    model_config = ConfigDict(
        populate_by_name=True,  # ✅ NEW
        json_schema_extra={
            "example": {
                "dayOfWeek": "monday",  # ✅ Update to camelCase
                "timeOfDay": "09:00"
            }
        }
    )
```

**Fields Updated**: 2
- `time_of_day` → `timeOfDay`
- `day_of_week` → `dayOfWeek`

---

## Model 3: PodcastUpdateRequest (Request Schema)

**Location**: `backend/app/schemas/f058.py:53-72`

**Purpose**: Request schema for podcast updates (F058)

**Status**: ❌ **NEEDS UPDATES** (3 fields)

### Current Code:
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

### Required Fix:
```python
class PodcastUpdateRequest(BaseModel):
    """Request schema for podcast updates (F058)"""

    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None

    # ✅ Add alias="episodeFrequency"
    episode_frequency: Optional[str] = Field(
        None,
        alias="episodeFrequency",  # ✅ NEW
        description="daily, weekly, or manual"
    )

    # ✅ Add alias="publicationSchedule"
    publication_schedule: Optional[dict] = Field(
        None,
        alias="publicationSchedule"  # ✅ NEW
    )

    # ✅ Add alias="contentAreaIds"
    content_area_ids: Optional[List[int]] = Field(
        None,
        alias="contentAreaIds",  # ✅ NEW
        max_length=5,
        description="Max 5 content areas"
    )

    model_config = ConfigDict(
        populate_by_name=True,  # ✅ NEW
        json_schema_extra={
            "example": {
                "title": "Updated Podcast Title",
                "episodeFrequency": "weekly",  # ✅ camelCase
                "publicationSchedule": {"dayOfWeek": "monday", "timeOfDay": "09:00"},  # ✅ camelCase
                "contentAreaIds": [1, 2, 3]  # ✅ camelCase
            }
        }
    )
```

**Fields Updated**: 3
- `episode_frequency` → `episodeFrequency`
- `publication_schedule` → `publicationSchedule`
- `content_area_ids` → `contentAreaIds`

---

## Model 4: CasterResponse (Response Schema)

**Location**: `backend/app/schemas/f058.py:74-83`

**Purpose**: Caster response for enhanced detail

**Status**: ❌ **NEEDS UPDATES** (3 fields)

### Current Code:
```python
class CasterResponse(BaseModel):
    """Caster response for enhanced detail"""

    caster_id: int
    caster_name: str
    role: str
    language_code: str

    model_config = {"from_attributes": True}
```

### Required Fix:
```python
class CasterResponse(BaseModel):
    """Caster response for enhanced detail"""

    # ✅ Add serialization_alias="casterId"
    caster_id: int = Field(..., serialization_alias="casterId")  # ✅ NEW

    # ✅ Add serialization_alias="casterName"
    caster_name: str = Field(..., serialization_alias="casterName")  # ✅ NEW

    role: str

    # ✅ Add serialization_alias="languageCode"
    language_code: str = Field(..., serialization_alias="languageCode")  # ✅ NEW

    model_config = ConfigDict(from_attributes=True)  # ✅ Updated to ConfigDict
```

**Fields Updated**: 3
- `caster_id` → `casterId`
- `caster_name` → `casterName`
- `language_code` → `languageCode`

**Note**: Response schemas use `serialization_alias` (one-way output only). Do NOT add `populate_by_name=True` to response schemas.

---

## Model 5: ContentAreaResponse (Response Schema)

**Location**: `backend/app/schemas/f058.py:85-93`

**Purpose**: Content area response

**Status**: ❌ **NEEDS UPDATES** (3 fields)

### Current Code:
```python
class ContentAreaResponse(BaseModel):
    """Content area response"""

    area_id: int
    area_name: str
    area_description: Optional[str]

    model_config = {"from_attributes": True}
```

### Required Fix:
```python
class ContentAreaResponse(BaseModel):
    """Content area response"""

    # ✅ Add serialization_alias="areaId"
    area_id: int = Field(..., serialization_alias="areaId")  # ✅ NEW

    # ✅ Add serialization_alias="areaName"
    area_name: str = Field(..., serialization_alias="areaName")  # ✅ NEW

    # ✅ Add serialization_alias="areaDescription"
    area_description: Optional[str] = Field(
        None,
        serialization_alias="areaDescription"  # ✅ NEW
    )

    model_config = ConfigDict(from_attributes=True)  # ✅ Updated to ConfigDict
```

**Fields Updated**: 3
- `area_id` → `areaId`
- `area_name` → `areaName`
- `area_description` → `areaDescription`

---

## Model 6: PodcastStatsResponse (Response Schema)

**Location**: `backend/app/schemas/f058.py:95-102`

**Purpose**: Podcast statistics

**Status**: ❌ **NEEDS UPDATES** (3 fields)

### Current Code:
```python
class PodcastStatsResponse(BaseModel):
    """Podcast statistics"""

    episode_count: int
    last_episode_date: Optional[datetime]
    total_duration_minutes: int
```

### Required Fix:
```python
class PodcastStatsResponse(BaseModel):
    """Podcast statistics"""

    # ✅ Add serialization_alias="episodeCount"
    episode_count: int = Field(..., serialization_alias="episodeCount")  # ✅ NEW

    # ✅ Add serialization_alias="lastEpisodeDate"
    last_episode_date: Optional[datetime] = Field(
        None,
        serialization_alias="lastEpisodeDate"  # ✅ NEW
    )

    # ✅ Add serialization_alias="totalDurationMinutes"
    total_duration_minutes: int = Field(
        ...,
        serialization_alias="totalDurationMinutes"  # ✅ NEW
    )

    model_config = ConfigDict(from_attributes=True)  # ✅ NEW
```

**Fields Updated**: 3
- `episode_count` → `episodeCount`
- `last_episode_date` → `lastEpisodeDate`
- `total_duration_minutes` → `totalDurationMinutes`

---

## Model 7: EnhancedPodcastDetailResponse (Response Schema)

**Location**: `backend/app/schemas/f058.py:103-131`

**Purpose**: Enhanced podcast detail with eager-loaded data (F058)

**Status**: ❌ **NEEDS UPDATES** (3 fields)

### Current Code:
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
                "description": "Daily tech news podcast",
                "language_code": "en",
                "episode_frequency": "daily",
                "publication_schedule": {"time_of_day": "09:00"},
                "casters": [...],
                "content_areas": [...],
                "stats": {...}
            }
        }
    }
```

### Required Fix:
```python
class EnhancedPodcastDetailResponse(BaseModel):
    """Enhanced podcast detail with eager-loaded data (F058)"""

    # ✅ Add serialization_alias="podcastId"
    podcast_id: int = Field(..., serialization_alias="podcastId")  # ✅ NEW

    title: str
    description: Optional[str]

    # ✅ Add serialization_alias="languageCode"
    language_code: str = Field(..., serialization_alias="languageCode")  # ✅ NEW

    # ✅ Add serialization_alias="episodeFrequency"
    episode_frequency: str = Field(..., serialization_alias="episodeFrequency")  # ✅ NEW

    # ✅ Add serialization_alias="publicationSchedule"
    publication_schedule: Optional[dict] = Field(
        None,
        serialization_alias="publicationSchedule"  # ✅ NEW
    )

    casters: List[CasterResponse]

    # ✅ Add serialization_alias="contentAreas"
    content_areas: List[ContentAreaResponse] = Field(
        ...,
        serialization_alias="contentAreas"  # ✅ NEW
    )

    stats: PodcastStatsResponse

    model_config = ConfigDict(
        from_attributes=True,  # ✅ NEW
        json_schema_extra={
            "example": {
                "podcastId": 1,  # ✅ camelCase
                "title": "Tech News Daily",
                "description": "Daily tech news podcast",
                "languageCode": "en",  # ✅ camelCase
                "episodeFrequency": "daily",  # ✅ camelCase
                "publicationSchedule": {"timeOfDay": "09:00"},  # ✅ camelCase
                "casters": [...],
                "contentAreas": [...],  # ✅ camelCase
                "stats": {...}
            }
        }
    )
```

**Fields Updated**: 5
- `podcast_id` → `podcastId`
- `language_code` → `languageCode`
- `episode_frequency` → `episodeFrequency`
- `publication_schedule` → `publicationSchedule`
- `content_areas` → `contentAreas`

---

## Model 8: SegmentResponse (Response Schema)

**Location**: `backend/app/schemas/f058.py:135-157`

**Purpose**: Episode segment response

**Status**: ❌ **NEEDS UPDATES** (6 fields)

### Current Code:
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

### Required Fix:
```python
class SegmentResponse(BaseModel):
    """Episode segment response"""

    # ✅ Add serialization_alias="segmentId"
    segment_id: int = Field(..., serialization_alias="segmentId")  # ✅ NEW

    # ✅ Add serialization_alias="segmentOrder"
    segment_order: int = Field(..., serialization_alias="segmentOrder")  # ✅ NEW

    # ✅ Add serialization_alias="segmentType"
    segment_type: str = Field(..., serialization_alias="segmentType")  # ✅ NEW

    # ✅ Add serialization_alias="scriptText"
    script_text: str = Field(..., serialization_alias="scriptText")  # ✅ NEW

    # ✅ Add serialization_alias="audioFilePath"
    audio_file_path: Optional[str] = Field(
        None,
        serialization_alias="audioFilePath"  # ✅ NEW
    )

    # ✅ Add serialization_alias="audioDurationSeconds"
    audio_duration_seconds: Optional[int] = Field(
        None,
        serialization_alias="audioDurationSeconds"  # ✅ NEW
    )

    model_config = ConfigDict(
        from_attributes=True,  # ✅ NEW
        json_schema_extra={
            "example": {
                "segmentId": 1,  # ✅ camelCase
                "segmentOrder": 1,  # ✅ camelCase
                "segmentType": "intro",  # ✅ camelCase
                "scriptText": "Welcome to Tech News Daily...",  # ✅ camelCase
                "audioFilePath": "/audio/segments/intro_123.mp3",  # ✅ camelCase
                "audioDurationSeconds": 30  # ✅ camelCase
            }
        }
    )
```

**Fields Updated**: 6
- `segment_id` → `segmentId`
- `segment_order` → `segmentOrder`
- `segment_type` → `segmentType`
- `script_text` → `scriptText`
- `audio_file_path` → `audioFilePath`
- `audio_duration_seconds` → `audioDurationSeconds`

---

## Model 9: EpisodeMetadataUpdateRequest (Request Schema)

**Location**: `backend/app/schemas/f058.py:159-173`

**Purpose**: Request schema for episode metadata updates

**Status**: ✅ **NO CHANGES NEEDED** (only title and description, no snake_case fields)

### Current Code:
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

**Note**: No field aliases needed. Update ConfigDict syntax only:

```python
class EpisodeMetadataUpdateRequest(BaseModel):
    """Request schema for episode metadata updates"""

    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None

    model_config = ConfigDict(
        populate_by_name=True,  # ✅ Add for consistency
        json_schema_extra={
            "example": {
                "title": "Updated Episode Title",
                "description": "Updated episode description"
            }
        }
    )
```

---

## Model 10: EpisodeShareResponse (Response Schema)

**Location**: `backend/app/schemas/f058.py:175-189`

**Purpose**: Response for episode share token generation

**Status**: ❌ **NEEDS UPDATES** (1 field)

### Current Code:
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

### Required Fix:
```python
class EpisodeShareResponse(BaseModel):
    """Response for episode share token generation"""

    token: str = Field(..., description="JWT share token")

    # ✅ Add serialization_alias="expiresHours"
    expires_hours: int = Field(
        ...,
        serialization_alias="expiresHours",  # ✅ NEW
        description="Token expiry in hours"
    )

    model_config = ConfigDict(
        from_attributes=True,  # ✅ NEW
        json_schema_extra={
            "example": {
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "expiresHours": 72  # ✅ camelCase
            }
        }
    )
```

**Fields Updated**: 1
- `expires_hours` → `expiresHours`

---

## Testing Requirements

After making the changes, verify that:

### 1. Import Check
```bash
cd /home/user/podforger/backend
python -c "from app.schemas.f058 import CoverImageUploadRequest, PodcastScheduleUpdate, PodcastUpdateRequest, CasterResponse, ContentAreaResponse, PodcastStatsResponse, EnhancedPodcastDetailResponse, SegmentResponse, EpisodeMetadataUpdateRequest, EpisodeShareResponse; print('✅ All imports successful')"
```

### 2. CamelCase Acceptance Test
```python
from app.schemas.f058 import PodcastUpdateRequest

# Test camelCase request (from frontend)
update_data = {
    "title": "Updated Title",
    "episodeFrequency": "weekly",  # ✅ camelCase
    "publicationSchedule": {"dayOfWeek": "monday", "timeOfDay": "09:00"},  # ✅ camelCase
    "contentAreaIds": [1, 2, 3]  # ✅ camelCase
}
podcast_update = PodcastUpdateRequest(**update_data)
assert podcast_update.episode_frequency == "weekly"
assert podcast_update.content_area_ids == [1, 2, 3]
print("✅ CamelCase acceptance works")

# Test backward compatibility (snake_case still works)
update_data_snake = {
    "title": "Updated Title",
    "episode_frequency": "weekly",  # snake_case
    "publication_schedule": {"day_of_week": "monday", "time_of_day": "09:00"},
    "content_area_ids": [1, 2, 3]
}
podcast_update2 = PodcastUpdateRequest(**update_data_snake)
assert podcast_update2.episode_frequency == "weekly"
print("✅ Backward compatibility (snake_case) works")
```

### 3. Serialization Test
```python
from app.schemas.f058 import CasterResponse
from datetime import datetime

# Test camelCase serialization
caster = CasterResponse(
    caster_id=1,
    caster_name="Alex",
    role="host",
    language_code="en"
)

serialized = caster.model_dump(by_alias=True)

# Should have camelCase keys
assert "casterId" in serialized
assert "casterName" in serialized
assert "languageCode" in serialized

# snake_case should NOT appear
assert "caster_id" not in serialized
assert "caster_name" not in serialized
assert "language_code" not in serialized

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
- ❌ Add `populate_by_name=True` to response schemas (only request schemas)
- ❌ Remove backward compatibility

**DO**:
- ✅ Add `alias="camelCase"` to request schema fields
- ✅ Use `serialization_alias="camelCase"` for response schema fields
- ✅ Add `ConfigDict(populate_by_name=True)` to request schemas only
- ✅ Add `ConfigDict(from_attributes=True)` to response schemas
- ✅ Update ConfigDict syntax from dict to ConfigDict()
- ✅ Preserve all existing validation logic
- ✅ Keep all existing imports
- ✅ Update examples to use camelCase

---

## Summary of Changes

| Model | Type | Fields Updated | Config Changes |
|-------|------|----------------|----------------|
| CoverImageUploadRequest | Request | 4 | ✅ Add populate_by_name=True |
| PodcastScheduleUpdate | Request | 2 | ✅ Add populate_by_name=True |
| PodcastUpdateRequest | Request | 3 | ✅ Add populate_by_name=True |
| CasterResponse | Response | 3 | ✅ Update to ConfigDict only |
| ContentAreaResponse | Response | 3 | ✅ Update to ConfigDict only |
| PodcastStatsResponse | Response | 3 | ✅ Add ConfigDict(from_attributes=True) |
| EnhancedPodcastDetailResponse | Response | 5 | ✅ Update to ConfigDict only |
| SegmentResponse | Response | 6 | ✅ Update to ConfigDict only |
| EpisodeMetadataUpdateRequest | Request | 0 | ✅ Add populate_by_name=True |
| EpisodeShareResponse | Response | 1 | ✅ Add ConfigDict(from_attributes=True) |
| **TOTAL** | - | **30 fields** | **10 models** |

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
python -m pytest tests/unit/schemas/test_f058_schemas.py -v
python -m pytest tests/integration/api/v1/test_podcasts_f058.py -v
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/podcasts-enhanced-api.yaml`
- **Backend Adaptation Plan**: `docs/reports/contract-extraction/podcasts-enhanced-backend-adaptation.md`
- **Frontend Analysis**: `docs/reports/contract-extraction/podcasts-enhanced-frontend-analysis.md`

---

**Agent Instructions**: Read this entire document, then update `backend/app/schemas/f058.py` with the exact changes specified above. Update all 10 models in order. Preserve all existing code except where explicitly instructed to modify. After all changes are complete, run the validation tests to confirm everything works correctly.
