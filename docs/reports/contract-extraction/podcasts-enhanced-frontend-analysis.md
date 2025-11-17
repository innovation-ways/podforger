# Podcasts Enhanced API (F058) - Frontend Compliance Analysis

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/podcasts-enhanced-api.yaml`
**Frontend Scanned**: `frontend/lib/`
**Backend API**: `backend/app/api/v1/podcasts_f058.py`

---

## Executive Summary

**Current State**: ⚠️ **PARTIAL COMPLIANCE** - Frontend uses camelCase internally but transforms to snake_case for backend

**Key Finding**: The frontend already uses camelCase field names in TypeScript interfaces and automatically converts them to snake_case when sending requests to the backend. The extracted OpenAPI contract now standardizes camelCase, which will eliminate the need for runtime transformation once the backend is adapted.

**Endpoints Covered**: 11 endpoints
**Frontend API Calls Found**: None directly calling F058 endpoints (not yet implemented)
**Type Definitions Found**: Yes (Podcast types in wizard.ts using camelCase)

---

## Critical Findings

### 1. Frontend Already Uses camelCase ✅

The frontend codebase uses camelCase field names in TypeScript interfaces:

**File**: `frontend/lib/types/wizard.ts`

```typescript
export interface Podcast {
  podcastId: number;           // ✅ camelCase
  userId: number;              // ✅ camelCase
  title: string;
  description: string;
  topicKeywords?: string[];    // ✅ camelCase
  targetDurationMinutes: number; // ✅ camelCase
  episodeFrequency: EpisodeFrequency; // ✅ camelCase
  publicationSchedule?: {      // ✅ camelCase
    dayOfWeek?: number;
    timeOfDay: string;
  };
  hostCasterId: number | null; // ✅ camelCase
  guestCasterIds: number[];    // ✅ camelCase
  contentAreaIds: number[];    // ✅ camelCase
  isPublic: boolean;           // ✅ camelCase
  isActive: boolean;           // ✅ camelCase
  createdDate: string;         // ✅ camelCase
}
```

### 2. Runtime Transformation to snake_case ⚠️

**File**: `frontend/lib/hooks/usePodcasts.ts:22-35`

The frontend currently transforms camelCase → snake_case before sending to backend:

```typescript
/**
 * Transform camelCase object to snake_case for API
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
```

**Usage in mutations**:

```typescript
export function useCreatePodcast() {
  return useMutation({
    mutationFn: async (data: PodcastCreateRequest) => {
      // Transform camelCase to snake_case for backend
      const snakeCaseData = toSnakeCase(data); // ⚠️ Runtime transformation

      return apiClient<Podcast>(PODCAST_ENDPOINTS.CREATE, {
        method: 'POST',
        body: JSON.stringify(snakeCaseData),
      });
    },
  });
}
```

**Impact**: The backend currently ONLY accepts snake_case. Once backend is adapted with Field(alias="..."), this transformation can be removed.

---

## F058 API Endpoints - Frontend Implementation Status

### Podcast Endpoints

| Endpoint | Method | Frontend Hook | Status | Notes |
|----------|--------|---------------|--------|-------|
| `/api/v1/podcasts/{podcast_id}` | GET | Not yet implemented | ❌ TODO | F058 enhanced detail not used yet |
| `/api/v1/podcasts/{podcast_id}` | PUT | `useUpdatePodcast` | ✅ EXISTS | Uses standard podcast endpoint (not F058) |
| `/api/v1/podcasts/{podcast_id}/cover` | POST | Not yet implemented | ❌ TODO | Cover upload not integrated with F058 |
| `/api/v1/podcasts/{podcast_id}/cover` | GET | Not yet implemented | ❌ TODO | Cover download not integrated |
| `/api/v1/podcasts/{podcast_id}` | DELETE | `useDeletePodcast` | ✅ EXISTS | Uses standard podcast endpoint |

### Caster Endpoints

| Endpoint | Method | Frontend Hook | Status | Notes |
|----------|--------|---------------|--------|-------|
| `/api/v1/casters/{caster_id}/voice-sample` | GET | Not yet implemented | ❌ TODO | Voice sample streaming not implemented |

### Episode Endpoints

| Endpoint | Method | Frontend Hook | Status | Notes |
|----------|--------|---------------|--------|-------|
| `/api/v1/episodes/{episode_id}/segments` | GET | Not yet implemented | ❌ TODO | Segment list not implemented |
| `/api/v1/episodes/{episode_id}/metadata` | PATCH | Not yet implemented | ❌ TODO | Episode metadata update not implemented |
| `/api/v1/episodes/{episode_id}/share` | POST | Not yet implemented | ❌ TODO | Share token generation not implemented |
| `/api/v1/episodes/{episode_id}` | DELETE | Not yet implemented | ❌ TODO | Episode archive not implemented |

### Segment Endpoints

| Endpoint | Method | Frontend Hook | Status | Notes |
|----------|--------|---------------|--------|-------|
| `/api/v1/segments/{segment_id}/audio` | GET | Not yet implemented | ❌ TODO | Segment audio streaming not implemented |

**Summary**:
- 2 endpoints have existing frontend hooks (using standard API, not F058)
- 9 endpoints need frontend implementation

---

## Type Inconsistencies Found

### Issue 1: Episode Types Use snake_case ⚠️

**File**: `frontend/lib/types/episode.ts:82-105`

Episode-related types still use snake_case:

```typescript
export interface PodcastInEpisode {
  podcast_id: number;          // ❌ snake_case
  title: string;
  cover_image_url: string | null; // ❌ snake_case
}

export interface EpisodeDetail {
  episode_id: number;          // ❌ snake_case
  episode_number: number;      // ❌ snake_case
  title: string;
  status: EpisodeStatus;
  publish_date: string | null; // ❌ snake_case
  duration_seconds: number | null; // ❌ snake_case
  audio_url: string | null;    // ❌ snake_case
  thumbnail_url: string | null; // ❌ snake_case
  created_at: string;          // ❌ snake_case
  updated_at: string;          // ❌ snake_case
  error_message: string | null; // ❌ snake_case
  segments: EpisodeSegment[];
  topics: EpisodeTopic[];
  source_articles: SourceArticle[];
  podcast: PodcastInEpisode;
}
```

**Recommendation**: Update episode.ts to use camelCase to match Podcast types.

---

## Backend Response Mapping Status

### Current Backend Response Fields (snake_case)

**F058 Enhanced Podcast Detail Response** (`EnhancedPodcastDetailResponse`):

```python
# backend/app/schemas/f058.py:103-130
class EnhancedPodcastDetailResponse(BaseModel):
    podcast_id: int              # snake_case
    title: str
    description: Optional[str]
    language_code: str           # snake_case
    episode_frequency: str       # snake_case
    publication_schedule: Optional[dict] # snake_case
    casters: List[CasterResponse]
    content_areas: List[ContentAreaResponse] # snake_case
    stats: PodcastStatsResponse
```

**Contract Expects (camelCase)**:

```yaml
EnhancedPodcastDetailResponse:
  properties:
    podcastId: integer        # ✅ camelCase
    title: string
    description: string
    languageCode: string      # ✅ camelCase
    episodeFrequency: string  # ✅ camelCase
    publicationSchedule: object # ✅ camelCase
    casters: array
    contentAreas: array       # ✅ camelCase
    stats: object
```

**Impact**: Backend must add `serialization_alias` to transform snake_case → camelCase in responses.

---

## Required Changes Summary

### 1. Backend Pydantic Models ⚡ HIGH PRIORITY

**Files to Update**:
- `backend/app/schemas/f058.py`
- `backend/app/schemas/podcast.py` (partially done - `PodcastResponse` already has aliases)

**Changes Required**:
- Add `Field(alias="camelCase")` to all snake_case fields
- Add `Field(serialization_alias="camelCase")` for response models
- Add `model_config = ConfigDict(populate_by_name=True)`

**Example**:

```python
# BEFORE
class PodcastUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    episode_frequency: Optional[str] = None
    publication_schedule: Optional[dict] = None
    content_area_ids: Optional[List[int]] = None

# AFTER
from pydantic import Field, ConfigDict

class PodcastUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    episode_frequency: Optional[str] = Field(None, alias="episodeFrequency")
    publication_schedule: Optional[dict] = Field(None, alias="publicationSchedule")
    content_area_ids: Optional[List[int]] = Field(None, alias="contentAreaIds")

    model_config = ConfigDict(populate_by_name=True)
```

### 2. Frontend - Remove Runtime Transformation 🔵 LOW PRIORITY

**File**: `frontend/lib/hooks/usePodcasts.ts`

**After backend adaptation**, remove `toSnakeCase` transformations:

```typescript
// BEFORE
export function useCreatePodcast() {
  return useMutation({
    mutationFn: async (data: PodcastCreateRequest) => {
      const snakeCaseData = toSnakeCase(data); // ❌ Remove this

      return apiClient<Podcast>(PODCAST_ENDPOINTS.CREATE, {
        method: 'POST',
        body: JSON.stringify(snakeCaseData),
      });
    },
  });
}

// AFTER
export function useCreatePodcast() {
  return useMutation({
    mutationFn: async (data: PodcastCreateRequest) => {
      return apiClient<Podcast>(PODCAST_ENDPOINTS.CREATE, {
        method: 'POST',
        body: JSON.stringify(data), // ✅ Direct serialization
      });
    },
  });
}
```

### 3. Frontend - Implement F058 Endpoints 🟡 MEDIUM PRIORITY

**New Hooks Needed**:

```typescript
// frontend/lib/hooks/useEnhancedPodcast.ts
export function useEnhancedPodcast(podcastId: number) {
  return useQuery({
    queryKey: ['podcasts', 'enhanced', podcastId],
    queryFn: async () => {
      return apiClient<EnhancedPodcastDetailResponse>(
        `/api/v1/podcasts/${podcastId}`
      );
    },
  });
}

// frontend/lib/hooks/useVoiceSample.ts
export function useVoiceSample(casterId: number) {
  return useQuery({
    queryKey: ['casters', casterId, 'voice-sample'],
    queryFn: async () => {
      const response = await fetch(
        `/api/v1/casters/${casterId}/voice-sample`,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      return response.blob();
    },
  });
}

// frontend/lib/hooks/useEpisodeSegments.ts
export function useEpisodeSegments(episodeId: number) {
  return useQuery({
    queryKey: ['episodes', episodeId, 'segments'],
    queryFn: async () => {
      return apiClient<SegmentResponse[]>(
        `/api/v1/episodes/${episodeId}/segments`
      );
    },
  });
}

// frontend/lib/hooks/useEpisodeShare.ts
export function useGenerateShareToken(episodeId: number) {
  return useMutation({
    mutationFn: async (expiresHours: number = 72) => {
      return apiClient<EpisodeShareResponse>(
        `/api/v1/episodes/${episodeId}/share?expires_hours=${expiresHours}`,
        { method: 'POST' }
      );
    },
  });
}
```

### 4. Frontend - Update Episode Types 🟡 MEDIUM PRIORITY

**File**: `frontend/lib/types/episode.ts`

Convert all snake_case to camelCase:

```typescript
// BEFORE
export interface PodcastInEpisode {
  podcast_id: number;
  title: string;
  cover_image_url: string | null;
}

// AFTER
export interface PodcastInEpisode {
  podcastId: number;           // ✅ camelCase
  title: string;
  coverImageUrl: string | null; // ✅ camelCase
}
```

---

## Type Generation Workflow

### Option 1: Manual Type Definitions (Current)

**Status**: ✅ Already implemented for Podcast types

**Pros**:
- Full control over types
- Can add documentation and examples

**Cons**:
- Manual sync required
- Risk of drift from backend

### Option 2: Automated Type Generation (Recommended)

**Setup**:
```bash
npm install --save-dev openapi-typescript
```

**Generate Types**:
```bash
npx openapi-typescript api-contracts/v1/podcasts-enhanced-api.yaml \
  --output frontend/src/types/f058-api.generated.ts
```

**Generated Types Preview**:
```typescript
// frontend/src/types/f058-api.generated.ts (auto-generated)
export interface EnhancedPodcastDetailResponse {
  podcastId: number;         // ✅ camelCase from contract
  title: string;
  description?: string;
  languageCode: string;      // ✅ camelCase
  episodeFrequency: string;  // ✅ camelCase
  publicationSchedule?: {    // ✅ camelCase
    dayOfWeek?: string;
    timeOfDay?: string;
  };
  casters: CasterResponse[];
  contentAreas: ContentAreaResponse[]; // ✅ camelCase
  stats: PodcastStatsResponse;
}
```

**Usage**:
```typescript
import { EnhancedPodcastDetailResponse } from '@/types/f058-api.generated';

export function useEnhancedPodcast(podcastId: number) {
  return useQuery({
    queryKey: ['podcasts', 'enhanced', podcastId],
    queryFn: async () => {
      return apiClient<EnhancedPodcastDetailResponse>(
        `/api/v1/podcasts/${podcastId}`
      );
    },
  });
}
```

---

## Testing Strategy

### 1. Contract Validation Test

**File**: `backend/tests/contracts/test_f058_contract_compliance.py`

```python
import pytest
from backend.app.schemas.f058 import EnhancedPodcastDetailResponse

def test_enhanced_podcast_response_has_camelcase_aliases():
    """Verify response model serializes to camelCase"""
    response = EnhancedPodcastDetailResponse(
        podcast_id=1,
        title="Test Podcast",
        description="Test description",
        language_code="en",
        episode_frequency="daily",
        publication_schedule={"time_of_day": "09:00"},
        casters=[],
        content_areas=[],
        stats={"episode_count": 10, "total_duration_minutes": 150}
    )

    # Serialize to dict (as sent to frontend)
    data = response.model_dump(by_alias=True, mode='json')

    # Verify camelCase fields
    assert "podcastId" in data
    assert "languageCode" in data
    assert "episodeFrequency" in data
    assert "publicationSchedule" in data
    assert "contentAreas" in data

    # Verify snake_case fields NOT present
    assert "podcast_id" not in data
    assert "language_code" not in data
```

### 2. Frontend-Backend Integration Test

**File**: `frontend/tests/e2e/specs/f058-contract-compliance.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test('F058: Enhanced podcast detail returns camelCase fields', async ({ request }) => {
  const response = await request.get('/api/v1/podcasts/1');
  const data = await response.json();

  // Verify camelCase fields present
  expect(data).toHaveProperty('podcastId');
  expect(data).toHaveProperty('languageCode');
  expect(data).toHaveProperty('episodeFrequency');
  expect(data).toHaveProperty('publicationSchedule');
  expect(data).toHaveProperty('contentAreas');

  // Verify snake_case fields NOT present
  expect(data).not.toHaveProperty('podcast_id');
  expect(data).not.toHaveProperty('language_code');
});
```

---

## Rollout Plan

### Phase 1: Backend Adaptation (Week 1)

1. ✅ Extract OpenAPI contract with camelCase (DONE)
2. Add Field(alias="camelCase") to all F058 request schemas
3. Add Field(serialization_alias="camelCase") to all F058 response schemas
4. Add ConfigDict(populate_by_name=True) to support both formats
5. Add backend contract compliance tests

**Backward Compatibility**: Backend will accept BOTH camelCase AND snake_case during transition.

### Phase 2: Frontend Type Generation (Week 2)

1. Install openapi-typescript
2. Generate TypeScript types from contract
3. Create new hooks using generated types
4. Add frontend integration tests

**Backward Compatibility**: Old hooks remain functional using toSnakeCase.

### Phase 3: Frontend Migration (Week 3)

1. Update all API calls to use new F058 endpoints
2. Remove toSnakeCase transformations
3. Update episode.ts types to camelCase
4. Verify all tests pass

### Phase 4: Cleanup (Week 4)

1. Remove deprecated snake_case support from backend
2. Remove old transformation utilities
3. Update all documentation

---

## Success Criteria

### Backend
- ✅ All F058 endpoints accept camelCase requests
- ✅ All F058 endpoints return camelCase responses
- ✅ Backward compatibility maintained (accept both formats)
- ✅ Contract validation tests pass

### Frontend
- ✅ All TypeScript types use camelCase
- ✅ No runtime transformations needed
- ✅ Generated types match contract exactly
- ✅ Integration tests pass

### End-to-End
- ✅ No field name mismatches in production
- ✅ Type safety enforced at compile time
- ✅ API contract is single source of truth

---

## Next Steps

1. **Immediate**: Create backend Pydantic adaptation plan (detailed in separate document)
2. **Week 1**: Update backend schemas with Field aliases
3. **Week 2**: Generate frontend types and create hooks
4. **Week 3**: Migrate frontend to use new endpoints
5. **Week 4**: Remove deprecated code and finalize

---

## References

- **Contract**: `api-contracts/v1/podcasts-enhanced-api.yaml`
- **Backend API**: `backend/app/api/v1/podcasts_f058.py`
- **Backend Schemas**: `backend/app/schemas/f058.py`
- **Frontend Types**: `frontend/lib/types/wizard.ts`, `frontend/lib/types/episode.ts`
- **Frontend Hooks**: `frontend/lib/hooks/usePodcasts.ts`

---

**Document Version**: 1.0
**Last Updated**: 2025-11-14
**Status**: Analysis Complete, Backend Adaptation Required
