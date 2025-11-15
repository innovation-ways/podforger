# AI Agent Prompt: Update Admin Dashboard API Backend Pydantic Models

**Contract**: `api-contracts/v1/admin-api.yaml`
**Target Files**: 8 backend schema files + 1 API file with inline models
**Task**: Add camelCase aliases to 50+ Pydantic models (~250+ fields)
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the Admin Dashboard API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` to all snake_case fields
- ✅ Add `model_config = ConfigDict(populate_by_name=True)` to all models
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic
- ✅ Update model_config dictionary syntax to ConfigDict
- ✅ Maintain all existing imports and dependencies

---

## Files to Update

### Summary

| File | Models | Fields with Aliases | Priority |
|------|--------|-------------------|----------|
| `dashboard.py` | 9 | 35+ | HIGH |
| `analytics.py` | 8 | 50+ | HIGH |
| `task_queue.py` | 10 | 45+ | HIGH |
| `audit_security.py` | 7 | 30+ | HIGH |
| `podcast_admin.py` | 5 | 35+ | MEDIUM |
| `episodes.py` | 7 | 25+ | MEDIUM |
| `launch_processes.py` | 8 inline | 15+ | MEDIUM |
| **TOTAL** | **54** | **235+ fields** | - |

---

## Import Requirements

Ensure these imports are present in all schema files:

```python
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Any
from datetime import datetime
from decimal import Decimal
```

---

## File 1: backend/app/schemas/admin/dashboard.py

**Location**: `/home/user/podforger/backend/app/schemas/admin/dashboard.py`

### Model 1.1: TaskQueueStats

**No aliases needed** (all fields are already single words)

```python
class TaskQueueStats(BaseModel):
    """Task queue statistics."""

    pending: int = Field(..., description="Number of pending tasks")
    running: int = Field(..., description="Number of running tasks")
    completed: int = Field(..., description="Number of completed tasks")
    failed: int = Field(..., description="Number of failed tasks")

    model_config = ConfigDict(from_attributes=True)
```

**Fields Updated**: 0 (no underscores)

---

### Model 1.2: EpisodeStats

**No aliases needed** (all fields are already single words)

```python
class EpisodeStats(BaseModel):
    """Episode statistics."""

    pending: int
    generating: int
    completed: int
    failed: int

    model_config = ConfigDict(from_attributes=True)
```

**Fields Updated**: 0

---

### Model 1.3: DashboardStatsResponse

**Changes Required**: Add aliases to 6 fields

```python
class DashboardStatsResponse(BaseModel):
    """Dashboard statistics response."""

    active_podcasts: int = Field(..., alias="activePodcasts")
    total_users: int = Field(..., alias="totalUsers")
    active_users: int = Field(..., alias="activeUsers")
    task_queue_stats: TaskQueueStats = Field(..., alias="taskQueueStats")
    episode_stats: EpisodeStats = Field(..., alias="episodeStats")
    recent_activity_count: int = Field(..., alias="recentActivityCount")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Fields Updated**: 6

---

### Model 1.4: ActivityEntry

**Changes Required**: Add aliases to 8 fields

```python
class ActivityEntry(BaseModel):
    """Activity entry for dashboard feed."""

    id: int
    user_email: str = Field(..., alias="userEmail")
    user_name: str = Field(..., alias="userName")
    action_type: str = Field(..., alias="actionType")
    resource_type: str | None = Field(None, alias="resourceType")
    resource_id: int | None = Field(None, alias="resourceId")
    details: dict | None = None
    ip_address: str | None = Field(None, alias="ipAddress")
    created_at: datetime = Field(..., alias="createdAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Fields Updated**: 8

---

### Model 1.5: RecentActivityResponse

**No aliases needed**

```python
class RecentActivityResponse(BaseModel):
    """Recent activity response."""

    activities: list[ActivityEntry]
    total: int
    limit: int
    offset: int

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 0

---

### Model 1.6: QuickActionResponse

**Changes Required**: Add alias to 1 field

```python
class QuickActionResponse(BaseModel):
    """Quick action response."""

    success: bool
    task_id: int | None = Field(None, alias="taskId")
    message: str

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 1

---

### Model 1.7: EpisodeTrendData

**No aliases needed**

```python
class EpisodeTrendData(BaseModel):
    """Episode trend data point."""

    date: str
    completed: int
    failed: int
    pending: int

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 0

