# AI Agent Prompt: Update Audio API Pydantic Models

**Contract**: `api-contracts/v1/audio-api.yaml`
**Target File**: `backend/app/api/v1/audio.py`
**Task**: Add camelCase aliases to 6 Pydantic models (~17 fields)
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the Audio API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` to all snake_case fields
- ✅ Add `model_config = ConfigDict(populate_by_name=True)` to all models
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic
- ✅ Update model_config dictionary syntax to ConfigDict
- ✅ Maintain all existing imports and dependencies

---

## File to Update

**File**: `backend/app/api/v1/audio.py`

**Models to Update**: 6 (out of 8 total - 2 are empty and require no changes)

1. ✅ `GenerateSegmentAudioRequest` - Empty model (no changes needed)
2. ❌ `GenerateSegmentAudioResponse` - 2 fields need aliases
3. ✅ `GenerateEpisodeAudioRequest` - Empty model (no changes needed)
4. ❌ `GenerateEpisodeAudioResponse` - 2 fields need aliases
5. ❌ `ConcatenateEpisodeRequest` - 1 field needs alias
6. ❌ `ConcatenateEpisodeResponse` - 2 fields need aliases
7. ❌ `SegmentAudioStatus` - 6 fields need aliases
8. ❌ `EpisodeAudioStatusResponse` - 4 fields need aliases

**Total Fields to Update**: 17

---

## Import Requirements

Ensure these imports are present at the top of the file:

```python
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
```

---

## Model Updates

### Model 1: GenerateSegmentAudioRequest

**Location**: Lines ~33-35

**Current Code**:
```python
class GenerateSegmentAudioRequest(BaseModel):
    """Request schema for segment audio generation"""
    pass  # No additional parameters needed, segment_id is in path
```

**Required**: ✅ **NO CHANGES NEEDED**

**Reason**: Empty request body (segment_id is path parameter)

---

### Model 2: GenerateSegmentAudioResponse ❌

**Location**: Lines ~38-43

**Current Code**:
```python
class GenerateSegmentAudioResponse(BaseModel):
    """Response schema for segment audio generation"""
    segment_id: int
    status: str
    job_id: str
    message: str = "Audio generation queued"
```

**Required Update**:
```python
from pydantic import Field, ConfigDict

class GenerateSegmentAudioResponse(BaseModel):
    """Response schema for segment audio generation"""
    segment_id: int = Field(..., alias="segmentId")
    status: str
    job_id: str = Field(..., alias="jobId")
    message: str = "Audio generation queued"

    model_config = ConfigDict(populate_by_name=True)
```

**Changes**:
- `segment_id` → `Field(..., alias="segmentId")`
- `job_id` → `Field(..., alias="jobId")`
- Add `model_config = ConfigDict(populate_by_name=True)`

**Fields Updated**: 2
- `segment_id` → `segmentId`
- `job_id` → `jobId`

---

### Model 3: GenerateEpisodeAudioRequest

**Location**: Lines ~46-48

**Current Code**:
```python
class GenerateEpisodeAudioRequest(BaseModel):
    """Request schema for episode audio generation"""
    pass  # No additional parameters needed
```

**Required**: ✅ **NO CHANGES NEEDED**

**Reason**: Empty request body

---

### Model 4: GenerateEpisodeAudioResponse ❌

**Location**: Lines ~51-56

**Current Code**:
```python
class GenerateEpisodeAudioResponse(BaseModel):
    """Response schema for episode audio generation"""
    episode_id: int
    status: str
    job_id: str
    message: str = "Episode audio generation queued"
```

**Required Update**:
```python
from pydantic import Field, ConfigDict

class GenerateEpisodeAudioResponse(BaseModel):
    """Response schema for episode audio generation"""
    episode_id: int = Field(..., alias="episodeId")
    status: str
    job_id: str = Field(..., alias="jobId")
    message: str = "Episode audio generation queued"

    model_config = ConfigDict(populate_by_name=True)
```

**Changes**:
- `episode_id` → `Field(..., alias="episodeId")`
- `job_id` → `Field(..., alias="jobId")`
- Add `model_config = ConfigDict(populate_by_name=True)`

**Fields Updated**: 2
- `episode_id` → `episodeId`
- `job_id` → `jobId`

---

### Model 5: ConcatenateEpisodeRequest ❌

**Location**: Lines ~59-61

**Current Code**:
```python
class ConcatenateEpisodeRequest(BaseModel):
    """Request schema for episode concatenation"""
    crossfade_ms: int = Field(default=500, ge=0, le=2000, description="Crossfade duration in milliseconds")
```

**Required Update**:
```python
from pydantic import Field, ConfigDict

class ConcatenateEpisodeRequest(BaseModel):
    """Request schema for episode concatenation"""
    crossfade_ms: int = Field(
        default=500,
        ge=0,
        le=2000,
        description="Crossfade duration in milliseconds",
        alias="crossfadeMs"
    )

    model_config = ConfigDict(populate_by_name=True)
