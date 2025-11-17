# Schedules API - Frontend Compliance Report

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/schedules-api.yaml`
**Frontend Scanned**: `frontend/src/admin/`, `frontend/lib/`, `frontend/components/`

---

## Summary

- **Total Endpoints in Contract**: 14 (7 podcast schedules + 7 admin schedules)
- **Frontend API Calls Found**: 0 (no API integration implemented yet)
- **Frontend Type Definitions**: 2 files with schedule types
- **CRITICAL Issues (Field Name Mismatches)**: 11 snake_case fields requiring conversion
- **HIGH Issues (Missing API Integration)**: 14 endpoints not yet implemented
- **MEDIUM Issues**: 1 (ScheduleValue interface uses inconsistent naming)
- **Compliance Status**: ❌ **FAILING** (0% API integration, 100% field name mismatches)

---

## CRITICAL Issues (Field Name Mismatches)

### Issue 1: Admin ScheduledTask Types - All Fields Use snake_case

**File**: `frontend/src/admin/resources/task-queue/types.ts:44-54`

**Current Type Definition**:
```typescript
export interface ScheduledTask {
  id: number;
  task_type: string;                // ❌ snake_case
  cron_expression: string;          // ❌ snake_case
  payload: Record<string, any>;
  is_active: boolean;               // ❌ snake_case
  description?: string;
  next_run_at?: string;             // ❌ snake_case (also wrong field name)
  last_run_at?: string;             // ❌ snake_case (also wrong field name)
  run_count: number;                // ❌ snake_case
  last_task_id?: number;            // ❌ snake_case
}
```

**Contract Field Names (camelCase)**:
```yaml
AdminScheduleResponse:
  properties:
    scheduleId: integer        # ✅ camelCase (missing in frontend)
    taskType: string          # ✅ camelCase
    payloadTemplate: object   # ✅ camelCase (frontend uses 'payload')
    cronExpression: string    # ✅ camelCase
    isActive: boolean         # ✅ camelCase
    nextRun: string          # ✅ camelCase (frontend uses next_run_at)
    lastRun: string          # ✅ camelCase (frontend uses last_run_at)
    runCount: integer        # ✅ camelCase
    lastTaskId: integer      # ✅ camelCase
    createdAt: string        # ✅ camelCase (missing in frontend)
```

**Required Fix**:
```typescript
// frontend/src/admin/resources/task-queue/types.ts
export interface ScheduledTask {
  scheduleId: number;              // ✅ camelCase + renamed from 'id'
  taskType: string;                // ✅ camelCase
  payloadTemplate: Record<string, any>; // ✅ camelCase + renamed
  cronExpression: string;          // ✅ camelCase
  description?: string;
  isActive: boolean;               // ✅ camelCase
  nextRun?: string;                // ✅ camelCase + renamed
  lastRun?: string;                // ✅ camelCase + renamed
  runCount: number;                // ✅ camelCase
  lastTaskId?: number;             // ✅ camelCase
  createdAt: string;               // ✅ camelCase + added
}
```

**Impact**: When API integration happens, all requests/responses will fail due to field name mismatches.
**Severity**: 🔴 **CRITICAL**
**Must Fix Before**: API integration

---

### Issue 2: ScheduledTaskCreateRequest - All Fields Use snake_case

**File**: `frontend/src/admin/resources/task-queue/types.ts:66-72`

**Current Type**:
```typescript
export interface ScheduledTaskCreateRequest {
  task_type: string;           // ❌ snake_case
  cron_expression: string;     // ❌ snake_case
  payload: Record<string, any>;
  is_active: boolean;          // ❌ snake_case
  description?: string;
}
```

**Contract Schema** (`AdminScheduleCreateRequest`):
```yaml
AdminScheduleCreateRequest:
  properties:
    taskType: string          # ✅ camelCase
    payloadTemplate: object   # ✅ camelCase
    cronExpression: string    # ✅ camelCase
    description: string
    isActive: boolean         # ✅ camelCase
