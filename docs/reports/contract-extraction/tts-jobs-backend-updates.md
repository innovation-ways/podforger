# TTS Jobs API - Backend Pydantic Updates

**File**: `tts_service/api/tts_jobs.py`
**Required Changes**: Add `Field(alias="...")` to support camelCase from frontend
**Reason**: Frontend uses camelCase, backend uses snake_case

---

## Summary

**Models Requiring Updates**: 5 Pydantic models
**Total Field Aliases**: 19 aliases to add
**Backward Compatibility**: ✅ Maintained (accepts both snake_case and camelCase)
**Database Impact**: None (internal snake_case unchanged)

---

## Why This Update Is Needed

### Current Behavior (FAILS)

**Frontend sends** (camelCase):
```json
{
  "segmentId": 123,
  "scriptText": "Hello world",
  "voiceFiles": ["voice.wav"],
  "numSpeakers": 1,
  "languageCode": "en"
}
```

**Backend expects** (snake_case):
```python
class CreateTTSJobRequest(BaseModel):
    segment_id: int  # ❌ Expects segment_id, gets segmentId
    script_text: str  # ❌ Expects script_text, gets scriptText
    # ... validation error: "field required"
```

**Result**: 422 Unprocessable Entity (validation error)

---

### Fixed Behavior (SUCCESS)

**Frontend sends** (camelCase):
```json
{
  "segmentId": 123,
  "scriptText": "Hello world",
  "voiceFiles": ["voice.wav"],
  "numSpeakers": 1,
  "languageCode": "en"
}
```

**Backend accepts** (with aliases):
```python
class CreateTTSJobRequest(BaseModel):
    segment_id: int = Field(..., alias="segmentId")  # ✅ Maps segmentId → segment_id
    script_text: str = Field(..., alias="scriptText")  # ✅ Maps scriptText → script_text
    # ...

    model_config = ConfigDict(populate_by_name=True)  # ✅ Accepts both names
```

**Result**: 202 Accepted (validation passes)

---

## Models Requiring Updates

### 1. CreateTTSJobRequest

**Current Code** (lines 32-50):
```python
class CreateTTSJobRequest(BaseModel):
    """Request to create a TTS job"""

    segment_id: int = Field(..., description="Episode segment ID", example=123)
    script_text: str = Field(..., description="Script text to synthesize", min_length=1)
    voice_files: List[str] = Field(
        ...,
        description="List of voice file names for multi-speaker generation",
        min_length=1,
        max_length=4,
        example=["voice_alex.wav", "voice_sam.wav"],
    )
    num_speakers: int = Field(
        ..., description="Number of speakers (1-4)", ge=1, le=4, example=2
    )
    language_code: str = Field(
        default="en", description="Language code (ISO 639-1)", example="en"
    )
```

**Updated Code** (with camelCase aliases):
```python
from pydantic import Field, ConfigDict

class CreateTTSJobRequest(BaseModel):
    """Request to create a TTS job"""

    segment_id: int = Field(
        ...,
        alias="segmentId",  # ✅ Accept camelCase from frontend
        description="Episode segment ID",
        example=123,
    )
    script_text: str = Field(
        ...,
        alias="scriptText",  # ✅ Accept camelCase from frontend
        description="Script text to synthesize",
        min_length=1,
    )
    voice_files: List[str] = Field(
        ...,
        alias="voiceFiles",  # ✅ Accept camelCase from frontend
        description="List of voice file names for multi-speaker generation",
        min_length=1,
        max_length=4,
        example=["voice_alex.wav", "voice_sam.wav"],
    )
    num_speakers: int = Field(
        ...,
        alias="numSpeakers",  # ✅ Accept camelCase from frontend
        description="Number of speakers (1-4)",
        ge=1,
        le=4,
        example=2,
    )
    language_code: str = Field(
        default="en",
        alias="languageCode",  # ✅ Accept camelCase from frontend
        description="Language code (ISO 639-1)",
        example="en",
    )

    model_config = ConfigDict(
        populate_by_name=True  # ✅ Accept both snake_case and camelCase
    )
```

**Fields Updated**: 5 aliases added
- `segment_id` → `segmentId`
- `script_text` → `scriptText`
- `voice_files` → `voiceFiles`
- `num_speakers` → `numSpeakers`
- `language_code` → `languageCode`

---

### 2. TTSJobResponse

