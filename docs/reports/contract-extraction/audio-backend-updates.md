# Audio API - Backend Pydantic Updates

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/audio-api.yaml`
**Backend File**: `backend/app/api/v1/audio.py`
**Required Changes**: Add Field(alias="...") to 8 Pydantic models

---

## Executive Summary

The Audio API contract has been standardized to use **camelCase** field naming for frontend compatibility. The backend Pydantic models currently use **snake_case** and must be updated to accept and return camelCase while maintaining internal snake_case usage.

**Strategy**: Use Pydantic `Field(alias="...")` with `ConfigDict(populate_by_name=True)`

**Benefits**:
- ✅ API returns camelCase matching contract: `{ "segmentId": 123 }`
- ✅ Backend code continues using snake_case: `response.segment_id`
- ✅ Database columns remain snake_case: `segment_id`
- ✅ No breaking changes to internal code
- ✅ Frontend receives contract-compliant responses

---

## Models Requiring Updates

**File**: `backend/app/api/v1/audio.py`

**Models to Update**: 8

1. ✅ `GenerateSegmentAudioRequest` (no changes needed - empty model)
2. ❌ `GenerateSegmentAudioResponse` (2 fields need aliases)
3. ✅ `GenerateEpisodeAudioRequest` (no changes needed - empty model)
4. ❌ `GenerateEpisodeAudioResponse` (2 fields need aliases)
5. ❌ `ConcatenateEpisodeRequest` (1 field needs alias)
6. ❌ `ConcatenateEpisodeResponse` (2 fields need aliases)
7. ❌ `SegmentAudioStatus` (6 fields need aliases)
8. ❌ `EpisodeAudioStatusResponse` (4 fields need aliases)

**Total Fields to Update**: 17

---

## Detailed Model Updates

### 1. GenerateSegmentAudioRequest

**Current** (Lines 33-35):
```python
class GenerateSegmentAudioRequest(BaseModel):
    """Request schema for segment audio generation"""
    pass  # No additional parameters needed, segment_id is in path
```

**Required**: ✅ **NO CHANGES NEEDED**

**Reason**: Empty request body (segment_id is path parameter)

---

### 2. GenerateSegmentAudioResponse ❌

**Current** (Lines 38-43):
```python
class GenerateSegmentAudioResponse(BaseModel):
    """Response schema for segment audio generation"""
    segment_id: int
    status: str
    job_id: str
    message: str = "Audio generation queued"
```

**Required**:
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
- Add import: `from pydantic import Field, ConfigDict`
- `segment_id` → `Field(..., alias="segmentId")`
- `job_id` → `Field(..., alias="jobId")`
- Add `model_config = ConfigDict(populate_by_name=True)`

**API Response Example**:
```json
{
  "segmentId": 123,
  "status": "queued",
  "jobId": "gen_seg_123_1699564800",
  "message": "Audio generation queued"
}
```

---

### 3. GenerateEpisodeAudioRequest

**Current** (Lines 46-48):
```python
class GenerateEpisodeAudioRequest(BaseModel):
    """Request schema for episode audio generation"""
    pass  # No additional parameters needed
```

**Required**: ✅ **NO CHANGES NEEDED**

**Reason**: Empty request body

---

### 4. GenerateEpisodeAudioResponse ❌

**Current** (Lines 51-56):
```python
class GenerateEpisodeAudioResponse(BaseModel):
    """Response schema for episode audio generation"""
    episode_id: int
    status: str
    job_id: str
    message: str = "Episode audio generation queued"
```

**Required**:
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

**API Response Example**:
```json
{
  "episodeId": 456,
  "status": "queued",
  "jobId": "gen_ep_456_1699564800",
  "message": "Episode audio generation queued"
}
```

---

### 5. ConcatenateEpisodeRequest ❌

**Current** (Lines 59-61):
```python
class ConcatenateEpisodeRequest(BaseModel):
    """Request schema for episode concatenation"""
    crossfade_ms: int = Field(default=500, ge=0, le=2000, description="Crossfade duration in milliseconds")
