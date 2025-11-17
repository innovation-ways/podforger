# AI Agent Prompt: Update Frontend for Podcasts Enhanced API Contract Compliance

**Contract**: `api-contracts/v1/podcasts-enhanced-api.yaml`
**Generated Types**: `frontend/src/types/api/podcasts-enhanced.generated.ts`
**Task**: Remove runtime snake_case transformation and use generated types
**Standard**: OpenAPI contract uses camelCase, frontend already uses camelCase internally

---

## Objective

Update the frontend code to use contract-generated types and remove the runtime snake_case transformation. The frontend already uses camelCase internally, so this is primarily a cleanup task.

**Key Requirements**:
- ✅ Import and use generated types from `@/types/api/podcasts-enhanced.generated`
- ✅ Remove `toSnakeCase` transformation function (no longer needed)
- ✅ Remove runtime transformations in API calls
- ✅ Replace manual type definitions with generated types
- ✅ Maintain all existing functionality

**Current Status**:
- Frontend already uses camelCase internally ✅
- Has runtime transformation to snake_case for backend ⚠️ (remove this)
- Manual type definitions in `wizard.ts` (replace with generated)
- Backend needs updates first (10 models, ~30 fields)

---

## Generated Types Location

After running the type generation script, import types from:
```typescript
import {
  // Podcast Update Types
  PodcastUpdateRequest,
  PodcastScheduleUpdate,

  // Enhanced Detail Types
  EnhancedPodcastDetailResponse,
  PodcastResponse,
  CasterResponse,
  ContentAreaResponse,
  PodcastStatsResponse,

  // Episode Segment Types
  SegmentResponse,
  EpisodeMetadataUpdateRequest,
  EpisodeShareResponse,

  // Cover Image Types
  CoverImageUploadRequest,

  // Error Types
  ErrorResponse,
  ValidationError
} from '@/types/api/podcasts-enhanced.generated';
```

---

## Files to Update

### Summary
- **1 hooks file** (usePodcasts.ts - remove toSnakeCase transformation)
- **1 types file** (wizard.ts - replace manual types with generated)
- **Total changes**: Remove ~20 lines of transformation code + type imports

---

## File 1: `frontend/lib/hooks/usePodcasts.ts`

**Issues**:
- Lines 22-35: `toSnakeCase` transformation function (remove)
- Lines 85, 92, 99: Runtime transformations in mutations (remove)

### Current Code (lines 22-105):
```typescript
/**
 * Transform camelCase object to snake_case for API
 * ❌ REMOVE THIS - Backend will accept camelCase after updates
 */
function toSnakeCase(obj: any): any {
  if (obj === null || obj === undefined) return obj;
  if (Array.isArray(obj)) return obj.map(toSnakeCase);
  if (typeof obj !== 'object') return obj;

  const snakeObj: any = {};
  for (const key in obj) {
    if (obj.hasOwnProperty(key)) {
      const snakeKey = key.replace(/[A-Z]/g, letter => `_${letter.toLowerCase()}`);
      snakeObj[snakeKey] = toSnakeCase(obj[key]);
    }
  }
  return snakeObj;
}

// ... later in the file ...

export function useCreatePodcast() {
  return useMutation({
    mutationFn: async (data: PodcastCreateRequest) => {
      // ❌ REMOVE transformation
      const snakeCaseData = toSnakeCase(data);

      return apiClient<Podcast>(PODCAST_ENDPOINTS.CREATE, {
        method: 'POST',
        body: JSON.stringify(snakeCaseData),  // ❌ Using transformed data
      });
    },
  });
}

export function useUpdatePodcast() {
  return useMutation({
    mutationFn: async ({ id, data }: { id: number; data: PodcastUpdateRequest }) => {
      // ❌ REMOVE transformation
      const snakeCaseData = toSnakeCase(data);

      return apiClient<Podcast>(PODCAST_ENDPOINTS.UPDATE(id), {
        method: 'PUT',
        body: JSON.stringify(snakeCaseData),  // ❌ Using transformed data
      });
    },
  });
}
```

