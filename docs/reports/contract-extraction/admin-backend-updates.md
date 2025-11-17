# Admin Dashboard API - Backend Pydantic Adaptation Plan

**Document Version**: 1.0
**Date**: 2025-11-14
**Scope**: Backend changes required to support camelCase OpenAPI contract
**Prerequisites**: frontend-mismatches.md (Option 2 - camelCase migration approved)

---

## Executive Summary

This document outlines the backend changes required to support the camelCase Admin Dashboard API contract.

**Current State**: Backend uses snake_case field naming without Field aliases
**Target State**: Backend accepts both snake_case AND camelCase, responds with camelCase
**Approach**: Add Pydantic Field aliases and ConfigDict to all request/response schemas
**Effort**: ~40-60 hours (1-2 weeks) for complete migration
**Risk**: MEDIUM (requires thorough testing, potential for field mapping errors)

---

## Architectural Pattern

### Pydantic Configuration

All Pydantic models will use this pattern:

```python
from pydantic import BaseModel, Field, ConfigDict

class ExampleResponse(BaseModel):
    """Example response schema with camelCase support."""

    # Internal field (snake_case) with camelCase alias
    user_id: int = Field(..., alias="userId")
    created_date: datetime = Field(..., alias="createdAt")
    is_active: bool = Field(..., alias="isActive")

    # ConfigDict enables dual naming support
    model_config = ConfigDict(
        from_attributes=True,        # Allow model_validate(orm_object)
        populate_by_name=True,        # Accept BOTH snake_case AND camelCase in requests
        by_alias=True,                # Serialize responses using aliases (camelCase)
    )
```

**How it works**:
- **Requests**: Backend accepts `{"userId": 123}` (camelCase) OR `{"user_id": 123}` (snake_case)
- **Database**: Internal code uses `user_id` (snake_case) for ORM compatibility
- **Responses**: JSON output uses `{"userId": 123}` (camelCase) via `by_alias=True`

---

## Schema Files Requiring Updates

### Priority 1: Core Admin Schemas (High Traffic)

#### 1. Dashboard Schemas

**File**: `backend/app/schemas/admin/dashboard.py`
**Models to Update**: 4
**Estimated Effort**: 2 hours

**Current**:
```python
class TaskQueueStats(BaseModel):
    pending: int
    running: int
    completed: int
    failed: int
```

**Required**:
```python
class TaskQueueStats(BaseModel):
    pending: int = Field(..., description="Number of pending tasks")
    running: int = Field(..., description="Number of running tasks")
    completed: int = Field(..., description="Number of completed tasks")
    failed: int = Field(..., description="Number of failed tasks")

    model_config = ConfigDict(from_attributes=True)
```

**Models**:
- `TaskQueueStats` - No aliases needed (already camelCase-compatible single words)
- `EpisodeStats` - No aliases needed
- `DashboardStatsResponse` - Requires aliases: `active_podcasts`, `total_users`, `active_users`, `task_queue_stats`, `episode_stats`, `recent_activity_count`
- `ActivityEntry` - Requires aliases: `user_email`, `user_name`, `action_type`, `resource_type`, `resource_id`, `ip_address`, `created_at`
- `RecentActivityResponse` - No aliases needed (already compatible)
- `QuickActionResponse` - Requires aliases: `task_id`
- `EpisodeTrendData` - No aliases needed
- `TaskBreakdownData` - No aliases needed
- `UserGrowthData` - Requires aliases: `new_users`, `total_users`

---

#### 2. Analytics Schemas

**File**: `backend/app/schemas/admin/analytics.py`
**Models to Update**: 8
**Estimated Effort**: 3 hours

**Example Conversion**:

**Before**:
```python
class ProviderCostBreakdown(BaseModel):
    provider: str
    request_count: int
    total_input_tokens: int
    total_output_tokens: int
    total_tokens: int
    total_cost: Decimal
    average_cost_per_request: Decimal
```