```

**Changes**:
- Add `alias="crossfadeMs"` to Field definition
- Add `model_config = ConfigDict(populate_by_name=True)`

**Fields Updated**: 1
- `crossfade_ms` → `crossfadeMs`

---

### Model 6: ConcatenateEpisodeResponse ❌

**Location**: Lines ~64-69

**Current Code**:
```python
class ConcatenateEpisodeResponse(BaseModel):
    """Response schema for episode concatenation"""
    episode_id: int
    status: str
    job_id: str
    message: str = "Episode concatenation queued"
```

**Required Update**:
```python
from pydantic import Field, ConfigDict

class ConcatenateEpisodeResponse(BaseModel):
    """Response schema for episode concatenation"""
    episode_id: int = Field(..., alias="episodeId")
    status: str
    job_id: str = Field(..., alias="jobId")
    message: str = "Episode concatenation queued"

    model_config = ConfigDict(populate_by_name=True)
```

**Changes**:
- `episode_id` → `Field(..., alias="episodeId")`
- `job_id` → `Field(..., alias="jobId")`
- Add `model_config = ConfigDict(populate_by_name=True)`

**Fields Updated**: 2
- `episode_id` → `episodeId`
- `job_id` → `jobId`

---

### Model 7: SegmentAudioStatus ❌ (MOST COMPLEX)

**Location**: Lines ~72-80

**Current Code**:
```python
class SegmentAudioStatus(BaseModel):
    """Segment audio status"""
    segment_id: int
    segment_type: str
    segment_order: int
    status: str
    audio_file_path: Optional[str]
    duration_seconds: Optional[int]
    error_message: Optional[str]
```

**Required Update**:
```python
from pydantic import Field, ConfigDict
from typing import Optional

class SegmentAudioStatus(BaseModel):
    """Segment audio status"""
    segment_id: int = Field(..., alias="segmentId")
    segment_type: str = Field(..., alias="segmentType")
    segment_order: int = Field(..., alias="segmentOrder")
    status: str
    audio_file_path: Optional[str] = Field(None, alias="audioFilePath")
    duration_seconds: Optional[int] = Field(None, alias="durationSeconds")
    error_message: Optional[str] = Field(None, alias="errorMessage")

    model_config = ConfigDict(populate_by_name=True)
```

**Changes**:
- `segment_id` → `Field(..., alias="segmentId")`
- `segment_type` → `Field(..., alias="segmentType")`
- `segment_order` → `Field(..., alias="segmentOrder")`
- `audio_file_path` → `Field(None, alias="audioFilePath")`
- `duration_seconds` → `Field(None, alias="durationSeconds")`
- `error_message` → `Field(None, alias="errorMessage")`
- Add `model_config = ConfigDict(populate_by_name=True)`

**Fields Updated**: 6
- `segment_id` → `segmentId`
- `segment_type` → `segmentType`
- `segment_order` → `segmentOrder`
- `audio_file_path` → `audioFilePath`
- `duration_seconds` → `durationSeconds`
- `error_message` → `errorMessage`

---

### Model 8: EpisodeAudioStatusResponse ❌

**Location**: Lines ~83-90

**Current Code**:
```python
class EpisodeAudioStatusResponse(BaseModel):
    """Response schema for episode audio status"""
    episode_id: int
    status: str
    audio_file_path: Optional[str]
    total_duration_seconds: Optional[int]
    final_audio_url: Optional[str]
    segments: list[SegmentAudioStatus]
```

**Required Update**:
```python
from pydantic import Field, ConfigDict
from typing import Optional

class EpisodeAudioStatusResponse(BaseModel):
    """Response schema for episode audio status"""
    episode_id: int = Field(..., alias="episodeId")
    status: str
    audio_file_path: Optional[str] = Field(None, alias="audioFilePath")
    total_duration_seconds: Optional[int] = Field(None, alias="totalDurationSeconds")
    final_audio_url: Optional[str] = Field(None, alias="finalAudioUrl")
    segments: list[SegmentAudioStatus]

    model_config = ConfigDict(populate_by_name=True)
```

**Changes**:
- `episode_id` → `Field(..., alias="episodeId")`
- `audio_file_path` → `Field(None, alias="audioFilePath")`
- `total_duration_seconds` → `Field(None, alias="totalDurationSeconds")`
- `final_audio_url` → `Field(None, alias="finalAudioUrl")`
- Add `model_config = ConfigDict(populate_by_name=True)`

**Fields Updated**: 4
- `episode_id` → `episodeId`
- `audio_file_path` → `audioFilePath`
- `total_duration_seconds` → `totalDurationSeconds`
- `final_audio_url` → `finalAudioUrl`

---

## Testing Requirements

After making the changes, verify that:

### 1. Import Check
```bash
cd /home/user/podforger/backend
python -c "from app.api.v1.audio import GenerateSegmentAudioResponse, GenerateEpisodeAudioResponse, ConcatenateEpisodeRequest, ConcatenateEpisodeResponse, SegmentAudioStatus, EpisodeAudioStatusResponse; print('All imports successful')"
```

### 2. CamelCase Acceptance Test
```python
from app.api.v1.audio import GenerateSegmentAudioResponse, EpisodeAudioStatusResponse, SegmentAudioStatus

