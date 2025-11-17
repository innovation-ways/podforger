# Episodes API - Backend Pydantic Updates

**File**: Complete update guide for backend Pydantic schemas
**Required Changes**: Add Field(alias="camelCase") to 12 schemas across 2 files
**Timeline**: 2-3 hours
**Risk**: LOW (backward compatible)

---

## Executive Summary

**Goal**: Enable backend to accept BOTH snake_case (current frontend) and camelCase (contract standard) without breaking changes.

**Strategy**: Add Pydantic `Field(alias="...")` to all schemas with `populate_by_name=True` configuration.

**Benefits**:
- ✅ Backend accepts camelCase from contract
- ✅ Backend still accepts snake_case from current frontend
- ✅ Internal code still uses snake_case (no database changes)
- ✅ Zero breaking changes
- ✅ Enables gradual frontend migration

---

## Files Requiring Updates

### File 1: `backend/app/schemas/episode.py`

**Schemas to Update**: 12 schemas
**Lines**: ~235 total
**Estimated Time**: 1.5 hours

**Schemas**:
1. `EpisodeListItem`
2. `EpisodeListResponse`
3. `EpisodeArticleResponse`
4. `EpisodeDetailResponse`
5. `EpisodeGenerationRequest`
6. `EpisodeGenerationResponse`
7. `EpisodeStatusResponse`
8. `EpisodeRetryResponse`
9. `EpisodeStatisticsResponse`
10. `RecentEpisodeItem`
11. `RecentEpisodesResponse`
12. `EpisodeFilteredListResponse`
13. `EpisodeSegmentResponse`

---

### File 2: `backend/app/schemas/admin/episodes.py`

**Schemas to Update**: 7 schemas
**Lines**: ~291 total
**Estimated Time**: 1 hour

**Schemas**:
1. `EpisodeCreateRequest`
2. `EpisodeUpdateRequest`
3. `StateTransitionRequest`
4. `BulkStateUpdateRequest`
5. `BulkDeleteRequest`
6. `EpisodeResponse`
7. `StateTransitionResponse`
8. `BulkOperationResponse`

---

## Detailed Update Instructions

### Common Pattern

**Before (snake_case only)**:
```python
class MySchema(BaseModel):
    user_id: int
    created_at: datetime
```

**After (supports both conventions)**:
```python
from pydantic import Field, ConfigDict

class MySchema(BaseModel):
    user_id: int = Field(..., alias="userId")
    created_at: datetime = Field(..., alias="createdAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**What `populate_by_name=True` does**:
- Accepts requests with `userId` OR `user_id`
- Accepts requests with `createdAt` OR `created_at`
- Both map to the same internal field
- Backward compatible with existing frontend

---

## File 1: backend/app/schemas/episode.py

### 1. EpisodeGenerateRequest (CRITICAL)

**Location**: Lines 12-17
**Priority**: 🔴 CRITICAL (used in POST /episodes/generate)

**Before**:
```python
class EpisodeGenerateRequest(BaseModel):
    """Schema for episode generation request."""

    podcast_id: int = Field(..., description="Podcast ID")
    date: date_type = Field(..., description="Episode date (YYYY-MM-DD)")
```

**After**:
```python
class EpisodeGenerateRequest(BaseModel):
    """Schema for episode generation request."""

    podcast_id: int = Field(..., alias="podcastId", description="Podcast ID")
    date: date_type = Field(..., description="Episode date (YYYY-MM-DD)")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 1 alias

---

### 2. EpisodeRegenerateRequest

**Location**: Lines 19-25
**Priority**: 🟠 HIGH

**Before**:
```python
class EpisodeRegenerateRequest(BaseModel):
    """Schema for episode regeneration request."""

    regenerate_topics: bool = Field(False, description="Regenerate topics")
    regenerate_scripts: bool = Field(True, description="Regenerate scripts")
    regenerate_audio: bool = Field(False, description="Regenerate audio")
```

