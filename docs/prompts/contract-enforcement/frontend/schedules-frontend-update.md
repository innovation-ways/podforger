# AI Agent Prompt: Update Frontend for Schedules API Contract Compliance

**Contract**: `api-contracts/v1/schedules-api.yaml`
**Generated Types**: `frontend/src/types/api/schedules.generated.ts`
**Task**: Fix all snake_case field name mismatches and implement API integration
**Standard**: OpenAPI contract uses camelCase, frontend must match

---

## Objective

Update the frontend code to use camelCase field names (as defined in the OpenAPI contract) and implement complete API integration for both podcast-level and admin-level scheduling.

**Key Requirements**:
- ✅ Import and use generated types from `@/types/api/schedules.generated`
- ✅ Replace all `snake_case` field names with `camelCase`
- ✅ Add missing fields (scheduleId, createdAt, payloadTemplate)
- ✅ Remove incorrect fields from update requests
- ✅ Create API endpoint constants
- ✅ Implement API client functions for all 14 endpoints
- ✅ Maintain all existing functionality

---

## Generated Types Location

After running the type generation script, types are available at:
```typescript
import {
  PodcastScheduleCreateRequest,
  PodcastScheduleUpdateRequest,
  PodcastScheduleResponse,
  AdminScheduleCreateRequest,
  AdminScheduleUpdateRequest,
  AdminScheduleResponse,
  ErrorResponse
} from '@/types/api/schedules.generated';
```

---

## Files to Update

### Summary
- **2 existing type files** (field name conversions)
- **1 UI component** (field name updates)
- **2 new API integration files** (endpoints + client)
- **Total changes**: ~11 snake_case field conversions + complete API integration

---

## File 1: `frontend/src/admin/resources/task-queue/types.ts`

**Issues**:
- Lines 44-54: ScheduledTask - 9 snake_case fields
- Lines 59-64: ScheduledTaskListResponse - 1 snake_case field
- Lines 66-72: ScheduledTaskCreateRequest - 4 snake_case fields
- Lines 74-80: ScheduledTaskUpdateRequest - 4 snake_case fields (+ incorrect structure)
- Lines 82-88: ScheduledTaskTestExecuteResponse - 2 snake_case fields

### Issue 1.1: ScheduledTask Interface

**Current Code** (lines 44-54):
```typescript
export interface ScheduledTask {
  id: number;
  task_type: string;                // ❌ snake_case
  cron_expression: string;          // ❌ snake_case
  payload: Record<string, any>;     // ❌ wrong field name
  is_active: boolean;               // ❌ snake_case
  description?: string;
  next_run_at?: string;             // ❌ snake_case + wrong name
  last_run_at?: string;             // ❌ snake_case + wrong name
  run_count: number;                // ❌ snake_case
  last_task_id?: number;            // ❌ snake_case
}
```

**Required Fix**:
```typescript
export interface ScheduledTask {
  scheduleId: number;               // ✅ camelCase + renamed from 'id'
  taskType: string;                 // ✅ camelCase
  payloadTemplate: Record<string, any>; // ✅ camelCase + renamed
  cronExpression: string;           // ✅ camelCase
  description?: string;
  isActive: boolean;                // ✅ camelCase
  nextRun?: string;                 // ✅ camelCase + renamed
  lastRun?: string;                 // ✅ camelCase + renamed
  runCount: number;                 // ✅ camelCase
  lastTaskId?: number;              // ✅ camelCase
  createdAt: string;                // ✅ camelCase + added (missing field)
}
```

**Changes**:
- `id` → `scheduleId`
- `task_type` → `taskType`
- `cron_expression` → `cronExpression`
- `payload` → `payloadTemplate`
- `is_active` → `isActive`
- `next_run_at` → `nextRun`
- `last_run_at` → `lastRun`
- `run_count` → `runCount`
- `last_task_id` → `lastTaskId`
- Added `createdAt` field

---

### Issue 1.2: ScheduledTaskListResponse

**Current Code** (lines 59-64):
```typescript
export interface ScheduledTaskListResponse {
  data: ScheduledTask[];
  total: number;
  page: number;
  page_size: number;           // ❌ snake_case
}
```

**Required Fix**:
```typescript
export interface ScheduledTaskListResponse {
  data: ScheduledTask[];       // Note: Contract returns array directly, not wrapped
  total: number;
  page: number;
  pageSize: number;            // ✅ camelCase
}
```

**Note**: The contract returns `ScheduledTask[]` directly for GET endpoints, not wrapped in a response object. This interface may need to be adjusted based on actual backend implementation.

---

### Issue 1.3: ScheduledTaskCreateRequest

