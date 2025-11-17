# AI Agent Prompt: Update Frontend for Admin API Contract Compliance

**Contract**: `api-contracts/v1/admin-api.yaml`
**Generated Types**: `frontend/src/types/api/admin.generated.ts`
**Task**: Fix all snake_case field name mismatches and use generated types
**Standard**: OpenAPI contract uses camelCase, frontend must match

---

## Objective

Update the frontend code to use camelCase field names (as defined in the OpenAPI contract) and replace all manual type definitions with auto-generated types from the contract.

**Key Requirements**:
- ✅ Import and use generated types from `@/types/api/admin.generated`
- ✅ Replace all `snake_case` field names with `camelCase`
- ✅ Remove manual type definitions (use generated types)
- ✅ Update all API calls to use correct field names
- ✅ Update React-Admin source attributes across all admin resources
- ✅ Maintain all existing functionality

---

## Generated Types Location

After running the type generation script, types are available at:
```typescript
import {
  // Dashboard types
  DashboardStatsResponse,
  TaskQueueStats,
  EpisodeStats,
  ActivityEntry,
  RecentActivityResponse,
  QuickActionResponse,
  EpisodeTrendData,
  TaskBreakdownData,
  UserGrowthData,

  // Analytics types
  ProviderCostBreakdown,
  LLMCostsResponse,
  EpisodeStatusCount,
  EpisodeStatisticsResponse,
  RSSSourceHealth,
  RssHealthResponse,
  UserGrowthDataPoint,
  UserActivityResponse,

  // Task Queue types
  TaskQueueResponse,
  TaskQueueListResponse,
  TaskQueueCancelRequest,
  TaskQueueRetryRequest,
  ScheduledTaskResponse,
  ScheduledTaskListResponse,

  // Audit & Security types
  AuditLogResponse,
  AuditLogListResponse,
  SecurityEventResponse,
  SecurityEventListResponse,

  // Launch Process types
  RSSFetchRequest,
  RSSFetchResponse,
  ClassificationRequest,
  EpisodeGenerationRequest,
  RSSSourceInfo,
  PodcastInfo,

  // Resource Admin types
  PodcastAdminCreateRequest,
  PodcastAdminUpdateRequest,
  EpisodeCreateRequest,
  StateTransitionRequest,
  BulkDeleteRequest,

  // Error types
  ErrorResponse
} from '@/types/api/admin.generated';
```

---

## Files to Update

### Summary
- **1 dataProvider file** (query parameters and ID mapping)
- **Multiple admin resource files** (dashboard, analytics, task-queue, audit, etc.)
- **Total changes**: ~100+ field name conversions

---

## File 1: `frontend/src/admin/dataProvider.ts`

**Issues**:
- Lines 44-53: snake_case ID field mapping
- Lines 80-81: snake_case query parameters

### Issue 1.1: ID Field Mapping

**Current Code** (lines 44-53):
```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rss_id',        // ❌ WRONG
  'casters': 'caster_id',         // ❌ WRONG
  'podcasts': 'podcast_id',       // ❌ WRONG
  'episodes': 'episode_id',       // ❌ WRONG
  'users': 'user_id',             // ❌ WRONG
  'llm-configs': 'llm_config_id', // ❌ WRONG
  'task-queue': 'task_id',        // ❌ WRONG
  'scheduled-tasks': 'schedule_id', // ❌ WRONG
};
```

**Required Fix**:
```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'id',        // ✅ CORRECT (contract uses id)
  'casters': 'id',            // ✅ CORRECT
  'podcasts': 'id',           // ✅ CORRECT
  'episodes': 'id',           // ✅ CORRECT
  'users': 'id',              // ✅ CORRECT
  'llm-configs': 'id',        // ✅ CORRECT
  'task-queue': 'id',         // ✅ CORRECT
  'scheduled-tasks': 'id',    // ✅ CORRECT
};
```

**Note**: The admin API contract uses `id` as the primary key field for all resources, not resource-specific IDs like `podcastId`, `episodeId`, etc.

### Issue 1.2: Query Parameters

**Current Code** (lines 80-81):
```typescript
const query = {
  page: page,
  limit: perPage,
  sort_field: convertSortField(resource, field),  // ❌ WRONG
  sort_order: order,                              // ❌ WRONG
  ...params.filter,
};
```

**Required Fix**:
```typescript
const query = {
  page: page,
  limit: perPage,
  sortField: convertSortField(resource, field),  // ✅ CORRECT
  sortOrder: order,                              // ✅ CORRECT
  ...params.filter,
};
```