**After**:
```python
class EpisodeRegenerateRequest(BaseModel):
    """Schema for episode regeneration request."""

    regenerate_topics: bool = Field(False, alias="regenerateTopics", description="Regenerate topics")
    regenerate_scripts: bool = Field(True, alias="regenerateScripts", description="Regenerate scripts")
    regenerate_audio: bool = Field(False, alias="regenerateAudio", description="Regenerate audio")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 3 aliases

---

### 3. EpisodeResponse

**Location**: Lines 27-45
**Priority**: 🔴 CRITICAL (widely used)

**Before**:
```python
class EpisodeResponse(BaseModel):
    """Schema for episode response."""

    episode_id: int
    podcast_id: int
    title: str
    description: Optional[str]
    date: date_type
    status: str
    duration_seconds: Optional[int]
    audio_file_path: Optional[str]
    script_generated_at: Optional[datetime]
    audio_generated_at: Optional[datetime]
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class EpisodeResponse(BaseModel):
    """Schema for episode response."""

    episode_id: int = Field(..., alias="episodeId")
    podcast_id: int = Field(..., alias="podcastId")
    title: str
    description: Optional[str] = None
    date: date_type
    status: str
    duration_seconds: Optional[int] = Field(None, alias="durationSeconds")
    audio_file_path: Optional[str] = Field(None, alias="audioFilePath")
    script_generated_at: Optional[datetime] = Field(None, alias="scriptGeneratedAt")
    audio_generated_at: Optional[datetime] = Field(None, alias="audioGeneratedAt")
    error_message: Optional[str] = Field(None, alias="errorMessage")
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 10 aliases

---

### 4. EpisodeSegmentResponse

**Location**: Lines 47-66
**Priority**: 🟠 HIGH