**Current Code** (lines 66-72):
```typescript
export interface ScheduledTaskCreateRequest {
  task_type: string;           // ❌ snake_case
  cron_expression: string;     // ❌ snake_case
  payload: Record<string, any>;
  is_active: boolean;          // ❌ snake_case
  description?: string;
}
```

**Required Fix**:
```typescript
export interface ScheduledTaskCreateRequest {
  taskType: string;                // ✅ camelCase
  payloadTemplate: Record<string, any>; // ✅ camelCase
  cronExpression: string;          // ✅ camelCase
  description?: string;
  isActive?: boolean;              // ✅ camelCase (default: true on backend)
}
```

**Changes**:
- `task_type` → `taskType`
- `cron_expression` → `cronExpression`
- `payload` → `payloadTemplate`
- `is_active` → `isActive` (made optional with default)

---

### Issue 1.4: ScheduledTaskUpdateRequest

**Current Code** (lines 74-80):
```typescript
export interface ScheduledTaskUpdateRequest {
  task_type: string;           // ❌ snake_case + should not be in update
  cron_expression: string;     // ❌ snake_case
  payload: Record<string, any>;
  is_active: boolean;          // ❌ snake_case + should not be in update
  description?: string;
}
```

**Required Fix**:
```typescript
export interface ScheduledTaskUpdateRequest {
  cronExpression?: string;           // ✅ camelCase + optional
  description?: string;
  payloadTemplate?: Record<string, any>; // ✅ camelCase + optional
  // Note: task_type and is_active removed - use activate/deactivate endpoints
}
```

**Changes**:
- `cron_expression` → `cronExpression` (made optional)
- `payload` → `payloadTemplate` (made optional)
- Removed `task_type` (cannot be changed after creation)
- Removed `is_active` (use activate/deactivate endpoints instead)

---

### Issue 1.5: ScheduledTaskTestExecuteResponse

**Current Code** (lines 82-88):
```typescript
export interface ScheduledTaskTestExecuteResponse {
  success: boolean;
  queued_task_id: number;      // ❌ snake_case
  message: string;
  task_type: string;           // ❌ snake_case
  payload: Record<string, any>;
}
```

**Required Fix**:
```typescript
export interface ScheduledTaskTestExecuteResponse {
  success: boolean;
  queuedTaskId: number;        // ✅ camelCase
  message: string;
  taskType: string;            // ✅ camelCase
  payload: Record<string, any>;
}
```

**Note**: This endpoint is not in the extracted contract - may be deprecated or custom. Keep for backward compatibility.

---

## File 2: `frontend/components/podcasts/ScheduleSelector.tsx`

**Issues**:
- Lines 25-29: ScheduleValue interface uses snake_case

### Issue 2.1: ScheduleValue Interface

**Current Code** (lines 25-29):
```typescript
export interface ScheduleValue {
  frequency: 'daily' | 'weekly' | 'monthly' | 'manual';
  day_of_week: number | null;  // ❌ snake_case
  time_of_day: string | null;  // ❌ snake_case
}
```

**Required Fix**:
```typescript
export interface ScheduleValue {
  frequency: 'daily' | 'weekly' | 'monthly' | 'manual';
  dayOfWeek: number | null;    // ✅ camelCase
  timeOfDay: string | null;    // ✅ camelCase
}
```

**Changes**:
- `day_of_week` → `dayOfWeek`
- `time_of_day` → `timeOfDay`

**Update all usages in the component**:
```typescript
// Find and replace in ScheduleSelector.tsx
// day_of_week → dayOfWeek
// time_of_day → timeOfDay
```

---

## File 3: `frontend/lib/api/endpoints.ts` (NEW)

**Action**: Add schedule endpoint constants