```

**Required**:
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

**API Request Example** (frontend sends camelCase):
```json
{
  "crossfadeMs": 500
}
```

**Backend receives and converts**:
```python
request.crossfade_ms  # Access via snake_case internally
```

---

### 6. ConcatenateEpisodeResponse ❌

**Current** (Lines 64-69):
```python
class ConcatenateEpisodeResponse(BaseModel):
    """Response schema for episode concatenation"""
    episode_id: int
    status: str
    job_id: str
    message: str = "Episode concatenation queued"
```

**Required**:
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

**API Response Example**:
```json
{
  "episodeId": 456,
  "status": "queued",
  "jobId": "concat_456_1699564800",
  "message": "Episode concatenation queued"
}
```

---

### 7. SegmentAudioStatus ❌ (MOST COMPLEX)

**Current** (Lines 72-80):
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

**Required**:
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

**API Response Example**:
```json
{
  "segmentId": 1,
  "segmentType": "intro",
  "segmentOrder": 1,
  "status": "completed",
  "audioFilePath": "/audio/segments/1.mp3",
  "durationSeconds": 30,
  "errorMessage": null
}
```

---

### 8. EpisodeAudioStatusResponse ❌

**Current** (Lines 83-90):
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

**Required**:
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

**API Response Example**:
```json
{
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
      "errorMessage": null
    }
  ]
}
```

---

## Complete Updated File

**File**: `backend/app/api/v1/audio.py`

**Import Changes** (Line 12):
```python
from pydantic import BaseModel, Field, ConfigDict  # Add ConfigDict
```

**Complete Updated Models** (Lines 31-90):
```python
# Request/Response Schemas

class GenerateSegmentAudioRequest(BaseModel):
    """Request schema for segment audio generation"""
    pass  # No additional parameters needed, segment_id is in path


class GenerateSegmentAudioResponse(BaseModel):
    """Response schema for segment audio generation"""
    segment_id: int = Field(..., alias="segmentId")
    status: str
    job_id: str = Field(..., alias="jobId")
    message: str = "Audio generation queued"

    model_config = ConfigDict(populate_by_name=True)


class GenerateEpisodeAudioRequest(BaseModel):
    """Request schema for episode audio generation"""
    pass  # No additional parameters needed


class GenerateEpisodeAudioResponse(BaseModel):
    """Response schema for episode audio generation"""
    episode_id: int = Field(..., alias="episodeId")
    status: str
    job_id: str = Field(..., alias="jobId")
    message: str = "Episode audio generation queued"

    model_config = ConfigDict(populate_by_name=True)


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


class ConcatenateEpisodeResponse(BaseModel):
    """Response schema for episode concatenation"""
    episode_id: int = Field(..., alias="episodeId")
    status: str
    job_id: str = Field(..., alias="jobId")
    message: str = "Episode concatenation queued"

    model_config = ConfigDict(populate_by_name=True)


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

---

## Testing the Changes

### Test 1: Generate Segment Audio (POST)

**Request**:
```bash
curl -X POST http://localhost:8000/api/v1/audio/segments/123/generate \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json"
```

**Expected Response** (camelCase):
```json
{
  "segmentId": 123,
  "status": "queued",
  "jobId": "gen_seg_123_1699564800",
  "message": "Audio generation queued"
}
```

**Verify**:
- ✅ `segmentId` (NOT `segment_id`)
- ✅ `jobId` (NOT `job_id`)

---

### Test 2: Concatenate Episode (POST with Request Body)

**Request**:
```bash
curl -X POST http://localhost:8000/api/v1/audio/episodes/456/concatenate \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"crossfadeMs": 750}'
```

**Expected Response** (camelCase):
```json
{
  "episodeId": 456,
  "status": "queued",
  "jobId": "concat_456_1699564800",
  "message": "Episode concatenation queued"
}
```

**Verify**:
- ✅ Request accepted with `crossfadeMs` (NOT `crossfade_ms`)
- ✅ Response has `episodeId`, `jobId` (camelCase)

---

