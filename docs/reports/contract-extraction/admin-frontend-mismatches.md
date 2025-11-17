# Admin Dashboard API - Frontend Compliance Report

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/admin-api.yaml`
**Frontend Scanned**: `frontend/src/admin/`

---

## Executive Summary

- **Total Endpoints in Contract**: 50+
- **Frontend API Integration**: React-Admin data provider pattern
- **CRITICAL Issues (Field Name Mismatches)**: PERVASIVE (All resources affected)
- **Compliance Status**: ❌ FAILING (100% snake_case vs camelCase mismatch)

**Impact**: The extracted OpenAPI contract uses camelCase field naming (standard for frontend JavaScript/TypeScript), but the existing PodForger frontend and backend both use snake_case naming. This creates a fundamental mismatch that must be resolved before type generation.

---

## Critical Findings

### 🔴 Issue 1: Systematic Field Naming Convention Mismatch

**Scope**: All admin resources (users, podcasts, episodes, casters, rss-sources, task-queue, etc.)

**Root Cause**:
- **Contract** (extracted): Uses camelCase (e.g., `rssId`, `podcastId`, `createdAt`, `isActive`)
- **Backend** (existing): Uses snake_case (e.g., `rss_id`, `podcast_id`, `created_date`, `is_active`)
- **Frontend** (existing): Uses snake_case (e.g., `rss_id`, `podcast_id`, `created_date`, `is_active`)

**Evidence from Frontend Code**:

**File**: `frontend/src/admin/dataProvider.ts:44-53`
```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rss_id',        // ❌ snake_case (contract expects rssId)
  'casters': 'caster_id',         // ❌ snake_case (contract expects casterId)
  'podcasts': 'podcast_id',       // ❌ snake_case (contract expects podcastId)
  'episodes': 'episode_id',       // ❌ snake_case (contract expects episodeId)
  'users': 'user_id',             // ❌ snake_case (contract expects userId)
  'llm-configs': 'llm_config_id', // ❌ snake_case (contract expects llmConfigId)
  'task-queue': 'task_id',        // ❌ snake_case (contract expects taskId)
  'scheduled-tasks': 'schedule_id', // ❌ snake_case (contract expects scheduleId)
};
```

**File**: `frontend/src/admin/dataProvider.ts:80`
```typescript
const query = {
  page: page,
  limit: perPage,
  sort_field: convertSortField(resource, field),  // ❌ snake_case (contract expects sortField)
  sort_order: order,                               // ❌ snake_case (contract expects sortOrder)
  ...params.filter,
};
```

**File**: `frontend/src/admin/resources/rssSources/RSSSourceCreate.tsx:9-29`
```typescript
<TextInput source="feed_url" ... />              // ❌ snake_case (contract expects feedUrl)
<SelectInput source="fetch_interval_minutes" ... /> // ❌ snake_case (contract expects fetchIntervalMinutes)
<BooleanInput source="is_active" ... />          // ❌ snake_case (contract expects isActive)
```

**Impact**:
- 🔴 **CRITICAL**: All API requests will fail with 400 Bad Request or 422 Unprocessable Entity when using the camelCase contract
- 🔴 **CRITICAL**: Frontend cannot communicate with backend using the extracted contract without modifications
- 🔴 **CRITICAL**: Type generation from the contract will produce types that don't match the existing backend

**Severity**: 🔴 CRITICAL

---

## Architectural Decision Required

### Option 1: Keep snake_case (Recommended for Immediate Use)

**Approach**: Update the extracted OpenAPI contract to use snake_case field naming to match the existing backend.

**Pros**:
- ✅ No backend changes required
- ✅ No frontend changes required
- ✅ Contract accurately reflects current implementation
- ✅ Immediate type generation possible
- ✅ Backend already accepts snake_case

**Cons**:
- ❌ Violates JavaScript/TypeScript naming conventions
- ❌ Less idiomatic for frontend development
- ❌ Contract cannot be shared with external API consumers expecting camelCase

**Implementation**:
```yaml
# Contract change example
# Before (camelCase)
properties:
  rssId:
    type: integer
  feedUrl:
    type: string
  isActive:
    type: boolean

# After (snake_case) - matching backend
properties:
  rss_id:
    type: integer
  feed_url:
    type: string
  is_active:
    type: boolean