**After**:
```python
from pydantic import Field, ConfigDict

class ProviderCostBreakdown(BaseModel):
    """Cost breakdown for a single LLM provider."""

    provider: str = Field(..., description="Provider name (ollama/openai/anthropic)")
    request_count: int = Field(..., alias="requestCount", description="Number of requests")
    total_input_tokens: int = Field(..., alias="totalInputTokens", description="Total input tokens")
    total_output_tokens: int = Field(..., alias="totalOutputTokens", description="Total output tokens")
    total_tokens: int = Field(..., alias="totalTokens", description="Total tokens (input + output)")
    total_cost: Decimal = Field(..., alias="totalCost", description="Total cost in USD")
    average_cost_per_request: Decimal = Field(..., alias="averageCostPerRequest", description="Average cost per request")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        by_alias=True,
    )
```

**Models**:
- `ProviderCostBreakdown` - 6 fields with underscores
- `LLMCostsResponse` - 7 fields with underscores
- `EpisodeStatusCount` - 0 fields (already compatible)
- `EpisodeStatisticsResponse` - 5 fields with underscores
- `RSSSourceHealth` - 10 fields with underscores
- `RssHealthResponse` - 7 fields with underscores
- `UserGrowthDataPoint` - 0 fields (already compatible)
- `UserActivityResponse` - 10 fields with underscores

---

#### 3. Task Queue Schemas

**File**: `backend/app/schemas/admin/task_queue.py`
**Models to Update**: 10
**Estimated Effort**: 3 hours

**Note**: This file already has SOME aliases defined, but not comprehensively.

**Current (Partial Aliases)**:
```python
class TaskQueueResponse(BaseModel):
    id: int = Field(..., alias="task_id")              # ✅ Has alias
    task_type: str                                      # ❌ Missing alias
    status: str                                         # ✅ No alias needed
    progress_percent: int = Field(default=0, alias="progress_percentage")  # ❌ Wrong alias
    task_payload: dict[str, Any] | None = None         # ❌ Missing alias
    error_message: str | None = None                   # ❌ Missing alias
    retry_count: int = 0                                # ❌ Missing alias
    max_retries: int = 3                                # ❌ Missing alias
    created_date: datetime                              # ❌ Missing alias
```

**Required (Complete Aliases)**:
```python
from pydantic import Field, ConfigDict

class TaskQueueResponse(BaseModel):
    """Response schema for task queue item."""

    id: int = Field(..., alias="task_id", description="Task ID")
    task_type: str = Field(..., alias="taskType")
    status: str
    progress_percent: int = Field(default=0, alias="progressPercent")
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
        populate_by_name=True,  # Accept both task_id AND taskId
        by_alias=True,          # Serialize as camelCase
    )
```

**Models**:
- `TaskQueueBase` - 3 fields with underscores
- `TaskQueueResponse` - 10 fields with underscores
- `TaskQueueListResponse` - 2 fields with underscores
- `TaskQueueCancelRequest` - 0 fields (optional reason)
- `TaskQueueCancelResponse` - 3 fields with underscores
- `TaskQueueRetryRequest` - 0 fields
- `TaskQueueRetryResponse` - 3 fields with underscores
- `ScheduledTaskBase` - 3 fields with underscores
- `ScheduledTaskResponse` - 8 fields with underscores
- `ScheduledTaskListResponse` - 2 fields with underscores

---

#### 4. Audit & Security Schemas

**File**: `backend/app/schemas/admin/audit_security.py`
**Models to Update**: 7
**Estimated Effort**: 2 hours

**Example**:

**Before**:
```python
class AuditLogResponse(BaseModel):
    id: int
    user_id: int
    action_type: str
    resource_type: str
    resource_id: Optional[int]
    details: Optional[dict]
    ip_address: Optional[str]
    user_agent: Optional[str]
    created_at: datetime
```

**After**:
```python
from pydantic import Field, ConfigDict

class AuditLogResponse(BaseModel):
    """Audit log response schema."""

    id: int
    user_id: int = Field(..., alias="userId")
    action_type: str = Field(..., alias="actionType")
    resource_type: str = Field(..., alias="resourceType")
    resource_id: Optional[int] = Field(None, alias="resourceId")
    details: Optional[dict] = None
    ip_address: Optional[str] = Field(None, alias="ipAddress")
    user_agent: Optional[str] = Field(None, alias="userAgent")
    created_at: datetime = Field(..., alias="createdAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        by_alias=True,
    )
```