**Current Code** (lines 52-94):
```python
class TTSJobResponse(BaseModel):
    """Response containing TTS job status"""

    job_id: int = Field(..., description="Unique job ID", example=456)
    segment_id: int = Field(..., description="Episode segment ID", example=123)
    status: str = Field(
        ...,
        description="Job status (pending, processing, completed, failed)",
        example="processing",
    )
    audio_file_path: str | None = Field(
        None,
        description="Path to generated audio file (only when completed)",
        example="/output/episodes/123/segment_456.wav",
    )
    audio_duration_seconds: float | None = Field(
        None, description="Audio duration in seconds", example=45.3
    )
    audio_file_size_bytes: int | None = Field(
        None, description="Audio file size in bytes", example=2500000
    )
    error_message: str | None = Field(
        None, description="Error message if failed", example="GPU out of memory"
    )
    retry_count: int = Field(
        ..., description="Number of retry attempts", example=0
    )
    max_retries: int = Field(
        ..., description="Maximum retry attempts allowed", example=3
    )
    submitted_at: str = Field(
        ..., description="Job submission timestamp (ISO 8601)", example="2025-10-30T14:30:00Z"
    )
    started_at: str | None = Field(
        None, description="Processing start timestamp", example="2025-10-30T14:30:05Z"
    )
    completed_at: str | None = Field(
        None, description="Completion timestamp", example="2025-10-30T14:31:20Z"
    )
    processing_time_seconds: float | None = Field(
        None, description="Total processing time", example=75.5
    )
```

**Updated Code** (with camelCase aliases):
```python
class TTSJobResponse(BaseModel):
    """Response containing TTS job status"""

    job_id: int = Field(
        ...,
        alias="jobId",
        description="Unique job ID",
        example=456,
    )
    segment_id: int = Field(
        ...,
        alias="segmentId",
        description="Episode segment ID",
        example=123,
    )
    status: str = Field(
        ...,
        description="Job status (pending, processing, completed, failed)",
        example="processing",
    )
    audio_file_path: str | None = Field(
        None,
        alias="audioFilePath",
        description="Path to generated audio file (only when completed)",
        example="/output/episodes/123/segment_456.wav",
    )
    audio_duration_seconds: float | None = Field(
        None,
        alias="audioDurationSeconds",
        description="Audio duration in seconds",
        example=45.3,
    )
    audio_file_size_bytes: int | None = Field(
        None,
        alias="audioFileSizeBytes",
        description="Audio file size in bytes",
        example=2500000,
    )
    error_message: str | None = Field(
        None,
        alias="errorMessage",
        description="Error message if failed",
        example="GPU out of memory",
    )
    retry_count: int = Field(
        ...,
        alias="retryCount",
        description="Number of retry attempts",
        example=0,
    )
    max_retries: int = Field(
        ...,
        alias="maxRetries",
        description="Maximum retry attempts allowed",
        example=3,
    )
    submitted_at: str = Field(
        ...,
        alias="submittedAt",
        description="Job submission timestamp (ISO 8601)",
        example="2025-10-30T14:30:00Z",
    )
    started_at: str | None = Field(
        None,
        alias="startedAt",
        description="Processing start timestamp",
        example="2025-10-30T14:30:05Z",
    )
    completed_at: str | None = Field(
        None,
        alias="completedAt",
        description="Completion timestamp",
        example="2025-10-30T14:31:20Z",
    )
    processing_time_seconds: float | None = Field(
        None,
        alias="processingTimeSeconds",
        description="Total processing time",
        example=75.5,
    )

    model_config = ConfigDict(
        populate_by_name=True,
        # Serialize by alias (send camelCase to frontend)
        by_alias=True,
    )
```

**Fields Updated**: 12 aliases added
- `job_id` → `jobId`
- `segment_id` → `segmentId`
- `audio_file_path` → `audioFilePath`
- `audio_duration_seconds` → `audioDurationSeconds`
- `audio_file_size_bytes` → `audioFileSizeBytes`
- `error_message` → `errorMessage`
- `retry_count` → `retryCount`
- `max_retries` → `maxRetries`
- `submitted_at` → `submittedAt`
- `started_at` → `startedAt`
- `completed_at` → `completedAt`
- `processing_time_seconds` → `processingTimeSeconds`

---

### 3. CreateTTSJobResponse

**Current Code** (lines 96-108):
```python
class CreateTTSJobResponse(BaseModel):
    """Response after creating a TTS job"""

    job_id: int = Field(..., description="Unique job ID", example=456)
    status: str = Field(
        default="pending", description="Initial job status", example="pending"
    )
    message: str = Field(
        default="Job created successfully",
        description="Status message",
        example="Job created successfully",
    )
```

**Updated Code** (with camelCase aliases):
```python
class CreateTTSJobResponse(BaseModel):
    """Response after creating a TTS job"""

    job_id: int = Field(
        ...,
        alias="jobId",
        description="Unique job ID",
        example=456,
    )
    status: str = Field(
        default="pending",
        description="Initial job status",
        example="pending",
    )
    message: str = Field(
        default="Job created successfully",
        description="Status message",
        example="Job created successfully",
    )

    model_config = ConfigDict(
        populate_by_name=True,
        by_alias=True,
    )
```