**Changes**:
- `sort_field` → `sortField`
- `sort_order` → `sortOrder`

---

## File 2: Dashboard Components

The admin dashboard has multiple views that need updates.

### File 2.1: `frontend/src/admin/pages/Dashboard.tsx`

**Issues**: Any inline field references need camelCase

**Example Manual Type Definition to Remove**:
```typescript
// ❌ REMOVE manual interface
interface DashboardStats {
  active_podcasts: number;
  total_users: number;
  // ... etc
}

// ✅ USE generated type
import { DashboardStatsResponse } from '@/types/api/admin.generated';
```

**Example Field Access Updates**:
```typescript
// ❌ WRONG
<StatCard title="Active Podcasts" value={stats.active_podcasts} />
<StatCard title="Total Users" value={stats.total_users} />
<StatCard title="Active Users" value={stats.active_users} />

// ✅ CORRECT
<StatCard title="Active Podcasts" value={stats.activePodcasts} />
<StatCard title="Total Users" value={stats.totalUsers} />
<StatCard title="Active Users" value={stats.activeUsers} />
```

**Activity Feed Updates**:
```typescript
// ❌ WRONG
{activities.map((activity: any) => (
  <div key={activity.id}>
    <span>{activity.user_email}</span>
    <span>{activity.action_type}</span>
    <span>{activity.resource_type}</span>
    <span>{activity.created_at}</span>
  </div>
))}

// ✅ CORRECT
import { ActivityEntry } from '@/types/api/admin.generated';

{activities.map((activity: ActivityEntry) => (
  <div key={activity.id}>
    <span>{activity.userEmail}</span>
    <span>{activity.actionType}</span>
    <span>{activity.resourceType}</span>
    <span>{activity.createdAt}</span>
  </div>
))}
```

---

## File 3: Analytics Components

### File 3.1: `frontend/src/admin/pages/Analytics.tsx` (if exists)

**LLM Costs Display**:
```typescript
// ❌ WRONG
import type { LLMCosts } from '../types';

interface ProviderCost {
  request_count: number;
  total_cost: number;
  average_cost_per_request: number;
}

// ✅ CORRECT
import { LLMCostsResponse, ProviderCostBreakdown } from '@/types/api/admin.generated';

// Usage
const renderProviderCosts = (provider: ProviderCostBreakdown) => (
  <div>
    <span>Requests: {provider.requestCount}</span>
    <span>Total Cost: ${provider.totalCost}</span>
    <span>Avg Cost: ${provider.averageCostPerRequest}</span>
    <span>Input Tokens: {provider.totalInputTokens}</span>
    <span>Output Tokens: {provider.totalOutputTokens}</span>
  </div>
);
```

**Episode Statistics Display**:
```typescript
// ❌ WRONG
<div>
  <p>Total: {stats.total_episodes}</p>
  <p>Success Rate: {stats.success_rate}%</p>
  <p>Avg Time: {stats.average_generation_time_minutes} min</p>
</div>

// ✅ CORRECT
import { EpisodeStatisticsResponse } from '@/types/api/admin.generated';

<div>
  <p>Total: {stats.totalEpisodes}</p>
  <p>Success Rate: {stats.successRate}%</p>
  <p>Avg Time: {stats.averageGenerationTimeMinutes} min</p>
</div>
```

**RSS Health Display**:
```typescript
// ❌ WRONG
{sources.map((source: any) => (
  <div key={source.source_id}>
    <h3>{source.source_name}</h3>
    <p>URL: {source.source_url}</p>
    <p>Stale: {source.is_stale ? 'Yes' : 'No'}</p>
    <p>Success Rate: {source.fetch_success_rate}%</p>
    <p>Total Articles: {source.total_articles_fetched}</p>
    <p>Last Fetch: {source.last_fetch}</p>
  </div>
))}

// ✅ CORRECT
import { RSSSourceHealth } from '@/types/api/admin.generated';

{sources.map((source: RSSSourceHealth) => (
  <div key={source.sourceId}>
    <h3>{source.sourceName}</h3>
    <p>URL: {source.sourceUrl}</p>
    <p>Stale: {source.isStale ? 'Yes' : 'No'}</p>
    <p>Success Rate: {source.fetchSuccessRate}%</p>
    <p>Total Articles: {source.totalArticlesFetched}</p>
    <p>Last Fetch: {source.lastFetch}</p>
  </div>
))}
```