**Models**:
- `AuditLogUserInfo` - 3 fields with underscores
- `AuditLogResponse` - 8 fields with underscores
- `AuditLogListResponse` - 3 fields with underscores
- `AuditLogExportRequest` - 5 fields with underscores
- `SecurityEventResponse` - 9 fields with underscores
- `SecurityEventListResponse` - 3 fields with underscores
- `SecurityEventResolveRequest` - 0 fields

---

#### 5. Podcast Admin Schemas

**File**: `backend/app/schemas/admin/podcast_admin.py`
**Models to Update**: 5
**Estimated Effort**: 3 hours

**Models**:
- `PodcastAdminCreateRequest` - 12 fields with underscores
- `PodcastAdminUpdateRequest` - 12 fields with underscores
- `PodcastAdminResponse` - 12 fields with underscores
- `BulkOperationResponse` - 0-1 fields
- `BulkUpdateRequest` - 0 fields

---

#### 6. Episode Admin Schemas

**File**: `backend/app/schemas/admin/episodes.py`
**Models to Update**: 7
**Estimated Effort**: 2 hours

**Models**:
- `EpisodeResponse` - 8 fields with underscores
- `EpisodeCreateRequest` - 2 fields with underscores
- `EpisodeUpdateRequest` - 0 fields
- `StateTransitionRequest` - 1 field with underscore
- `StateTransitionResponse` - 2 fields with underscores
- `BulkDeleteRequest` - 1 field with underscore
- `BulkStateUpdateRequest` - 2 fields with underscores

---

### Priority 2: Supporting Schemas

#### 7. User, Caster, RSS Source Schemas

**Files**:
- `backend/app/schemas/user.py` - UserResponse, UserCreateRequest, UserUpdateRequest
- `backend/app/schemas/caster.py` - CasterResponse, CasterCreateRequest, CasterUpdateRequest
- `backend/app/schemas/rss.py` - RSSSourceResponse, RSSSourceCreate, RSSSourceUpdate

**Estimated Effort**: 3 hours

---

### Priority 3: Launch Processes Schemas

#### 8. Launch Processes

**File**: `backend/app/api/v1/admin/launch_processes.py` (inline schemas)
**Models to Update**: 8
**Estimated Effort**: 1 hour

**Models** (defined inline in file):
- `RSSFetchRequest` - 1 field with underscore
- `RSSFetchResponse` - 2 fields with underscores
- `ClassificationRequest` - 1 field with underscore
- `ClassificationResponse` - 2 fields with underscores
- `EpisodeGenerationRequest` - 1 field with underscore
- `EpisodeGenerationResponse` - 2 fields with underscores
- `RSSSourceInfo` - 3 fields with underscores
- `PodcastInfo` - 2 fields with underscores

---

## Implementation Checklist

### Phase 1: Setup and Testing Infrastructure (Day 1)

- [ ] Create test harness for dual-naming support
- [ ] Write integration tests for camelCase requests
- [ ] Write unit tests for Pydantic model serialization
- [ ] Document Field alias pattern in CLAUDE.md

**Test Example**:
```python
import pytest
from app.schemas.admin.task_queue import TaskQueueResponse
from datetime import datetime

def test_task_queue_response_camelcase_input():
    """Test that camelCase input is accepted."""
    data = {
        "taskId": 123,
        "taskType": "rss_fetch_single",
        "status": "pending",
        "progressPercent": 50,
        "createdDate": datetime.now().isoformat(),
    }

    response = TaskQueueResponse(**data)
    assert response.task_id == 123  # Internal field (snake_case)
    assert response.task_type == "rss_fetch_single"
    assert response.progress_percent == 50

def test_task_queue_response_snakecase_input():
    """Test that snake_case input is still accepted (backward compatibility)."""
    data = {
        "task_id": 123,
        "task_type": "rss_fetch_single",
        "status": "pending",
        "progress_percent": 50,
        "created_date": datetime.now().isoformat(),
    }

    response = TaskQueueResponse(**data)
    assert response.task_id == 123

def test_task_queue_response_camelcase_output():
    """Test that output is serialized as camelCase."""
    response = TaskQueueResponse(
        task_id=123,
        task_type="rss_fetch_single",
        status="pending",
        progress_percent=50,
        created_date=datetime.now(),
    )

    json_output = response.model_dump(by_alias=True)

    assert "taskId" in json_output  # ✅ camelCase in output
    assert "task_id" not in json_output  # ❌ snake_case NOT in output
```

