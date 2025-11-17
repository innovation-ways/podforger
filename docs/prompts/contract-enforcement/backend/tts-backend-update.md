# AI Agent Prompt: Update TTS Jobs API Pydantic Models

**Contract**: `api-contracts/v1/tts-jobs-api.yaml`
**Target File**: `tts_service/api/tts_jobs.py`
**Task**: Add camelCase aliases to 5 Pydantic models (21 fields total)
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the TTS Jobs API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` to all snake_case fields
- ✅ Add `model_config = ConfigDict(populate_by_name=True, by_alias=True)` to all response models
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic
- ✅ Update import to include ConfigDict
- ✅ Maintain all existing database query code (no changes needed)

---

## Files to Update

### File: `tts_service/api/tts_jobs.py` (5 models, 21 fields)

**Location**: `/home/user/podforger/tts_service/api/tts_jobs.py`

---

## Import Requirements

**Current Import** (line 11):
```python
from pydantic import BaseModel, Field
```

**Updated Import**:
```python
from pydantic import BaseModel, Field, ConfigDict
```

**Change**: Add `ConfigDict` to imports

---

## Model Updates

### Model 1: CreateTTSJobRequest

**Purpose**: Request schema for creating TTS jobs
**Changes Required**: Add aliases to 5 fields

**Current Code** (approximate lines 32-50):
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

**Updated Code**:
```python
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

### Model 2: CreateTTSJobResponse

**Purpose**: Response schema after creating a TTS job
**Changes Required**: Add aliases to 1 field

**Current Code** (approximate lines 96-108):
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

**Updated Code**:
```python
class CreateTTSJobResponse(BaseModel):
    """Response after creating a TTS job"""

    job_id: int = Field(
        ...,
        alias="jobId",  # ✅ Return camelCase to frontend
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
        by_alias=True,  # ✅ Serialize to camelCase when sending to frontend
    )
```

**Fields Updated**: 1 alias added
- `job_id` → `jobId`

---

### Model 3: TTSJobResponse

**Purpose**: Response schema for TTS job status
**Changes Required**: Add aliases to 12 fields

**Current Code** (approximate lines 52-94):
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

**Updated Code**:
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
        by_alias=True,  # ✅ Serialize to camelCase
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

### Model 4: RetryJobResponse

**Purpose**: Response schema after retrying a failed job
**Changes Required**: Add aliases to 1 field

**Current Code** (approximate lines 110-120):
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

**Updated Code**:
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

### Model 5: ListTTSJobsResponse

**Purpose**: Response schema for listing TTS jobs with pagination
**Changes Required**: Add aliases to 2 fields

**Current Code** (approximate lines 122-132):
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

**Updated Code**:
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

## Testing Requirements

After making the changes, verify that:

### 1. Import Check
```bash
cd /home/user/podforger/tts_service
python -c "from api.tts_jobs import CreateTTSJobRequest, TTSJobResponse, CreateTTSJobResponse, RetryJobResponse, ListTTSJobsResponse; print('All imports successful')"
```

### 2. CamelCase Acceptance Test
```python
from api.tts_jobs import CreateTTSJobRequest, TTSJobResponse

# Test CreateTTSJobRequest accepts camelCase
job_request = CreateTTSJobRequest(**{
    "segmentId": 123,
    "scriptText": "Welcome to the podcast",
    "voiceFiles": ["voice_alex.wav", "voice_sam.wav"],
    "numSpeakers": 2,
    "languageCode": "en",
})
assert job_request.segment_id == 123
assert job_request.script_text == "Welcome to the podcast"
assert job_request.voice_files == ["voice_alex.wav", "voice_sam.wav"]
assert job_request.num_speakers == 2
assert job_request.language_code == "en"
print("✅ CreateTTSJobRequest camelCase acceptance works")

# Test TTSJobResponse serializes to camelCase
job_response = TTSJobResponse(
    job_id=456,
    segment_id=123,
    status="completed",
    audio_file_path="/output/episodes/1/segment_123.wav",
    audio_duration_seconds=45.3,
    audio_file_size_bytes=2500000,
    error_message=None,
    retry_count=0,
    max_retries=3,
    submitted_at="2025-10-30T14:30:00Z",
    started_at="2025-10-30T14:30:05Z",
    completed_at="2025-10-30T14:31:20Z",
    processing_time_seconds=75.5,
)
serialized = job_response.model_dump(by_alias=True)
assert "jobId" in serialized
assert "segmentId" in serialized
assert "audioFilePath" in serialized
assert "audioDurationSeconds" in serialized
assert "audioFileSizeBytes" in serialized
assert "retryCount" in serialized
assert "maxRetries" in serialized
assert "submittedAt" in serialized
assert "startedAt" in serialized
assert "completedAt" in serialized
assert "processingTimeSeconds" in serialized
assert "job_id" not in serialized  # snake_case should NOT appear
print("✅ TTSJobResponse camelCase serialization works")
```