**Required Addition**:
```typescript
// Add to frontend/lib/api/endpoints.ts

export const PODCAST_SCHEDULE_ENDPOINTS = {
  // Podcast-level schedules (user-facing)
  LIST: (podcastId: number) => `/api/v1/podcasts/${podcastId}/schedules`,
  CREATE: (podcastId: number) => `/api/v1/podcasts/${podcastId}/schedules`,
  DETAIL: (podcastId: number, scheduleId: number) =>
    `/api/v1/podcasts/${podcastId}/schedules/${scheduleId}`,
  UPDATE: (podcastId: number, scheduleId: number) =>
    `/api/v1/podcasts/${podcastId}/schedules/${scheduleId}`,
  DELETE: (podcastId: number, scheduleId: number) =>
    `/api/v1/podcasts/${podcastId}/schedules/${scheduleId}`,
  ACTIVATE: (podcastId: number, scheduleId: number) =>
    `/api/v1/podcasts/${podcastId}/schedules/${scheduleId}/activate`,
  DEACTIVATE: (podcastId: number, scheduleId: number) =>
    `/api/v1/podcasts/${podcastId}/schedules/${scheduleId}/deactivate`,
} as const;

export const ADMIN_SCHEDULE_ENDPOINTS = {
  // Admin system schedules
  LIST: '/api/v1/admin/schedules',
  CREATE: '/api/v1/admin/schedules',
  DETAIL: (scheduleId: number) => `/api/v1/admin/schedules/${scheduleId}`,
  UPDATE: (scheduleId: number) => `/api/v1/admin/schedules/${scheduleId}`,
  DELETE: (scheduleId: number) => `/api/v1/admin/schedules/${scheduleId}`,
  ACTIVATE: (scheduleId: number) => `/api/v1/admin/schedules/${scheduleId}/activate`,
  DEACTIVATE: (scheduleId: number) => `/api/v1/admin/schedules/${scheduleId}/deactivate`,
} as const;
```

---

## File 4: `frontend/lib/api/schedules.ts` (NEW FILE)

**Action**: Create complete API client for schedules