**Fields Updated**: 1 alias added
- `job_id` → `jobId`

---

### 4. RetryJobResponse

**Current Code** (lines 110-120):
```python
class RetryJobResponse(BaseModel):
    """Response after retrying a failed job"""

    job_id: int = Field(..., description="Job ID", example=456)
    status: str = Field(
        ..., description="New job status after retry", example="pending"
    )
    message: str = Field(
        ..., description="Status message", example="Job reset for retry"
    )
```

**Updated Code** (with camelCase aliases):
```python
class RetryJobResponse(BaseModel):
    """Response after retrying a failed job"""

    job_id: int = Field(
        ...,
        alias="jobId",
        description="Job ID",
        example=456,
    )
    status: str = Field(
        ...,
        description="New job status after retry",
        example="pending",
    )
    message: str = Field(
        ...,
        description="Status message",
        example="Job reset for retry",
    )

    model_config = ConfigDict(
        populate_by_name=True,
        by_alias=True,
    )
```

**Fields Updated**: 1 alias added
- `job_id` → `jobId`

---

### 5. ListTTSJobsResponse

**Current Code** (lines 122-132):
```python
class ListTTSJobsResponse(BaseModel):
    """Response containing list of TTS jobs with pagination"""

    jobs: List[TTSJobResponse] = Field(
        ..., description="List of TTS jobs matching filters"
    )
    total: int = Field(..., description="Total number of jobs matching filters", example=42)
    page: int = Field(..., description="Current page number (1-indexed)", example=1)
    page_size: int = Field(..., description="Number of jobs per page", example=20)
    total_pages: int = Field(..., description="Total number of pages", example=3)
```

**Updated Code** (with camelCase aliases):
```python
class ListTTSJobsResponse(BaseModel):
    """Response containing list of TTS jobs with pagination"""

    jobs: List[TTSJobResponse] = Field(
        ...,
        description="List of TTS jobs matching filters",
    )
    total: int = Field(
        ...,
        description="Total number of jobs matching filters",
        example=42,
    )
    page: int = Field(
        ...,
        description="Current page number (1-indexed)",
        example=1,
    )
    page_size: int = Field(
        ...,
        alias="pageSize",
        description="Number of jobs per page",
        example=20,
    )
    total_pages: int = Field(
        ...,
        alias="totalPages",
        description="Total number of pages",
        example=3,
    )

    model_config = ConfigDict(
        populate_by_name=True,
        by_alias=True,
    )
```

**Fields Updated**: 2 aliases added
- `page_size` → `pageSize`
- `total_pages` → `totalPages`

---

## Import Statement Update

**Add at top of file** (after line 11):
```python
from pydantic import BaseModel, Field, ConfigDict
```

**Current import** (line 11):
```python
from pydantic import BaseModel, Field
```

**Updated import**:
```python
from pydantic import BaseModel, Field, ConfigDict
```

---

## Complete File Diff

**File**: `tts_service/api/tts_jobs.py`

**Changes Summary**:
- Line 11: Add `ConfigDict` to imports
- Lines 32-50: Update `CreateTTSJobRequest` with 5 aliases + config
- Lines 52-94: Update `TTSJobResponse` with 12 aliases + config
- Lines 96-108: Update `CreateTTSJobResponse` with 1 alias + config
- Lines 110-120: Update `RetryJobResponse` with 1 alias + config
- Lines 122-132: Update `ListTTSJobsResponse` with 2 aliases + config

**Total Aliases Added**: 21 (5 + 12 + 1 + 1 + 2)
**Total Models Updated**: 5

---

## Testing the Update

### Test 1: Frontend camelCase Request (NEW)

```bash
# Test creating job with camelCase (frontend format)
curl -X POST http://localhost:8001/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "segmentId": 123,
    "scriptText": "Test script",
    "voiceFiles": ["voice.wav"],
    "numSpeakers": 1,
    "languageCode": "en"
  }'

# Expected: 202 Accepted
# Response: {"jobId": 456, "status": "pending", "message": "Job created successfully"}
```

### Test 2: Backend snake_case Request (BACKWARD COMPATIBLE)

```bash
# Test creating job with snake_case (backend format)
curl -X POST http://localhost:8001/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "segment_id": 123,
    "script_text": "Test script",
    "voice_files": ["voice.wav"],
    "num_speakers": 1,
    "language_code": "en"
  }'

# Expected: 202 Accepted (still works!)
# Response: {"jobId": 456, "status": "pending", "message": "Job created successfully"}
```

### Test 3: Response Format (camelCase to Frontend)