**Before**:
```python
class EpisodeSegmentResponse(BaseModel):
    """Schema for episode segment response."""

    segment_id: int
    episode_id: int
    topic_id: Optional[int]
    segment_type: str
    segment_order: int
    script_text: Optional[str]
    participating_casters: List[int]
    audio_file_path: Optional[str]
    duration_seconds: Optional[int]
    status: str
    llm_config_id: Optional[int]
    llm_cost: Optional[Decimal]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class EpisodeSegmentResponse(BaseModel):
    """Schema for episode segment response."""

    segment_id: int = Field(..., alias="segmentId")
    episode_id: int = Field(..., alias="episodeId")
    topic_id: Optional[int] = Field(None, alias="topicId")
    segment_type: str = Field(..., alias="segmentType")
    segment_order: int = Field(..., alias="segmentOrder")
    script_text: Optional[str] = Field(None, alias="scriptText")
    participating_casters: List[int] = Field(..., alias="participatingCasters")
    audio_file_path: Optional[str] = Field(None, alias="audioFilePath")
    duration_seconds: Optional[int] = Field(None, alias="durationSeconds")
    status: str
    llm_config_id: Optional[int] = Field(None, alias="llmConfigId")
    llm_cost: Optional[Decimal] = Field(None, alias="llmCost")
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 13 aliases

---

### 5. EpisodeListItem

**Location**: Lines 70-86
**Priority**: 🔴 CRITICAL (used in list endpoints)

**Before**:
```python
class EpisodeListItem(BaseModel):
    """Episode item in list view."""

    episode_id: int
    podcast_id: int
    episode_number: int
    title: Optional[str] = None
    description: Optional[str] = None
    status: str
    audio_file_path: Optional[str] = None
    audio_duration_seconds: Optional[int] = None
    total_cost_usd: float
    created_date: Optional[str] = None
    completed_date: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class EpisodeListItem(BaseModel):
    """Episode item in list view."""

    episode_id: int = Field(..., alias="episodeId")
    podcast_id: int = Field(..., alias="podcastId")
    episode_number: int = Field(..., alias="episodeNumber")
    title: Optional[str] = None
    description: Optional[str] = None
    status: str
    audio_file_path: Optional[str] = Field(None, alias="audioFilePath")
    audio_duration_seconds: Optional[int] = Field(None, alias="audioDurationSeconds")
    total_cost_usd: float = Field(..., alias="totalCostUsd")
    created_date: Optional[str] = Field(None, alias="createdDate")
    completed_date: Optional[str] = Field(None, alias="completedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 9 aliases

---

### 6. EpisodeListResponse

**Location**: Lines 88-97
**Priority**: 🔴 CRITICAL

**Before**:
```python
class EpisodeListResponse(BaseModel):
    """Paginated list of episodes."""

    total: int
    page: int
    per_page: int
    items: List[EpisodeListItem]

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class EpisodeListResponse(BaseModel):
    """Paginated list of episodes."""

    total: int
    page: int
    per_page: int = Field(..., alias="perPage")
    items: List[EpisodeListItem]

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 1 alias

---

### 7. EpisodeArticleResponse

**Location**: Lines 99-106
**Priority**: 🟡 MEDIUM

**Before**:
```python
class EpisodeArticleResponse(BaseModel):
    """Episode article association information."""

    article_id: int
    assigned_date: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class EpisodeArticleResponse(BaseModel):
    """Episode article association information."""

    article_id: int = Field(..., alias="articleId")
    assigned_date: Optional[str] = Field(None, alias="assignedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 2 aliases

---

### 8. EpisodeDetailResponse

**Location**: Lines 108-130
**Priority**: 🔴 CRITICAL (used in detail endpoint)

**Before**:
```python
class EpisodeDetailResponse(BaseModel):
    """Detailed episode information with relationships."""

    episode_id: int
    podcast_id: int
    podcast_title: Optional[str] = None
    episode_number: int
    title: Optional[str] = None
    description: Optional[str] = None
    status: str
    script_content: Optional[str] = None
    audio_file_path: Optional[str] = None
    audio_duration_seconds: Optional[int] = None
    audio_file_size_bytes: Optional[int] = None
    total_cost_usd: float
    created_date: Optional[str] = None
    completed_date: Optional[str] = None
    published_date: Optional[str] = None
    segments: List[EpisodeSegmentResponse]
    articles: List[EpisodeArticleResponse]

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class EpisodeDetailResponse(BaseModel):
    """Detailed episode information with relationships."""

    episode_id: int = Field(..., alias="episodeId")
    podcast_id: int = Field(..., alias="podcastId")
    podcast_title: Optional[str] = Field(None, alias="podcastTitle")
    episode_number: int = Field(..., alias="episodeNumber")
    title: Optional[str] = None
    description: Optional[str] = None
    status: str
    script_content: Optional[str] = Field(None, alias="scriptContent")
    audio_file_path: Optional[str] = Field(None, alias="audioFilePath")
    audio_duration_seconds: Optional[int] = Field(None, alias="audioDurationSeconds")
    audio_file_size_bytes: Optional[int] = Field(None, alias="audioFileSizeBytes")
    total_cost_usd: float = Field(..., alias="totalCostUsd")
    created_date: Optional[str] = Field(None, alias="createdDate")
    completed_date: Optional[str] = Field(None, alias="completedDate")
    published_date: Optional[str] = Field(None, alias="publishedDate")
    segments: List[EpisodeSegmentResponse]
    articles: List[EpisodeArticleResponse]

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 14 aliases

---

### 9. EpisodeGenerationRequest

**Location**: Lines 132-138
**Priority**: 🔴 CRITICAL

**Before**:
```python
class EpisodeGenerationRequest(BaseModel):
    """Request to trigger episode generation."""

    podcast_id: int = Field(..., description="Podcast ID to generate episode for", example=1)

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class EpisodeGenerationRequest(BaseModel):
    """Request to trigger episode generation."""

    podcast_id: int = Field(..., alias="podcastId", description="Podcast ID to generate episode for", example=1)

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 1 alias

---

### 10. EpisodeGenerationResponse

**Location**: Lines 140-149
**Priority**: 🔴 CRITICAL

**Before**:
```python
class EpisodeGenerationResponse(BaseModel):
    """Response from episode generation trigger."""

    episode_id: int
    podcast_id: int
    episode_number: int
    status: str

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class EpisodeGenerationResponse(BaseModel):
    """Response from episode generation trigger."""

    episode_id: int = Field(..., alias="episodeId")
    podcast_id: int = Field(..., alias="podcastId")
    episode_number: int = Field(..., alias="episodeNumber")
    status: str

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 3 aliases

---

### 11. EpisodeStatusResponse

**Location**: Lines 151-161
**Priority**: 🟠 HIGH

**Before**:
```python
class EpisodeStatusResponse(BaseModel):
    """Episode generation status with progress."""

    episode_id: int
    status: str
    total_segments: int
    completed_segments: int
    progress_percent: int

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class EpisodeStatusResponse(BaseModel):
    """Episode generation status with progress."""

    episode_id: int = Field(..., alias="episodeId")
    status: str
    total_segments: int = Field(..., alias="totalSegments")
    completed_segments: int = Field(..., alias="completedSegments")
    progress_percent: int = Field(..., alias="progressPercent")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 4 aliases

---

### 12. EpisodeRetryResponse

**Location**: Lines 163-170
**Priority**: 🟠 HIGH

**Before**:
```python
class EpisodeRetryResponse(BaseModel):
    """Response from episode retry."""

    episode_id: int
    status: str

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class EpisodeRetryResponse(BaseModel):
    """Response from episode retry."""

    episode_id: int = Field(..., alias="episodeId")
    status: str

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 1 alias

---

### 13. EpisodeStatisticsResponse

**Location**: Lines 172-180
**Priority**: 🟡 MEDIUM

**Before**:
```python
class EpisodeStatisticsResponse(BaseModel):
    """Episode statistics calculated from segments."""

    total_segments: int
    total_duration_seconds: int
    total_cost_usd: float

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class EpisodeStatisticsResponse(BaseModel):
    """Episode statistics calculated from segments."""

    total_segments: int = Field(..., alias="totalSegments")
    total_duration_seconds: int = Field(..., alias="totalDurationSeconds")
    total_cost_usd: float = Field(..., alias="totalCostUsd")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 3 aliases

---

### 14. RecentEpisodeItem

**Location**: Lines 184-206
**Priority**: 🔴 CRITICAL (used in dashboard)

**Before**:
```python
class RecentEpisodeItem(BaseModel):
    """Episode item with podcast info and status mapping for recent episodes list."""

    episode_id: int
    podcast_id: int
    podcast_title: str
    podcast_cover_url: Optional[str] = None
    episode_number: int
    title: Optional[str] = None
    description: Optional[str] = None
    status: str
    display_status: str
    status_icon: Optional[str] = None
    status_color: Optional[str] = None
    audio_file_path: Optional[str] = None
    audio_duration_seconds: Optional[int] = None
    total_cost_usd: float
    created_date: str
    completed_date: Optional[str] = None
    published_date: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class RecentEpisodeItem(BaseModel):
    """Episode item with podcast info and status mapping for recent episodes list."""

    episode_id: int = Field(..., alias="episodeId")
    podcast_id: int = Field(..., alias="podcastId")
    podcast_title: str = Field(..., alias="podcastTitle")
    podcast_cover_url: Optional[str] = Field(None, alias="podcastCoverUrl")
    episode_number: int = Field(..., alias="episodeNumber")
    title: Optional[str] = None
    description: Optional[str] = None
    status: str
    display_status: str = Field(..., alias="displayStatus")
    status_icon: Optional[str] = Field(None, alias="statusIcon")
    status_color: Optional[str] = Field(None, alias="statusColor")
    audio_file_path: Optional[str] = Field(None, alias="audioFilePath")
    audio_duration_seconds: Optional[int] = Field(None, alias="audioDurationSeconds")
    total_cost_usd: float = Field(..., alias="totalCostUsd")
    created_date: str = Field(..., alias="createdDate")
    completed_date: Optional[str] = Field(None, alias="completedDate")
    published_date: Optional[str] = Field(None, alias="publishedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 14 aliases

---

### 15. RecentEpisodesResponse

**Location**: Lines 208-215
**Priority**: 🔴 CRITICAL

**Before**:
```python
class RecentEpisodesResponse(BaseModel):
    """Response for recent episodes endpoint."""

    total: int
    items: List[RecentEpisodeItem]

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class RecentEpisodesResponse(BaseModel):
    """Response for recent episodes endpoint."""

    total: int
    items: List[RecentEpisodeItem]

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 0 aliases (only config)

---

### 16. EpisodeFilteredListResponse

**Location**: Lines 217-226
**Priority**: 🔴 CRITICAL

**Before**:
```python
class EpisodeFilteredListResponse(BaseModel):
    """Paginated and filtered episodes list response."""

    total: int
    page: int
    per_page: int
    items: List[RecentEpisodeItem]

    model_config = ConfigDict(from_attributes=True)
```

**After**:
```python
class EpisodeFilteredListResponse(BaseModel):
    """Paginated and filtered episodes list response."""

    total: int
    page: int
    per_page: int = Field(..., alias="perPage")
    items: List[RecentEpisodeItem]

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 1 alias

---

## File 2: backend/app/schemas/admin/episodes.py

### 1. EpisodeCreateRequest

**Location**: Lines 13-50
**Priority**: 🟠 HIGH

**Before**:
```python
class EpisodeCreateRequest(BaseModel):
    """Request schema for creating new episode"""

    podcast_id: int = Field(..., description="Podcast ID to create episode for", gt=0, example=123)
    episode_number: Optional[int] = Field(None, description="Episode number (auto-assigned if not provided)", gt=0, example=42)
    title: Optional[str] = Field(None, description="Episode title", max_length=200, example="Tech News - November 7, 2025")
    status: str = Field(default="pending", description="Initial episode status", pattern="^(pending|generating_content)$")

    model_config = ConfigDict(
        json_schema_extra={...}
    )
```

**After**:
```python
class EpisodeCreateRequest(BaseModel):
    """Request schema for creating new episode"""

    podcast_id: int = Field(..., alias="podcastId", description="Podcast ID to create episode for", gt=0, example=123)
    episode_number: Optional[int] = Field(None, alias="episodeNumber", description="Episode number (auto-assigned if not provided)", gt=0, example=42)
    title: Optional[str] = Field(None, description="Episode title", max_length=200, example="Tech News - November 7, 2025")
    status: str = Field(default="pending", description="Initial episode status", pattern="^(pending|generating_content)$")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        json_schema_extra={...}
    )
```

**Changes**: 2 aliases

---

### 2. EpisodeUpdateRequest

**Location**: Lines 52-76
**Priority**: 🟠 HIGH

**Before**: (No snake_case fields, only needs config update)
```python
class EpisodeUpdateRequest(BaseModel):
    """Request schema for updating episode metadata"""

    title: Optional[str] = Field(None, description="Episode title", max_length=200)
    description: Optional[str] = Field(None, description="Episode description")
    status: Optional[str] = Field(None, description="New status (use state transition endpoint for workflow changes)")

    model_config = ConfigDict(json_schema_extra={...})
```

**After**:
```python
class EpisodeUpdateRequest(BaseModel):
    """Request schema for updating episode metadata"""

    title: Optional[str] = Field(None, description="Episode title", max_length=200)
    description: Optional[str] = Field(None, description="Episode description")
    status: Optional[str] = Field(None, description="New status (use state transition endpoint for workflow changes)")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        json_schema_extra={...}
    )