### Required Fix:
```typescript
// ✅ REMOVE toSnakeCase function entirely

import { PodcastCreateRequest, PodcastUpdateRequest, PodcastResponse } from '@/types/api/podcasts-enhanced.generated';

// ... other imports ...

export function useCreatePodcast() {
  return useMutation({
    mutationFn: async (data: PodcastCreateRequest) => {
      // ✅ Send camelCase directly - backend now accepts it
      return apiClient<PodcastResponse>(PODCAST_ENDPOINTS.CREATE, {
        method: 'POST',
        body: JSON.stringify(data),  // ✅ No transformation needed
      });
    },
  });
}

export function useUpdatePodcast() {
  return useMutation({
    mutationFn: async ({ id, data }: { id: number; data: PodcastUpdateRequest }) => {
      // ✅ Send camelCase directly - backend now accepts it
      return apiClient<PodcastResponse>(PODCAST_ENDPOINTS.UPDATE(id), {
        method: 'PUT',
        body: JSON.stringify(data),  // ✅ No transformation needed
      });
    },
  });
}
```

**Changes**:
1. **Remove** `toSnakeCase` function (lines 22-35) ✅
2. **Remove** `toSnakeCase(data)` calls in mutations ✅
3. **Import** generated types instead of manual types ✅
4. **Send** camelCase data directly to backend ✅

**Note**: This change depends on backend Pydantic models having `Field(alias="camelCase")` configured. Backend updates MUST be completed first.

---

## File 2: `frontend/lib/types/wizard.ts`

**Issues**:
- Manual type definitions (replace with generated types)
- All types already use camelCase ✅ (no field name changes needed)

### Current Code (excerpt):
```typescript
export interface Podcast {
  podcastId: number;           // ✅ Already camelCase
  userId: number;              // ✅ Already camelCase
  title: string;
  description: string;
  topicKeywords?: string[];    // ✅ Already camelCase
  targetDurationMinutes: number; // ✅ Already camelCase
  episodeFrequency: EpisodeFrequency; // ✅ Already camelCase
  publicationSchedule?: {      // ✅ Already camelCase
    dayOfWeek?: number;
    timeOfDay: string;
  };
  hostCasterId: number | null; // ✅ Already camelCase
  guestCasterIds: number[];    // ✅ Already camelCase
  contentAreaIds: number[];    // ✅ Already camelCase
  isPublic: boolean;           // ✅ Already camelCase
  isActive: boolean;           // ✅ Already camelCase
  createdDate: string;         // ✅ Already camelCase
}

export interface PodcastCreateRequest {
  title: string;
  description: string;
  topicKeywords?: string[];
  targetDurationMinutes: number;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule?: PublicationSchedule;
  hostCasterId: number;
  guestCasterIds?: number[];
  contentAreaIds: number[];
}

// ... more manual types ...
```

### Required Fix:
```typescript
// ✅ Replace manual types with generated types
import {
  PodcastResponse,
  PodcastCreateRequest,
  PodcastUpdateRequest,
  PodcastScheduleUpdate,
  EnhancedPodcastDetailResponse,
  CasterResponse,
  ContentAreaResponse,
  PodcastStatsResponse,
  SegmentResponse,
  EpisodeMetadataUpdateRequest,
  EpisodeShareResponse,
  CoverImageUploadRequest
} from '@/types/api/podcasts-enhanced.generated';

// ✅ Re-export for convenience (optional)
export type {
  PodcastResponse as Podcast,
  PodcastCreateRequest,
  PodcastUpdateRequest,
  PodcastScheduleUpdate,
  EnhancedPodcastDetailResponse,
  CasterResponse,
  ContentAreaResponse,
  PodcastStatsResponse,
  SegmentResponse,
  EpisodeMetadataUpdateRequest,
  EpisodeShareResponse,
  CoverImageUploadRequest
};

// ✅ Keep local enums if not in generated types
export type EpisodeFrequency =
  | 'daily'
  | 'weekly'
  | 'weekly_custom'
  | 'monthly'
  | 'manual';
```

**Changes**:
1. **Remove** all manual type definitions ✅
2. **Import** generated types from contract ✅
3. **Re-export** for convenience (optional) ✅
4. **Keep** local enums if needed ✅

---

## File 3: Components Using F058 Endpoints (if they exist)

**Note**: The frontend analysis shows F058 endpoints are not yet integrated. This section is for future reference when components are added.

### Example: Enhanced Podcast Detail View

**If you create a component to display enhanced podcast details**:

```typescript
import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { EnhancedPodcastDetailResponse } from '@/types/api/podcasts-enhanced.generated';

interface EnhancedPodcastDetailProps {
  podcastId: number;
}

export function EnhancedPodcastDetail({ podcastId }: EnhancedPodcastDetailProps) {
  const { data: podcast, isLoading } = useQuery({
    queryKey: ['podcast', 'enhanced', podcastId],
    queryFn: async () => {
      const response = await fetch(`/api/v1/podcasts/${podcastId}/enhanced`);
      const data: EnhancedPodcastDetailResponse = await response.json();
      return data;
    }
  });

  if (isLoading) return <div>Loading...</div>;
  if (!podcast) return <div>Podcast not found</div>;

  return (
    <div>
      <h1>{podcast.title}</h1>
      <p>{podcast.description}</p>

      {/* Display casters with role */}
      <section>
        <h2>Casters</h2>
        {podcast.casters.map((caster) => (
          <div key={caster.casterId}>
            <span>{caster.casterName}</span>
            <span>({caster.role})</span>
            <span>{caster.languageCode}</span>
          </div>
        ))}
      </section>

      {/* Display content areas */}
      <section>
        <h2>Content Areas</h2>
        {podcast.contentAreas.map((area) => (
          <div key={area.areaId}>
            <h3>{area.areaName}</h3>
            <p>{area.areaDescription}</p>
          </div>
        ))}
      </section>

      {/* Display stats */}
      <section>
        <h2>Statistics</h2>
        <dl>
          <dt>Episodes:</dt>
          <dd>{podcast.stats.episodeCount}</dd>

          <dt>Total Duration:</dt>
          <dd>{podcast.stats.totalDurationMinutes} minutes</dd>

          {podcast.stats.lastEpisodeDate && (
            <>
              <dt>Last Episode:</dt>
              <dd>{new Date(podcast.stats.lastEpisodeDate).toLocaleDateString()}</dd>
            </>
          )}
        </dl>
      </section>
    </div>
  );
}
```

**Key Points**:
- ✅ Import `EnhancedPodcastDetailResponse` type
- ✅ Access nested objects with correct field names (camelCase)
- ✅ No transformation needed (backend returns camelCase)

---

## Testing Requirements

After making changes, verify:

### 1. TypeScript Type Check
```bash
cd frontend
npm run typecheck
```

**Expected**: No type errors

### 2. Search for toSnakeCase Usage (should return 0 results)
```bash
cd frontend
rg "toSnakeCase" lib/ --type ts
```

**Expected**: 0 results (transformation removed)

### 3. Verify Import Statements
```bash
cd frontend
rg "@/types/api/podcasts-enhanced.generated" lib/ --type ts
```

**Expected**: Multiple matches (generated types being used)

### 4. Manual Testing Checklist

**Podcast Create/Update**:
- [ ] Create podcast form loads
- [ ] Form sends camelCase data directly
- [ ] Backend accepts camelCase without errors
- [ ] No transformation errors in console

**Enhanced Detail View** (when implemented):
- [ ] Detail view loads with enhanced data
- [ ] Casters display correctly (casterId, casterName, role)
- [ ] Content areas display correctly (areaId, areaName, areaDescription)
- [ ] Stats display correctly (episodeCount, lastEpisodeDate, totalDurationMinutes)
- [ ] No TypeScript errors

**Episode Segments** (when implemented):
- [ ] Segments display with correct field names
- [ ] Audio paths correct (audioFilePath)
- [ ] Duration displays (audioDurationSeconds)

### 5. API Request Inspection

Use browser DevTools Network tab to verify:

**PUT /api/v1/podcasts/{id}** (Update):
```json
{
  "title": "Updated Title",
  "episodeFrequency": "weekly",  // ✅ camelCase (no transformation)
  "publicationSchedule": {       // ✅ camelCase
    "dayOfWeek": "monday",
    "timeOfDay": "09:00"
  },
  "contentAreaIds": [1, 2, 3]    // ✅ camelCase
}
```

**GET /api/v1/podcasts/{id}/enhanced** (Response):
```json
{
  "podcastId": 1,                // ✅ camelCase
  "title": "Tech News Daily",
  "languageCode": "en",          // ✅ camelCase
  "episodeFrequency": "daily",   // ✅ camelCase
  "casters": [                   // ✅ camelCase
    {
      "casterId": 1,
      "casterName": "Alex",
      "role": "host",
      "languageCode": "en"
    }
  ],
  "contentAreas": [              // ✅ camelCase
    {
      "areaId": 1,
      "areaName": "Technology",
      "areaDescription": "Tech news"
    }
  ],
  "stats": {
    "episodeCount": 10,
    "lastEpisodeDate": "2025-11-12T00:00:00Z",
    "totalDurationMinutes": 150
  }
}
```