### 3. Backward Compatibility Test
```python
# Test that snake_case still works (backward compatibility)
job_request_snake = CreateTTSJobRequest(**{
    "segment_id": 123,
    "script_text": "Welcome to the podcast",
    "voice_files": ["voice_alex.wav"],
    "num_speakers": 1,
    "language_code": "en",
})
assert job_request_snake.segment_id == 123
print("✅ Backward compatibility with snake_case works")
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
- ❌ Modify database query code (queries remain unchanged)

**DO**:
- ✅ Only add `alias="camelCase"` parameters to Field()
- ✅ Only add `model_config` with ConfigDict
- ✅ Preserve all existing validation logic
- ✅ Keep all existing imports (just add ConfigDict)
- ✅ Maintain exact field order
- ✅ Keep all database queries using snake_case (no changes needed)

---

## Summary of Changes

| File | Models Updated | Fields with Aliases | Import Changes |
|------|---------------|-------------------|----------------|
| tts_service/api/tts_jobs.py | 5 | 21 | Add ConfigDict |
| **TOTAL** | **5** | **21 fields** | **1 import** |

**Model Breakdown**:
- CreateTTSJobRequest: 5 aliases
- CreateTTSJobResponse: 1 alias
- TTSJobResponse: 12 aliases
- RetryJobResponse: 1 alias
- ListTTSJobsResponse: 2 aliases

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
8. ✅ Database queries remain unchanged (no refactoring needed)

---

## Validation Command

After making changes, run:
```bash
cd /home/user/podforger/tts_service

# Test with camelCase request
curl -X POST http://localhost:8001/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "segmentId": 123,
    "scriptText": "Test script",
    "voiceFiles": ["voice.wav"],
    "numSpeakers": 1,
    "languageCode": "en"
  }'

# Test getting job status (should return camelCase)
curl http://localhost:8001/jobs/1 | jq .

# Expected response format:
# {
#   "jobId": 1,
#   "segmentId": 123,
#   "status": "pending",
#   "audioFilePath": null,
#   ...
# }
```

---

## Database Query Impact

**IMPORTANT**: Database queries DO NOT need changes. The `populate_by_name=True` configuration allows:

```python
# Internal code accesses fields via snake_case
query = """
    INSERT INTO tts_jobs (
        segment_id,        -- ✅ Still snake_case in database
        script_text,       -- ✅ Still snake_case in database
        voice_files,       -- ✅ Still snake_case in database
        num_speakers,      -- ✅ Still snake_case in database
        language_code      -- ✅ Still snake_case in database
    ) VALUES ($1, $2, $3, $4, $5)
"""

# Access Pydantic model fields via snake_case (unchanged)
await database.execute(
    query,
    request.segment_id,    # ✅ Still snake_case internally
    request.script_text,   # ✅ Still snake_case internally
    json.dumps(request.voice_files),
    request.num_speakers,
    request.language_code,
)
```

**How it works**:
- Frontend sends: `{ "segmentId": 123 }`
- Pydantic maps: `segmentId` → `segment_id`
- Internal code uses: `request.segment_id` (snake_case)
- Database receives: `segment_id` (snake_case)
- Frontend receives: `{ "jobId": 456 }` (camelCase via `by_alias=True`)

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/tts-jobs-api.yaml`
- **Backend Update Spec**: `docs/reports/contract-extraction/tts-jobs-backend-updates.md`
- **Frontend Status**: `docs/reports/contract-extraction/tts-jobs-frontend-mismatches.md` (no frontend code exists yet)

---

**Agent Instructions**: Read this entire document, then update the `tts_service/api/tts_jobs.py` file with the exact changes specified above. Add aliases to all 21 fields across 5 models, update the import statement, and add model_config to all models. Preserve all existing code except where explicitly instructed to modify.