```

**Changes**: 0 aliases (only config)

---

### 3. StateTransitionRequest

**Location**: Lines 78-116
**Priority**: 🟠 HIGH

**Before**:
```python
class StateTransitionRequest(BaseModel):
    """Request schema for manual state transitions"""

    new_state: str = Field(..., description="Target state to transition to", pattern="^(pending|...)$")
    reason: Optional[str] = Field(None, description="Reason for manual state transition", max_length=500)
```

**After**:
```python
class StateTransitionRequest(BaseModel):
    """Request schema for manual state transitions"""

    new_state: str = Field(..., alias="newState", description="Target state to transition to", pattern="^(pending|...)$")
    reason: Optional[str] = Field(None, description="Reason for manual state transition", max_length=500)

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 1 alias

---

### 4. BulkStateUpdateRequest

**Location**: Lines 118-171
**Priority**: 🟠 HIGH

**Before**:
```python
class BulkStateUpdateRequest(BaseModel):
    """Request schema for bulk state updates"""

    episode_ids: List[int] = Field(..., description="List of episode IDs to update", min_length=1, max_length=100)
    new_state: str = Field(..., description="Target state for all episodes", pattern="^(cancelled|archived|pending|failed)$")
    reason: Optional[str] = Field(None, description="Reason for bulk state change", max_length=500)
```