---

## Critical Rules

**DO NOT**:
- ❌ Keep `toSnakeCase` transformation (remove it)
- ❌ Transform data before sending to backend (send camelCase directly)
- ❌ Use manual type definitions (use generated types)
- ❌ Mix transformed and non-transformed data

**DO**:
- ✅ Remove `toSnakeCase` function entirely
- ✅ Import types from `@/types/api/podcasts-enhanced.generated`
- ✅ Send camelCase data directly to backend
- ✅ Verify backend has been updated first (Field aliases configured)
- ✅ Test all CRUD operations after changes

---

## Summary of Changes

| File | Changes | Lines Removed | Imports Added |
|------|---------|---------------|---------------|
| usePodcasts.ts | Remove toSnakeCase | ~20 | 3 types |
| wizard.ts | Replace manual types | ~50 | 12 types |
| **TOTAL** | - | **~70** | **15 types** |

---

## Backend Dependency

**CRITICAL**: These frontend changes depend on backend Pydantic models having proper `alias="camelCase"` configuration.

**Backend Prerequisites** (must be completed first):
1. ✅ Add `Field(alias="camelCase")` to all snake_case fields in request schemas
2. ✅ Add `Field(serialization_alias="camelCase")` to all snake_case fields in response schemas
3. ✅ Add `ConfigDict(populate_by_name=True)` to all request schemas
4. ✅ Test backend accepts camelCase requests and returns camelCase responses

**Verification**:
```bash
# Test backend accepts camelCase
curl -X PUT http://localhost:8000/api/v1/podcasts/1 \
  -H "Content-Type: application/json" \
  -d '{"episodeFrequency": "weekly", "contentAreaIds": [1, 2]}'

# Should succeed (not fail with validation error)
```

---

## Expected Outcome

After applying these changes:

1. ✅ Frontend sends camelCase data directly (no transformation)
2. ✅ Frontend receives camelCase responses (no transformation)
3. ✅ TypeScript types enforced from contract (no manual types)
4. ✅ Simpler codebase (no transformation logic)
5. ✅ Better performance (no runtime transformation overhead)
6. ✅ Type safety from contract (auto-generated types)
7. ✅ No breaking changes (backend accepts both via `populate_by_name=True`)

---

## Validation Command

After making changes, run:
```bash
cd frontend
npm run typecheck
npm run lint
rg "toSnakeCase" lib/ --type ts  # Should return 0
rg "@/types/api/podcasts-enhanced.generated" lib/ --type ts  # Should find imports
```

**Expected**:
- TypeScript: ✅ No errors
- Lint: ✅ No errors
- toSnakeCase: ✅ 0 matches (removed)
- Generated imports: ✅ Multiple matches

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/podcasts-enhanced-api.yaml`
- **Backend Adaptation**: `docs/reports/contract-extraction/podcasts-enhanced-backend-adaptation.md`
- **Frontend Analysis**: `docs/reports/contract-extraction/podcasts-enhanced-frontend-analysis.md`
- **Generated Types**: `frontend/src/types/api/podcasts-enhanced.generated.ts` (after running type-gen script)

---

## Migration Notes

### Why Remove toSnakeCase?

The `toSnakeCase` transformation was a workaround because the backend only accepted snake_case. After backend Pydantic updates with `Field(alias="camelCase")`, the backend accepts both:
- ✅ camelCase (from frontend, via alias)
- ✅ snake_case (legacy, via populate_by_name=True)

The transformation is no longer needed and adds unnecessary complexity.

### Migration Steps (Sequential Order)

1. **Backend First**: Update Pydantic models (backend/app/schemas/f058.py)
2. **Test Backend**: Verify camelCase acceptance with curl/Postman
3. **Generate Types**: Run type-gen script to create TypeScript types
4. **Frontend Updates**: Remove transformation, import generated types
5. **Test Frontend**: Verify all CRUD operations work
6. **Deploy**: Backend first, then frontend (zero downtime)

---

**Agent Instructions**: Read this entire document carefully. Before making any frontend changes, VERIFY that backend has been updated with Field aliases. Then remove `toSnakeCase` transformation, replace manual types with generated types, and test all API calls. Do NOT proceed if backend is not ready (you'll get validation errors).
