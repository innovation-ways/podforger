# AI Agent Prompt: Update Episodes API Backend Pydantic Models

**Contract**: `api-contracts/v1/episodes-api.yaml`
**Target Files**: 2 backend schema files
**Task**: Add camelCase aliases to 24+ Pydantic models (~100+ fields)
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the Episodes API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` OR `serialization_alias="camelCase"` to all snake_case fields
- ✅ Add `model_config = ConfigDict(populate_by_name=True)` to request schemas
- ✅ Add `model_config = ConfigDict(from_attributes=True)` to response schemas (no populate_by_name needed)
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic
- ✅ Update model_config dictionary syntax to ConfigDict
- ✅ Maintain all existing imports and dependencies

**Episodes API Context**:
This is the **largest and most complex API** with 27 schemas covering the full episode lifecycle from generation to publication.

---

## Important Distinction: Request vs Response Schemas

### Request Schemas (POST/PUT/PATCH bodies)
Use `alias="camelCase"` with `populate_by_name=True`:
```python
class EpisodeGenerationRequest(BaseModel):
    podcast_id: int = Field(..., alias="podcastId")
    model_config = ConfigDict(populate_by_name=True)  # Accepts BOTH camelCase AND snake_case
```

### Response Schemas (GET responses)
Use `serialization_alias="camelCase"` only (one-way, output only):
```python
class EpisodeResponse(BaseModel):
    episode_id: int = Field(..., serialization_alias="episodeId")
    model_config = ConfigDict(from_attributes=True)  # NOT populate_by_name
```

---

## Import Requirements

Ensure these imports are present in all schema files:

```python
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime, date
```

---

## Files to Update

### Summary
- **File 1**: `backend/app/schemas/episode.py` (~16 schemas)
- **File 2**: `backend/app/schemas/admin/episodes.py` (~8 schemas)
- **Total**: ~24 schemas, ~100+ fields requiring aliases
- **Estimated time**: 3-4 hours

---

## File 1: backend/app/schemas/episode.py

This file contains the core Episodes API schemas used by the public-facing endpoints.

---

### Model 1.1: EpisodeGenerateRequest (Request Schema) - CRITICAL

**Location**: `backend/app/schemas/episode.py:12-17`

**Purpose**: Request schema for episode generation - the primary entry point for creating episodes

**Status**: ❌ **NEEDS UPDATES** (1 field)

**Current Code**:
```python
class EpisodeGenerateRequest(BaseModel):
    """Schema for episode generation request."""

    podcast_id: int = Field(..., description="Podcast ID")
    date: date = Field(..., description="Episode date (YYYY-MM-DD)")
```

**Required Fix**:
```python
from pydantic import Field, ConfigDict

class EpisodeGenerateRequest(BaseModel):
    """Schema for episode generation request."""

    # ✅ Add alias="podcastId"
    podcast_id: int = Field(
        ...,
        alias="podcastId",  # ✅ NEW
        description="Podcast ID"
    )

    date: date = Field(..., description="Episode date (YYYY-MM-DD)")

    # ✅ Add ConfigDict with populate_by_name=True
    model_config = ConfigDict(populate_by_name=True)  # ✅ NEW
```

**Fields Updated**: 1
- `podcast_id` → `podcastId`

---

### Model 1.2: EpisodeRegenerateRequest (Request Schema)

**Location**: `backend/app/schemas/episode.py:19-25`

**Purpose**: Request schema for episode regeneration with selective regeneration flags

**Status**: ❌ **NEEDS UPDATES** (3 fields)

**Current Code**:
```python
class EpisodeRegenerateRequest(BaseModel):
    """Schema for episode regeneration request."""

    regenerate_topics: bool = Field(False, description="Regenerate topics")
    regenerate_scripts: bool = Field(True, description="Regenerate scripts")
    regenerate_audio: bool = Field(False, description="Regenerate audio")