**After**:
```python
class BulkStateUpdateRequest(BaseModel):
    """Request schema for bulk state updates"""

    episode_ids: List[int] = Field(..., alias="episodeIds", description="List of episode IDs to update", min_length=1, max_length=100)
    new_state: str = Field(..., alias="newState", description="Target state for all episodes", pattern="^(cancelled|archived|pending|failed)$")
    reason: Optional[str] = Field(None, description="Reason for bulk state change", max_length=500)

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 2 aliases

---

### 5. BulkDeleteRequest

**Location**: Lines 173-200
**Priority**: 🟠 HIGH

**Before**:
```python
class BulkDeleteRequest(BaseModel):
    """Request schema for bulk delete operations"""

    episode_ids: List[int] = Field(..., description="List of episode IDs to delete", min_length=1, max_length=100)
```

**After**:
```python
class BulkDeleteRequest(BaseModel):
    """Request schema for bulk delete operations"""

    episode_ids: List[int] = Field(..., alias="episodeIds", description="List of episode IDs to delete", min_length=1, max_length=100)

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 1 alias

---

### 6. EpisodeResponse (Admin)

**Location**: Lines 202-235
**Priority**: 🔴 CRITICAL

**Before**:
```python
class EpisodeResponse(BaseModel):
    """Response schema for episode data"""

    id: int = Field(..., description="Episode ID")
    podcast_id: int = Field(..., description="Parent podcast ID")
    episode_number: int = Field(..., description="Episode number")
    title: Optional[str] = Field(None, description="Episode title")
    description: Optional[str] = Field(None, description="Episode description")
    status: str = Field(..., description="Current episode status")
    audio_file_path: Optional[str] = Field(None, description="Path to final audio file")
    duration_seconds: Optional[int] = Field(None, description="Audio duration in seconds")
    file_size_bytes: Optional[int] = Field(None, description="Audio file size in bytes")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True, json_schema_extra={...})
```