---

## File 4: Task Queue Components

### File 4.1: `frontend/src/admin/pages/TaskQueue.tsx` (if exists)

**Task List Display**:
```typescript
// ❌ WRONG
{tasks.map((task: any) => (
  <div key={task.id}>
    <span>Type: {task.task_type}</span>
    <span>Status: {task.status}</span>
    <span>Progress: {task.progress_percent}%</span>
    <span>Created: {task.created_date}</span>
    <span>Started: {task.started_at}</span>
    <span>Completed: {task.completed_at}</span>
    <span>Retries: {task.retry_count}/{task.max_retries}</span>
    {task.error_message && <p>Error: {task.error_message}</p>}
  </div>
))}

// ✅ CORRECT
import { TaskQueueResponse } from '@/types/api/admin.generated';

{tasks.map((task: TaskQueueResponse) => (
  <div key={task.id}>
    <span>Type: {task.taskType}</span>
    <span>Status: {task.status}</span>
    <span>Progress: {task.progressPercent}%</span>
    <span>Created: {task.createdDate}</span>
    <span>Started: {task.startedAt}</span>
    <span>Completed: {task.completedAt}</span>
    <span>Retries: {task.retryCount}/{task.maxRetries}</span>
    {task.errorMessage && <p>Error: {task.errorMessage}</p>}
  </div>
))}
```

**Scheduled Tasks Display**:
```typescript
// ❌ WRONG
{scheduledTasks.map((task: any) => (
  <div key={task.id}>
    <span>Type: {task.task_type}</span>
    <span>Cron: {task.cron_expression}</span>
    <span>Active: {task.is_active ? 'Yes' : 'No'}</span>
    <span>Next Run: {task.next_run_at}</span>
    <span>Last Run: {task.last_run_at}</span>
    <span>Run Count: {task.run_count}</span>
  </div>
))}

// ✅ CORRECT
import { ScheduledTaskResponse } from '@/types/api/admin.generated';

{scheduledTasks.map((task: ScheduledTaskResponse) => (
  <div key={task.id}>
    <span>Type: {task.taskType}</span>
    <span>Cron: {task.cronExpression}</span>
    <span>Active: {task.isActive ? 'Yes' : 'No'}</span>
    <span>Next Run: {task.nextRunAt}</span>
    <span>Last Run: {task.lastRunAt}</span>
    <span>Run Count: {task.runCount}</span>
  </div>
))}
```

**Task Actions (Cancel, Retry)**:
```typescript
// ❌ WRONG
const cancelTask = async (taskId: number) => {
  const response = await fetch(`/api/v1/admin/task-queue/${taskId}/cancel`, {
    method: 'POST',
  });
  const data = await response.json();
  console.log('Cancelled:', data.task_id, 'Previous:', data.previous_status);
};

// ✅ CORRECT
import { TaskQueueCancelResponse } from '@/types/api/admin.generated';

const cancelTask = async (taskId: number) => {
  const response = await fetch(`/api/v1/admin/task-queue/${taskId}/cancel`, {
    method: 'POST',
  });
  const data: TaskQueueCancelResponse = await response.json();
  console.log('Cancelled:', data.taskId, 'Previous:', data.previousStatus);
};
```

---

## File 5: Audit & Security Components

### File 5.1: `frontend/src/admin/pages/AuditLogs.tsx` (if exists)

**Audit Log Display**:
```typescript
// ❌ WRONG
{logs.map((log: any) => (
  <div key={log.id}>
    <span>User: {log.user?.email}</span>
    <span>Action: {log.action_type}</span>
    <span>Resource: {log.resource_type}</span>
    <span>Resource ID: {log.resource_id}</span>
    <span>IP: {log.ip_address}</span>
    <span>Time: {log.created_at}</span>
  </div>
))}

// ✅ CORRECT
import { AuditLogResponse } from '@/types/api/admin.generated';

{logs.map((log: AuditLogResponse) => (
  <div key={log.id}>
    <span>User: {log.user?.email}</span>
    <span>Action: {log.actionType}</span>
    <span>Resource: {log.resourceType}</span>
    <span>Resource ID: {log.resourceId}</span>
    <span>IP: {log.ipAddress}</span>
    <span>Time: {log.createdAt}</span>
  </div>
))}
```