### Test 3: Get Episode Audio Status (GET)

**Request**:
```bash
curl -X GET http://localhost:8000/api/v1/audio/episodes/456/status \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Response** (camelCase):
```json
{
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
      "errorMessage": null
    },
    {
      "segmentId": 2,
      "segmentType": "news",
      "segmentOrder": 2,
      "status": "generating_audio",
      "audioFilePath": null,
      "durationSeconds": null,
      "errorMessage": null
    }
  ]
}
```

**Verify**:
- ✅ All top-level fields camelCase: `episodeId`, `audioFilePath`, `totalDurationSeconds`, `finalAudioUrl`
- ✅ All segment fields camelCase: `segmentId`, `segmentType`, `segmentOrder`, `audioFilePath`, `durationSeconds`, `errorMessage`

---

## Internal Code Impact

### No Changes Required to Endpoint Functions

The endpoint functions continue to use snake_case internally:

**Example** (Line 149):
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

### Database Queries Unchanged

**Example** (Lines 345-365):
```python
segment_statuses = [
    SegmentAudioStatus(
        segment_id=seg.segment_id,           # ✅ Still snake_case
        segment_type=seg.segment_type,       # ✅ Still snake_case
        segment_order=seg.segment_order,     # ✅ Still snake_case
        status=seg.status,
        audio_file_path=seg.audio_file_path,  # ✅ Still snake_case
        duration_seconds=seg.audio_duration_seconds,  # ✅ Still snake_case
        error_message=seg.error_message,     # ✅ Still snake_case
    )
    for seg in segments
]

return EpisodeAudioStatusResponse(
    episode_id=episode_id,                   # ✅ Still snake_case
    status=episode.status,
    audio_file_path=episode.audio_file_path,  # ✅ Still snake_case
    total_duration_seconds=episode.total_duration_seconds,  # ✅ Still snake_case
    final_audio_url=episode.final_audio_url,  # ✅ Still snake_case
    segments=segment_statuses,
)
```

**Database columns remain snake_case**:
- `segment_id`, `segment_type`, `segment_order`, etc.

**No database migrations required!**

---

## FastAPI OpenAPI Documentation

After updating models, FastAPI will automatically update the OpenAPI docs at `/docs`:

**Before** (snake_case):
```yaml
GenerateSegmentAudioResponse:
  properties:
    segment_id: integer
    job_id: string
```

**After** (camelCase):
```yaml
GenerateSegmentAudioResponse:
  properties:
    segmentId: integer
    jobId: string
```

**Verify**: Visit `http://localhost:8000/docs` and check schema examples

---

## Migration Checklist

### Pre-Implementation

- [ ] Backup current `backend/app/api/v1/audio.py`
- [ ] Review all model definitions (lines 31-90)
- [ ] Understand `Field(alias="...")` and `ConfigDict(populate_by_name=True)`

### Implementation Steps

1. [ ] Update import line (add `ConfigDict`)
   ```python
   from pydantic import BaseModel, Field, ConfigDict
   ```

2. [ ] Update `GenerateSegmentAudioResponse` (lines 38-43)
3. [ ] Update `GenerateEpisodeAudioResponse` (lines 51-56)
4. [ ] Update `ConcatenateEpisodeRequest` (lines 59-61)
5. [ ] Update `ConcatenateEpisodeResponse` (lines 64-69)
6. [ ] Update `SegmentAudioStatus` (lines 72-80)
7. [ ] Update `EpisodeAudioStatusResponse` (lines 83-90)

### Testing

8. [ ] Start backend: `docker-compose up backend`
9. [ ] Test endpoint 1: POST `/audio/segments/{segmentId}/generate`
10. [ ] Test endpoint 2: POST `/audio/episodes/{episodeId}/generate`
11. [ ] Test endpoint 3: POST `/audio/episodes/{episodeId}/concatenate` (with `crossfadeMs`)
12. [ ] Test endpoint 4: GET `/audio/episodes/{episodeId}/status`
13. [ ] Verify all responses use camelCase
14. [ ] Verify OpenAPI docs at `/docs` show camelCase