```

**Required Fix**:
```python
class EpisodeRegenerateRequest(BaseModel):
    """Schema for episode regeneration request."""

    # ✅ Add alias="regenerateTopics"
    regenerate_topics: bool = Field(
        False,
        alias="regenerateTopics",  # ✅ NEW
        description="Regenerate topics"
    )

    # ✅ Add alias="regenerateScripts"
    regenerate_scripts: bool = Field(
        True,
        alias="regenerateScripts",  # ✅ NEW
        description="Regenerate scripts"
    )

    # ✅ Add alias="regenerateAudio"
    regenerate_audio: bool = Field(
        False,
        alias="regenerateAudio",  # ✅ NEW
        description="Regenerate audio"
    )

    model_config = ConfigDict(populate_by_name=True)  # ✅ NEW
```

**Fields Updated**: 3
- `regenerate_topics` → `regenerateTopics`
- `regenerate_scripts` → `regenerateScripts`
- `regenerate_audio` → `regenerateAudio`

---

### Model 1.3: EpisodeResponse (Response Schema)

**Location**: `backend/app/schemas/episode.py:27-51`

**Purpose**: Complete episode response with all fields including generation status

**Status**: ❌ **NEEDS UPDATES** (12 fields)

**Current Code**:
```python
class EpisodeResponse(BaseModel):
    """Schema for complete episode response."""

    episode_id: int
    podcast_id: int
    episode_number: int
    title: str
    description: Optional[str]
    target_date: date
    duration_minutes: int
    status: str
    audio_file_path: Optional[str]
    audio_file_size: Optional[int]
    created_date: datetime
    updated_date: datetime
    completed_date: Optional[datetime]
    current_stage: Optional[str]
    error_message: Optional[str]

    model_config = {"from_attributes": True}
```

**Required Fix**:
```python
class EpisodeResponse(BaseModel):
    """Schema for complete episode response."""

    # ✅ Add serialization_alias="episodeId"
    episode_id: int = Field(..., serialization_alias="episodeId")

    # ✅ Add serialization_alias="podcastId"
    podcast_id: int = Field(..., serialization_alias="podcastId")

    # ✅ Add serialization_alias="episodeNumber"
    episode_number: int = Field(..., serialization_alias="episodeNumber")

    title: str
    description: Optional[str]

    # ✅ Add serialization_alias="targetDate"
    target_date: date = Field(..., serialization_alias="targetDate")

    # ✅ Add serialization_alias="durationMinutes"
    duration_minutes: int = Field(..., serialization_alias="durationMinutes")

    status: str

    # ✅ Add serialization_alias="audioFilePath"
    audio_file_path: Optional[str] = Field(None, serialization_alias="audioFilePath")

    # ✅ Add serialization_alias="audioFileSize"
    audio_file_size: Optional[int] = Field(None, serialization_alias="audioFileSize")

    # ✅ Add serialization_alias="createdDate"
    created_date: datetime = Field(..., serialization_alias="createdDate")

    # ✅ Add serialization_alias="updatedDate"
    updated_date: datetime = Field(..., serialization_alias="updatedDate")

    # ✅ Add serialization_alias="completedDate"
    completed_date: Optional[datetime] = Field(None, serialization_alias="completedDate")

    # ✅ Add serialization_alias="currentStage"
    current_stage: Optional[str] = Field(None, serialization_alias="currentStage")

    # ✅ Add serialization_alias="errorMessage"
    error_message: Optional[str] = Field(None, serialization_alias="errorMessage")

    model_config = ConfigDict(from_attributes=True)  # ✅ Updated to ConfigDict