**Security Events Display**:
```typescript
// ❌ WRONG
{events.map((event: any) => (
  <div key={event.id}>
    <span>Type: {event.event_type}</span>
    <span>Severity: {event.severity}</span>
    <span>User: {event.user?.email}</span>
    <span>IP: {event.ip_address}</span>
    <span>Resolved: {event.resolved ? 'Yes' : 'No'}</span>
    {event.resolved && <span>Resolved By: {event.resolved_by?.email}</span>}
    {event.resolved && <span>Resolved At: {event.resolved_at}</span>}
  </div>
))}

// ✅ CORRECT
import { SecurityEventResponse } from '@/types/api/admin.generated';

{events.map((event: SecurityEventResponse) => (
  <div key={event.id}>
    <span>Type: {event.eventType}</span>
    <span>Severity: {event.severity}</span>
    <span>User: {event.user?.email}</span>
    <span>IP: {event.ipAddress}</span>
    <span>Resolved: {event.resolved ? 'Yes' : 'No'}</span>
    {event.resolved && <span>Resolved By: {event.resolvedBy?.email}</span>}
    {event.resolved && <span>Resolved At: {event.resolvedAt}</span>}
  </div>
))}
```

---

## File 6: Launch Process Components

### File 6.1: `frontend/src/admin/pages/LaunchProcesses.tsx` (if exists)

**RSS Fetch Form**:
```typescript
// ❌ WRONG
const handleRSSFetch = async (sourceIds?: number[]) => {
  const response = await fetch('/api/v1/admin/launch/rss-fetch', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ source_ids: sourceIds }),  // ❌ snake_case
  });
  const data = await response.json();
  console.log('Fetched:', data.source_count, 'Task IDs:', data.task_ids);  // ❌ snake_case
};

// ✅ CORRECT
import { RSSFetchRequest, RSSFetchResponse } from '@/types/api/admin.generated';

const handleRSSFetch = async (sourceIds?: number[]) => {
  const body: RSSFetchRequest = { sourceIds };  // ✅ camelCase

  const response = await fetch('/api/v1/admin/launch/rss-fetch', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  const data: RSSFetchResponse = await response.json();
  console.log('Fetched:', data.sourceCount, 'Task IDs:', data.taskIds);  // ✅ camelCase
};
```

**Classification Form**:
```typescript
// ❌ WRONG
const handleClassification = async (podcastId: number) => {
  const response = await fetch('/api/v1/admin/launch/classify', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ podcast_id: podcastId }),  // ❌ snake_case
  });
  const data = await response.json();
  console.log('Task:', data.task_id, 'Podcast:', data.podcast_id);  // ❌ snake_case
};

// ✅ CORRECT
import { ClassificationRequest, ClassificationResponse } from '@/types/api/admin.generated';

const handleClassification = async (podcastId: number) => {
  const body: ClassificationRequest = { podcastId, limit: 100 };  // ✅ camelCase

  const response = await fetch('/api/v1/admin/launch/classify', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  const data: ClassificationResponse = await response.json();
  console.log('Task:', data.taskId, 'Podcast:', data.podcastId);  // ✅ camelCase
};
```

**Episode Generation Form**:
```typescript
// ❌ WRONG
const handleEpisodeGeneration = async (podcastId: number, date: string) => {
  const response = await fetch('/api/v1/admin/launch/generate-episode', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ podcast_id: podcastId, date }),  // ❌ snake_case
  });
  const data = await response.json();
  console.log('Task:', data.task_id);  // ❌ snake_case
};

// ✅ CORRECT
import { EpisodeGenerationRequest, EpisodeGenerationResponse } from '@/types/api/admin.generated';

const handleEpisodeGeneration = async (podcastId: number, date: string) => {
  const body: EpisodeGenerationRequest = { podcastId, date };  // ✅ camelCase

  const response = await fetch('/api/v1/admin/launch/generate-episode', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  const data: EpisodeGenerationResponse = await response.json();
  console.log('Task:', data.taskId);  // ✅ camelCase
};
```

---

## File 7: Resource-Specific Admin Components

**Note**: The admin API also includes full CRUD operations for podcasts, episodes, users, casters, and RSS sources. These resources already have their own contract-enforcement prompts:

- **Podcasts**: See `docs/prompts/contract-enforcement/frontend/podcasts-core-frontend-update.md`
- **Episodes**: See `docs/prompts/contract-enforcement/frontend/episodes-frontend-update.md`
- **Users**: See `docs/prompts/contract-enforcement/frontend/users-frontend-update.md`
- **Casters**: Create similar prompt if doesn't exist
- **RSS Sources**: See `docs/prompts/contract-enforcement/frontend/rss-sources-frontend-update.md`