```

**Required Fix**:
```typescript
export interface ScheduledTaskCreateRequest {
  taskType: string;                // ✅ camelCase
  payloadTemplate: Record<string, any>; // ✅ camelCase
  cronExpression: string;          // ✅ camelCase
  description?: string;
  isActive: boolean;               // ✅ camelCase (default: true)
}
```

**Impact**: Backend will reject all create requests (400 Bad Request)
**Severity**: 🔴 **CRITICAL**

---

### Issue 3: ScheduledTaskUpdateRequest - All Fields Use snake_case

**File**: `frontend/src/admin/resources/task-queue/types.ts:74-80`

**Current Type**:
```typescript
export interface ScheduledTaskUpdateRequest {
  task_type: string;           // ❌ snake_case
  cron_expression: string;     // ❌ snake_case
  payload: Record<string, any>;
  is_active: boolean;          // ❌ snake_case
  description?: string;
}
```

**Contract Schema** (`AdminScheduleUpdateRequest`):
```yaml
AdminScheduleUpdateRequest:
  properties:
    cronExpression: string?   # ✅ camelCase (optional)
    description: string?
    payloadTemplate: object?  # ✅ camelCase (optional)
```

**Required Fix**:
```typescript
export interface ScheduledTaskUpdateRequest {
  cronExpression?: string;           // ✅ camelCase + optional
  description?: string;
  payloadTemplate?: Record<string, any>; // ✅ camelCase + optional
  // Note: task_type and is_active should NOT be in update request
}
```

**Impact**: Backend will reject all update requests (400 Bad Request)
**Severity**: 🔴 **CRITICAL**
**Additional Issue**: Update request should not include `task_type` or `is_active` fields

---

### Issue 4: ScheduledTaskTestExecuteResponse - Uses snake_case

**File**: `frontend/src/admin/resources/task-queue/types.ts:82-88`

**Current Type**:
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

**Impact**: Response parsing will fail if this endpoint exists
**Severity**: 🟠 **HIGH**
**Note**: This endpoint is not in the extracted contract - may be deprecated or custom

---

### Issue 5: ScheduledTaskListResponse - Uses snake_case

**File**: `frontend/src/admin/resources/task-queue/types.ts:59-64`

**Current Type**:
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

**Impact**: Pagination data parsing will fail
**Severity**: 🟠 **HIGH**
**Additional Note**: Contract returns `ScheduledTask[]` directly, not wrapped in response object

---

### Issue 6: ScheduleValue Interface - Inconsistent Naming

**File**: `frontend/components/podcasts/ScheduleSelector.tsx:25-29`

**Current Type**:
```typescript
export interface ScheduleValue {
  frequency: 'daily' | 'weekly' | 'monthly' | 'manual';
  day_of_week: number | null;  // ❌ snake_case
  time_of_day: string | null;  // ❌ snake_case
}
```

**Required Fix** (for UI consistency):
```typescript
export interface ScheduleValue {
  frequency: 'daily' | 'weekly' | 'monthly' | 'manual';
  dayOfWeek: number | null;    // ✅ camelCase
  timeOfDay: string | null;    // ✅ camelCase
}
```

**Impact**: UI component uses snake_case, inconsistent with API types
**Severity**: 🟡 **MEDIUM** (UI-only, but should match API naming convention)
**Note**: This is for the ScheduleSelector UI component, not directly the API schema

---

## HIGH Issues (Missing API Integration)

### Issue 7: No API Endpoints Defined for Schedules

**Missing in**: `frontend/lib/api/endpoints.ts`

**Current State**: No SCHEDULE_ENDPOINTS constant exists

**Required Addition**:
```typescript
// frontend/lib/api/endpoints.ts