---

### Phase 2: Core Schemas (Days 2-4)

Priority order (implement and test one file at a time):

- [ ] Day 2: `backend/app/schemas/admin/dashboard.py` (4 models)
- [ ] Day 2: `backend/app/schemas/admin/task_queue.py` (10 models)
- [ ] Day 3: `backend/app/schemas/admin/analytics.py` (8 models)
- [ ] Day 4: `backend/app/schemas/admin/audit_security.py` (7 models)

**Per-Model Checklist**:
- [ ] Add Field(..., alias="camelCase") for all snake_case fields
- [ ] Add ConfigDict(from_attributes=True, populate_by_name=True, by_alias=True)
- [ ] Write unit tests for model (camelCase input, snake_case input, camelCase output)
- [ ] Update API endpoint to serialize with by_alias=True
- [ ] Run integration tests
- [ ] Update contract if needed

---

### Phase 3: Resource Schemas (Days 5-7)

- [ ] Day 5: `backend/app/schemas/admin/podcast_admin.py` (5 models)
- [ ] Day 6: `backend/app/schemas/admin/episodes.py` (7 models)
- [ ] Day 6: `backend/app/api/v1/admin/launch_processes.py` (8 inline models)
- [ ] Day 7: `backend/app/schemas/user.py`, `caster.py`, `rss.py` (9 models)

---

### Phase 4: API Endpoint Updates (Days 8-9)

Update all API endpoint return statements to use `by_alias=True`:

**Before**:
```python
@router.get("/api/v1/admin/task-queue/{task_id}")
async def get_task(task_id: int, session: AsyncSession = Depends(get_db)):
    task = await session.get(TaskQueue, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return TaskQueueResponse.model_validate(task)  # ❌ Uses model_dump() with by_alias=False by default
```

**After**:
```python
@router.get("/api/v1/admin/task-queue/{task_id}")
async def get_task(task_id: int, session: AsyncSession = Depends(get_db)):
    task = await session.get(TaskQueue, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    response = TaskQueueResponse.model_validate(task)
    return response.model_dump(by_alias=True)  # ✅ Serialize with camelCase aliases
```

**OR** (preferred - use FastAPI response_model):
```python
@router.get("/api/v1/admin/task-queue/{task_id}", response_model=TaskQueueResponse)
async def get_task(task_id: int, session: AsyncSession = Depends(get_db)):
    task = await session.get(TaskQueue, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return TaskQueueResponse.model_validate(task)  # ✅ FastAPI handles by_alias via response_model
```

**Files to Update**:
- [ ] `backend/app/api/v1/admin/dashboard.py`
- [ ] `backend/app/api/v1/admin/analytics.py`
- [ ] `backend/app/api/v1/admin/task_queue.py`
- [ ] `backend/app/api/v1/admin/audit_security.py`
- [ ] `backend/app/api/v1/admin/launch_processes.py`
- [ ] `backend/app/api/v1/admin/podcasts.py`
- [ ] `backend/app/api/v1/admin/episodes.py`
- [ ] `backend/app/api/v1/admin/users.py`
- [ ] `backend/app/api/v1/admin/casters.py`
- [ ] `backend/app/api/v1/admin/rss_sources.py`

---

### Phase 5: Integration Testing (Day 10)

- [ ] Run full test suite
- [ ] Test all admin endpoints with camelCase requests
- [ ] Test all admin endpoints with snake_case requests (backward compatibility)
- [ ] Verify all responses use camelCase
- [ ] Update contract if any discrepancies found
- [ ] Run openapi-spec-validator
- [ ] Generate TypeScript types from contract
- [ ] Test frontend with generated types

---

## Estimated Total Effort