**Important**: The admin API reuses these resource schemas, so they must be updated separately with their specific prompts.

---

## Search and Replace Commands

To help automate the updates, use these search patterns:

### 1. Find all snake_case field usages (Admin-specific):
```bash
cd /home/user/podforger/frontend

# Find all files with snake_case admin field names
rg "active_podcasts|total_users|active_users|task_queue_stats|episode_stats|recent_activity_count" \
   src/admin/ \
   --type ts -l

rg "user_email|user_name|action_type|resource_type|resource_id|ip_address|created_at" \
   src/admin/ \
   --type ts -l

rg "task_type|progress_percent|task_payload|error_message|retry_count|max_retries" \
   src/admin/ \
   --type ts -l

rg "request_count|total_cost|total_tokens|average_cost_per_request" \
   src/admin/ \
   --type ts -l
```

### 2. Replace patterns (use your editor's find/replace):

**Pattern 1: Dashboard Fields**
- Find: `\.active_podcasts`
- Replace: `.activePodcasts`

- Find: `\.total_users`
- Replace: `.totalUsers`

- Find: `\.active_users`
- Replace: `.activeUsers`

- Find: `\.task_queue_stats`
- Replace: `.taskQueueStats`

- Find: `\.episode_stats`
- Replace: `.episodeStats`

- Find: `\.recent_activity_count`
- Replace: `.recentActivityCount`

**Pattern 2: Activity Feed Fields**
- Find: `\.user_email`
- Replace: `.userEmail`

- Find: `\.user_name`
- Replace: `.userName`

- Find: `\.action_type`
- Replace: `.actionType`

- Find: `\.resource_type`
- Replace: `.resourceType`

- Find: `\.resource_id`
- Replace: `.resourceId`

- Find: `\.ip_address`
- Replace: `.ipAddress`

**Pattern 3: Task Queue Fields**
- Find: `\.task_type`
- Replace: `.taskType`

- Find: `\.progress_percent`
- Replace: `.progressPercent`

- Find: `\.task_payload`
- Replace: `.taskPayload`

- Find: `\.error_message`
- Replace: `.errorMessage`

- Find: `\.retry_count`
- Replace: `.retryCount`

- Find: `\.max_retries`
- Replace: `.maxRetries`

- Find: `\.started_at`
- Replace: `.startedAt`

- Find: `\.completed_at`
- Replace: `.completedAt`

- Find: `\.created_date`
- Replace: `.createdDate`

**Pattern 4: Scheduled Tasks**
- Find: `\.cron_expression`
- Replace: `.cronExpression`

- Find: `\.is_active`
- Replace: `.isActive`

- Find: `\.next_run_at`
- Replace: `.nextRunAt`

- Find: `\.last_run_at`
- Replace: `.lastRunAt`

- Find: `\.run_count`
- Replace: `.runCount`

- Find: `\.last_task_id`
- Replace: `.lastTaskId`

**Pattern 5: Analytics Fields**
- Find: `\.request_count`
- Replace: `.requestCount`

- Find: `\.total_cost`
- Replace: `.totalCost`

- Find: `\.total_tokens`
- Replace: `.totalTokens`

- Find: `\.total_input_tokens`
- Replace: `.totalInputTokens`

- Find: `\.total_output_tokens`
- Replace: `.totalOutputTokens`

- Find: `\.average_cost_per_request`
- Replace: `.averageCostPerRequest`

- Find: `\.total_episodes`
- Replace: `.totalEpisodes`

- Find: `\.success_rate`
- Replace: `.successRate`

- Find: `\.average_generation_time_minutes`
- Replace: `.averageGenerationTimeMinutes`

**Pattern 6: RSS Health**
- Find: `\.source_id`
- Replace: `.sourceId`

- Find: `\.source_name`
- Replace: `.sourceName`

- Find: `\.source_url`
- Replace: `.sourceUrl`

- Find: `\.is_stale`
- Replace: `.isStale`

- Find: `\.last_fetch`
- Replace: `.lastFetch`

- Find: `\.fetch_success_rate`
- Replace: `.fetchSuccessRate`

- Find: `\.total_articles_fetched`
- Replace: `.totalArticlesFetched`

