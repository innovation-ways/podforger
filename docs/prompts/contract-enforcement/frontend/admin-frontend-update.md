# AI Agent Prompt: Update Frontend for Admin Dashboard API Contract Compliance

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
- ✅ Update React-Admin source attributes
- ✅ Maintain all existing functionality

---

## Generated Types Location

After running the type generation script, types are available at:

```typescript
import {
  // Dashboard Types
  DashboardStatsResponse,
  TaskQueueStats,
  EpisodeStats,
  ActivityEntry,
  RecentActivityResponse,
  QuickActionResponse,
  EpisodeTrendData,
  TaskBreakdownData,
  UserGrowthData,

  // Analytics Types
  ProviderCostBreakdown,
  LlmCostsResponse,
  EpisodeStatusCount,
  EpisodeStatisticsResponse,
  RssSourceHealth,
  RssHealthResponse,
  UserGrowthDataPoint,
  UserActivityResponse,

  // Task Queue Types
  TaskQueueResponse,
  TaskQueueListResponse,
  TaskQueueCancelRequest,
  TaskQueueCancelResponse,
  TaskQueueRetryRequest,
  TaskQueueRetryResponse,
  ScheduledTaskCreateRequest,
  ScheduledTaskUpdateRequest,
  ScheduledTaskResponse,
  ScheduledTaskListResponse,
  ScheduledTaskTestExecuteResponse,

  // Audit & Security Types
  AuditLogUserInfo,
  AuditLogResponse,
  AuditLogListResponse,
  AuditLogExportRequest,
  SecurityEventResponse,
  SecurityEventListResponse,
  SecurityEventResolveRequest,

  // Launch Processes Types
  RssSourceInfo,
  PodcastInfo,
  RssFetchRequest,
  RssFetchResponse,
  ClassificationRequest,
  ClassificationResponse,
  EpisodeGenerationRequest,
  EpisodeGenerationResponse,

  // Common Types
  ErrorResponse
} from '@/types/api/admin.generated';
```

---

## Files to Update

### Summary

| File Category | Files | Main Changes |
|--------------|-------|-------------|
| **Data Provider** | 1 | Query parameter field names |
| **Dashboard Pages** | 5+ | API response field access |
| **Analytics Pages** | 4 | API response field access |
| **Task Queue Pages** | 2+ | Source attributes, API calls |
| **Audit Pages** | 2 | Source attributes, API calls |
| **Launch Pages** | 1 | API request/response fields |
| **TOTAL** | 15+ | ~100+ field name conversions |

---

## File 1: `frontend/src/admin/dataProvider.ts`

**Location**: `/home/user/podforger/frontend/src/admin/dataProvider.ts`

### Issue 1.1: Query Parameter Field Names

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

### Issue 1.2: ID Field Mapping (OPTIONAL - depends on resource contracts)

**Current Code** (lines 44-53):

```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rss_id',        // ❌ snake_case
  'casters': 'caster_id',         // ❌ snake_case
  'podcasts': 'podcast_id',       // ❌ snake_case
  'episodes': 'episode_id',       // ❌ snake_case
  'users': 'user_id',             // ❌ snake_case
  'llm-configs': 'llm_config_id', // ❌ snake_case
  'task-queue': 'task_id',        // ❌ snake_case (ID field is just 'id')
  'scheduled-tasks': 'schedule_id', // ❌ snake_case (ID field is just 'id')
};
```

**Required Fix**:

```typescript
const idFieldMap: Record<string, string> = {
  // Most admin resources use 'id' directly in the contract
  // Only map if the resource contract uses a different field name
  'task-queue': 'id',        // ✅ TaskQueueResponse uses 'id'
  'scheduled-tasks': 'id',   // ✅ ScheduledTaskResponse uses 'id'

  // These resources have their own contracts - check each one:
  // (Leave as-is for now, will be handled by resource-specific prompts)
  'rss-sources': 'rss_id',
  'casters': 'caster_id',
  'podcasts': 'podcast_id',
  'episodes': 'episode_id',
  'users': 'user_id',
  'llm-configs': 'llm_config_id',
};
```

