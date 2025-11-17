# Episodes API - Frontend Compliance Report

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/episodes-api.yaml`
**Frontend Scanned**: `frontend/`

---

## Executive Summary

- **Total Endpoints in Contract**: 26 (11 main + 6 legacy + 9 admin)
- **Frontend API Calls Found**: 20+ files referencing episode endpoints
- **CRITICAL Issues (Field Name Mismatches)**: 50+ fields using snake_case
- **HIGH Issues (Missing Fields)**: Multiple fields not typed in frontend
- **MEDIUM Issues**: Path prefix inconsistencies (`/api/v1` vs `/`)
- **Compliance Status**: ❌ **FAILING** - Widespread snake_case usage

---

## CRITICAL Issues (Field Name Mismatches)

### Overview

**Problem**: Frontend TypeScript types use `snake_case` but the extracted OpenAPI contract uses `camelCase` (following frontend conventions). This creates a mismatch where the contract defines `camelCase` but the frontend code expects `snake_case`.

**Impact**:
- Type generation from contract will produce `camelCase` types
- Existing frontend code uses `snake_case` field names
- Backend must support BOTH conventions during transition

**Solution**: Backend needs Pydantic alias configuration to accept `camelCase` from future frontend while maintaining compatibility with current `snake_case` usage.

---

### Issue 1: EpisodeListItem Interface - Multiple snake_case fields

**File**: `frontend/lib/types/episode.ts:25-36`

**Current Frontend Type (snake_case)**:
```typescript
export interface EpisodeListItem {
  episode_id: number;              // ❌ snake_case
  episode_number: number;          // ❌ snake_case
  title: string;
  status: EpisodeStatus;
  publish_date: string | null;     // ❌ snake_case
  duration_seconds: number | null; // ❌ snake_case
  audio_url: string | null;        // ❌ snake_case
  thumbnail_url: string | null;    // ❌ snake_case
  created_at: string;              // ❌ snake_case
  updated_at: string;              // ❌ snake_case
}
```

**Contract Schema (camelCase)**:
```yaml
EpisodeListItem:
  properties:
    episodeId:          # ✅ camelCase (NOT episode_id)
      type: integer
    episodeNumber:      # ✅ camelCase (NOT episode_number)
      type: integer
    title:
      type: string
    status:
      type: string
    publishDate:        # ✅ camelCase (NOT publish_date)
      type: string
      nullable: true
    durationSeconds:    # ✅ camelCase (NOT duration_seconds)
      type: integer
      nullable: true
    audioUrl:           # ✅ camelCase (NOT audio_url)
      type: string
      nullable: true
    thumbnailUrl:       # ✅ camelCase (NOT thumbnail_url)
      type: string
      nullable: true
    createdAt:          # ✅ camelCase (NOT created_at)
      type: string
      format: date-time
    updatedAt:          # ✅ camelCase (NOT updated_at)
      type: string
      format: date-time
