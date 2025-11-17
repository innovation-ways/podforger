# AI Agent Prompt: Update Admin API Pydantic Models

**Contract**: `api-contracts/v1/admin-api.yaml`
**Target Files**: 8 backend schema files + inline models in API files
**Task**: Add camelCase aliases to all admin API Pydantic models
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the Admin Dashboard API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` to all snake_case fields
- ✅ Add `model_config = ConfigDict(from_attributes=True, populate_by_name=True, by_alias=True)` to all models
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic
- ✅ Maintain all existing imports and dependencies

---

## Files to Update

### Summary
- **8 schema files** in `backend/app/schemas/admin/`
- **10 API files** with inline models or response handling
- **Total models**: ~60+ models
- **Total fields with aliases**: ~300+ fields

---

## Import Requirements

Ensure these imports are present in all schema files:

```python
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Optional, Any
from datetime import datetime
from decimal import Decimal
```

---

## File 1: backend/app/schemas/admin/dashboard.py

**Location**: `/home/user/podforger/backend/app/schemas/admin/dashboard.py`

### Models to Update

#### Model 1.1: DashboardStatsResponse

**Changes Required**: Add aliases to 6 fields

**Updated Code**:
```python
from pydantic import Field, ConfigDict

class DashboardStatsResponse(BaseModel):
    """Dashboard statistics response schema."""

    active_podcasts: int = Field(..., alias="activePodcasts", description="Count of non-archived podcasts")
    total_users: int = Field(..., alias="totalUsers", description="Total user count")
    active_users: int = Field(..., alias="activeUsers", description="Count of active users (isActive=true)")
    task_queue_stats: TaskQueueStats = Field(..., alias="taskQueueStats")
    episode_stats: EpisodeStats = Field(..., alias="episodeStats")
    recent_activity_count: int = Field(..., alias="recentActivityCount", description="Number of audit log entries in last 24h")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, by_alias=True)