# Test GenerateSegmentAudioResponse accepts camelCase
response_data = {
    "segmentId": 123,
    "status": "queued",
    "jobId": "gen_seg_123_1699564800",
    "message": "Audio generation queued"
}
response = GenerateSegmentAudioResponse(**response_data)
assert response.segment_id == 123
assert response.job_id == "gen_seg_123_1699564800"
print("✅ GenerateSegmentAudioResponse camelCase acceptance works")

# Test EpisodeAudioStatusResponse with nested SegmentAudioStatus
episode_data = {
    "episodeId": 456,
    "status": "generating_audio",
    "audioFilePath": "/audio/episodes/456/final.mp3",
    "totalDurationSeconds": 1800,
    "finalAudioUrl": "https://cdn.podforger.com/episodes/456/final.mp3",
    "segments": [
        {
            "segmentId": 1,
            "segmentType": "intro",
            "segmentOrder": 1,
            "status": "completed",
            "audioFilePath": "/audio/segments/1.mp3",
            "durationSeconds": 30,
            "errorMessage": None
        }
    ]
}
episode_status = EpisodeAudioStatusResponse(**episode_data)
assert episode_status.episode_id == 456
assert episode_status.total_duration_seconds == 1800
assert episode_status.segments[0].segment_id == 1
assert episode_status.segments[0].duration_seconds == 30
print("✅ EpisodeAudioStatusResponse camelCase acceptance works")
```

### 3. Serialization Test
```python
# Test camelCase serialization
serialized = response.model_dump(by_alias=True)
assert "segmentId" in serialized
assert "jobId" in serialized
assert "segment_id" not in serialized  # snake_case should NOT appear
print("✅ CamelCase serialization works")

# Test nested serialization
episode_serialized = episode_status.model_dump(by_alias=True)
assert "episodeId" in episode_serialized
assert "audioFilePath" in episode_serialized
assert "totalDurationSeconds" in episode_serialized
assert "finalAudioUrl" in episode_serialized
assert "segmentId" in episode_serialized["segments"][0]
assert "segmentType" in episode_serialized["segments"][0]
assert "durationSeconds" in episode_serialized["segments"][0]
print("✅ Nested camelCase serialization works")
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
- ❌ Modify endpoint function signatures

**DO**:
- ✅ Only add `alias="camelCase"` parameters to Field()
- ✅ Only update `model_config` syntax
- ✅ Preserve all existing validation logic
- ✅ Keep all existing imports
- ✅ Maintain exact field order
- ✅ Keep endpoint functions unchanged (they continue using snake_case internally)

---

## Internal Code Impact

### No Changes Required to Endpoint Functions

The endpoint functions continue to use snake_case internally:

**Example**:
```python
return GenerateSegmentAudioResponse(
    segment_id=segment_id,     # ✅ Still snake_case internally
    status="queued",
    job_id=job_id,             # ✅ Still snake_case internally
)
```

**Pydantic Automatically Converts**:
- Internal: `segment_id=123, job_id="gen_seg_123"`
- API Response: `{ "segmentId": 123, "jobId": "gen_seg_123" }`

**No breaking changes to internal code!**

---

## Summary of Changes

| Model | Fields with Aliases | Changes |
|-------|-------------------|---------|
| GenerateSegmentAudioRequest | 0 | ✅ No changes needed |
| GenerateSegmentAudioResponse | 2 | segment_id, job_id |
| GenerateEpisodeAudioRequest | 0 | ✅ No changes needed |
| GenerateEpisodeAudioResponse | 2 | episode_id, job_id |
| ConcatenateEpisodeRequest | 1 | crossfade_ms |
| ConcatenateEpisodeResponse | 2 | episode_id, job_id |
| SegmentAudioStatus | 6 | segment_id, segment_type, segment_order, audio_file_path, duration_seconds, error_message |
| EpisodeAudioStatusResponse | 4 | episode_id, audio_file_path, total_duration_seconds, final_audio_url |
| **TOTAL** | **17 fields** | **6 models** |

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
python -m pytest tests/unit/api/v1/test_audio.py -v
python -m pytest tests/integration/api/v1/test_audio_endpoints.py -v
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/audio-api.yaml`
- **Backend Update Spec**: `docs/reports/contract-extraction/audio-backend-updates.md`
- **Frontend Implementation**: `docs/reports/contract-extraction/audio-frontend-compliance.md`

---

**Agent Instructions**: Read this entire document, then update the `backend/app/api/v1/audio.py` file with the exact changes specified above. Update the import statement to include `ConfigDict`, then update each of the 6 models (skip the 2 empty request models). Preserve all existing code except where explicitly instructed to modify.