**Full File Content**:
```typescript
/**
 * Schedules API Client
 *
 * Provides type-safe API functions for podcast and admin schedule management.
 *
 * Contract: api-contracts/v1/schedules-api.yaml
 * Generated Types: @/types/api/schedules.generated
 */

import { apiClient } from './client';
import { PODCAST_SCHEDULE_ENDPOINTS, ADMIN_SCHEDULE_ENDPOINTS } from './endpoints';
import type {
  PodcastScheduleCreateRequest,
  PodcastScheduleUpdateRequest,
  PodcastScheduleResponse,
  AdminScheduleCreateRequest,
  AdminScheduleUpdateRequest,
  AdminScheduleResponse,
} from '@/types/api/schedules.generated';

// ============================================================================
// Podcast Schedule Functions (User-level)
// ============================================================================

/**
 * Podcast-level episode scheduling API
 *
 * Allows users to schedule automatic episode generation for their podcasts.
 */
export const podcastSchedules = {
  /**
   * List all schedules for a podcast
   *
   * @param podcastId - Podcast ID
   * @returns Array of podcast schedules
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't own the podcast
   * @throws 404 if podcast not found
   */
  list: async (podcastId: number): Promise<PodcastScheduleResponse[]> => {
    return apiClient.get(PODCAST_SCHEDULE_ENDPOINTS.LIST(podcastId));
  },

  /**
   * Create a new podcast schedule
   *
   * @param podcastId - Podcast ID
   * @param data - Schedule creation data
   * @returns Created schedule
   * @throws 400 if cron expression is invalid
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't own the podcast
   * @throws 404 if podcast not found
   */
  create: async (
    podcastId: number,
    data: PodcastScheduleCreateRequest
  ): Promise<PodcastScheduleResponse> => {
    return apiClient.post(PODCAST_SCHEDULE_ENDPOINTS.CREATE(podcastId), data);
  },

  /**
   * Get schedule details
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @returns Schedule details
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   */
  get: async (
    podcastId: number,
    scheduleId: number
  ): Promise<PodcastScheduleResponse> => {
    return apiClient.get(PODCAST_SCHEDULE_ENDPOINTS.DETAIL(podcastId, scheduleId));
  },

  /**
   * Update a podcast schedule
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @param data - Schedule update data
   * @returns Updated schedule
   * @throws 400 if cron expression is invalid
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   */
  update: async (
    podcastId: number,
    scheduleId: number,
    data: PodcastScheduleUpdateRequest
  ): Promise<PodcastScheduleResponse> => {
    return apiClient.patch(
      PODCAST_SCHEDULE_ENDPOINTS.UPDATE(podcastId, scheduleId),
      data
    );
  },

  /**
   * Delete a podcast schedule
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   */
  delete: async (podcastId: number, scheduleId: number): Promise<void> => {
    return apiClient.delete(PODCAST_SCHEDULE_ENDPOINTS.DELETE(podcastId, scheduleId));
  },

  /**
   * Activate a podcast schedule
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @returns Updated schedule with isActive=true
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   */
  activate: async (
    podcastId: number,
    scheduleId: number
  ): Promise<PodcastScheduleResponse> => {
    return apiClient.post(PODCAST_SCHEDULE_ENDPOINTS.ACTIVATE(podcastId, scheduleId));
  },

  /**
   * Deactivate a podcast schedule
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @returns Updated schedule with isActive=false
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   */
  deactivate: async (
    podcastId: number,
    scheduleId: number
  ): Promise<PodcastScheduleResponse> => {
    return apiClient.post(PODCAST_SCHEDULE_ENDPOINTS.DEACTIVATE(podcastId, scheduleId));
  },
};

// ============================================================================
// Admin Schedule Functions (System-level)
// ============================================================================

/**
 * Admin-level system scheduling API
 *
 * Allows admins to schedule system tasks like RSS fetching, article classification,
 * and episode generation.
 */
export const adminSchedules = {
  /**
   * List all system schedules
   *
   * @param params - Optional query parameters
   * @param params.taskType - Filter by task type
   * @param params.activeOnly - Show only active schedules
   * @returns Array of admin schedules
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   */
  list: async (params?: {
    taskType?: 'episode_generation' | 'rss_fetch_single' | 'rss_fetch_all' | 'classify_articles';
    activeOnly?: boolean;
  }): Promise<AdminScheduleResponse[]> => {
    return apiClient.get(ADMIN_SCHEDULE_ENDPOINTS.LIST, { params });
  },

  /**
   * Create a new system schedule
   *
   * @param data - Schedule creation data with task type and payload template
   * @returns Created schedule
   * @throws 400 if task type or cron expression is invalid
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   */
  create: async (data: AdminScheduleCreateRequest): Promise<AdminScheduleResponse> => {
    return apiClient.post(ADMIN_SCHEDULE_ENDPOINTS.CREATE, data);
  },

  /**
   * Get system schedule details
   *
   * @param scheduleId - Schedule ID
   * @returns Schedule details
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   * @throws 404 if schedule not found
   */
  get: async (scheduleId: number): Promise<AdminScheduleResponse> => {
    return apiClient.get(ADMIN_SCHEDULE_ENDPOINTS.DETAIL(scheduleId));
  },

  /**
   * Update a system schedule
   *
   * @param scheduleId - Schedule ID
   * @param data - Schedule update data
   * @returns Updated schedule
   * @throws 400 if cron expression is invalid
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   * @throws 404 if schedule not found
   */
  update: async (
    scheduleId: number,
    data: AdminScheduleUpdateRequest
  ): Promise<AdminScheduleResponse> => {
    return apiClient.patch(ADMIN_SCHEDULE_ENDPOINTS.UPDATE(scheduleId), data);
  },

  /**
   * Delete a system schedule
   *
   * @param scheduleId - Schedule ID
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   * @throws 404 if schedule not found
   */
  delete: async (scheduleId: number): Promise<void> => {
    return apiClient.delete(ADMIN_SCHEDULE_ENDPOINTS.DELETE(scheduleId));
  },

  /**
   * Activate a system schedule
   *
   * @param scheduleId - Schedule ID
   * @returns Updated schedule with isActive=true
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   * @throws 404 if schedule not found
   */
  activate: async (scheduleId: number): Promise<AdminScheduleResponse> => {
    return apiClient.post(ADMIN_SCHEDULE_ENDPOINTS.ACTIVATE(scheduleId));
  },

  /**
   * Deactivate a system schedule
   *
   * @param scheduleId - Schedule ID
   * @returns Updated schedule with isActive=false
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   * @throws 404 if schedule not found
   */
  deactivate: async (scheduleId: number): Promise<AdminScheduleResponse> => {
    return apiClient.post(ADMIN_SCHEDULE_ENDPOINTS.DEACTIVATE(scheduleId));
  },
};
```

---

## Search and Replace Commands

To help automate the updates, use these search patterns:

### 1. Find all snake_case field usages (Schedules-specific):
```bash
cd /home/user/podforger/frontend

# Find all files with snake_case schedule field names
rg "task_type|cron_expression|is_active|next_run_at|last_run_at|run_count|last_task_id|page_size|queued_task_id|day_of_week|time_of_day|payload(?!Template)" \
   src/admin/resources/task-queue/ \
   components/podcasts/ \
   --type ts -l
```

### 2. Replace patterns (use your editor's find/replace):

**Pattern 1: Task Queue Types**
- Find: `task_type`
- Replace: `taskType`

- Find: `cron_expression`
- Replace: `cronExpression`

- Find: `is_active`
- Replace: `isActive`

- Find: `next_run_at`
- Replace: `nextRun`

- Find: `last_run_at`
- Replace: `lastRun`

- Find: `run_count`
- Replace: `runCount`

- Find: `last_task_id`
- Replace: `lastTaskId`

- Find: `page_size`
- Replace: `pageSize`

- Find: `queued_task_id`
- Replace: `queuedTaskId`