### Post-Implementation

15. [ ] Update contract if any discrepancies found
16. [ ] Generate TypeScript types: `./scripts/validate-and-generate-types.sh`
17. [ ] Commit changes with descriptive message
18. [ ] Update `CLAUDE.md` to note Audio API uses camelCase

---

## Common Pitfalls

### ❌ Pitfall 1: Forgetting `model_config`

**Wrong**:
```python
class MyResponse(BaseModel):
    user_id: int = Field(..., alias="userId")
    # Missing: model_config = ConfigDict(populate_by_name=True)
```

**Impact**: Backend code using `user_id=123` will fail

**Fix**: Always add `model_config = ConfigDict(populate_by_name=True)`

---

### ❌ Pitfall 2: Incorrect Field Syntax for Optional

**Wrong**:
```python
audio_file_path: Optional[str] = Field(alias="audioFilePath")  # Missing default
```

**Impact**: Pydantic validation error

**Fix**:
```python
audio_file_path: Optional[str] = Field(None, alias="audioFilePath")  # ✅ Default None
```

---

### ❌ Pitfall 3: Not Testing Request Bodies

**Issue**: Testing only GET endpoints, missing POST with request bodies

**Impact**: `crossfade_ms` vs `crossfadeMs` mismatch not caught

**Fix**: Test POST `/concatenate` with `{"crossfadeMs": 500}`

---

### ❌ Pitfall 4: Breaking Internal Code

**Wrong**:
```python
# Renaming internal variables
segment_id = segment.segmentId  # ❌ Database column is segment_id
```

**Fix**: Keep internal code using snake_case (Pydantic handles conversion)

---

## Rollback Plan

If issues occur after deployment:

### Quick Rollback (5 minutes)

1. Revert `backend/app/api/v1/audio.py` to previous version:
   ```bash
   git checkout HEAD~1 backend/app/api/v1/audio.py
   ```

2. Restart backend:
   ```bash
   docker-compose restart backend
   ```

3. Verify snake_case responses restored

### Full Rollback (15 minutes)

1. Revert Git commit:
   ```bash
   git revert <commit-hash>
   git push origin claude/extract-audio-api-contract-*
   ```

2. Redeploy backend
3. Update contract to use snake_case (temporary)
4. Investigate issue before re-attempting

---

## Success Criteria

### Backend Changes Complete When:

- ✅ All 6 models updated (excluding empty request models)
- ✅ All 17 fields have `Field(alias="...")` with camelCase
- ✅ All models have `model_config = ConfigDict(populate_by_name=True)`
- ✅ All 4 endpoints return camelCase responses
- ✅ Request body accepts camelCase: `crossfadeMs`
- ✅ Internal code still uses snake_case
- ✅ Database columns remain snake_case
- ✅ OpenAPI docs show camelCase at `/docs`
- ✅ Tests pass

---

## Next Steps After Backend Update

1. **Verify API Responses**:
   ```bash
   # All responses should have camelCase
   curl http://localhost:8000/api/v1/audio/episodes/456/status | jq
   ```

2. **Generate Frontend Types**:
   ```bash
   ./scripts/validate-and-generate-types.sh
   ```

3. **Implement Frontend Service**:
   - See: `docs/reports/contract-extraction/audio-frontend-compliance.md`
   - Use generated types
   - Test with real API

4. **Integration Testing**:
   - Test full workflow: generate → poll status → concatenate
   - Verify camelCase throughout

---

## Conclusion

**Required Changes**: 17 field aliases across 6 Pydantic models
**Estimated Time**: 30 minutes implementation + 30 minutes testing
**Risk Level**: LOW (non-breaking change with rollback available)

**Impact**:
- ✅ API becomes frontend-compatible (camelCase)
- ✅ Contract serves as single source of truth
- ✅ TypeScript types can be auto-generated
- ✅ No internal code changes required
- ✅ No database migrations required

**Ready to Implement**: YES

---

**Document Version**: 1.0
**Last Updated**: 2025-11-14
**Status**: COMPLETE