export const PODCAST_SCHEDULE_ENDPOINTS = {
  // Podcast-level schedules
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

**Impact**: No way to call schedule APIs from frontend
**Severity**: 🟠 **HIGH**

---

### Issue 8: No API Client Functions for Schedules

**Missing in**: `frontend/lib/api/client.ts` or dedicated schedule API file

**Required**: API client functions for all 14 endpoints

**Example Implementation Needed**:
```typescript
// frontend/lib/api/schedules.ts (new file)
import { apiClient } from './client';
import { PODCAST_SCHEDULE_ENDPOINTS, ADMIN_SCHEDULE_ENDPOINTS } from './endpoints';
import type {
  PodcastScheduleCreateRequest,
  PodcastScheduleUpdateRequest,
  PodcastScheduleResponse,
  AdminScheduleCreateRequest,
  AdminScheduleUpdateRequest,
  AdminScheduleResponse,
} from './types';

// Podcast schedule functions
export const podcastSchedules = {
  list: async (podcastId: number): Promise<PodcastScheduleResponse[]> => {
    return apiClient.get(PODCAST_SCHEDULE_ENDPOINTS.LIST(podcastId));
  },

  create: async (
    podcastId: number,
    data: PodcastScheduleCreateRequest
  ): Promise<PodcastScheduleResponse> => {
    return apiClient.post(PODCAST_SCHEDULE_ENDPOINTS.CREATE(podcastId), data);
  },

  get: async (
    podcastId: number,
    scheduleId: number
  ): Promise<PodcastScheduleResponse> => {
    return apiClient.get(PODCAST_SCHEDULE_ENDPOINTS.DETAIL(podcastId, scheduleId));
  },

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

  delete: async (podcastId: number, scheduleId: number): Promise<void> => {
    return apiClient.delete(PODCAST_SCHEDULE_ENDPOINTS.DELETE(podcastId, scheduleId));
  },

  activate: async (
    podcastId: number,
    scheduleId: number
  ): Promise<PodcastScheduleResponse> => {
    return apiClient.post(PODCAST_SCHEDULE_ENDPOINTS.ACTIVATE(podcastId, scheduleId));
  },

  deactivate: async (
    podcastId: number,
    scheduleId: number
  ): Promise<PodcastScheduleResponse> => {
    return apiClient.post(PODCAST_SCHEDULE_ENDPOINTS.DEACTIVATE(podcastId, scheduleId));
  },
};

// Admin schedule functions
export const adminSchedules = {
  list: async (params?: {
    taskType?: string;
    activeOnly?: boolean;
  }): Promise<AdminScheduleResponse[]> => {
    return apiClient.get(ADMIN_SCHEDULE_ENDPOINTS.LIST, { params });
  },

  create: async (data: AdminScheduleCreateRequest): Promise<AdminScheduleResponse> => {
    return apiClient.post(ADMIN_SCHEDULE_ENDPOINTS.CREATE, data);
  },

  get: async (scheduleId: number): Promise<AdminScheduleResponse> => {
    return apiClient.get(ADMIN_SCHEDULE_ENDPOINTS.DETAIL(scheduleId));
  },

  update: async (
    scheduleId: number,
    data: AdminScheduleUpdateRequest
  ): Promise<AdminScheduleResponse> => {
    return apiClient.patch(ADMIN_SCHEDULE_ENDPOINTS.UPDATE(scheduleId), data);
  },

  delete: async (scheduleId: number): Promise<void> => {
    return apiClient.delete(ADMIN_SCHEDULE_ENDPOINTS.DELETE(scheduleId));
  },

  activate: async (scheduleId: number): Promise<AdminScheduleResponse> => {
    return apiClient.post(ADMIN_SCHEDULE_ENDPOINTS.ACTIVATE(scheduleId));
  },

  deactivate: async (scheduleId: number): Promise<AdminScheduleResponse> => {
    return apiClient.post(ADMIN_SCHEDULE_ENDPOINTS.DEACTIVATE(scheduleId));
  },
};
```

**Impact**: No API integration possible
**Severity**: 🟠 **HIGH**

---

## Recommendations

### Immediate Actions (CRITICAL Fixes)

#### 1. Fix All Field Name Mismatches in Frontend Types

**Action**: Update all schedule-related types to use camelCase

**Files to Update**:
- `frontend/src/admin/resources/task-queue/types.ts` (lines 44-98)
- `frontend/components/podcasts/ScheduleSelector.tsx` (lines 25-29)

**Search and Replace Pattern**:
```bash
# Find all snake_case schedule fields in frontend
rg "(task_type|cron_expression|is_active|next_run_at|last_run_at|run_count|last_task_id|page_size|queued_task_id|day_of_week|time_of_day)" frontend/src/admin/resources/task-queue/types.ts frontend/components/podcasts/ScheduleSelector.tsx --type ts
```

**Replacement Map**:
- `task_type` → `taskType`
- `cron_expression` → `cronExpression`
- `is_active` → `isActive`
- `next_run_at` → `nextRun`
- `last_run_at` → `lastRun`
- `run_count` → `runCount`
- `last_task_id` → `lastTaskId`
- `page_size` → `pageSize`
- `queued_task_id` → `queuedTaskId`
- `day_of_week` → `dayOfWeek`
- `time_of_day` → `timeOfDay`
- `payload` → `payloadTemplate` (for schedule types only)

#### 2. Add Missing Fields to Frontend Types

**ScheduledTask Response** should include:
- `scheduleId` (instead of `id`)
- `createdAt` (currently missing)
- `payloadTemplate` (instead of `payload`)

#### 3. Remove Incorrect Fields from Update Request

**ScheduledTaskUpdateRequest** should NOT include:
- `task_type` (cannot be changed)
- `is_active` (use activate/deactivate endpoints instead)

---

### After Contract Validation

#### 4. Add API Endpoints Constants

**File**: `frontend/lib/api/endpoints.ts`

Add `PODCAST_SCHEDULE_ENDPOINTS` and `ADMIN_SCHEDULE_ENDPOINTS` constants (see Issue 7 above)

#### 5. Create API Client Functions

**New File**: `frontend/lib/api/schedules.ts`

Implement `podcastSchedules` and `adminSchedules` API clients (see Issue 8 above)

#### 6. Update Frontend Types File

**File**: `frontend/lib/api/types.ts`

Add contract-compliant types:
```typescript
// Podcast schedule types
export interface PodcastScheduleCreateRequest {
  cronExpression: string;
  description?: string;
  isActive?: boolean;
}

export interface PodcastScheduleUpdateRequest {
  cronExpression?: string;
  description?: string;
}

export interface PodcastScheduleResponse {
  scheduleId: number;
  podcastId: number;
  taskType: string;
  cronExpression: string;
  description: string | null;
  isActive: boolean;
  nextRun: string | null;
  lastRun: string | null;
  runCount: number;
  createdAt: string;
}

// Admin schedule types
export interface AdminScheduleCreateRequest {
  taskType: 'episode_generation' | 'rss_fetch_single' | 'rss_fetch_all' | 'classify_articles';
  payloadTemplate: Record<string, any>;
  cronExpression: string;
  description?: string;
  isActive?: boolean;
}

export interface AdminScheduleUpdateRequest {
  cronExpression?: string;
  description?: string;
  payloadTemplate?: Record<string, any>;
}

export interface AdminScheduleResponse {
  scheduleId: number;
  taskType: string;
  payloadTemplate: Record<string, any>;
  cronExpression: string;
  description: string | null;
  isActive: boolean;
  nextRun: string | null;
  lastRun: string | null;
  runCount: number;
  lastTaskId: number | null;
  createdAt: string;
}
```

#### 7. Generate TypeScript Types from Contract (Future)

**After backend Pydantic adaptation is complete**, run type generation:
```bash
# Install openapi-typescript generator
npm install --save-dev openapi-typescript

# Generate types
npx openapi-typescript api-contracts/v1/schedules-api.yaml --output frontend/src/types/schedules-api.generated.ts
```

**Usage in Frontend**:
```typescript
import type { components } from '@/types/schedules-api.generated';

type PodcastScheduleResponse = components['schemas']['PodcastScheduleResponse'];
type AdminScheduleCreateRequest = components['schemas']['AdminScheduleCreateRequest'];
```

---

## Type Generation Preview

**After running** `npx openapi-typescript api-contracts/v1/schedules-api.yaml`:

**Generated TypeScript** (`frontend/src/types/schedules-api.generated.ts`):
```typescript
// Auto-generated from api-contracts/v1/schedules-api.yaml
// DO NOT EDIT MANUALLY

export interface components {
  schemas: {
    PodcastScheduleCreateRequest: {
      cronExpression: string;
      description?: string;
      isActive?: boolean;
    };

    PodcastScheduleUpdateRequest: {
      cronExpression?: string;
      description?: string;
    };

    PodcastScheduleResponse: {
      scheduleId: number;
      podcastId: number;
      taskType: string;
      cronExpression: string;
      description: string | null;
      isActive: boolean;
      nextRun: string | null;
      lastRun: string | null;
      runCount: number;
      createdAt: string;
    };

    AdminScheduleCreateRequest: {
      taskType: 'episode_generation' | 'rss_fetch_single' | 'rss_fetch_all' | 'classify_articles';
      payloadTemplate: { [key: string]: any };
      cronExpression: string;
      description?: string;
      isActive?: boolean;
    };

    AdminScheduleUpdateRequest: {
      cronExpression?: string;
      description?: string;
      payloadTemplate?: { [key: string]: any };
    };

    AdminScheduleResponse: {
      scheduleId: number;
      taskType: string;
      payloadTemplate: { [key: string]: any };
      cronExpression: string;
      description: string | null;
      isActive: boolean;
      nextRun: string | null;
      lastRun: string | null;
      runCount: number;
      lastTaskId: number | null;
      createdAt: string;
    };

    ErrorResponse: {
      detail: string;
    };
  };
}

export interface paths {
  '/api/v1/podcasts/{podcastId}/schedules': {
    post: {
      parameters: {
        path: {
          podcastId: number;
        };
      };
      requestBody: {
        content: {
          'application/json': components['schemas']['PodcastScheduleCreateRequest'];
        };
      };
      responses: {
        201: {
          content: {
            'application/json': components['schemas']['PodcastScheduleResponse'];
          };
        };
      };
    };
    // ... more operations
  };
  // ... more paths
}
```

---

## Testing Checklist

### Before API Integration

- [ ] Update all frontend types to camelCase
- [ ] Fix field name mismatches in ScheduledTask types
- [ ] Add missing fields (scheduleId, createdAt, payloadTemplate)
- [ ] Remove incorrect fields from update request
- [ ] Update ScheduleValue interface to camelCase
- [ ] Add API endpoint constants
- [ ] Create API client functions

### After Backend Adaptation

- [ ] Backend accepts camelCase requests (test with Postman/curl)
- [ ] Backend returns camelCase responses
- [ ] All 14 endpoints working with camelCase

### Integration Testing

- [ ] Create podcast schedule (POST)
- [ ] List podcast schedules (GET)
- [ ] Get schedule details (GET)
- [ ] Update schedule (PATCH)
- [ ] Activate schedule (POST)
- [ ] Deactivate schedule (POST)
- [ ] Delete schedule (DELETE)
- [ ] Create admin schedule (POST)
- [ ] List admin schedules with filters (GET)
- [ ] Admin schedule CRUD operations

---

## Summary of Required Changes

### Frontend Files to Update

1. **`frontend/src/admin/resources/task-queue/types.ts`**
   - Convert all snake_case fields to camelCase
   - Add missing fields (scheduleId, createdAt)
   - Fix field name: `payload` → `payloadTemplate`
   - Fix field names: `next_run_at` → `nextRun`, `last_run_at` → `lastRun`
   - Remove `task_type` and `is_active` from update request

2. **`frontend/components/podcasts/ScheduleSelector.tsx`**
   - Convert `day_of_week` → `dayOfWeek`
   - Convert `time_of_day` → `timeOfDay`
   - Update all usages in component

3. **`frontend/lib/api/endpoints.ts`**
   - Add `PODCAST_SCHEDULE_ENDPOINTS` constant
   - Add `ADMIN_SCHEDULE_ENDPOINTS` constant

4. **`frontend/lib/api/types.ts`** (or new `schedules.ts`)
   - Add contract-compliant schedule types
   - Use camelCase for all fields

5. **`frontend/lib/api/schedules.ts`** (new file)
   - Create API client functions for all 14 endpoints
   - Export `podcastSchedules` and `adminSchedules` objects

### Estimated Effort

- **Type Updates**: ~2 hours (careful find-replace + testing)
- **API Integration**: ~4 hours (endpoints + client + testing)
- **Type Generation Setup**: ~1 hour (after backend adaptation)
- **Total**: ~7 hours

---

## Document Status

**Status**: ✅ COMPLETE
**Version**: 1.0
**Next Step**: Backend Pydantic adaptation (see schedules-backend-updates.md)

---

**Contract Validation**: ✅ PASSED (`openapi-spec-validator`)
**Field Naming Standard**: camelCase (contract enforces this)
**Frontend Compliance**: ❌ FAILING (0% integration, 100% naming mismatches)
**Ready for**: Backend adaptation + Frontend type fixes