```

**Fields Updated**: 12
- `episode_id` → `episodeId`
- `podcast_id` → `podcastId`
- `episode_number` → `episodeNumber`
- `target_date` → `targetDate`
- `duration_minutes` → `durationMinutes`
- `audio_file_path` → `audioFilePath`
- `audio_file_size` → `audioFileSize`
- `created_date` → `createdDate`
- `updated_date` → `updatedDate`
- `completed_date` → `completedDate`
- `current_stage` → `currentStage`
- `error_message` → `errorMessage`

---

### Model 1.4: EpisodeSegmentResponse (Response Schema)

**Location**: `backend/app/schemas/episode.py:53-78`

**Purpose**: Episode segment response with audio and script details

**Status**: ❌ **NEEDS UPDATES** (8 fields)

**Current Code**:
```python
class EpisodeSegmentResponse(BaseModel):
    """Schema for episode segment response."""

    segment_id: int
    episode_id: int
    segment_type: str
    sequence_number: int
    caster_id: Optional[int]
    script_text: Optional[str]
    audio_file_path: Optional[str]
    audio_duration_seconds: Optional[int]
    created_date: datetime

    model_config = {"from_attributes": True}
```

**Required Fix**:
```python
class EpisodeSegmentResponse(BaseModel):
    """Schema for episode segment response."""

    # ✅ Add serialization_alias for all snake_case fields
    segment_id: int = Field(..., serialization_alias="segmentId")
    episode_id: int = Field(..., serialization_alias="episodeId")
    segment_type: str = Field(..., serialization_alias="segmentType")
    sequence_number: int = Field(..., serialization_alias="sequenceNumber")
    caster_id: Optional[int] = Field(None, serialization_alias="casterId")
    script_text: Optional[str] = Field(None, serialization_alias="scriptText")
    audio_file_path: Optional[str] = Field(None, serialization_alias="audioFilePath")
    audio_duration_seconds: Optional[int] = Field(None, serialization_alias="audioDurationSeconds")
    created_date: datetime = Field(..., serialization_alias="createdDate")

    model_config = ConfigDict(from_attributes=True)  # ✅ Updated to ConfigDict
```

**Fields Updated**: 8

---

### Remaining Models in File 1 (Summary)

The following models follow the same pattern. For complete details, see the reference document.

**Model 1.5: EpisodeListItem** (Response) - 7 fields
- `episode_id` → `episodeId`
- `podcast_id` → `podcastId`
- `episode_number` → `episodeNumber`
- `target_date` → `targetDate`
- `audio_file_path` → `audioFilePath`
- `created_date` → `createdDate`
- `current_stage` → `currentStage`

**Model 1.6: EpisodeListResponse** (Response) - 3 fields
- `total_count` → `totalCount`
- `page_number` → `pageNumber`
- `page_size` → `pageSize`

**Model 1.7: EpisodeArticleResponse** (Response) - 2 fields
- `article_id` → `articleId`
- `is_selected` → `isSelected`

**Model 1.8: EpisodeDetailResponse** (Response) - 13 fields
- Same as EpisodeResponse plus nested arrays

**Model 1.9: EpisodeGenerationRequest** (Request) - 2 fields
- `podcast_id` → `podcastId`
- `target_date` → `targetDate`

**Model 1.10: EpisodeGenerationResponse** (Response) - 4 fields
- `episode_id` → `episodeId`
- `task_id` → `taskId`
- `estimated_completion` → `estimatedCompletion`
- `queue_position` → `queuePosition`

**Model 1.11: EpisodeStatusResponse** (Response) - 5 fields
- `episode_id` → `episodeId`
- `current_stage` → `currentStage`
- `is_complete` → `isComplete`
- `error_message` → `errorMessage`
- `last_updated` → `lastUpdated`

**Model 1.12: EpisodeRetryResponse** (Response) - 2 fields
- `episode_id` → `episodeId`
- `retry_initiated` → `retryInitiated`

**Model 1.13: EpisodeStatisticsResponse** (Response) - 4 fields
- `total_episodes` → `totalEpisodes`
- `completed_episodes` → `completedEpisodes`
- `failed_episodes` → `failedEpisodes`
- `avg_duration_minutes` → `avgDurationMinutes`

**Model 1.14: RecentEpisodeItem** (Response) - 8 fields
- Similar to EpisodeListItem with additional fields

**Model 1.15: RecentEpisodesResponse** (Response) - 1 field
- Wrapper with items array

**Model 1.16: EpisodeFilteredListResponse** (Response) - 3 fields
- Similar to EpisodeListResponse

**File 1 Summary**: ~16 models, ~80+ fields with aliases

---

## File 2: backend/app/schemas/admin/episodes.py

This file contains admin-specific episode schemas for management operations.

---

### Model 2.1: AdminEpisodeCreateRequest (Request Schema)

**Location**: `backend/app/schemas/admin/episodes.py`

**Purpose**: Admin endpoint for manual episode creation

**Status**: ❌ **NEEDS UPDATES** (4 fields)

**Required Pattern**:
```python
class AdminEpisodeCreateRequest(BaseModel):
    """Admin schema for episode creation."""

    podcast_id: int = Field(..., alias="podcastId")
    episode_number: int = Field(..., alias="episodeNumber")
    target_date: date = Field(..., alias="targetDate")
    duration_minutes: int = Field(default=20, alias="durationMinutes")

    model_config = ConfigDict(populate_by_name=True)