**Note**: The admin API contract shows that TaskQueueResponse and ScheduledTaskResponse use `id` (not `taskId` or `scheduleId`). Update accordingly.

---

## File 2: `frontend/src/admin/pages/Dashboard.tsx`

**Location**: `/home/user/podforger/frontend/src/admin/pages/Dashboard.tsx`

### Issue 2.1: Dashboard Stats Field Access

**Current Code** (approximate):

```typescript
const { data: stats } = useQuery({
  queryKey: ['admin', 'dashboard', 'stats'],
  queryFn: () => fetch('/api/v1/admin/dashboard/stats').then(r => r.json())
});

// Accessing fields with snake_case
const activePodcasts = stats?.active_podcasts;  // ❌ WRONG
const totalUsers = stats?.total_users;          // ❌ WRONG
const taskStats = stats?.task_queue_stats;      // ❌ WRONG
```

**Required Fix**:

```typescript
import { DashboardStatsResponse } from '@/types/api/admin.generated';

const { data: stats } = useQuery<DashboardStatsResponse>({
  queryKey: ['admin', 'dashboard', 'stats'],
  queryFn: () => fetch('/api/v1/admin/dashboard/stats').then(r => r.json())
});

// Accessing fields with camelCase
const activePodcasts = stats?.activePodcasts;  // ✅ CORRECT
const totalUsers = stats?.totalUsers;          // ✅ CORRECT
const taskStats = stats?.taskQueueStats;       // ✅ CORRECT
```

**Changes**:
- `active_podcasts` → `activePodcasts`
- `total_users` → `totalUsers`
- `active_users` → `activeUsers`
- `task_queue_stats` → `taskQueueStats`
- `episode_stats` → `episodeStats`
- `recent_activity_count` → `recentActivityCount`

---

### Issue 2.2: Activity Feed Field Access

**Current Code**:

```typescript
{activities.map(activity => (
  <div key={activity.id}>
    <span>{activity.user_email}</span>        {/* ❌ WRONG */}
    <span>{activity.action_type}</span>       {/* ❌ WRONG */}
    <span>{activity.created_at}</span>        {/* ❌ WRONG */}
  </div>
))}
```

**Required Fix**:

```typescript
import { ActivityEntry } from '@/types/api/admin.generated';

{activities.map((activity: ActivityEntry) => (
  <div key={activity.id}>
    <span>{activity.userEmail}</span>        {/* ✅ CORRECT */}
    <span>{activity.actionType}</span>       {/* ✅ CORRECT */}
    <span>{activity.createdAt}</span>        {/* ✅ CORRECT */}
  </div>
))}
```

**Changes**:
- `user_email` → `userEmail`
- `user_name` → `userName`
- `action_type` → `actionType`
- `resource_type` → `resourceType`
- `resource_id` → `resourceId`
- `ip_address` → `ipAddress`
- `created_at` → `createdAt`

---

## File 3: `frontend/src/admin/pages/TaskQueue/TaskQueueList.tsx`

**Location**: `/home/user/podforger/frontend/src/admin/pages/TaskQueue/TaskQueueList.tsx`

### Issue 3.1: Source Attributes in Datagrid

**Current Code**:

```typescript
<Datagrid rowClick="edit">
  <TextField source="id" />
  <TextField source="task_type" />              {/* ❌ WRONG */}
  <TextField source="status" />
  <NumberField source="progress_percent" />     {/* ❌ WRONG */}
  <DateField source="created_date" showTime />  {/* ❌ WRONG */}
</Datagrid>
```

**Required Fix**:

```typescript
import { TaskQueueResponse } from '@/types/api/admin.generated';

<Datagrid rowClick="edit">
  <TextField source="id" />
  <TextField source="taskType" />              {/* ✅ CORRECT */}
  <TextField source="status" />
  <NumberField source="progressPercent" />     {/* ✅ CORRECT */}
  <DateField source="createdDate" showTime />  {/* ✅ CORRECT */}
  <TextField source="errorMessage" label="Error" />  {/* ✅ NEW */}
  <NumberField source="retryCount" label="Retries" />  {/* ✅ NEW */}
</Datagrid>
```

**Changes**:
- `task_type` → `taskType`
- `progress_percent` → `progressPercent`
- `task_payload` → `taskPayload`
- `error_message` → `errorMessage`
- `retry_count` → `retryCount`
- `max_retries` → `maxRetries`
- `scheduled_for` → `scheduledFor`
- `started_at` → `startedAt`
- `completed_at` → `completedAt`
- `created_date` → `createdDate`

---

### Issue 3.2: Filter Parameters

**Current Code**:

```typescript
const taskFilters = [
  <SelectInput source="status" choices={[...]} />,
  <TextInput source="task_type" />,  // ❌ WRONG
];
```

**Required Fix**:

```typescript
const taskFilters = [
  <SelectInput source="status" choices={[...]} />,
  <TextInput source="taskType" />,  // ✅ CORRECT
];
```

**Changes**: `task_type` → `taskType`

---

## File 4: `frontend/src/admin/pages/TaskQueue/ScheduledTaskList.tsx`

**Location**: `/home/user/podforger/frontend/src/admin/pages/TaskQueue/ScheduledTaskList.tsx`

### Issue 4.1: Source Attributes

**Current Code**:

```typescript
<Datagrid rowClick="edit">
  <TextField source="id" />
  <TextField source="task_type" />              {/* ❌ WRONG */}
  <TextField source="cron_expression" />        {/* ❌ WRONG */}
  <BooleanField source="is_active" />           {/* ❌ WRONG */}
  <DateField source="next_run_at" showTime />   {/* ❌ WRONG */}
  <NumberField source="run_count" />            {/* ❌ WRONG */}
</Datagrid>
```

**Required Fix**:

```typescript
import { ScheduledTaskResponse } from '@/types/api/admin.generated';

<Datagrid rowClick="edit">
  <TextField source="id" />
  <TextField source="taskType" />              {/* ✅ CORRECT */}
  <TextField source="cronExpression" />        {/* ✅ CORRECT */}
  <BooleanField source="isActive" />           {/* ✅ CORRECT */}
  <DateField source="nextRunAt" showTime />    {/* ✅ CORRECT */}
  <NumberField source="runCount" />            {/* ✅ CORRECT */}
  <DateField source="lastRunAt" showTime label="Last Run" />  {/* ✅ NEW */}
</Datagrid>
```

**Changes**:
- `task_type` → `taskType`
- `cron_expression` → `cronExpression`
- `is_active` → `isActive`
- `next_run_at` → `nextRunAt`
- `last_run_at` → `lastRunAt`
- `run_count` → `runCount`
- `last_task_id` → `lastTaskId`
- `created_date` → `createdDate`
- `updated_date` → `updatedDate`

---

## File 5: `frontend/src/admin/pages/Analytics/LlmCosts.tsx`

**Location**: `/home/user/podforger/frontend/src/admin/pages/Analytics/LlmCosts.tsx`

### Issue 5.1: API Response Field Access

**Current Code**:

```typescript
const { data: costsData } = useQuery({
  queryKey: ['admin', 'analytics', 'llm-costs'],
  queryFn: () => fetch('/api/v1/admin/analytics/llm-costs').then(r => r.json())
});

const totalCost = costsData?.total_cost;          // ❌ WRONG
const providers = costsData?.costs_by_provider;   // ❌ WRONG
```

**Required Fix**:

```typescript
import { LlmCostsResponse, ProviderCostBreakdown } from '@/types/api/admin.generated';

const { data: costsData } = useQuery<LlmCostsResponse>({
  queryKey: ['admin', 'analytics', 'llm-costs'],
  queryFn: () => fetch('/api/v1/admin/analytics/llm-costs').then(r => r.json())
});

const totalCost = costsData?.totalCost;          // ✅ CORRECT
const providers = costsData?.costsByProvider;    // ✅ CORRECT
```

**Changes**:
- `costs_by_provider` → `costsByProvider`
- `total_cost` → `totalCost`
- `total_requests` → `totalRequests`
- `total_tokens` → `totalTokens`
- `date_range` → `dateRange`
- `period_start` → `periodStart`
- `period_end` → `periodEnd`

---

### Issue 5.2: Provider Breakdown Field Access

**Current Code**:

```typescript
{providers.map(provider => (
  <tr key={provider.provider}>
    <td>{provider.provider}</td>
    <td>{provider.request_count}</td>          {/* ❌ WRONG */}
    <td>{provider.total_input_tokens}</td>     {/* ❌ WRONG */}
    <td>{provider.total_cost}</td>             {/* ❌ WRONG */}
  </tr>
))}
```

**Required Fix**:

```typescript
{providers.map((provider: ProviderCostBreakdown) => (
  <tr key={provider.provider}>
    <td>{provider.provider}</td>
    <td>{provider.requestCount}</td>          {/* ✅ CORRECT */}
    <td>{provider.totalInputTokens}</td>      {/* ✅ CORRECT */}
    <td>{provider.totalCost}</td>             {/* ✅ CORRECT */}
    <td>{provider.averageCostPerRequest}</td> {/* ✅ NEW */}
  </tr>
))}
```

**Changes**:
- `request_count` → `requestCount`
- `total_input_tokens` → `totalInputTokens`
- `total_output_tokens` → `totalOutputTokens`
- `total_tokens` → `totalTokens`
- `total_cost` → `totalCost`
- `average_cost_per_request` → `averageCostPerRequest`

---

## File 6: `frontend/src/admin/pages/Analytics/RssHealth.tsx`

**Location**: `/home/user/podforger/frontend/src/admin/pages/Analytics/RssHealth.tsx`

### Issue 6.1: RSS Health Response Fields

**Current Code**:

```typescript
const totalSources = healthData?.total_sources;           // ❌ WRONG
const activeSources = healthData?.active_sources;         // ❌ WRONG
const staleSources = healthData?.stale_sources;           // ❌ WRONG
const successRate = healthData?.overall_fetch_success_rate; // ❌ WRONG
```

**Required Fix**:

```typescript
import { RssHealthResponse, RssSourceHealth } from '@/types/api/admin.generated';

const { data: healthData } = useQuery<RssHealthResponse>(...);

const totalSources = healthData?.totalSources;           // ✅ CORRECT
const activeSources = healthData?.activeSources;         // ✅ CORRECT
const staleSources = healthData?.staleSources;           // ✅ CORRECT
const successRate = healthData?.overallFetchSuccessRate; // ✅ CORRECT
```

**Changes**:
- `total_sources` → `totalSources`
- `active_sources` → `activeSources`
- `stale_sources` → `staleSources`
- `overall_fetch_success_rate` → `overallFetchSuccessRate`
- `source_stats` → `sourceStats`

---

### Issue 6.2: RSS Source Health Fields

**Current Code**:

```typescript
{sourceStats.map(source => (
  <tr key={source.source_id}>              {/* ❌ WRONG */}
    <td>{source.source_name}</td>          {/* ❌ WRONG */}
    <td>{source.is_stale ? '⚠️' : '✅'}</td> {/* ❌ WRONG */}
    <td>{source.fetch_success_rate}%</td>  {/* ❌ WRONG */}
  </tr>
))}
```

**Required Fix**:

```typescript
{sourceStats.map((source: RssSourceHealth) => (
  <tr key={source.sourceId}>              {/* ✅ CORRECT */}
    <td>{source.sourceName}</td>          {/* ✅ CORRECT */}
    <td>{source.isStale ? '⚠️' : '✅'}</td> {/* ✅ CORRECT */}
    <td>{source.fetchSuccessRate}%</td>   {/* ✅ CORRECT */}
  </tr>
))}
```

**Changes**:
- `source_id` → `sourceId`
- `source_name` → `sourceName`
- `source_url` → `sourceUrl`
- `is_stale` → `isStale`
- `last_fetch` → `lastFetch`
- `total_fetch_jobs` → `totalFetchJobs`
- `successful_fetches` → `successfulFetches`
- `failed_fetches` → `failedFetches`
- `fetch_success_rate` → `fetchSuccessRate`
- `total_articles_fetched` → `totalArticlesFetched`
- `average_articles_per_fetch` → `averageArticlesPerFetch`

---

## File 7: `frontend/src/admin/pages/AuditLogs/AuditLogList.tsx`

**Location**: `/home/user/podforger/frontend/src/admin/pages/AuditLogs/AuditLogList.tsx`

### Issue 7.1: Source Attributes

**Current Code**:

```typescript
<Datagrid rowClick="show">
  <TextField source="id" />
  <TextField source="action_type" />      {/* ❌ WRONG */}
  <TextField source="resource_type" />    {/* ❌ WRONG */}
  <NumberField source="resource_id" />    {/* ❌ WRONG */}
  <TextField source="ip_address" />       {/* ❌ WRONG */}
  <DateField source="created_at" showTime /> {/* ❌ WRONG */}
</Datagrid>
```

**Required Fix**:

```typescript
import { AuditLogResponse } from '@/types/api/admin.generated';

<Datagrid rowClick="show">
  <TextField source="id" />
  <FunctionField
    label="User"
    render={(record: AuditLogResponse) => record.user?.email || 'N/A'}
  />
  <TextField source="actionType" />      {/* ✅ CORRECT */}
  <TextField source="resourceType" />    {/* ✅ CORRECT */}
  <NumberField source="resourceId" />    {/* ✅ CORRECT */}
  <TextField source="ipAddress" />       {/* ✅ CORRECT */}
  <DateField source="createdAt" showTime /> {/* ✅ CORRECT */}
</Datagrid>
```

**Changes**:
- `action_type` → `actionType`
- `resource_type` → `resourceType`
- `resource_id` → `resourceId`
- `ip_address` → `ipAddress`
- `user_agent` → `userAgent`
- `created_at` → `createdAt`

---

## File 8: `frontend/src/admin/pages/LaunchProcesses/LaunchProcesses.tsx`

**Location**: `/home/user/podforger/frontend/src/admin/pages/LaunchProcesses/LaunchProcesses.tsx`

### Issue 8.1: RSS Fetch Request

**Current Code**:

```typescript
const handleRssFetch = async () => {
  const response = await fetch('/api/v1/admin/launch-processes/rss-fetch', {
    method: 'POST',
    body: JSON.stringify({
      source_ids: selectedSourceIds  // ❌ WRONG
    })
  });
  const data = await response.json();
  console.log(data.task_ids);  // ❌ WRONG
};
```

**Required Fix**:

```typescript
import { RssFetchRequest, RssFetchResponse } from '@/types/api/admin.generated';

const handleRssFetch = async () => {
  const requestBody: RssFetchRequest = {
    sourceIds: selectedSourceIds  // ✅ CORRECT
  };

  const response = await fetch('/api/v1/admin/launch-processes/rss-fetch', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(requestBody)
  });

  const data: RssFetchResponse = await response.json();
  console.log(data.taskIds);       // ✅ CORRECT
  console.log(data.sourceCount);   // ✅ CORRECT
};
```