---

### Model 1.8: TaskBreakdownData

**No aliases needed**

```python
class TaskBreakdownData(BaseModel):
    """Task breakdown data point."""

    status: str
    count: int

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 0

---

### Model 1.9: UserGrowthData

**Changes Required**: Add aliases to 2 fields

```python
class UserGrowthData(BaseModel):
    """User growth data point."""

    date: str
    new_users: int = Field(..., alias="newUsers")
    total_users: int = Field(..., alias="totalUsers")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 2

---

**File 1 Summary**: 9 models, 17 fields with aliases

---

## File 2: backend/app/schemas/admin/analytics.py

**Location**: `/home/user/podforger/backend/app/schemas/admin/analytics.py`

### Model 2.1: ProviderCostBreakdown

**Changes Required**: Add aliases to 6 fields

```python
class ProviderCostBreakdown(BaseModel):
    """Cost breakdown for a single LLM provider."""

    provider: str
    request_count: int = Field(..., alias="requestCount")
    total_input_tokens: int = Field(..., alias="totalInputTokens")
    total_output_tokens: int = Field(..., alias="totalOutputTokens")
    total_tokens: int = Field(..., alias="totalTokens")
    total_cost: Decimal = Field(..., alias="totalCost")
    average_cost_per_request: Decimal = Field(..., alias="averageCostPerRequest")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Fields Updated**: 6

---

### Model 2.2: LlmCostsResponse

**Changes Required**: Add aliases to 7 fields

```python
class LlmCostsResponse(BaseModel):
    """LLM costs analytics response."""

    costs_by_provider: list[ProviderCostBreakdown] = Field(..., alias="costsByProvider")
    total_cost: Decimal = Field(..., alias="totalCost")
    total_requests: int = Field(..., alias="totalRequests")
    total_tokens: int = Field(..., alias="totalTokens")
    date_range: str = Field(..., alias="dateRange")
    period_start: str | None = Field(None, alias="periodStart")
    period_end: str | None = Field(None, alias="periodEnd")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 7

---

### Model 2.3: EpisodeStatusCount

**No aliases needed**

```python
class EpisodeStatusCount(BaseModel):
    """Episode count by status."""

    status: str
    count: int
    percentage: float

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 0

---

### Model 2.4: EpisodeStatisticsResponse

**Changes Required**: Add aliases to 5 fields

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

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 5

---

### Model 2.5: RssSourceHealth

**Changes Required**: Add aliases to 10 fields

```python
class RssSourceHealth(BaseModel):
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

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Fields Updated**: 10

---

### Model 2.6: RssHealthResponse

**Changes Required**: Add aliases to 7 fields

```python
class RssHealthResponse(BaseModel):
    """RSS health monitoring response."""

    total_sources: int = Field(..., alias="totalSources")
    active_sources: int = Field(..., alias="activeSources")
    stale_sources: int = Field(..., alias="staleSources")
    overall_fetch_success_rate: float = Field(..., alias="overallFetchSuccessRate")
    source_stats: list[RssSourceHealth] = Field(..., alias="sourceStats")
    date_range: str = Field(..., alias="dateRange")
    period_start: str | None = Field(None, alias="periodStart")
    period_end: str | None = Field(None, alias="periodEnd")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 7

---

### Model 2.7: UserGrowthDataPoint

**No aliases needed**

```python
class UserGrowthDataPoint(BaseModel):
    """User growth data point."""

    date: str
    count: int

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 0

---

### Model 2.8: UserActivityResponse

**Changes Required**: Add aliases to 10 fields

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

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 10

---

**File 2 Summary**: 8 models, 45 fields with aliases

---

## File 3: backend/app/schemas/admin/task_queue.py

**Location**: `/home/user/podforger/backend/app/schemas/admin/task_queue.py`

**NOTE**: This file already has SOME aliases, but they need to be corrected and completed.

### Model 3.1: TaskQueueResponse

**Changes Required**: Fix and complete aliases for 14 fields