```bash
# Test getting job status
curl http://localhost:8001/jobs/456

# Expected response (camelCase):
{
  "jobId": 456,
  "segmentId": 123,
  "status": "completed",
  "audioFilePath": "/output/episodes/1/segment_123.wav",
  "audioDurationSeconds": 45.3,
  "audioFileSizeBytes": 2500000,
  "errorMessage": null,
  "retryCount": 0,
  "maxRetries": 3,
  "submittedAt": "2025-10-30T14:30:00Z",
  "startedAt": "2025-10-30T14:30:05Z",
  "completedAt": "2025-10-30T14:31:20Z",
  "processingTimeSeconds": 75.5
}
```

---

## Benefits of This Approach

✅ **Frontend Compatibility**: Frontend can use camelCase (standard JavaScript convention)
✅ **Backend Consistency**: Internal code still uses snake_case (Python convention)
✅ **Backward Compatible**: Existing backend code using snake_case still works
✅ **Type Safety**: Pydantic validates both formats
✅ **Database Unchanged**: No database schema changes required
✅ **Contract Compliance**: Matches OpenAPI contract exactly

---

## Implementation Checklist

- [ ] Update import statement (add `ConfigDict`)
- [ ] Update `CreateTTSJobRequest` with 5 aliases + config
- [ ] Update `TTSJobResponse` with 12 aliases + config
- [ ] Update `CreateTTSJobResponse` with 1 alias + config
- [ ] Update `RetryJobResponse` with 1 alias + config
- [ ] Update `ListTTSJobsResponse` with 2 aliases + config
- [ ] Test camelCase request (frontend format)
- [ ] Test snake_case request (backend format - should still work)
- [ ] Test response format (should return camelCase)
- [ ] Verify contract compliance with OpenAPI validator
- [ ] Update any internal tests that assert response field names

---

## Internal Code Impact

### Database Queries (NO CHANGES REQUIRED)

Database queries use snake_case column names - **no changes needed**:

```python
# Lines 190-214: INSERT query (unchanged)
query = """
    INSERT INTO tts_jobs (
        segment_id,        -- ✅ Still snake_case in database
        status,
        script_text,       -- ✅ Still snake_case in database
        voice_files,       -- ✅ Still snake_case in database
        num_speakers,      -- ✅ Still snake_case in database
        language_code,     -- ✅ Still snake_case in database
        max_retries,
        submitted_at
    ) VALUES (
        $1, 'pending', $2, $3, $4, $5, $6, NOW()
    )
    RETURNING job_id
"""

# Access via snake_case internally (Pydantic converts)
result = await database.fetch_one(
    query,
    request.segment_id,    # ✅ Still snake_case internally
    request.script_text,   # ✅ Still snake_case internally
    json.dumps(request.voice_files),
    request.num_speakers,
    request.language_code,
    settings.MAX_RETRIES,
)
```

**Key Point**: `ConfigDict(populate_by_name=True)` allows:
- Frontend sends: `{ "segmentId": 123 }`
- Pydantic maps: `segmentId` → `segment_id`
- Internal code accesses: `request.segment_id` (snake_case)
- Database receives: `segment_id` (snake_case)
- Frontend receives: `{ "jobId": 456 }` (camelCase via `by_alias=True`)

---

## Alternative: Automated Update Script

If preferred, use search-replace automation:

```bash
# Search pattern for Field definitions with snake_case
rg "(\w+)_(\w+):\s*(int|str|float|List)" tts_service/api/tts_jobs.py

# For each match, add alias manually or use sed/awk
# (Manual editing recommended for clarity and maintainability)
```

---

## Contract Validation After Update

After making changes, verify contract compliance:

```bash
# 1. Start TTS service with updated models
python start_tts_service.py

# 2. Test camelCase request
curl -X POST http://localhost:8001/jobs \
  -H "Content-Type: application/json" \
  -d '{"segmentId":123,"scriptText":"Test","voiceFiles":["v.wav"],"numSpeakers":1}'

# 3. Verify response uses camelCase
curl http://localhost:8001/jobs/1 | jq .

# 4. Run contract tests (if available)
pytest tests/integration/test_tts_workflow.py -v
```

---

## Conclusion

**Total Work**: Update 5 Pydantic models + 1 import statement
**Aliases Added**: 21 field aliases
**Backward Compatibility**: ✅ Maintained
**Database Changes**: None required
**Contract Compliance**: ✅ Full compliance after update

**Next Steps**:
1. Apply updates to `tts_service/api/tts_jobs.py`
2. Test camelCase requests and responses
3. Verify backward compatibility with snake_case
4. Update tests if needed
5. Deploy and monitor for issues

---

**Document Version**: 1.0
**Last Updated**: 2025-11-14
**Contract Version**: v1