**Changes**:
- `source_ids` → `sourceIds`
- `task_ids` → `taskIds`
- `source_count` → `sourceCount`

---

### Issue 8.2: Classification Request

**Current Code**:

```typescript
const handleClassification = async (podcastId: number) => {
  await fetch('/api/v1/admin/launch-processes/classify', {
    method: 'POST',
    body: JSON.stringify({
      podcast_id: podcastId  // ❌ WRONG
    })
  });
};
```

**Required Fix**:

```typescript
import { ClassificationRequest, ClassificationResponse } from '@/types/api/admin.generated';

const handleClassification = async (podcastId: number) => {
  const requestBody: ClassificationRequest = {
    podcastId: podcastId  // ✅ CORRECT
  };

  const response = await fetch('/api/v1/admin/launch-processes/classify', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(requestBody)
  });

  const data: ClassificationResponse = await response.json();
  console.log(data.taskId);     // ✅ CORRECT
  console.log(data.podcastId);  // ✅ CORRECT
};
```

**Changes**: `podcast_id` → `podcastId`, `task_id` → `taskId`

---

### Issue 8.3: Episode Generation Request

**Current Code**:

```typescript
const handleEpisodeGeneration = async () => {
  await fetch('/api/v1/admin/launch-processes/generate-episode', {
    method: 'POST',
    body: JSON.stringify({
      podcast_id: selectedPodcastId,  // ❌ WRONG
      date: selectedDate
    })
  });
};
```

**Required Fix**:

```typescript
import { EpisodeGenerationRequest, EpisodeGenerationResponse } from '@/types/api/admin.generated';

const handleEpisodeGeneration = async () => {
  const requestBody: EpisodeGenerationRequest = {
    podcastId: selectedPodcastId,  // ✅ CORRECT
    date: selectedDate
  };

  const response = await fetch('/api/v1/admin/launch-processes/generate-episode', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(requestBody)
  });

  const data: EpisodeGenerationResponse = await response.json();
  console.log(data.taskId);     // ✅ CORRECT
  console.log(data.podcastId);  // ✅ CORRECT
};
```

**Changes**: `podcast_id` → `podcastId`, `task_id` → `taskId`

---

## Search and Replace Patterns

To help automate the updates, use these search patterns:

### 1. Find all snake_case field usages (Admin-specific):

```bash
cd /home/user/podforger/frontend

# Find all files with snake_case admin field names
rg "task_type|progress_percent|error_message|retry_count|created_date|task_id|source_id|podcast_id|action_type|resource_type|ip_address|user_agent|total_cost|request_count|fetch_success_rate|is_stale" \
   src/admin/pages/ \
   src/admin/dataProvider.ts \
   --type ts -l
```

### 2. Replace patterns (use your editor's find/replace):

**Pattern 1: Task Queue Fields**
- Find: `source="task_type"`
- Replace: `source="taskType"`

- Find: `source="progress_percent"`
- Replace: `source="progressPercent"`

- Find: `source="error_message"`
- Replace: `source="errorMessage"`

- Find: `source="retry_count"`
- Replace: `source="retryCount"`

- Find: `source="created_date"`
- Replace: `source="createdDate"`

**Pattern 2: Scheduled Task Fields**
- Find: `source="cron_expression"`
- Replace: `source="cronExpression"`

- Find: `source="is_active"`
- Replace: `source="isActive"`

- Find: `source="run_count"`
- Replace: `source="runCount"`

- Find: `source="next_run_at"`
- Replace: `source="nextRunAt"`

**Pattern 3: Query Parameters**
- Find: `sort_field:`
- Replace: `sortField:`

- Find: `sort_order:`
- Replace: `sortOrder:`

**Pattern 4: API Request Fields**
- Find: `podcast_id:`
- Replace: `podcastId:`

- Find: `source_ids:`
- Replace: `sourceIds:`