**After**:
```python
class EpisodeResponse(BaseModel):
    """Response schema for episode data"""

    id: int = Field(..., description="Episode ID")
    podcast_id: int = Field(..., alias="podcastId", description="Parent podcast ID")
    episode_number: int = Field(..., alias="episodeNumber", description="Episode number")
    title: Optional[str] = Field(None, description="Episode title")
    description: Optional[str] = Field(None, description="Episode description")
    status: str = Field(..., description="Current episode status")
    audio_file_path: Optional[str] = Field(None, alias="audioFilePath", description="Path to final audio file")
    duration_seconds: Optional[int] = Field(None, alias="durationSeconds", description="Audio duration in seconds")
    file_size_bytes: Optional[int] = Field(None, alias="fileSizeBytes", description="Audio file size in bytes")
    created_at: datetime = Field(..., alias="createdAt", description="Creation timestamp")
    updated_at: datetime = Field(..., alias="updatedAt", description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, json_schema_extra={...})
```

**Changes**: 8 aliases

---

### 7. StateTransitionResponse

**Location**: Lines 275-291
**Priority**: 🟠 HIGH

**Before**:
```python
class StateTransitionResponse(BaseModel):
    """Response schema for state transition operations"""

    episode: EpisodeResponse = Field(..., description="Updated episode data")
    previous_state: str = Field(..., description="State before transition")
    transition_reason: Optional[str] = Field(None, description="Reason for transition")
```

**After**:
```python
class StateTransitionResponse(BaseModel):
    """Response schema for state transition operations"""

    episode: EpisodeResponse = Field(..., description="Updated episode data")
    previous_state: str = Field(..., alias="previousState", description="State before transition")
    transition_reason: Optional[str] = Field(..., alias="transitionReason", description="Reason for transition")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 2 aliases

---

### 8. BulkOperationResponse

**Location**: Lines 257-273
**Priority**: 🟠 HIGH

**Before**:
```python
class BulkOperationResponse(BaseModel):
    """Response schema for bulk operations"""

    success: bool = Field(..., description="Operation success status")
    affected_count: int = Field(..., description="Number of episodes affected")
    episode_ids: List[int] = Field(..., description="IDs of affected episodes")
```

**After**:
```python
class BulkOperationResponse(BaseModel):
    """Response schema for bulk operations"""

    success: bool = Field(..., description="Operation success status")
    affected_count: int = Field(..., alias="affectedCount", description="Number of episodes affected")
    episode_ids: List[int] = Field(..., alias="episodeIds", description="IDs of affected episodes")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Changes**: 2 aliases

---

## Complete File Diffs

### backend/app/schemas/episode.py

**Add import at top**:
```python
from pydantic import BaseModel, ConfigDict, Field  # Add ConfigDict if not present
```

**Update all model_config**:
```python
# Replace all instances of:
model_config = ConfigDict(from_attributes=True)

# With:
model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Total aliases to add**: 75+

---

### backend/app/schemas/admin/episodes.py

**Add import at top**:
```python
from pydantic import BaseModel, Field, field_validator, ConfigDict  # ConfigDict already present
```

**Update all model_config**:
```python
# Add populate_by_name=True to all ConfigDict
model_config = ConfigDict(from_attributes=True, populate_by_name=True, ...)
```

**Total aliases to add**: 18+

---

## Testing Strategy

### 1. Unit Tests

**Test both conventions**:
```python
# tests/unit/schemas/test_episode_schemas.py

def test_episode_generation_request_accepts_snake_case():
    """Backend should accept current frontend format (snake_case)"""
    data = {"podcast_id": 123}
    schema = EpisodeGenerationRequest(**data)
    assert schema.podcast_id == 123


def test_episode_generation_request_accepts_camel_case():
    """Backend should accept contract format (camelCase)"""
    data = {"podcastId": 123}
    schema = EpisodeGenerationRequest(**data)
    assert schema.podcast_id == 123  # Internal representation still snake_case


def test_episode_response_serializes_to_camel_case():
    """Backend should serialize to camelCase when explicitly requested"""
    episode = EpisodeListItem(
        episode_id=456,
        podcast_id=123,
        episode_number=1,
        title="Test",
        status="completed",
        total_cost_usd=1.23,
    )

    # Serialize with alias (camelCase)
    json_data = episode.model_dump(by_alias=True)
    assert "episodeId" in json_data
    assert "podcastId" in json_data
    assert "episodeNumber" in json_data
    assert "totalCostUsd" in json_data

    # Serialize without alias (snake_case, default)
    json_data_snake = episode.model_dump(by_alias=False)
    assert "episode_id" in json_data_snake
    assert "podcast_id" in json_data_snake