```

#### Model 1.2: ActivityEntry

**Changes Required**: Add aliases to 7 fields

**Updated Code**:
```python
class ActivityEntry(BaseModel):
    """Activity feed entry schema."""

    id: int
    user_email: str = Field(..., alias="userEmail")
    user_name: str = Field(..., alias="userName")
    action_type: str = Field(..., alias="actionType")
    resource_type: str | None = Field(None, alias="resourceType")
    resource_id: int | None = Field(None, alias="resourceId")
    details: dict | None = None
    ip_address: str | None = Field(None, alias="ipAddress")
    created_at: datetime = Field(..., alias="createdAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, by_alias=True)
```

#### Model 1.3: QuickActionResponse

**Changes Required**: Add alias to 1 field

**Updated Code**:
```python
class QuickActionResponse(BaseModel):
    """Quick action response schema."""

    success: bool
    task_id: int | None = Field(None, alias="taskId")
    message: str

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

#### Model 1.4: UserGrowthData

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class UserGrowthData(BaseModel):
    """User growth data point schema."""

    date: str
    new_users: int = Field(..., alias="newUsers")
    total_users: int = Field(..., alias="totalUsers")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

**Note**: TaskQueueStats, EpisodeStats, EpisodeTrendData, TaskBreakdownData have no snake_case fields - add model_config only.

---

## File 2: backend/app/schemas/admin/analytics.py

**Location**: `/home/user/podforger/backend/app/schemas/admin/analytics.py`

### Model 2.1: ProviderCostBreakdown

**Changes Required**: Add aliases to 6 fields

**Updated Code**:
```python
from decimal import Decimal

class ProviderCostBreakdown(BaseModel):
    """Cost breakdown for a single LLM provider."""

    provider: str
    request_count: int = Field(..., alias="requestCount")
    total_input_tokens: int = Field(..., alias="totalInputTokens")
    total_output_tokens: int = Field(..., alias="totalOutputTokens")
    total_tokens: int = Field(..., alias="totalTokens")
    total_cost: Decimal = Field(..., alias="totalCost")
    average_cost_per_request: Decimal = Field(..., alias="averageCostPerRequest")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 2.2: LLMCostsResponse

**Changes Required**: Add aliases to 5 fields

**Updated Code**:
```python
class LLMCostsResponse(BaseModel):
    """LLM costs analytics response."""

    costs_by_provider: list[ProviderCostBreakdown] = Field(..., alias="costsByProvider")
    total_cost: Decimal = Field(..., alias="totalCost")
    total_requests: int = Field(..., alias="totalRequests")
    total_tokens: int = Field(..., alias="totalTokens")
    date_range: str = Field(..., alias="dateRange")
    period_start: str | None = Field(None, alias="periodStart")
    period_end: str | None = Field(None, alias="periodEnd")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 2.3: EpisodeStatisticsResponse

**Changes Required**: Add aliases to 4 fields

**Updated Code**:
```python
class EpisodeStatisticsResponse(BaseModel):
    """Episode statistics response."""

    total_episodes: int = Field(..., alias="totalEpisodes")
    status_breakdown: list[EpisodeStatusCount] = Field(..., alias="statusBreakdown")
    success_rate: float = Field(..., alias="successRate")
    average_generation_time_minutes: float = Field(..., alias="averageGenerationTimeMinutes")
    date_range: str = Field(..., alias="dateRange")
    period_start: str | None = Field(None, alias="periodStart")
    period_end: str | None = Field(None, alias="periodEnd")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 2.4: RSSSourceHealth

**Changes Required**: Add aliases to 9 fields

**Updated Code**:
```python
class RSSSourceHealth(BaseModel):
    """RSS source health metrics."""

    source_id: int = Field(..., alias="sourceId")
    source_name: str = Field(..., alias="sourceName")
    source_url: str = Field(..., alias="sourceUrl")
    is_stale: bool = Field(..., alias="isStale")
    last_fetch: datetime | None = Field(None, alias="lastFetch")
    total_fetch_jobs: int = Field(..., alias="totalFetchJobs")
    successful_fetches: int = Field(..., alias="successfulFetches")
    failed_fetches: int = Field(..., alias="failedFetches")
    fetch_success_rate: float = Field(..., alias="fetchSuccessRate")
    total_articles_fetched: int = Field(..., alias="totalArticlesFetched")
    average_articles_per_fetch: float = Field(..., alias="averageArticlesPerFetch")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 2.5: RssHealthResponse

**Changes Required**: Add aliases to 6 fields

**Updated Code**:
```python
class RssHealthResponse(BaseModel):
    """RSS health monitoring response."""

    total_sources: int = Field(..., alias="totalSources")
    active_sources: int = Field(..., alias="activeSources")
    stale_sources: int = Field(..., alias="staleSources")
    overall_fetch_success_rate: float = Field(..., alias="overallFetchSuccessRate")
    source_stats: list[RSSSourceHealth] = Field(..., alias="sourceStats")
    date_range: str = Field(..., alias="dateRange")
    period_start: str | None = Field(None, alias="periodStart")
    period_end: str | None = Field(None, alias="periodEnd")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 2.6: UserActivityResponse

**Changes Required**: Add aliases to 8 fields

**Updated Code**:
```python
class UserActivityResponse(BaseModel):
    """User activity analytics response."""

    total_users: int = Field(..., alias="totalUsers")
    active_users_today: int = Field(..., alias="activeUsersToday")
    active_users_7days: int = Field(..., alias="activeUsers7days")
    active_users_30days: int = Field(..., alias="activeUsers30days")
    new_users_today: int = Field(..., alias="newUsersToday")
    new_users_7days: int = Field(..., alias="newUsers7days")
    new_users_30days: int = Field(..., alias="newUsers30days")
    user_growth_data: list[UserGrowthDataPoint] = Field(..., alias="userGrowthData")
    date_range: str = Field(..., alias="dateRange")
    period_start: str | None = Field(None, alias="periodStart")
    period_end: str | None = Field(None, alias="periodEnd")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

---

## File 3: backend/app/schemas/admin/task_queue.py

**Location**: `/home/user/podforger/backend/app/schemas/admin/task_queue.py`

**Note**: This file already has SOME aliases but they are incomplete/incorrect.

### Model 3.1: TaskQueueResponse

**Changes Required**: Fix existing aliases and add missing ones (13 fields total)

**Updated Code**:
```python
class TaskQueueResponse(BaseModel):
    """Task queue response schema."""

    id: int  # No alias needed (contract uses id, not taskId)
    task_type: str = Field(..., alias="taskType")
    status: str  # No alias needed
    progress_percent: int = Field(0, alias="progressPercent")  # Fix: was progressPercentage
    task_payload: dict[str, Any] | None = Field(None, alias="taskPayload")
    result: dict[str, Any] | None = None
    error_message: str | None = Field(None, alias="errorMessage")
    retry_count: int = Field(0, alias="retryCount")
    max_retries: int = Field(3, alias="maxRetries")
    priority: int = 0
    scheduled_for: datetime | None = Field(None, alias="scheduledFor")
    started_at: datetime | None = Field(None, alias="startedAt")
    completed_at: datetime | None = Field(None, alias="completedAt")
    created_date: datetime = Field(..., alias="createdDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, by_alias=True)
```

### Model 3.2: TaskQueueListResponse

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class TaskQueueListResponse(BaseModel):
    """Paginated task queue list response."""

    data: list[TaskQueueResponse]
    total: int
    page: int
    page_size: int = Field(..., alias="pageSize")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 3.3: TaskQueueCancelResponse

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class TaskQueueCancelResponse(BaseModel):
    """Task cancellation response."""

    success: bool
    task_id: int = Field(..., alias="taskId")
    previous_status: str = Field(..., alias="previousStatus")
    message: str

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 3.4: TaskQueueRetryResponse

**Changes Required**: Add aliases to 3 fields

**Updated Code**:
```python
class TaskQueueRetryResponse(BaseModel):
    """Task retry response."""

    success: bool
    original_task_id: int = Field(..., alias="originalTaskId")
    new_task_id: int = Field(..., alias="newTaskId")
    message: str

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 3.5: ScheduledTaskResponse

**Changes Required**: Add aliases to 8 fields

**Updated Code**:
```python
class ScheduledTaskResponse(BaseModel):
    """Scheduled task response schema."""

    id: int
    task_type: str = Field(..., alias="taskType")
    cron_expression: str = Field(..., alias="cronExpression")
    payload: dict[str, Any]
    is_active: bool = Field(..., alias="isActive")
    description: str | None = None
    next_run_at: datetime | None = Field(None, alias="nextRunAt")
    last_run_at: datetime | None = Field(None, alias="lastRunAt")
    run_count: int = Field(..., alias="runCount")
    last_task_id: int | None = Field(None, alias="lastTaskId")
    created_date: datetime = Field(..., alias="createdDate")
    updated_date: datetime = Field(..., alias="updatedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, by_alias=True)
```

### Model 3.6: ScheduledTaskListResponse

**Changes Required**: Add alias to 1 field

**Updated Code**:
```python
class ScheduledTaskListResponse(BaseModel):
    """Paginated scheduled tasks list response."""

    data: list[ScheduledTaskResponse]
    total: int
    page: int
    page_size: int = Field(..., alias="pageSize")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 3.7: ScheduledTaskTestExecuteResponse

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class ScheduledTaskTestExecuteResponse(BaseModel):
    """Scheduled task test execution response."""

    success: bool
    queued_task_id: int = Field(..., alias="queuedTaskId")
    message: str
    task_type: str = Field(..., alias="taskType")
    payload: dict[str, Any]

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

**Note**: ScheduledTaskCreateRequest and ScheduledTaskUpdateRequest need similar updates for `task_type`, `cron_expression`, `is_active` fields.

---

## File 4: backend/app/schemas/admin/audit_security.py

**Location**: `/home/user/podforger/backend/app/schemas/admin/audit_security.py`

### Model 4.1: AuditLogUserInfo

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class AuditLogUserInfo(BaseModel):
    """User information in audit log."""

    id: int
    email: str
    first_name: str | None = Field(None, alias="firstName")
    last_name: str | None = Field(None, alias="lastName")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, by_alias=True)
```

### Model 4.2: AuditLogResponse

**Changes Required**: Add aliases to 5 fields

**Updated Code**:
```python
class AuditLogResponse(BaseModel):
    """Audit log response schema."""

    id: int
    user: AuditLogUserInfo | None = None
    action_type: str = Field(..., alias="actionType")
    resource_type: str = Field(..., alias="resourceType")
    resource_id: int | None = Field(None, alias="resourceId")
    details: dict | None = None
    ip_address: str | None = Field(None, alias="ipAddress")
    user_agent: str | None = Field(None, alias="userAgent")
    created_at: datetime = Field(..., alias="createdAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, by_alias=True)
```

### Model 4.3: AuditLogListResponse

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class AuditLogListResponse(BaseModel):
    """Paginated audit logs response."""

    data: list[AuditLogResponse]
    total: int
    page: int
    page_size: int = Field(..., alias="pageSize")
    total_pages: int = Field(..., alias="totalPages")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 4.4: AuditLogExportRequest

**Changes Required**: Add aliases to 3 fields

**Updated Code**:
```python
class AuditLogExportRequest(BaseModel):
    """Audit log export request."""

    format: str  # csv or json
    user_id: int | None = Field(None, alias="userId")
    action_type: str | None = Field(None, alias="actionType")
    resource_type: str | None = Field(None, alias="resourceType")
    date_from: datetime | None = Field(None, alias="dateFrom")
    date_to: datetime | None = Field(None, alias="dateTo")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 4.5: SecurityEventResponse

**Changes Required**: Add aliases to 7 fields

**Updated Code**:
```python
class SecurityEventResponse(BaseModel):
    """Security event response schema."""

    id: int
    event_type: str = Field(..., alias="eventType")
    severity: str  # low, medium, high, critical
    user: AuditLogUserInfo | None = None
    ip_address: str | None = Field(None, alias="ipAddress")
    user_agent: str | None = Field(None, alias="userAgent")
    details: dict | None = None
    resolved: bool
    resolved_by: AuditLogUserInfo | None = Field(None, alias="resolvedBy")
    resolved_at: datetime | None = Field(None, alias="resolvedAt")
    created_at: datetime = Field(..., alias="createdAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, by_alias=True)
```

### Model 4.6: SecurityEventListResponse

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class SecurityEventListResponse(BaseModel):
    """Paginated security events response."""

    data: list[SecurityEventResponse]
    total: int
    page: int
    page_size: int = Field(..., alias="pageSize")
    total_pages: int = Field(..., alias="totalPages")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

---

## File 5: backend/app/api/v1/admin/launch_processes.py

**Location**: `/home/user/podforger/backend/app/api/v1/admin/launch_processes.py`

**Note**: This file has inline Pydantic models defined. Update them directly in the file.

### Model 5.1: RSSSourceInfo

**Changes Required**: Add aliases to 3 fields

**Updated Code**:
```python
class RSSSourceInfo(BaseModel):
    """RSS source information for selection."""

    rss_id: int = Field(..., alias="rssId")
    rss_name: str = Field(..., alias="rssName")
    feed_url: str = Field(..., alias="feedUrl")
    is_active: bool = Field(..., alias="isActive")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, by_alias=True)
```

### Model 5.2: PodcastInfo

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class PodcastInfo(BaseModel):
    """Podcast information for selection."""

    podcast_id: int = Field(..., alias="podcastId")
    title: str
    is_active: bool = Field(..., alias="isActive")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, by_alias=True)
```

### Model 5.3: RSSFetchRequest

**Changes Required**: Add alias to 1 field

**Updated Code**:
```python
class RSSFetchRequest(BaseModel):
    """RSS fetch request schema."""

    source_ids: list[int] | None = Field(None, alias="sourceIds")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 5.4: RSSFetchResponse

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class RSSFetchResponse(BaseModel):
    """RSS fetch response schema."""

    message: str
    task_ids: list[int] = Field(..., alias="taskIds")
    source_count: int = Field(..., alias="sourceCount")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 5.5: ClassificationRequest

**Changes Required**: Add alias to 1 field

**Updated Code**:
```python
class ClassificationRequest(BaseModel):
    """Classification request schema."""

    podcast_id: int = Field(..., alias="podcastId")
    limit: int = 100

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 5.6: ClassificationResponse

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class ClassificationResponse(BaseModel):
    """Classification response schema."""

    message: str
    task_id: int = Field(..., alias="taskId")
    podcast_id: int = Field(..., alias="podcastId")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 5.7: EpisodeGenerationRequest

**Changes Required**: Add alias to 1 field

**Updated Code**:
```python
class EpisodeGenerationRequest(BaseModel):
    """Episode generation request schema."""

    podcast_id: int = Field(..., alias="podcastId")
    date: str  # YYYY-MM-DD format

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 5.8: EpisodeGenerationResponse

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class EpisodeGenerationResponse(BaseModel):
    """Episode generation response schema."""

    message: str
    task_id: int = Field(..., alias="taskId")
    podcast_id: int = Field(..., alias="podcastId")
    date: str

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

---

## File 6: backend/app/schemas/podcast.py (Podcast Admin Schemas)

**Location**: `/home/user/podforger/backend/app/schemas/podcast.py`

### Model 6.1: PodcastResponse

**Changes Required**: Add aliases to 11 fields

**Updated Code**:
```python
class PodcastResponse(BaseModel):
    """Podcast response schema (used by admin API)."""

    id: int
    user_id: int = Field(..., alias="userId")
    title: str
    description: str
    language_code: str = Field(..., alias="languageCode")
    target_duration_minutes: int = Field(..., alias="targetDurationMinutes")
    status: str
    segment_mix: dict | None = Field(None, alias="segmentMix")
    episode_frequency: str = Field(..., alias="episodeFrequency")
    publication_schedule: dict | None = Field(None, alias="publicationSchedule")
    eligible_host_casters: list[int] | None = Field(None, alias="eligibleHostCasters")
    eligible_guest_casters: list[int] | None = Field(None, alias="eligibleGuestCasters")
    archived_at: datetime | None = Field(None, alias="archivedAt")
    created_date: datetime = Field(..., alias="createdDate")
    updated_at: datetime | None = Field(None, alias="updatedAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, by_alias=True)
```

### Model 6.2: PodcastAdminCreateRequest

**Changes Required**: Add aliases to 11 fields

**Updated Code**:
```python
class PodcastAdminCreateRequest(BaseModel):
    """Podcast creation request (admin)."""

    user_id: int = Field(..., alias="userId")
    title: str
    description: str
    language_code: str = Field(..., alias="languageCode")
    target_duration_minutes: int = Field(..., alias="targetDurationMinutes")
    status: str = "active"
    segment_mix: dict | None = Field(None, alias="segmentMix")
    episode_frequency: str = Field(..., alias="episodeFrequency")
    publication_schedule: dict | None = Field(None, alias="publicationSchedule")
    content_area_ids: list[int] = Field(..., alias="contentAreaIds")
    rss_source_ids: list[int] | None = Field(None, alias="rssSourceIds")
    eligible_host_casters: list[int] | None = Field(None, alias="eligibleHostCasters")
    eligible_guest_casters: list[int] | None = Field(None, alias="eligibleGuestCasters")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 6.3: PodcastAdminUpdateRequest

**Changes Required**: Same as create (all fields optional)

**Updated Code**:
```python
class PodcastAdminUpdateRequest(BaseModel):
    """Podcast update request (admin)."""

    title: str | None = None
    description: str | None = None
    language_code: str | None = Field(None, alias="languageCode")
    target_duration_minutes: int | None = Field(None, alias="targetDurationMinutes")
    status: str | None = None
    segment_mix: dict | None = Field(None, alias="segmentMix")
    episode_frequency: str | None = Field(None, alias="episodeFrequency")
    publication_schedule: dict | None = Field(None, alias="publicationSchedule")
    content_area_ids: list[int] | None = Field(None, alias="contentAreaIds")
    rss_source_ids: list[int] | None = Field(None, alias="rssSourceIds")
    eligible_host_casters: list[int] | None = Field(None, alias="eligibleHostCasters")
    eligible_guest_casters: list[int] | None = Field(None, alias="eligibleGuestCasters")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

---

## File 7: backend/app/schemas/episode.py (Episode Admin Schemas)

**Location**: `/home/user/podforger/backend/app/schemas/episode.py`

### Model 7.1: EpisodeResponse

**Changes Required**: Add aliases to 7 fields

**Updated Code**:
```python
class EpisodeResponse(BaseModel):
    """Episode response schema (used by admin API)."""

    id: int
    podcast_id: int = Field(..., alias="podcastId")
    episode_number: int = Field(..., alias="episodeNumber")
    title: str
    description: str | None = None
    status: str
    audio_file_path: str | None = Field(None, alias="audioFilePath")
    duration_seconds: int | None = Field(None, alias="durationSeconds")
    file_size_bytes: int | None = Field(None, alias="fileSizeBytes")
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime | None = Field(None, alias="updatedAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, by_alias=True)
```

### Model 7.2: EpisodeCreateRequest

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class EpisodeCreateRequest(BaseModel):
    """Episode creation request."""

    podcast_id: int = Field(..., alias="podcastId")
    episode_number: int | None = Field(None, alias="episodeNumber")
    title: str
    status: str = "pending"

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 7.3: StateTransitionRequest

**Changes Required**: Add alias to 1 field

**Updated Code**:
```python
class StateTransitionRequest(BaseModel):
    """State transition request."""

    new_state: str = Field(..., alias="newState")
    reason: str | None = None

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 7.4: StateTransitionResponse

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class StateTransitionResponse(BaseModel):
    """State transition response."""

    episode: EpisodeResponse
    previous_state: str = Field(..., alias="previousState")
    transition_reason: str | None = Field(None, alias="transitionReason")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 7.5: BulkDeleteRequest

**Changes Required**: Add alias to 1 field

**Updated Code**:
```python
class BulkDeleteRequest(BaseModel):
    """Bulk delete request."""

    episode_ids: list[int] = Field(..., alias="episodeIds", max_items=100)

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 7.6: BulkStateUpdateRequest

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class BulkStateUpdateRequest(BaseModel):
    """Bulk state update request."""

    episode_ids: list[int] = Field(..., alias="episodeIds")
    new_state: str = Field(..., alias="newState")
    reason: str | None = None

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

### Model 7.7: BulkOperationResponseEpisode

**Changes Required**: Add aliases to 2 fields

**Updated Code**:
```python
class BulkOperationResponseEpisode(BaseModel):
    """Bulk operation response for episodes."""

    success: bool
    affected_count: int = Field(..., alias="affectedCount")
    episode_ids: list[int] = Field(..., alias="episodeIds")

    model_config = ConfigDict(populate_by_name=True, by_alias=True)
```

---

## File 8: Existing Resource Schemas (Users, Casters, RSS)

These schemas already have their own contract-enforcement prompts:
- **Users**: See `docs/prompts/contract-enforcement/backend/users-backend-update.md`
- **Casters**: Create similar prompt if doesn't exist
- **RSS Sources**: Create similar prompt if doesn't exist

**Note**: The admin API reuses these schemas, so they must be updated separately.

---

## Testing Requirements

After making changes, verify:

### 1. Import Check
```bash
cd /home/user/podforger/backend
python -c "
from app.schemas.admin.dashboard import DashboardStatsResponse
from app.schemas.admin.analytics import LLMCostsResponse
from app.schemas.admin.task_queue import TaskQueueResponse
from app.schemas.admin.audit_security import AuditLogResponse
print('All imports successful')
"
```

### 2. CamelCase Acceptance Test
```python
from app.schemas.admin.task_queue import TaskQueueResponse
from datetime import datetime

# Test camelCase input
task_data = {
    "id": 123,
    "taskType": "rss_fetch",
    "status": "running",
    "progressPercent": 75,
    "createdDate": datetime.now().isoformat(),
}
task = TaskQueueResponse(**task_data)
assert task.task_type == "rss_fetch"
print("✅ CamelCase acceptance works")
```

### 3. Serialization Test
```python
# Test camelCase serialization
serialized = task.model_dump(by_alias=True)
assert "taskType" in serialized
assert "task_type" not in serialized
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
- ❌ Remove backward compatibility

**DO**:
- ✅ Only add `alias="camelCase"` parameters to Field()
- ✅ Only update `model_config` syntax
- ✅ Preserve all existing validation logic
- ✅ Keep all existing imports
- ✅ Maintain exact field order

---

## Summary of Changes

| File | Models Updated | Fields with Aliases |
|------|---------------|-------------------|
| dashboard.py | 9 | ~15 |
| analytics.py | 8 | ~45 |
| task_queue.py | 10 | ~50 |
| audit_security.py | 7 | ~30 |
| launch_processes.py | 8 | ~15 |
| podcast.py | 3 | ~35 |
| episode.py | 7 | ~20 |
| **TOTAL** | **52** | **~210 fields** |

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
python -m pytest tests/unit/schemas/ -v -k admin
python -m pytest tests/integration/api/v1/test_admin*.py -v
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/admin-api.yaml`
- **Backend Update Plan**: `docs/reports/contract-extraction/admin-backend-updates.md`
- **Frontend Mismatches**: `docs/reports/contract-extraction/admin-frontend-mismatches.md`

---

**Agent Instructions**: Read this entire document, then update the schema files with the exact changes specified above. Preserve all existing code except where explicitly instructed to modify. This is a large task affecting 8+ files - work systematically through each file.