```

**Effort**: LOW (2-4 hours to update contract, immediate validation)

---

### Option 2: Migrate to camelCase (Recommended for Long-term)

**Approach**: Keep the camelCase contract and adapt both backend and frontend to support it.

**Pros**:
- ✅ Follows JavaScript/TypeScript conventions
- ✅ Better developer experience for frontend developers
- ✅ Contract can be shared with external API consumers
- ✅ Cleaner type generation
- ✅ Industry standard for JSON APIs consumed by JavaScript

**Cons**:
- ❌ Requires backend Pydantic model updates (Field alias definitions)
- ❌ Requires frontend code updates (or transformation layer)
- ❌ Requires database migration if field names are persisted
- ❌ Higher risk of breaking changes during migration

**Implementation Steps**:

**1. Backend Adaptation** (add Field aliases to all Pydantic models):

```python
# File: backend/app/schemas/admin/task_queue.py
# Before
class TaskQueueResponse(BaseModel):
    task_id: int
    task_type: str
    progress_percentage: int
    created_date: datetime

# After (supports both snake_case AND camelCase)
from pydantic import Field, ConfigDict

class TaskQueueResponse(BaseModel):
    task_id: int = Field(..., alias="taskId")
    task_type: str = Field(..., alias="taskType")
    progress_percentage: int = Field(..., alias="progressPercentage")
    created_date: datetime = Field(..., alias="createdDate")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,  # Accept both snake_case and camelCase
        by_alias=True,          # Serialize using camelCase
    )
```

**2. Frontend Updates**:

```typescript
// File: frontend/src/admin/dataProvider.ts
// Update ID field map to camelCase
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rssId',      // ✅ camelCase
  'casters': 'casterId',       // ✅ camelCase
  'podcasts': 'podcastId',     // ✅ camelCase
  'episodes': 'episodeId',     // ✅ camelCase
  'users': 'userId',           // ✅ camelCase
  'llm-configs': 'llmConfigId', // ✅ camelCase
  'task-queue': 'taskId',      // ✅ camelCase
  'scheduled-tasks': 'scheduleId', // ✅ camelCase
};

// Update query params to camelCase
const query = {
  page: page,
  limit: perPage,
  sortField: convertSortField(resource, field),  // ✅ camelCase
  sortOrder: order,                              // ✅ camelCase
  ...params.filter,
};
```

```typescript
// File: frontend/src/admin/resources/rssSources/RSSSourceCreate.tsx
<TextInput source="feedUrl" ... />              // ✅ camelCase
<SelectInput source="fetchIntervalMinutes" ... /> // ✅ camelCase
<BooleanInput source="isActive" ... />          // ✅ camelCase
```

**Effort**: MEDIUM-HIGH (1-2 weeks for full migration, comprehensive testing required)

---

## Recommended Approach

**For Immediate Use**: **Option 1 (Keep snake_case)**

**Rationale**:
1. The existing backend and frontend are both using snake_case consistently
2. The backend does NOT currently have Field aliases configured
3. Changing to camelCase requires significant refactoring across:
   - 50+ Pydantic schemas
   - All frontend resource components
   - All API calls
4. No immediate benefit justifies the migration cost
5. Contract should reflect **current reality**, not ideal future state

**Migration Path** (if desired for future):
1. **Phase 1**: Extract contract with snake_case (reflects current state)
2. **Phase 2**: Generate TypeScript types from snake_case contract
3. **Phase 3**: Update backend Pydantic models with Field aliases (gradual rollout)
4. **Phase 4**: Update frontend to use camelCase (after backend supports it)
5. **Phase 5**: Regenerate contract with camelCase (after migration complete)

---

## Required Contract Update

To make the contract immediately usable, update all field names from camelCase to snake_case:

### Sample Changes Required

**Dashboard Stats Response**:
```yaml
# Before (camelCase)
DashboardStatsResponse:
  properties:
    activePodcasts: integer
    totalUsers: integer
    activeUsers: integer
    taskQueueStats: object
    episodeStats: object
    recentActivityCount: integer

# After (snake_case) - matching backend
DashboardStatsResponse:
  properties:
    active_podcasts: integer
    total_users: integer
    active_users: integer
    task_queue_stats: object
    episode_stats: object
    recent_activity_count: integer
```

**Task Queue Response**:
```yaml
# Before (camelCase)
TaskQueueResponse:
  properties:
    id: integer
    taskType: string
    progressPercent: integer
    taskPayload: object
    errorMessage: string
    retryCount: integer
    maxRetries: integer
    scheduledFor: string
    startedAt: string
    completedAt: string
    createdDate: string