**Pattern 7: Request Bodies (JSON.stringify)**
- Find: `source_ids:`
- Replace: `sourceIds:`

- Find: `podcast_id:`
- Replace: `podcastId:`

- Find: `task_id:`
- Replace: `taskId:`

---

## Testing Requirements

After making the changes, verify that:

### 1. TypeScript Compilation
```bash
cd /home/user/podforger/frontend
npm run typecheck
```

**Expected**: No TypeScript errors related to field names

### 2. Import Check
```bash
# Verify generated types are imported
rg "from '@/types/api/admin.generated'" src/admin/ --type ts
```

**Expected**: Multiple files importing generated types

### 3. No Snake Case Usage
```bash
# Verify no snake_case field access (admin fields)
rg "\.(active_podcasts|total_users|task_type|progress_percent|request_count|source_id)" src/admin/ --type ts
```

**Expected**: 0 results (all converted to camelCase)

### 4. Query Parameter Check
```bash
# Find query parameter usage
rg "sort_field|sort_order" src/admin/ --type ts
```

**Expected**: 0 results (all converted to sortField, sortOrder)

---

## Validation Steps

1. **Dashboard View**:
   - Navigate to `/admin/dashboard`
   - All statistics should display correctly
   - Recent activity feed should show user email, action, resource type
   - No console errors about missing fields

2. **Analytics View**:
   - Navigate to `/admin/analytics`
   - LLM costs chart should render
   - Episode statistics should display
   - RSS health should show source status
   - No console errors

3. **Task Queue View**:
   - Navigate to `/admin/task-queue`
   - Task list should display with type, status, progress
   - Task actions (cancel, retry) should work
   - Scheduled tasks should display correctly
   - No console errors

4. **Audit Logs View**:
   - Navigate to `/admin/audit-logs`
   - Audit logs should display with user, action, resource
   - Security events should display if applicable
   - No console errors

5. **Launch Processes**:
   - Test RSS fetch trigger (should send camelCase request)
   - Test classification trigger
   - Test episode generation trigger
   - All should create tasks successfully

6. **Data Provider**:
   - Test pagination (should send `page`, `limit`)
   - Test sorting (should send `sortField`, `sortOrder`)
   - Check network tab - all query params should be camelCase

---

## Critical Rules

**DO NOT**:
- ❌ Change API endpoint URLs
- ❌ Modify authentication logic flow
- ❌ Remove error handling
- ❌ Change component structure
- ❌ Modify any business logic

**DO**:
- ✅ Only change field names from snake_case to camelCase
- ✅ Import and use generated types
- ✅ Remove manual type definitions that duplicate generated types
- ✅ Maintain all existing functionality
- ✅ Keep all error handling intact

---

## Summary of Changes

| Component Type | Files Affected | Field Conversions |
|---------------|----------------|-------------------|
| dataProvider | 1 | sort_field, sort_order, ID mapping |
| Dashboard | 1-2 | active_podcasts, total_users, user_email, action_type, etc. |
| Analytics | 1-2 | request_count, total_cost, success_rate, source_id, etc. |
| Task Queue | 1-2 | task_type, progress_percent, retry_count, cron_expression, etc. |
| Audit Logs | 1-2 | action_type, resource_type, ip_address, event_type, etc. |
| Launch Processes | 1 | source_ids, podcast_id, task_id |

**Total Files**: ~10-15 files
**Total Field Conversions**: ~100+ conversions

---

## Expected Outcome

After applying these changes:

1. ✅ Frontend sends camelCase requests to backend
2. ✅ Frontend receives camelCase responses from backend
3. ✅ TypeScript enforces correct field names at compile time
4. ✅ No runtime errors from field name mismatches
5. ✅ Generated types are the single source of truth
6. ✅ Contract changes auto-propagate to frontend via type regeneration
7. ✅ All admin dashboard features work correctly
8. ✅ Data provider handles all resources consistently

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/admin-api.yaml`
- **Generated Types**: `frontend/src/types/api/admin.generated.ts`
- **Frontend Mismatches Report**: `docs/reports/contract-extraction/admin-frontend-mismatches.md`
- **Backend Updates**: `docs/reports/contract-extraction/admin-backend-updates.md`

---

**Agent Instructions**: Read this entire document, then update all affected frontend files with the exact changes specified above. Use the generated types from `@/types/api/admin.generated` and replace all snake_case field names with camelCase equivalents. Work systematically through each component type (dataProvider, dashboard, analytics, task-queue, audit, launch processes).