| Phase | Duration | Description |
|-------|----------|-------------|
| Phase 1 | 1 day | Setup and testing infrastructure |
| Phase 2 | 3 days | Core schemas (dashboard, task queue, analytics, audit) |
| Phase 3 | 3 days | Resource schemas (podcasts, episodes, users, casters, rss) |
| Phase 4 | 2 days | API endpoint return statement updates |
| Phase 5 | 1 day | Integration testing and validation |
| **Total** | **10 days** | **~40-60 hours for complete migration** |

---

## Risks and Mitigation

### Risk 1: Field Mapping Errors

**Risk**: Incorrect alias definitions leading to field not found errors

**Mitigation**:
- [ ] Comprehensive unit tests for each model
- [ ] Integration tests for each endpoint
- [ ] Type generation validation (TypeScript types should compile)
- [ ] Manual testing of critical workflows

---

### Risk 2: Backward Compatibility

**Risk**: Breaking existing clients that use snake_case

**Mitigation**:
- [ ] `populate_by_name=True` ensures both naming conventions work
- [ ] Keep snake_case internal field names for ORM compatibility
- [ ] Test both camelCase AND snake_case requests
- [ ] Document dual-naming support in API docs

---

### Risk 3: Performance Impact

**Risk**: Field alias resolution adds overhead

**Mitigation**:
- [ ] Pydantic v2 has optimized Field alias handling
- [ ] Benchmark critical endpoints before/after
- [ ] Profile response serialization time
- [ ] Expected impact: <5ms per response (negligible)

---

### Risk 4: Database Field Name Confusion

**Risk**: Developers confusing camelCase (API) with snake_case (database)

**Mitigation**:
- [ ] Clear documentation in CLAUDE.md
- [ ] Code review checklist item
- [ ] Naming convention: Use snake_case in Python code, camelCase in JSON
- [ ] Type hints enforce correct usage

---

## Success Criteria

- [ ] All Pydantic models have Field aliases for snake_case fields
- [ ] All models have ConfigDict with populate_by_name=True and by_alias=True
- [ ] All API endpoints return camelCase JSON
- [ ] All API endpoints accept both camelCase AND snake_case
- [ ] Test coverage: 100% of updated models
- [ ] OpenAPI contract validates
- [ ] Generated TypeScript types compile without errors
- [ ] Frontend can use generated types without modifications
- [ ] No breaking changes for existing clients (backward compatible)

---

## Rollout Plan

### Development Environment
1. Implement changes on feature branch
2. Run all tests
3. Deploy to dev environment
4. Test with Postman/curl using camelCase
5. Test with Postman/curl using snake_case
6. Generate TypeScript types
7. Update frontend to use generated types
8. Run E2E tests

### Staging Environment
1. Deploy to staging
2. Run smoke tests
3. Performance benchmarking
4. Manual testing by QA team
5. Frontend testing with generated types

### Production Environment
1. Feature flag: `enable_camelcase_api` (default: false)
2. Gradual rollout:
   - Week 1: 10% of traffic
   - Week 2: 50% of traffic
   - Week 3: 100% of traffic
3. Monitor error rates and performance
4. Rollback plan: Disable feature flag

---

## Conclusion

Migrating to camelCase API requires systematic updates to ~50+ Pydantic models across 8 schema files and 10 API endpoint files. The use of Pydantic Field aliases and ConfigDict ensures backward compatibility while providing a clean camelCase JSON API.

**Recommended**: Only proceed with this migration if the team commits to maintaining the camelCase contract long-term and the frontend team is prepared to use generated TypeScript types.

**Alternative**: Keep snake_case in the contract to match current implementation (see frontend-mismatches.md for details).

---

## Next Steps

1. Review this plan with team
2. Make architectural decision (snake_case vs camelCase)
3. If camelCase approved:
   - [ ] Create feature branch
   - [ ] Begin Phase 1 (testing infrastructure)
   - [ ] Follow implementation checklist
4. If snake_case chosen:
   - [ ] Update contract to snake_case
   - [ ] Generate TypeScript types
   - [ ] Skip this entire backend migration

---

**Document Status**: READY FOR REVIEW
**Version**: 1.0
**Maintainer**: Backend Team