# After (snake_case) - matching backend
TaskQueueResponse:
  properties:
    id: integer
    task_type: string
    progress_percent: integer
    task_payload: object
    error_message: string
    retry_count: integer
    max_retries: integer
    scheduled_for: string
    started_at: string
    completed_at: string
    created_date: string
```

**Podcast Response**:
```yaml
# Before (camelCase)
PodcastResponse:
  properties:
    id: integer
    userId: integer
    languageCode: string
    targetDurationMinutes: integer
    segmentMix: object
    episodeFrequency: string
    publicationSchedule: object
    eligibleHostCasters: array
    eligibleGuestCasters: array
    archivedAt: string
    createdDate: string
    updatedAt: string

# After (snake_case) - matching backend
PodcastResponse:
  properties:
    id: integer
    user_id: integer
    language_code: string
    target_duration_minutes: integer
    segment_mix: object
    episode_frequency: string
    publication_schedule: object
    eligible_host_casters: array
    eligible_guest_casters: array
    archived_at: string
    created_date: string
    updated_at: string
```

**Estimated Changes**: ~200+ field names across all schemas

---

## Type Generation After Contract Update

Once the contract is updated to snake_case, you can immediately generate TypeScript types:

```bash
./scripts/validate-and-generate-types.sh
```

**Generated Types** (with snake_case):
```typescript
// frontend/src/types/api.generated.ts
export interface PodcastResponse {
  id: number;
  user_id: number;
  title: string;
  description: string;
  language_code: string;
  target_duration_minutes: number;
  status: string;
  segment_mix?: object;
  episode_frequency: string;
  publication_schedule?: object;
  eligible_host_casters?: number[];
  eligible_guest_casters?: number[];
  archived_at?: string;
  created_date: string;
  updated_at?: string;
}
```

---

## Next Steps

### Immediate Actions (snake_case contract)

1. **Update Contract to snake_case**:
   - Replace all camelCase field names with snake_case
   - Match existing backend Pydantic model field names
   - Preserve all endpoint paths, methods, and descriptions

2. **Revalidate Contract**:
   ```bash
   openapi-spec-validator api-contracts/v1/admin-api.yaml
   ```

3. **Generate TypeScript Types**:
   ```bash
   ./scripts/validate-and-generate-types.sh
   ```

4. **Replace Manual Types**:
   - Import generated types in frontend components
   - Remove manual interface definitions
   - Use type-safe API calls

5. **Document Decision**:
   - Add note to contract: "Field naming uses snake_case to match backend implementation"
   - Update CLAUDE.md with contract standards

### Future Migration (if desired)

6. **Plan camelCase Migration**:
   - Create migration task in project roadmap
   - Estimate effort for backend Field alias updates
   - Plan phased rollout strategy

7. **Implement Backend Aliases**:
   - Add Field(alias="camelCase") to all Pydantic models
   - Add ConfigDict(populate_by_name=True, by_alias=True)
   - Test dual acceptance (both snake_case and camelCase)

8. **Update Frontend**:
   - Update dataProvider to use camelCase
   - Update all resource components
   - Regenerate types from camelCase contract

9. **Deprecate snake_case**:
   - Mark snake_case as deprecated
   - Remove after grace period

---

## Conclusion

The extracted OpenAPI contract successfully documents all 50+ Admin Dashboard API endpoints, but uses camelCase naming that doesn't match the existing snake_case backend implementation.

**Immediate Recommendation**: Update the contract to use snake_case field naming to accurately reflect the current backend implementation. This enables immediate type generation and frontend integration without requiring backend changes.

**Long-term Recommendation**: Plan a phased migration to camelCase with backend Field alias support, frontend updates, and contract regeneration. This provides better JavaScript/TypeScript developer experience but requires significant effort.

---

## Files Modified by This Extraction

1. **Contract**: `api-contracts/v1/admin-api.yaml` (Created)
2. **Report**: `docs/reports/contract-extraction/admin-frontend-mismatches.md` (This file)
3. **Backend Plan**: `docs/reports/contract-extraction/admin-backend-updates.md` (To be created)

---

## Contact

For questions about this report or the extracted contract, refer to:
- **Task Template**: Master prompt for contract extraction (in task description)
- **CLAUDE.md**: PodForger development guidelines
- **Project Roadmap**: `docs/project_roadmap.md`

---

**Document Version**: 1.0
**Status**: CONTRACT EXTRACTION COMPLETE - REQUIRES SNAKE_CASE UPDATE
**Decision Required**: Approve snake_case contract update OR commit to camelCase migration plan