```

---

### Model 2.2: AdminEpisodeUpdateRequest (Request Schema)

**Purpose**: Admin endpoint for episode updates

**Status**: ❌ **NEEDS UPDATES** (3 fields)

**Required Pattern**:
```python
class AdminEpisodeUpdateRequest(BaseModel):
    """Admin schema for episode updates."""

    target_date: Optional[date] = Field(None, alias="targetDate")
    duration_minutes: Optional[int] = Field(None, alias="durationMinutes")
    error_message: Optional[str] = Field(None, alias="errorMessage")

    model_config = ConfigDict(populate_by_name=True)
```

---

### Model 2.3: StateTransitionRequest (Request Schema)

**Purpose**: Change episode state (pending → generating → completed, etc.)

**Status**: ❌ **NEEDS UPDATES** (1 field)

**Required Pattern**:
```python
class StateTransitionRequest(BaseModel):
    """Request to transition episode state."""

    target_state: str = Field(..., alias="targetState")

    model_config = ConfigDict(populate_by_name=True)
```

---

### Model 2.4: BulkStateUpdateRequest (Request Schema)

**Purpose**: Bulk state updates for multiple episodes

**Status**: ❌ **NEEDS UPDATES** (2 fields)

**Required Pattern**:
```python
class BulkStateUpdateRequest(BaseModel):
    """Bulk state update request."""

    episode_ids: List[int] = Field(..., alias="episodeIds")
    target_state: str = Field(..., alias="targetState")

    model_config = ConfigDict(populate_by_name=True)
```

---

### Model 2.5: BulkDeleteRequest (Request Schema)

**Purpose**: Bulk delete episodes

**Status**: ❌ **NEEDS UPDATES** (1 field)

**Required Pattern**:
```python
class BulkDeleteRequest(BaseModel):
    """Bulk delete request."""

    episode_ids: List[int] = Field(..., alias="episodeIds")

    model_config = ConfigDict(populate_by_name=True)
```

---

### Model 2.6: AdminEpisodeResponse (Response Schema)

**Purpose**: Admin episode response with extended fields

**Status**: ❌ **NEEDS UPDATES** (10+ fields)

**Required Pattern**:
```python
class AdminEpisodeResponse(BaseModel):
    """Admin episode response with extended fields."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    episode_number: int = Field(..., serialization_alias="episodeNumber")
    # ... all other fields with serialization_alias ...

    model_config = ConfigDict(from_attributes=True)
```

---

### Model 2.7: StateTransitionResponse (Response Schema)

**Purpose**: Result of state transition operation

**Status**: ❌ **NEEDS UPDATES** (2 fields)

**Required Pattern**:
```python
class StateTransitionResponse(BaseModel):
    """State transition result."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    new_state: str = Field(..., serialization_alias="newState")

    model_config = ConfigDict(from_attributes=True)