- Find: `task_id`
- Replace: `taskId`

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
# Verify no snake_case field access (admin-specific fields)
rg "\\.task_type|\\.progress_percent|\\.error_message|\\.created_date|\\.task_id" src/admin/pages/ --type ts
```

**Expected**: 0 results (all converted to camelCase)

### 4. React-Admin Source Attributes

```bash
# Find any remaining snake_case in source attributes (admin pages)
rg 'source="[a-z]+_[a-z_]+"' src/admin/pages/ --type tsx
```

**Expected**: 0 results (all converted to camelCase)

---

## Validation Steps

1. **Dashboard Page**:
   - Navigate to `/admin/dashboard`
   - Dashboard stats should display without errors
   - Recent activity feed should render correctly
   - Quick action buttons should work
   - No console errors about missing fields

2. **Task Queue Page**:
   - Navigate to `/admin/task-queue`
   - Task list should display with correct fields
   - Filtering by status and task type should work
   - Task details should show all fields correctly
   - Cancel and retry actions should work

3. **Scheduled Tasks Page**:
   - Navigate to `/admin/scheduled-tasks`
   - Scheduled task list should display correctly
   - Create/edit forms should work
   - Test execute functionality should work

4. **Analytics Pages**:
   - Navigate to `/admin/analytics/llm-costs`
   - Cost breakdown should display correctly
   - Provider stats should show all fields
   - Export functionality should work
   - RSS health page should display source stats correctly

5. **Audit Logs Page**:
   - Navigate to `/admin/audit-logs`
   - Audit log list should display correctly
   - Filtering should work (by user, action type, resource type)
   - Log details should show all fields

6. **Launch Processes Page**:
   - Navigate to `/admin/launch-processes`
   - RSS fetch should accept selected sources
   - Classification should work with podcast selection
   - Episode generation should work with podcast and date

---

## Critical Rules

**DO NOT**:
- ❌ Change API endpoint URLs
- ❌ Modify authentication logic flow
- ❌ Remove error handling
- ❌ Change React-Admin resource configurations
- ❌ Modify any business logic

**DO**:
- ✅ Only change field names from snake_case to camelCase
- ✅ Import and use generated types
- ✅ Remove manual type definitions that duplicate generated types
- ✅ Maintain all existing functionality
- ✅ Keep all error handling intact
- ✅ Add missing fields where appropriate

---

## Summary of Changes

| File Category | Changes Required | Estimated Fields |
|--------------|-----------------|-----------------|
| Data Provider | Query params | 2 |
| Dashboard Pages | API field access | 20+ |
| Task Queue Pages | Source attributes, API calls | 30+ |
| Analytics Pages | API field access | 40+ |
| Audit Log Pages | Source attributes | 15+ |
| Launch Pages | API requests/responses | 10+ |
| **TOTAL** | **~120+ field conversions** | - |

---

## Expected Outcome

After applying these changes:

1. ✅ Frontend sends camelCase requests to backend
2. ✅ Frontend receives camelCase responses from backend
3. ✅ TypeScript enforces correct field names at compile time
4. ✅ No runtime errors from field name mismatches
5. ✅ Generated types are the single source of truth
6. ✅ Contract changes auto-propagate to frontend via type regeneration
7. ✅ React-Admin components work correctly with camelCase
8. ✅ All admin dashboard features work as expected

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/admin-api.yaml`
- **Generated Types**: `frontend/src/types/api/admin.generated.ts`
- **Frontend Mismatches Report**: `docs/reports/contract-extraction/admin-frontend-mismatches.md`
- **Backend Updates**: `docs/reports/contract-extraction/admin-backend-updates.md`

---

**Agent Instructions**: Read this entire document, then update all admin frontend files with the exact changes specified above. Use the generated types from `@/types/api/admin.generated` and replace all snake_case field names with camelCase equivalents. Focus on admin dashboard, analytics, task queue, audit logs, and launch processes pages.