```python
from pydantic import Field, ConfigDict

class TaskQueueResponse(BaseModel):
    """Response schema for task queue item."""

    id: int = Field(..., description="Task ID")  # Contract uses 'id', not 'taskId'
    task_type: str = Field(..., alias="taskType")
    status: str
    progress_percent: int = Field(default=0, alias="progressPercent")  # Fix alias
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

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )
```

**Fields Updated**: 10 (correcting existing + adding missing)

---

### Model 3.2: TaskQueueListResponse

**Changes Required**: Add aliases to 3 fields

```python
class TaskQueueListResponse(BaseModel):
    """Task queue list response."""

    data: list[TaskQueueResponse]
    total: int
    page: int
    page_size: int = Field(..., alias="pageSize")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 1

---

### Model 3.3: TaskQueueCancelRequest

**No aliases needed**

```python
class TaskQueueCancelRequest(BaseModel):
    """Request to cancel a task."""

    reason: str | None = None

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 0

---

### Model 3.4: TaskQueueCancelResponse

**Changes Required**: Add aliases to 3 fields

```python
class TaskQueueCancelResponse(BaseModel):
    """Response after cancelling a task."""

    success: bool
    task_id: int = Field(..., alias="taskId")
    previous_status: str = Field(..., alias="previousStatus")
    message: str

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 2

---

### Model 3.5: TaskQueueRetryRequest

**No aliases needed**

```python
class TaskQueueRetryRequest(BaseModel):
    """Request to retry a failed task."""

    reason: str | None = None

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 0

---

### Model 3.6: TaskQueueRetryResponse

**Changes Required**: Add aliases to 3 fields

```python
class TaskQueueRetryResponse(BaseModel):
    """Response after retrying a task."""

    success: bool
    original_task_id: int = Field(..., alias="originalTaskId")
    new_task_id: int = Field(..., alias="newTaskId")
    message: str

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 2

---

### Model 3.7: ScheduledTaskCreateRequest

**Changes Required**: Add aliases to 3 fields

```python
class ScheduledTaskCreateRequest(BaseModel):
    """Create scheduled task request."""

    task_type: str = Field(..., alias="taskType")
    cron_expression: str = Field(..., alias="cronExpression")
    payload: dict | None = None
    is_active: bool = Field(True, alias="isActive")
    description: str | None = None

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 3

---

### Model 3.8: ScheduledTaskUpdateRequest

**Changes Required**: Add aliases to 3 fields