```

---

### Model 2.8: BulkOperationResponse (Response Schema)

**Purpose**: Result of bulk operations

**Status**: ❌ **NEEDS UPDATES** (3 fields)

**Required Pattern**:
```python
class BulkOperationResponse(BaseModel):
    """Bulk operation result."""

    total_processed: int = Field(..., serialization_alias="totalProcessed")
    successful_count: int = Field(..., serialization_alias="successfulCount")
    failed_count: int = Field(..., serialization_alias="failedCount")

    model_config = ConfigDict(from_attributes=True)
```

---

**File 2 Summary**: ~8 models, ~30 fields with aliases

---

## Testing Requirements

After making the changes, verify that:

### 1. Import Check
```bash
cd /home/user/podforger/backend
python -c "from app.schemas.episode import EpisodeGenerateRequest, EpisodeResponse, EpisodeSegmentResponse, EpisodeListItem; print('✅ File 1 imports successful')"
python -c "from app.schemas.admin.episodes import AdminEpisodeCreateRequest, AdminEpisodeResponse, BulkOperationResponse; print('✅ File 2 imports successful')"
```

### 2. CamelCase Acceptance Test
```python
from app.schemas.episode import EpisodeGenerateRequest, EpisodeResponse
from datetime import date, datetime

# Test request accepts camelCase
gen_request = EpisodeGenerateRequest(
    podcastId=1,  # ✅ camelCase
    date=date.today()
)
assert gen_request.podcast_id == 1
print("✅ Request camelCase acceptance works")

# Test backward compatibility (snake_case still works)
gen_request2 = EpisodeGenerateRequest(
    podcast_id=1,  # snake_case
    date=date.today()
)
assert gen_request2.podcast_id == 1
print("✅ Backward compatibility works")
```

### 3. Serialization Test
```python
from app.schemas.episode import EpisodeResponse
from datetime import datetime, date

# Test response serialization
episode = EpisodeResponse(
    episode_id=1,
    podcast_id=1,
    episode_number=5,
    title="Test Episode",
    description="Test",
    target_date=date.today(),
    duration_minutes=20,
    status="completed",
    audio_file_path="/audio/ep1.mp3",
    audio_file_size=1024000,
    created_date=datetime.now(),
    updated_date=datetime.now(),
    completed_date=datetime.now(),
    current_stage="completed",
    error_message=None
)

serialized = episode.model_dump(by_alias=True)

# Should have camelCase keys
assert "episodeId" in serialized
assert "podcastId" in serialized
assert "episodeNumber" in serialized
assert "targetDate" in serialized
assert "durationMinutes" in serialized
assert "audioFilePath" in serialized
assert "createdDate" in serialized
assert "currentStage" in serialized

# snake_case should NOT appear
assert "episode_id" not in serialized
assert "podcast_id" not in serialized

print("✅ Response camelCase serialization works")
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

| File | Models | Fields Updated | Estimated Time |
|------|--------|----------------|----------------|
| episode.py | ~16 | ~80 | 2-2.5 hours |
| admin/episodes.py | ~8 | ~30 | 1-1.5 hours |
| **TOTAL** | **~24** | **~110** | **3-4 hours** |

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
python -m pytest tests/unit/schemas/test_episode_schemas.py -v
python -m pytest tests/integration/api/v1/test_episodes.py -v
python -m pytest tests/unit/schemas/admin/test_episode_admin_schemas.py -v
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/episodes-api.yaml`
- **Backend Updates Detail**: `docs/reports/contract-extraction/episodes-backend-updates.md` (complete field mappings)
- **Frontend Mismatches**: `docs/reports/contract-extraction/episodes-frontend-mismatches.md`

---

**Agent Instructions**: Read this entire document and the detailed reference document at `docs/reports/contract-extraction/episodes-backend-updates.md`. Update both files (`episode.py` and `admin/episodes.py`) with the exact changes specified. This is the largest API with ~24 schemas and ~110 fields. Follow the pattern consistently for all models. After all changes are complete, run the validation tests to confirm everything works correctly.