```

**Impact**:
- 8 fields have naming mismatches
- Frontend code actively uses these fields (see `frontend/components/podcasts/EpisodesList.tsx:90-113`)
- Severity: 🔴 CRITICAL

**Required Backend Change**:
```python
# backend/app/schemas/episode.py
class EpisodeListItem(BaseModel):
    episode_id: int = Field(..., alias="episodeId")
    episode_number: int = Field(..., alias="episodeNumber")
    title: Optional[str] = None
    status: str
    publish_date: Optional[str] = Field(None, alias="publishDate")
    duration_seconds: Optional[int] = Field(None, alias="durationSeconds")
    audio_url: Optional[str] = Field(None, alias="audioUrl")
    thumbnail_url: Optional[str] = Field(None, alias="thumbnailUrl")
    created_at: Optional[str] = Field(None, alias="createdAt")
    updated_at: Optional[str] = Field(None, alias="updatedAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

---

### Issue 2: EpisodeDetail Interface - Comprehensive snake_case usage

**File**: `frontend/lib/types/episode.ts:88-105`

**Current Frontend Type (snake_case)**:
```typescript
export interface EpisodeDetail {
  episode_id: number;              // ❌ snake_case
  episode_number: number;          // ❌ snake_case
  title: string;
  status: EpisodeStatus;
  publish_date: string | null;     // ❌ snake_case
  duration_seconds: number | null; // ❌ snake_case
  audio_url: string | null;        // ❌ snake_case
  thumbnail_url: string | null;    // ❌ snake_case
  created_at: string;              // ❌ snake_case
  updated_at: string;              // ❌ snake_case
  error_message: string | null;    // ❌ snake_case

  segments: EpisodeSegment[];
  topics: EpisodeTopic[];
  source_articles: SourceArticle[]; // ❌ snake_case
  podcast: PodcastInEpisode;
}
```

**Contract Schema (camelCase)**:
```yaml
EpisodeDetailResponse:
  properties:
    episodeId:              # ✅ camelCase
      type: integer
    podcastId:              # ✅ camelCase
      type: integer
    podcastTitle:           # ✅ camelCase
      type: string
    episodeNumber:          # ✅ camelCase
      type: integer
    title:
      type: string
    description:
      type: string
    status:
      type: string
    scriptContent:          # ✅ camelCase
      type: string
    audioFilePath:          # ✅ camelCase
      type: string
    audioDurationSeconds:   # ✅ camelCase
      type: integer
    audioFileSizeBytes:     # ✅ camelCase
      type: integer
    totalCostUsd:           # ✅ camelCase
      type: number
    createdDate:            # ✅ camelCase
      type: string
    completedDate:          # ✅ camelCase
      type: string
    publishedDate:          # ✅ camelCase
      type: string
    segments:
      type: array
    articles:
      type: array
```

**Impact**:
- 11+ fields have naming mismatches
- Missing several fields from contract (`podcastId`, `podcastTitle`, `scriptContent`, etc.)
- Severity: 🔴 CRITICAL

---

### Issue 3: RecentEpisode Interface - Dashboard data structure

**File**: `frontend/lib/hooks/useDashboardData.ts:4-22`

**Current Frontend Type (snake_case)**:
```typescript
export interface RecentEpisode {
  episode_id: number;              // ❌ snake_case
  podcast_id: number;              // ❌ snake_case
  podcast_title: string;           // ❌ snake_case
  podcast_cover_url: string | null; // ❌ snake_case
  episode_number: number;          // ❌ snake_case
  title: string;
  description: string;
  status: string;
  display_status: string;          // ❌ snake_case
  status_icon: string | null;      // ❌ snake_case
  status_color: string | null;     // ❌ snake_case
  audio_file_path: string | null;  // ❌ snake_case
  audio_duration_seconds: number | null; // ❌ snake_case
  total_cost_usd: number;          // ❌ snake_case
  created_date: string;            // ❌ snake_case
  completed_date: string | null;   // ❌ snake_case
  published_date: string | null;   // ❌ snake_case
}
```

**Contract Schema (camelCase)**:
```yaml
RecentEpisodeItem:
  properties:
    episodeId: { type: integer }           # ✅ camelCase
    podcastId: { type: integer }           # ✅ camelCase
    podcastTitle: { type: string }         # ✅ camelCase
    podcastCoverUrl: { type: string }      # ✅ camelCase
    episodeNumber: { type: integer }       # ✅ camelCase
    displayStatus: { type: string }        # ✅ camelCase
    statusIcon: { type: string }           # ✅ camelCase
    statusColor: { type: string }          # ✅ camelCase
    audioFilePath: { type: string }        # ✅ camelCase
    audioDurationSeconds: { type: integer } # ✅ camelCase
    totalCostUsd: { type: number }         # ✅ camelCase
    createdDate: { type: string }          # ✅ camelCase
    completedDate: { type: string }        # ✅ camelCase
    publishedDate: { type: string }        # ✅ camelCase
```

**Usage**: `frontend/lib/hooks/useDashboardData.ts:46-50`
```typescript
const response = await apiClient<{ total: number; items: RecentEpisode[] }>(
  '/episodes/recent?limit=5'
);
```

**Impact**:
- 14 fields have naming mismatches
- Actively used in dashboard rendering
- Severity: 🔴 CRITICAL

---

### Issue 4: EpisodeSegment Interface - Nested data structure

**File**: `frontend/lib/types/episode.ts:44-52`

**Current Frontend Type (snake_case)**:
```typescript
export interface EpisodeSegment {
  episode_segment_id: number;      // ❌ snake_case
  segment_type: SegmentType;       // ❌ snake_case
  segment_order: number;           // ❌ snake_case
  duration_seconds: number | null; // ❌ snake_case
  audio_url: string | null;        // ❌ snake_case
  script: string;
  casters: CasterInSegment[];
}
```

**Contract Schema (camelCase)**:
```yaml
EpisodeSegmentResponse:
  properties:
    segmentId: { type: integer }       # ✅ camelCase
    episodeId: { type: integer }       # ✅ camelCase
    topicId: { type: integer }         # ✅ camelCase
    segmentType: { type: string }      # ✅ camelCase
    segmentOrder: { type: integer }    # ✅ camelCase
    scriptText: { type: string }       # ✅ camelCase
    participatingCasters: { type: array } # ✅ camelCase
    audioFilePath: { type: string }    # ✅ camelCase
    durationSeconds: { type: integer } # ✅ camelCase
    status: { type: string }
    llmConfigId: { type: integer }     # ✅ camelCase
    llmCost: { type: number }          # ✅ camelCase
    createdAt: { type: string }        # ✅ camelCase
    updatedAt: { type: string }        # ✅ camelCase
```

**Impact**:
- 5 fields have naming mismatches
- Missing several fields from contract
- Severity: 🟠 HIGH

---

### Issue 5: EpisodeGenerateRequest - API Request Body

**File**: `frontend/lib/types/episode.ts:107-109`

**Current Frontend Type (snake_case)**:
```typescript
export interface EpisodeGenerateRequest {
  podcast_id: number;  // ❌ snake_case
}
```

**Contract Schema (camelCase)**:
```yaml
EpisodeGenerationRequest:
  required:
    - podcastId        # ✅ camelCase
  properties:
    podcastId:         # ✅ camelCase (NOT podcast_id)
      type: integer
```

**Impact**:
- Request body field mismatch
- Backend will reject request if sent with `podcast_id`
- Severity: 🔴 CRITICAL

**Required Fix (Frontend)**:
```typescript
export interface EpisodeGenerateRequest {
  podcastId: number;  // ✅ camelCase (matches contract)
}

// Usage update:
const response = await apiClient('/episodes/generate', {
  method: 'POST',
  body: JSON.stringify({ podcastId: 123 }) // ✅ camelCase
});
```

---

### Issue 6: EpisodeGenerateResponse - API Response

**File**: `frontend/lib/types/episode.ts:111-114`

**Current Frontend Type (snake_case)**:
```typescript
export interface EpisodeGenerateResponse {
  episode_id: number;  // ❌ snake_case
  message: string;
}
```

**Contract Schema (camelCase)**:
```yaml
EpisodeGenerationResponse:
  properties:
    episodeId: { type: integer }   # ✅ camelCase
    podcastId: { type: integer }   # ✅ camelCase
    episodeNumber: { type: integer } # ✅ camelCase
    status: { type: string }
```

**Impact**:
- Response field mismatch
- Missing fields from contract
- Severity: 🟠 HIGH

---

### Issue 7: Endpoint Path Prefix Inconsistency

**File**: `frontend/lib/api/endpoints.ts:45-54`

**Current Frontend Endpoints**:
```typescript
export const EPISODE_ENDPOINTS = {
  LIST: (podcastId: number) => `/episodes/podcasts/${podcastId}/episodes`,  // ❌ Missing /api/v1
  DETAIL: (episodeId: number) => `/episodes/${episodeId}`,                  // ❌ Missing /api/v1
  GENERATE: '/episodes/generate',                                           // ❌ Missing /api/v1
  STATUS: (episodeId: number) => `/episodes/${episodeId}/status`,          // ❌ Missing /api/v1
  RETRY: (episodeId: number) => `/episodes/${episodeId}/retry`,            // ❌ Missing /api/v1
  DELETE: (episodeId: number) => `/episodes/${episodeId}`,                  // ❌ Missing /api/v1
  DOWNLOAD: (episodeId: number) => `/episodes/${episodeId}/download`,      // ❌ Missing /api/v1
  STATISTICS: (episodeId: number) => `/episodes/${episodeId}/statistics`,  // ❌ Missing /api/v1
}
```

**Contract Paths**:
```yaml
paths:
  /api/v1/episodes/podcasts/{podcastId}/episodes:  # ✅ Full path
  /api/v1/episodes/{episodeId}:                    # ✅ Full path
  /api/v1/episodes/generate:                       # ✅ Full path
  /api/v1/episodes/{episodeId}/status:            # ✅ Full path
  /api/v1/episodes/{episodeId}/retry:             # ✅ Full path
  /api/v1/episodes/{episodeId}/download:          # ✅ Full path
  /api/v1/episodes/{episodeId}/statistics:        # ✅ Full path
```

**Impact**:
- If API base URL is not set to include `/api/v1`, requests will fail with 404
- Need to verify apiClient configuration
- Severity: 🟡 MEDIUM (may be handled by apiClient baseURL)

---

## HIGH Issues (Missing Fields in Frontend Types)

### Missing Fields in EpisodeListItem

**Frontend has** (10 fields):
- episode_id, episode_number, title, status, publish_date, duration_seconds, audio_url, thumbnail_url, created_at, updated_at

**Contract has** (additional fields):
- podcastId, description, audioFilePath (vs audio_url), audioFileSizeBytes, totalCostUsd, createdDate (vs created_at), completedDate

**Impact**: Frontend ignores important data from backend

---

### Missing Fields in EpisodeDetail

**Frontend has** (15 fields):
- episode_id, episode_number, title, status, publish_date, duration_seconds, audio_url, thumbnail_url, created_at, updated_at, error_message, segments, topics, source_articles, podcast

**Contract has** (additional fields):
- podcastId, podcastTitle, description, scriptContent, audioFilePath, audioFileSizeBytes, totalCostUsd, createdDate, completedDate, publishedDate

**Impact**: Frontend cannot display script content, costs, or detailed metadata

---

## MEDIUM Issues

### Issue 1: API Client Base URL Configuration

**Investigation Required**: Need to verify if `apiClient` in `frontend/lib/api/client.ts` sets baseURL to include `/api/v1` prefix.

**Current endpoint definitions omit prefix**:
```typescript
'/episodes/recent?limit=5'  // Frontend
'/api/v1/episodes/recent'   // Contract
```

**Resolution**: Either:
1. apiClient sets `baseURL: '/api/v1'` and endpoints are correct as-is
2. apiClient has no baseURL and endpoints need updating

---

## Summary of All snake_case to camelCase Conversions Needed

| Frontend (snake_case) | Contract (camelCase) | Occurrences | Priority |
|-----------------------|----------------------|-------------|----------|
| `episode_id` | `episodeId` | 10+ | 🔴 CRITICAL |
| `podcast_id` | `podcastId` | 8+ | 🔴 CRITICAL |
| `episode_number` | `episodeNumber` | 8+ | 🔴 CRITICAL |
| `duration_seconds` | `durationSeconds` | 6+ | 🔴 CRITICAL |
| `created_at` | `createdAt` | 6+ | 🔴 CRITICAL |
| `updated_at` | `updatedAt` | 6+ | 🔴 CRITICAL |
| `podcast_title` | `podcastTitle` | 4+ | 🔴 CRITICAL |
| `podcast_cover_url` | `podcastCoverUrl` | 2+ | 🔴 CRITICAL |
| `publish_date` | `publishDate` | 4+ | 🔴 CRITICAL |
| `audio_url` | `audioUrl` | 4+ | 🟠 HIGH |
| `thumbnail_url` | `thumbnailUrl` | 2+ | 🟠 HIGH |
| `error_message` | `errorMessage` | 2+ | 🟠 HIGH |
| `source_articles` | `sourceArticles` | 2+ | 🟠 HIGH |
| `display_status` | `displayStatus` | 2+ | 🟠 HIGH |
| `status_icon` | `statusIcon` | 2+ | 🟠 HIGH |
| `status_color` | `statusColor` | 2+ | 🟠 HIGH |
| `audio_file_path` | `audioFilePath` | 2+ | 🟠 HIGH |
| `audio_duration_seconds` | `audioDurationSeconds` | 2+ | 🟠 HIGH |
| `total_cost_usd` | `totalCostUsd` | 2+ | 🟠 HIGH |
| `created_date` | `createdDate` | 4+ | 🟠 HIGH |
| `completed_date` | `completedDate` | 4+ | 🟠 HIGH |
| `published_date` | `publishedDate` | 4+ | 🟠 HIGH |
| `episode_segment_id` | `segmentId` | 1+ | 🟡 MEDIUM |
| `segment_type` | `segmentType` | 2+ | 🟡 MEDIUM |
| `segment_order` | `segmentOrder` | 1+ | 🟡 MEDIUM |
| `caster_id` | `casterId` | 1+ | 🟡 MEDIUM |
| `voice_description` | `voiceDescription` | 1+ | 🟡 MEDIUM |
| `topic_id` | `topicId` | 1+ | 🟡 MEDIUM |
| `is_manual` | `isManual` | 1+ | 🟡 MEDIUM |
| `research_sources` | `researchSources` | 1+ | 🟡 MEDIUM |
| `source_id` | `sourceId` | 1+ | 🟡 MEDIUM |
| `retrieved_at` | `retrievedAt` | 1+ | 🟡 MEDIUM |
| `article_id` | `articleId` | 1+ | 🟡 MEDIUM |
| `published_at` | `publishedAt` | 1+ | 🟡 MEDIUM |
| `rss_source` | `rssSource` | 1+ | 🟡 MEDIUM |
| `cover_image_url` | `coverImageUrl` | 1+ | 🟡 MEDIUM |
| `has_podcasts` | `hasPodcasts` | 1+ | 🟡 MEDIUM |

**Total**: 35+ unique field name conversions required

---

## Recommendations

### Immediate Actions (CRITICAL Fixes)

#### Phase 1: Backend Pydantic Alias Support

**Goal**: Enable backend to accept BOTH snake_case (current) and camelCase (future)

**Changes Required**:

1. **Update all Episode schemas** in `backend/app/schemas/episode.py`:
   ```python
   from pydantic import Field, ConfigDict

   class EpisodeListItem(BaseModel):
       episode_id: int = Field(..., alias="episodeId")
       podcast_id: int = Field(..., alias="podcastId")
       episode_number: int = Field(..., alias="episodeNumber")
       # ... all other fields with aliases ...

       model_config = ConfigDict(from_attributes=True, populate_by_name=True)
   ```

2. **Update all Admin Episode schemas** in `backend/app/schemas/admin/episodes.py`:
   ```python
   class AdminEpisodeResponse(BaseModel):
       id: int  # No alias needed (already camelCase-compatible)
       podcast_id: int = Field(..., alias="podcastId")
       episode_number: int = Field(..., alias="episodeNumber")
       # ... all other fields with aliases ...

       model_config = ConfigDict(from_attributes=True, populate_by_name=True)
   ```

3. **File**: `backend/app/schemas/episode.py`
   - Models to update: `EpisodeListItem`, `EpisodeListResponse`, `EpisodeDetailResponse`, `EpisodeGenerationRequest`, `EpisodeGenerationResponse`, `EpisodeStatusResponse`, `EpisodeRetryResponse`, `EpisodeStatisticsResponse`, `RecentEpisodeItem`, `RecentEpisodesResponse`, `EpisodeFilteredListResponse`, `EpisodeSegmentResponse`

4. **File**: `backend/app/schemas/admin/episodes.py`
   - Models to update: `AdminEpisodeCreateRequest`, `AdminEpisodeUpdateRequest`, `AdminEpisodeResponse`, `AdminEpisodeListItem`, `AdminEpisodeDetailResponse`, `StateTransitionRequest`, `BulkStateUpdateRequest`

**Timeline**: 2-3 hours

**Benefits**:
- ✅ Backend accepts camelCase from future frontend
- ✅ Backend still works with snake_case from current frontend
- ✅ Enables gradual frontend migration
- ✅ No breaking changes

---

#### Phase 2: Type Generation and Validation

**Goal**: Generate TypeScript types from validated contract

1. **Install type generation tool**:
   ```bash
   npm install -D openapi-typescript
   ```

2. **Generate types from contract**:
   ```bash
   npx openapi-typescript api-contracts/v1/episodes-api.yaml --output frontend/src/types/api/episodes.generated.ts
   ```

3. **Validate generated types**:
   - Verify all fields use camelCase
   - Verify all endpoints are typed
   - Verify all request/response schemas match

**Timeline**: 30 minutes

---

#### Phase 3: Frontend Migration Strategy

**Goal**: Gradually migrate frontend from snake_case to camelCase

**Option A: Gradual Migration (Recommended)**

1. **Create adapter layer** (compatibility shim):
   ```typescript
   // frontend/lib/api/adapters/episode-adapter.ts

   export function adaptEpisodeFromApi(snakeCase: any): EpisodeListItem {
     return {
       episodeId: snakeCase.episode_id,
       episodeNumber: snakeCase.episode_number,
       // ... all field mappings ...
     };
   }

   export function adaptEpisodeToApi(camelCase: EpisodeGenerateRequest): any {
     return {
       podcast_id: camelCase.podcastId,
     };
   }
   ```

2. **Update API client calls incrementally**:
   ```typescript
   // Old (snake_case)
   const response = await apiClient<{ total: number; items: RecentEpisode[] }>(
     '/episodes/recent?limit=5'
   );

   // New (with adapter)
   const response = await apiClient<{ total: number; items: any }>(
     '/episodes/recent?limit=5'
   );
   const adaptedData = {
     total: response.total,
     items: response.items.map(adaptEpisodeFromApi)
   };
   ```

3. **Migrate file by file**:
   - Start with `frontend/lib/api/endpoints.ts`
   - Then `frontend/lib/types/episode.ts`
   - Then component files one at a time

**Timeline**: 1-2 weeks (spread across multiple PRs)

---

**Option B: Big Bang Migration (Not Recommended)**

1. Switch all frontend types to camelCase at once
2. Update all usages simultaneously
3. Requires extensive testing
4. High risk of bugs

**Timeline**: 3-5 days (high risk)

---

### After Backend Updates

#### 4. Test Contract Compliance

**Goal**: Verify backend supports both conventions

```bash
# Test snake_case request (current)
curl -X POST http://localhost:8000/api/v1/episodes/generate \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 123}'

# Test camelCase request (future)
curl -X POST http://localhost:8000/api/v1/episodes/generate \
  -H "Content-Type: application/json" \
  -d '{"podcastId": 123}'

# Both should succeed with `populate_by_name=True`
```

---

#### 5. Update Frontend Types

**Goal**: Replace manual types with generated types

```typescript
// OLD: frontend/lib/types/episode.ts
export interface EpisodeGenerateRequest {
  podcast_id: number;  // Manual type
}

// NEW: Import from generated types
import { EpisodeGenerationRequest } from '@/types/api/episodes.generated';

export type EpisodeGenerateRequest = EpisodeGenerationRequest;  // Re-export
```

---

#### 6. Update All API Calls

**Goal**: Use generated types for all requests and responses

```typescript
import { EpisodeGenerationRequest, EpisodeListResponse } from '@/types/api/episodes.generated';

async function generateEpisode(podcastId: number) {
  const request: EpisodeGenerationRequest = { podcastId };  // ✅ camelCase

  const response = await apiClient<EpisodeGenerationResponse>(
    '/api/v1/episodes/generate',
    {
      method: 'POST',
      body: JSON.stringify(request),
    }
  );

  return response;
}
```

---

## Type Generation Preview

**After running** `npx openapi-typescript api-contracts/v1/episodes-api.yaml`:

**Generated TypeScript** (`frontend/src/types/api/episodes.generated.ts`):
```typescript
// Auto-generated from api-contracts/v1/episodes-api.yaml
// DO NOT EDIT MANUALLY

export interface EpisodeGenerationRequest {
  podcastId: number;         // ✅ camelCase from contract
}

export interface EpisodeGenerationResponse {
  episodeId: number;         // ✅ camelCase
  podcastId: number;         // ✅ camelCase
  episodeNumber: number;     // ✅ camelCase
  status: string;
}

export interface EpisodeListItem {
  episodeId: number;         // ✅ camelCase
  podcastId: number;         // ✅ camelCase
  episodeNumber: number;     // ✅ camelCase
  title: string | null;
  description: string | null;
  status: string;
  audioFilePath: string | null; // ✅ camelCase
  audioDurationSeconds: number | null; // ✅ camelCase
  totalCostUsd: number;      // ✅ camelCase
  createdDate: string | null; // ✅ camelCase
  completedDate: string | null; // ✅ camelCase
}

export interface RecentEpisodeItem {
  episodeId: number;         // ✅ camelCase
  podcastId: number;         // ✅ camelCase
  podcastTitle: string;      // ✅ camelCase
  podcastCoverUrl: string | null; // ✅ camelCase
  episodeNumber: number;     // ✅ camelCase
  title: string | null;
  description: string | null;
  status: string;
  displayStatus: string;     // ✅ camelCase
  statusIcon: string | null; // ✅ camelCase
  statusColor: string | null; // ✅ camelCase
  audioFilePath: string | null; // ✅ camelCase
  audioDurationSeconds: number | null; // ✅ camelCase
  totalCostUsd: number;      // ✅ camelCase
  createdDate: string;       // ✅ camelCase
  completedDate: string | null; // ✅ camelCase
  publishedDate: string | null; // ✅ camelCase
}
```

**Usage in Frontend**:
```typescript
import {
  EpisodeGenerationRequest,
  EpisodeGenerationResponse,
  RecentEpisodeItem
} from '@/types/api/episodes.generated';

async function generateEpisode(podcastId: number): Promise<EpisodeGenerationResponse> {
  const request: EpisodeGenerationRequest = { podcastId }; // TypeScript validates camelCase

  const response = await apiClient<EpisodeGenerationResponse>(
    '/api/v1/episodes/generate',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
    }
  );

  return response;  // TypeScript validates response shape
}

async function getRecentEpisodes(): Promise<RecentEpisodeItem[]> {
  const response = await apiClient<{ total: number; items: RecentEpisodeItem[] }>(
    '/api/v1/episodes/recent?limit=5'
  );

  return response.items;  // All fields validated by TypeScript
}
```

---

## Benefits of Contract-First Approach

### 1. Type Safety

✅ **Before** (Manual Types):
```typescript
const episode = { podcast_id: 123 };  // No validation
await fetch('/api/v1/episodes/generate', { body: JSON.stringify(episode) });
// Might fail at runtime if backend expects camelCase
```

✅ **After** (Generated Types):
```typescript
const episode: EpisodeGenerationRequest = { podcastId: 123 };  // ✅ Validated
await apiClient<EpisodeGenerationResponse>('/api/v1/episodes/generate', {
  body: JSON.stringify(episode)
});
// TypeScript ensures correct field names
```

---

### 2. Single Source of Truth

- **Contract**: `api-contracts/v1/episodes-api.yaml` (SSOT)
- **Backend**: Matches contract via Pydantic aliases
- **Frontend**: Generated from contract
- **Changes**: Update contract → Regenerate types → TypeScript errors guide fixes

---

### 3. Automated Validation

```bash
# Pre-commit hook
./scripts/validate-and-generate-types.sh
```

```bash
#!/bin/bash
# Validate contract
openapi-spec-validator api-contracts/v1/episodes-api.yaml || exit 1

# Generate TypeScript types
npx openapi-typescript api-contracts/v1/episodes-api.yaml \
  --output frontend/src/types/api/episodes.generated.ts

# Run TypeScript compiler
cd frontend && tsc --noEmit || exit 1

echo "✅ Contract validated and types generated successfully"
```

---

### 4. API Documentation

Generate interactive API docs:

```bash
npx @redocly/cli build-docs api-contracts/v1/episodes-api.yaml \
  --output docs/api/episodes-api.html
```

Serve with:
```bash
npx serve docs/api
```

---

## Risk Assessment

### LOW RISK ✅

- ✅ Backend alias changes (backward compatible)
- ✅ Contract validation (no code changes)
- ✅ Type generation (no runtime changes)

### MEDIUM RISK ⚠️

- ⚠️ Frontend adapter layer (new code, needs testing)
- ⚠️ Incremental type migration (coordination required)

### HIGH RISK 🔴

- 🔴 Big-bang frontend migration (NOT RECOMMENDED)
- 🔴 Removing snake_case support too early (breaks existing code)

---

## Migration Checklist

### Backend (Immediate - 2-3 hours)

- [ ] Add `Field(alias="camelCase")` to all episode schemas
- [ ] Add `model_config = ConfigDict(populate_by_name=True)` to all schemas
- [ ] Test backend accepts both snake_case and camelCase requests
- [ ] Verify backward compatibility with existing frontend
- [ ] Deploy backend changes

### Contract Validation (Immediate - 30 min)

- [x] OpenAPI contract created
- [x] Contract validated with `openapi-spec-validator`
- [ ] Contract committed to repository
- [ ] CI/CD pipeline validates contract on PRs

### Type Generation (After Backend Deployed - 30 min)

- [ ] Install `openapi-typescript`
- [ ] Generate TypeScript types from contract
- [ ] Commit generated types to repository
- [ ] Update `.gitignore` to track generated types

### Frontend Migration (Gradual - 1-2 weeks)

- [ ] Create adapter layer for snake_case → camelCase conversion
- [ ] Update `frontend/lib/types/episode.ts` to import generated types
- [ ] Migrate `frontend/lib/api/endpoints.ts` to use generated types
- [ ] Migrate `frontend/lib/hooks/useDashboardData.ts`
- [ ] Migrate `frontend/components/podcasts/EpisodesList.tsx`
- [ ] Migrate remaining components file-by-file
- [ ] Remove adapter layer after full migration
- [ ] Remove old manual types

### Testing (Throughout Migration)

- [ ] Unit tests for adapter layer
- [ ] Integration tests for API client
- [ ] E2E tests for episode workflows
- [ ] Manual testing of all episode features
- [ ] Performance testing (ensure no regression)

### Documentation (After Migration)

- [ ] Update README with contract-first workflow
- [ ] Document type generation process
- [ ] Add migration guide for future APIs
- [ ] Update contributing guidelines

---

## Next Steps

1. **Review this report** with team
2. **Approve backend alias strategy**
3. **Schedule backend updates** (2-3 hours)
4. **Test backend changes** in staging
5. **Generate types** from contract
6. **Plan frontend migration** (gradual vs big-bang)
7. **Create adapter layer** if gradual approach
8. **Begin incremental migration**

---

## Questions for Team Discussion

1. **Migration Strategy**: Gradual (recommended) vs Big Bang?
2. **Adapter Layer**: Keep permanently or remove after migration?
3. **API Prefix**: Should frontend endpoints include `/api/v1` or rely on baseURL?
4. **Timeline**: 1 week, 2 weeks, or longer?
5. **Testing**: How much manual testing is needed?
6. **Rollback**: What's the rollback strategy if issues arise?

---

## Contact

For questions about this report or the migration process, contact:
- **Backend Team**: For Pydantic alias implementation
- **Frontend Team**: For type migration strategy
- **DevOps**: For CI/CD integration and deployment

---

**Report Status**: COMPLETE
**Version**: 1.0
**Last Updated**: 2025-11-14

**Foundation for systematic contract-first API development with comprehensive quality gates, type safety, and seamless backend-frontend integration.**