```python
class ScheduledTaskUpdateRequest(BaseModel):
    """Update scheduled task request."""

    task_type: str = Field(..., alias="taskType")
    cron_expression: str = Field(..., alias="cronExpression")
    payload: dict | None = None
    is_active: bool = Field(..., alias="isActive")
    description: str | None = None

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 3

---

### Model 3.9: ScheduledTaskResponse

**Changes Required**: Add aliases to 8 fields

```python
class ScheduledTaskResponse(BaseModel):
    """Scheduled task response."""

    id: int
    task_type: str = Field(..., alias="taskType")
    cron_expression: str = Field(..., alias="cronExpression")
    payload: dict
    is_active: bool = Field(..., alias="isActive")
    description: str | None = None
    next_run_at: datetime | None = Field(None, alias="nextRunAt")
    last_run_at: datetime | None = Field(None, alias="lastRunAt")
    run_count: int = Field(..., alias="runCount")
    last_task_id: int | None = Field(None, alias="lastTaskId")
    created_date: datetime = Field(..., alias="createdDate")
    updated_date: datetime = Field(..., alias="updatedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Fields Updated**: 8

---

### Model 3.10: ScheduledTaskListResponse

**Changes Required**: Add aliases to 3 fields

```python
class ScheduledTaskListResponse(BaseModel):
    """Scheduled task list response."""

    data: list[ScheduledTaskResponse]
    total: int
    page: int
    page_size: int = Field(..., alias="pageSize")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 1

---

**File 3 Summary**: 10 models, 33 fields with aliases

---

## File 4: backend/app/schemas/admin/audit_security.py

**Location**: `/home/user/podforger/backend/app/schemas/admin/audit_security.py`

### Model 4.1: AuditLogUserInfo

**Changes Required**: Add aliases to 2 fields

```python
class AuditLogUserInfo(BaseModel):
    """User info for audit logs."""

    id: int
    email: str
    first_name: str | None = Field(None, alias="firstName")
    last_name: str | None = Field(None, alias="lastName")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Fields Updated**: 2

---

### Model 4.2: AuditLogResponse

**Changes Required**: Add aliases to 6 fields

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

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Fields Updated**: 6

---

### Model 4.3: AuditLogListResponse

**Changes Required**: Add aliases to 4 fields

```python
class AuditLogListResponse(BaseModel):
    """Audit log list response."""

    data: list[AuditLogResponse]
    total: int
    page: int
    page_size: int = Field(..., alias="pageSize")
    total_pages: int = Field(..., alias="totalPages")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 2

---

### Model 4.4: AuditLogExportRequest

**Changes Required**: Add aliases to 4 fields

```python
class AuditLogExportRequest(BaseModel):
    """Audit log export request."""

    format: str
    user_id: int | None = Field(None, alias="userId")
    action_type: str | None = Field(None, alias="actionType")
    resource_type: str | None = Field(None, alias="resourceType")
    date_from: datetime | None = Field(None, alias="dateFrom")
    date_to: datetime | None = Field(None, alias="dateTo")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 4

---

### Model 4.5: SecurityEventResponse

**Changes Required**: Add aliases to 7 fields

```python
class SecurityEventResponse(BaseModel):
    """Security incident response."""

    id: int
    event_type: str = Field(..., alias="eventType")
    severity: str
    user: AuditLogUserInfo | None = None
    ip_address: str | None = Field(None, alias="ipAddress")
    user_agent: str | None = Field(None, alias="userAgent")
    details: dict | None = None
    resolved: bool
    resolved_by: AuditLogUserInfo | None = Field(None, alias="resolvedBy")
    resolved_at: datetime | None = Field(None, alias="resolvedAt")
    created_at: datetime = Field(..., alias="createdAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Fields Updated**: 7

---

### Model 4.6: SecurityEventListResponse

**Changes Required**: Add aliases to 4 fields

```python
class SecurityEventListResponse(BaseModel):
    """Security incident list response."""

    data: list[SecurityEventResponse]
    total: int
    page: int
    page_size: int = Field(..., alias="pageSize")
    total_pages: int = Field(..., alias="totalPages")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 2

---

### Model 4.7: SecurityEventResolveRequest

**No aliases needed**

```python
class SecurityEventResolveRequest(BaseModel):
    """Request to resolve security incident."""

    notes: str | None = None

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 0

---

**File 4 Summary**: 7 models, 23 fields with aliases

---

## File 5: backend/app/schemas/admin/podcast_admin.py

**Location**: `/home/user/podforger/backend/app/schemas/admin/podcast_admin.py`

### Model 5.1: PodcastAdminCreateRequest

**Changes Required**: Add aliases to 12 fields

```python
class PodcastAdminCreateRequest(BaseModel):
    """Create podcast request (admin)."""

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

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 12

---

### Model 5.2: PodcastAdminUpdateRequest

**Changes Required**: Add aliases to 12 fields

```python
class PodcastAdminUpdateRequest(BaseModel):
    """Update podcast request (admin)."""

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

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 12

---

### Model 5.3: PodcastAdminResponse

**Note**: Use PodcastResponse from podcasts API (see separate contract)

**Fields Updated**: 0 (handled by podcasts API)

---

### Model 5.4: BulkOperationResponse

**No aliases needed**

```python
class BulkOperationResponse(BaseModel):
    """Bulk operation response."""

    success: bool
    archived: int | None = None
    updated: int | None = None
    message: str

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 0

---

### Model 5.5: BulkUpdateRequest

**No aliases needed**

```python
class BulkUpdateRequest(BaseModel):
    """Bulk update request."""

    ids: list[int]
    status: str

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 0

---

**File 5 Summary**: 5 models, 24 fields with aliases

---

## File 6: backend/app/schemas/admin/episodes.py

**Location**: `/home/user/podforger/backend/app/schemas/admin/episodes.py`

### Model 6.1: EpisodeResponse

**Changes Required**: Add aliases to 8 fields

```python
class EpisodeResponse(BaseModel):
    """Episode response schema."""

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

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Fields Updated**: 8

---

### Model 6.2: EpisodeCreateRequest

**Changes Required**: Add aliases to 2 fields

```python
class EpisodeCreateRequest(BaseModel):
    """Create episode request."""

    podcast_id: int = Field(..., alias="podcastId")
    episode_number: int | None = Field(None, alias="episodeNumber")
    title: str
    status: str = "pending"

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 2

---

### Model 6.3: EpisodeUpdateRequest

**No aliases needed**

```python
class EpisodeUpdateRequest(BaseModel):
    """Update episode request."""

    title: str | None = None
    description: str | None = None
    status: str | None = None

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 0

---

### Model 6.4: StateTransitionRequest

**Changes Required**: Add alias to 1 field

```python
class StateTransitionRequest(BaseModel):
    """State transition request."""

    new_state: str = Field(..., alias="newState")
    reason: str | None = None

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 1

---

### Model 6.5: StateTransitionResponse

**Changes Required**: Add aliases to 2 fields

```python
class StateTransitionResponse(BaseModel):
    """State transition response."""

    episode: EpisodeResponse
    previous_state: str = Field(..., alias="previousState")
    transition_reason: str | None = Field(None, alias="transitionReason")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 2

---

### Model 6.6: BulkDeleteRequest

**Changes Required**: Add alias to 1 field

```python
class BulkDeleteRequest(BaseModel):
    """Bulk delete episodes request."""

    episode_ids: list[int] = Field(..., alias="episodeIds", max_items=100)

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 1

---

### Model 6.7: BulkStateUpdateRequest

**Changes Required**: Add aliases to 2 fields

```python
class BulkStateUpdateRequest(BaseModel):
    """Bulk state update request."""

    episode_ids: list[int] = Field(..., alias="episodeIds")
    new_state: str = Field(..., alias="newState")
    reason: str | None = None

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 2

---

**File 6 Summary**: 7 models, 16 fields with aliases

---

## File 7: backend/app/api/v1/admin/launch_processes.py (Inline Schemas)

**Location**: `/home/user/podforger/backend/app/api/v1/admin/launch_processes.py`

**NOTE**: These schemas are defined inline in the API file. Extract them to a separate schema file first, or update them inline.

### Model 7.1: RssSourceInfo

**Changes Required**: Add aliases to 3 fields

```python
class RssSourceInfo(BaseModel):
    """RSS source info for launch processes."""

    rss_id: int = Field(..., alias="rssId")
    rss_name: str = Field(..., alias="rssName")
    feed_url: str = Field(..., alias="feedUrl")
    is_active: bool = Field(..., alias="isActive")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Fields Updated**: 3

---

### Model 7.2: PodcastInfo

**Changes Required**: Add aliases to 2 fields

```python
class PodcastInfo(BaseModel):
    """Podcast info for launch processes."""

    podcast_id: int = Field(..., alias="podcastId")
    title: str
    is_active: bool = Field(..., alias="isActive")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Fields Updated**: 2

---

### Model 7.3: RssFetchRequest

**Changes Required**: Add alias to 1 field

```python
class RssFetchRequest(BaseModel):
    """RSS fetch request."""

    source_ids: list[int] | None = Field(None, alias="sourceIds")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 1

---

### Model 7.4: RssFetchResponse

**Changes Required**: Add aliases to 2 fields

```python
class RssFetchResponse(BaseModel):
    """RSS fetch response."""

    message: str
    task_ids: list[int] = Field(..., alias="taskIds")
    source_count: int = Field(..., alias="sourceCount")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 2

---

### Model 7.5: ClassificationRequest

**Changes Required**: Add alias to 1 field

```python
class ClassificationRequest(BaseModel):
    """Classification request."""

    podcast_id: int = Field(..., alias="podcastId")
    limit: int = 100

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 1

---

### Model 7.6: ClassificationResponse

**Changes Required**: Add aliases to 2 fields

```python
class ClassificationResponse(BaseModel):
    """Classification response."""

    message: str
    task_id: int = Field(..., alias="taskId")
    podcast_id: int = Field(..., alias="podcastId")

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 2

---

### Model 7.7: EpisodeGenerationRequest

**Changes Required**: Add alias to 1 field

```python
class EpisodeGenerationRequest(BaseModel):
    """Episode generation request."""

    podcast_id: int = Field(..., alias="podcastId")
    date: str

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 1

---

### Model 7.8: EpisodeGenerationResponse

**Changes Required**: Add aliases to 2 fields

```python
class EpisodeGenerationResponse(BaseModel):
    """Episode generation response."""

    message: str
    task_id: int = Field(..., alias="taskId")
    podcast_id: int = Field(..., alias="podcastId")
    date: str

    model_config = ConfigDict(populate_by_name=True)
```

**Fields Updated**: 2

---

**File 7 Summary**: 8 models (inline), 14 fields with aliases

---

## Testing Requirements

After making the changes, verify that:

### 1. Import Check

```bash
cd /home/user/podforger/backend
python -c "
from app.schemas.admin.dashboard import DashboardStatsResponse
from app.schemas.admin.analytics import LlmCostsResponse
from app.schemas.admin.task_queue import TaskQueueResponse
from app.schemas.admin.audit_security import AuditLogResponse
from app.schemas.admin.podcast_admin import PodcastAdminCreateRequest
from app.schemas.admin.episodes import EpisodeResponse
print('All imports successful')
"
```

### 2. CamelCase Acceptance Test

```python
from app.schemas.admin.dashboard import DashboardStatsResponse
from app.schemas.admin.task_queue import TaskQueueResponse
from datetime import datetime

# Test DashboardStatsResponse accepts camelCase
dashboard_data = {
    "activePodcasts": 10,
    "totalUsers": 50,
    "activeUsers": 25,
    "taskQueueStats": {
        "pending": 5,
        "running": 2,
        "completed": 100,
        "failed": 3
    },
    "episodeStats": {
        "pending": 3,
        "generating": 2,
        "completed": 50,
        "failed": 1
    },
    "recentActivityCount": 25
}
dashboard = DashboardStatsResponse(**dashboard_data)
assert dashboard.active_podcasts == 10
print("✅ DashboardStatsResponse camelCase acceptance works")

# Test TaskQueueResponse accepts camelCase
task_data = {
    "id": 123,
    "taskType": "rss_fetch_single",
    "status": "pending",
    "progressPercent": 50,
    "taskPayload": {"source_id": 1},
    "result": None,
    "errorMessage": None,
    "retryCount": 0,
    "maxRetries": 3,
    "priority": 0,
    "scheduledFor": None,
    "startedAt": None,
    "completedAt": None,
    "createdDate": datetime.now().isoformat(),
}
task = TaskQueueResponse(**task_data)
assert task.task_type == "rss_fetch_single"
assert task.progress_percent == 50
print("✅ TaskQueueResponse camelCase acceptance works")
```

### 3. Serialization Test

```python
# Test camelCase serialization
serialized = task.model_dump(by_alias=True)
assert "taskType" in serialized
assert "progressPercent" in serialized
assert "errorMessage" in serialized
assert "task_type" not in serialized  # snake_case should NOT appear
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
- ❌ Remove backward compatibility (populate_by_name=True is required)

**DO**:
- ✅ Only add `alias="camelCase"` parameters to Field()
- ✅ Only update `model_config` syntax to ConfigDict
- ✅ Preserve all existing validation logic
- ✅ Keep all existing imports
- ✅ Maintain exact field order

---

## Summary of Changes

| File | Models | Fields with Aliases |
|------|--------|-------------------|
| dashboard.py | 9 | 17 |
| analytics.py | 8 | 45 |
| task_queue.py | 10 | 33 |
| audit_security.py | 7 | 23 |
| podcast_admin.py | 5 | 24 |
| episodes.py | 7 | 16 |
| launch_processes.py | 8 | 14 |
| **TOTAL** | **54** | **172 fields** |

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
python -m pytest tests/unit/schemas/admin/ -v
python -m pytest tests/integration/api/v1/admin/ -v
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/admin-api.yaml`
- **Backend Update Spec**: `docs/reports/contract-extraction/admin-backend-updates.md`
- **Frontend Mismatches**: `docs/reports/contract-extraction/admin-frontend-mismatches.md`

---

**Agent Instructions**: Read this entire document, then update the 7 schema files with the exact changes specified above. Preserve all existing code except where explicitly instructed to modify.