**Pattern 2: Schedule Selector**
- Find: `day_of_week`
- Replace: `dayOfWeek`

- Find: `time_of_day`
- Replace: `timeOfDay`

**Pattern 3: Payload Field**
- Find: `payload: Record<string, any>` (in schedule types only)
- Replace: `payloadTemplate: Record<string, any>`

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
rg "from '@/types/api/schedules.generated'" src/ --type ts
```

**Expected**: At least 1 file importing generated types (schedules.ts)

### 3. No Snake Case Usage
```bash
# Verify no snake_case field access (schedules fields)
rg "\\.task_type|\\.cron_expression|\\.is_active|\\.next_run_at|\\.last_run_at" \
   src/admin/resources/task-queue/ \
   components/podcasts/ \
   --type ts
```

**Expected**: 0 results (all converted to camelCase)

### 4. API Endpoint Constants Exist
```bash
# Verify schedule endpoints are defined
rg "PODCAST_SCHEDULE_ENDPOINTS|ADMIN_SCHEDULE_ENDPOINTS" lib/api/endpoints.ts --type ts
```

**Expected**: Both constants defined

---

## Validation Steps

### 1. Podcast Schedule Management
- Navigate to a podcast detail page
- Create a new schedule with cron expression "0 9 * * *"
- List should display the schedule with correct field names
- Edit the schedule to change time to "0 10 * * *"
- Activate/deactivate toggle should work
- Delete schedule should work
- No console errors about missing fields

### 2. Admin Schedule Management
- Navigate to `/admin/schedules`
- List should show all system schedules
- Filter by task type should work
- Filter by active only should work
- Create new RSS fetch schedule:
  ```json
  {
    "taskType": "rss_fetch_single",
    "payloadTemplate": {"sourceId": 1},
    "cronExpression": "0 */6 * * *",
    "description": "Fetch RSS every 6 hours",
    "isActive": true
  }
  ```
- Schedule should appear in list
- Edit, activate, deactivate, delete should all work
- No console errors

### 3. Schedule Selector Component
- Use ScheduleSelector in a form
- Select frequency, day of week, time of day
- Component should use camelCase internally
- Form submission should work correctly
- No console errors

---

## Critical Rules

**DO NOT**:
- ❌ Change API endpoint URLs
- ❌ Modify authentication logic flow
- ❌ Remove error handling
- ❌ Change UI component behavior
- ❌ Modify any business logic

**DO**:
- ✅ Only change field names from snake_case to camelCase
- ✅ Import and use generated types
- ✅ Add missing fields (scheduleId, createdAt, payloadTemplate)
- ✅ Remove incorrect fields from update request (task_type, is_active)
- ✅ Maintain all existing functionality
- ✅ Keep all error handling intact
- ✅ Add comprehensive JSDoc comments

---

## Summary of Changes

| File | Changes Required | Fields Updated |
|------|-----------------|----------------|
| task-queue/types.ts | Fix all schedule types, add missing fields | task_type, cron_expression, is_active, next_run_at, last_run_at, run_count, last_task_id, page_size, queued_task_id, payload |
| ScheduleSelector.tsx | Fix ScheduleValue interface | day_of_week, time_of_day |
| endpoints.ts | Add schedule endpoints | 14 endpoints (7 podcast + 7 admin) |
| schedules.ts (NEW) | Create API client | 14 functions with full JSDoc |

**Total Files**: 4 (2 updates + 2 new)
**Total Field Conversions**: 11+
**New API Functions**: 14

---

## Expected Outcome

After applying these changes:

1. ✅ Frontend sends camelCase requests to backend
2. ✅ Frontend receives camelCase responses from backend
3. ✅ TypeScript enforces correct field names at compile time
4. ✅ No runtime errors from field name mismatches
5. ✅ Generated types are the single source of truth
6. ✅ Contract changes auto-propagate to frontend via type regeneration
7. ✅ Complete API integration for all 14 schedule endpoints
8. ✅ Type-safe API client with comprehensive error documentation

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/schedules-api.yaml`
- **Generated Types**: `frontend/src/types/api/schedules.generated.ts`
- **Frontend Mismatches Report**: `docs/reports/contract-extraction/schedules-frontend-mismatches.md`
- **Backend Updates**: `docs/reports/contract-extraction/schedules-backend-updates.md`

---

**Agent Instructions**: Read this entire document, then update all 2 existing frontend files and create 2 new API files with the exact changes specified above. Use the generated types from `@/types/api/schedules.generated` and replace all snake_case field names with camelCase equivalents. Implement complete API integration for all 14 schedule endpoints with comprehensive error handling and JSDoc documentation.