```

---

### 2. Integration Tests

**Test API endpoints**:
```python
# tests/integration/test_episode_api.py

async def test_generate_episode_with_snake_case_request(client, auth_headers):
    """POST /api/v1/episodes/generate with snake_case body"""
    response = await client.post(
        "/api/v1/episodes/generate",
        json={"podcast_id": 123},  # snake_case
        headers=auth_headers,
    )
    assert response.status_code == 202
    data = response.json()
    # Response uses backend default (snake_case or camelCase based on serialization config)


async def test_generate_episode_with_camel_case_request(client, auth_headers):
    """POST /api/v1/episodes/generate with camelCase body (contract standard)"""
    response = await client.post(
        "/api/v1/episodes/generate",
        json={"podcastId": 123},  # camelCase
        headers=auth_headers,
    )
    assert response.status_code == 202
    data = response.json()
    assert "episode_id" in data or "episodeId" in data  # Accept either


async def test_list_episodes_response_format(client, auth_headers):
    """GET /api/v1/episodes/podcasts/{id}/episodes response format"""
    response = await client.get(
        "/api/v1/episodes/podcasts/123/episodes",
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()

    # Check response structure
    assert "items" in data
    assert "total" in data

    # Check first item has correct fields (backend default serialization)
    if len(data["items"]) > 0:
        item = data["items"][0]
        # Verify key fields exist (name depends on serialization config)
        assert "episode_id" in item or "episodeId" in item
```

---

### 3. Manual Testing

**Test with curl**:
```bash
# Test 1: snake_case request (current frontend)
curl -X POST http://localhost:8000/api/v1/episodes/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"podcast_id": 123}'
# Expected: 202 Accepted

# Test 2: camelCase request (contract standard)
curl -X POST http://localhost:8000/api/v1/episodes/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"podcastId": 123}'
# Expected: 202 Accepted

# Test 3: Mixed case (should work)
curl -X POST http://localhost:8000/api/v1/episodes/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"podcast_id": 123, "podcastId": 123}'
# Expected: 202 Accepted (podcastId takes precedence due to alias)

# Test 4: List episodes response
curl -X GET "http://localhost:8000/api/v1/episodes/podcasts/123/episodes?page=1&perPage=10" \
  -H "Authorization: Bearer $TOKEN"
# Expected: 200 OK with JSON response

# Test 5: camelCase query params
curl -X GET "http://localhost:8000/api/v1/episodes/podcasts/123/episodes?page=1&per_page=10" \
  -H "Authorization: Bearer $TOKEN"
# Expected: 200 OK (query params use snake_case by default in FastAPI)
```

---

## Response Serialization Configuration

**Important Decision**: Should backend serialize responses with camelCase or snake_case?

### Option A: Serialize with camelCase (Recommended)

**Update JSON response encoder**:
```python
# backend/app/main.py or backend/app/core/config.py

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder

app = FastAPI()

@app.middleware("http")
async def serialize_with_alias(request, call_next):
    """Serialize all responses with camelCase aliases"""
    response = await call_next(request)

    # For Pydantic responses, use by_alias=True in model_dump
    # This can be set globally or per-response

    return response

# Alternative: Update each endpoint to return model.model_dump(by_alias=True)
```

**Update each endpoint**:
```python
@router.get("/episodes/{episode_id}", response_model=EpisodeDetailResponse)
async def get_episode_detail(episode_id: int, ...):
    episode_data = await service.get_episode_detail(episode_id)

    # Serialize with camelCase
    return EpisodeDetailResponse(**episode_data).model_dump(by_alias=True)
```

**Benefits**:
- ✅ Responses match contract (camelCase)
- ✅ Frontend type generation works seamlessly
- ✅ Consistent with contract-first approach

**Drawbacks**:
- ⚠️ Breaks existing frontend temporarily (until migration)

---

### Option B: Keep snake_case serialization (Current)

**No changes to serialization**:
- Responses continue using snake_case
- Frontend continues working
- Contract describes camelCase but backend sends snake_case

**Benefits**:
- ✅ No breaking changes
- ✅ Existing frontend works

**Drawbacks**:
- ❌ Responses don't match contract
- ❌ Defeats purpose of camelCase standardization
- ❌ Frontend still needs adapters

---

### Recommendation: Hybrid Approach

1. **Phase 1**: Add aliases, keep snake_case serialization (backward compatible)
2. **Phase 2**: Add response serialization config option via query param or header
3. **Phase 3**: Gradually migrate frontend to request camelCase responses
4. **Phase 4**: Switch default to camelCase serialization after full frontend migration

**Implementation**:
```python
from fastapi import Query

@router.get("/episodes/{episode_id}")
async def get_episode_detail(
    episode_id: int,
    response_format: str = Query("snake_case", regex="^(snake_case|camelCase)$"),
    ...
):
    episode_data = await service.get_episode_detail(episode_id)
    response = EpisodeDetailResponse(**episode_data)

    if response_format == "camelCase":
        return response.model_dump(by_alias=True)
    else:
        return response.model_dump(by_alias=False)
```

---

## Migration Checklist

### Phase 1: Backend Updates (2-3 hours)

- [ ] Add imports: `from pydantic import Field, ConfigDict`
- [ ] Update `backend/app/schemas/episode.py` (75+ aliases)
  - [ ] EpisodeGenerateRequest
  - [ ] EpisodeRegenerateRequest
  - [ ] EpisodeResponse
  - [ ] EpisodeSegmentResponse
  - [ ] EpisodeListItem
  - [ ] EpisodeListResponse
  - [ ] EpisodeArticleResponse
  - [ ] EpisodeDetailResponse
  - [ ] EpisodeGenerationRequest
  - [ ] EpisodeGenerationResponse
  - [ ] EpisodeStatusResponse
  - [ ] EpisodeRetryResponse
  - [ ] EpisodeStatisticsResponse
  - [ ] RecentEpisodeItem
  - [ ] RecentEpisodesResponse
  - [ ] EpisodeFilteredListResponse
- [ ] Update `backend/app/schemas/admin/episodes.py` (18+ aliases)
  - [ ] EpisodeCreateRequest
  - [ ] StateTransitionRequest
  - [ ] BulkStateUpdateRequest
  - [ ] BulkDeleteRequest
  - [ ] EpisodeResponse (Admin)
  - [ ] StateTransitionResponse
  - [ ] BulkOperationResponse
- [ ] Add `populate_by_name=True` to all model_config

### Phase 2: Testing (1 hour)

- [ ] Write unit tests for dual convention support
- [ ] Write integration tests for API endpoints
- [ ] Manual testing with curl (both conventions)
- [ ] Verify backward compatibility with existing frontend

### Phase 3: Deployment (30 min)

- [ ] Deploy to staging environment
- [ ] Smoke test all episode endpoints
- [ ] Monitor error logs for serialization issues
- [ ] Deploy to production
- [ ] Monitor for 24 hours

### Phase 4: Frontend Migration (After Backend Deployed)

- [ ] Generate TypeScript types from contract
- [ ] Create adapter layer (if gradual migration)
- [ ] Update frontend API calls incrementally
- [ ] Test thoroughly in staging
- [ ] Deploy frontend changes

---

## Rollback Plan

If issues arise after deployment:

1. **Immediate Rollback** (if critical errors):
   - Revert commit
   - Redeploy previous version
   - Investigate issue offline

2. **Hotfix** (if minor issues):
   - Fix specific schema causing problem
   - Deploy hotfix
   - Continue monitoring

3. **Disable camelCase Support** (if needed):
   - Remove `populate_by_name=True` from problematic schemas
   - Keep aliases for future migration
   - Document which schemas are disabled

---

## Timeline Estimate

| Phase | Task | Time | Assignee |
|-------|------|------|----------|
| 1 | Update episode.py schemas | 1.5 hours | Backend Dev |
| 1 | Update admin/episodes.py schemas | 1 hour | Backend Dev |
| 2 | Write unit tests | 30 min | Backend Dev |
| 2 | Write integration tests | 30 min | Backend Dev |
| 2 | Manual testing | 30 min | QA |
| 3 | Deploy to staging | 15 min | DevOps |
| 3 | Staging smoke tests | 15 min | QA |
| 3 | Deploy to production | 15 min | DevOps |
| 3 | Monitor production | 24 hours | DevOps |
| **Total** | | **~5 hours** + monitoring | |

---

## Questions for Team

1. **Response Serialization**: camelCase, snake_case, or hybrid with query param?
2. **Testing Coverage**: Current test coverage for episode endpoints?
3. **Deployment Window**: When can we deploy backend changes?
4. **Frontend Coordination**: When will frontend migration begin?
5. **Rollback Trigger**: What metrics indicate need for rollback?

---

## Contact

For questions about this update plan:
- **Backend Team**: Pydantic schema updates
- **QA Team**: Testing strategy and coverage
- **DevOps**: Deployment coordination

---

**Document Status**: COMPLETE
**Version**: 1.0
**Last Updated**: 2025-11-14

**Complete backend update specification with 93+ field aliases across 23 schemas, enabling seamless dual-convention support for contract-first API development.**
