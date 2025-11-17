# Topics API - Frontend Compliance Report

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/topics-api.yaml`
**Frontend Scanned**: `frontend/`

---

## Executive Summary

- **Total Endpoints in Contract**: 5
- **Frontend API Calls Found**: 0 (No Topics API integration yet)
- **CRITICAL Issues (Field Name Mismatches)**: 5 fields
- **HIGH Issues (Missing Fields)**: 6 fields
- **MEDIUM Issues**: 1 (No API endpoints defined)
- **Compliance Status**: ❌ **FAILING** - Frontend not yet integrated with Topics API

---

## Current Situation

### Backend Status: ✅ COMPLETE
- API endpoints: 5 endpoints implemented
- Schemas: Request/response models defined
- Authentication: Bearer JWT required
- Access control: Role-based (owner/editor/viewer)

### Frontend Status: ⚠️ NOT INTEGRATED
- **No API client for Topics endpoints**
- **No CRUD operations implemented**
- **Existing type definitions use snake_case**
- **Type definitions incomplete (missing 6 fields)**

---

## CRITICAL Issues (Field Name Mismatches)

The frontend type definition `EpisodeTopic` uses snake_case, which is incompatible with the camelCase standard established in the OpenAPI contract.

### Issue 1: EpisodeTopic Type Definition - snake_case Fields

**File**: `frontend/lib/types/episode.ts:62`

**Current Type (snake_case)**:
```typescript
export interface EpisodeTopic {
  topic_id: number;          // ❌ snake_case (should be topicId)
  title: string;             // ✅ OK
  description: string;       // ✅ OK
  is_manual: boolean;        // ❌ snake_case (should be isManual)
  research_sources: ResearchSource[];  // ❌ snake_case (should be researchSources)
}
```

**Contract Response Fields (camelCase)**:
```yaml
TopicResponse:
  properties:
    topicId: integer           # ❌ Missing in frontend (uses topic_id)
    podcastId: integer         # ❌ Missing in frontend
    title: string              # ✅ Present
    description: string        # ✅ Present (nullable)
    topicSource: string        # ❌ Missing in frontend
    isUsed: boolean            # ❌ Missing in frontend
    usedInEpisodeId: integer   # ❌ Missing in frontend
    status: string             # ❌ Missing in frontend
    relevanceScore: integer    # ❌ Missing in frontend
    sourceArticleCount: integer # ❌ Missing in frontend
    createdDate: string        # ❌ Missing in frontend
```

**Required Fix**:
```typescript
// frontend/lib/types/episode.ts
export interface EpisodeTopic {
  topicId: number;              // ✅ camelCase (matches contract)
  podcastId: number;            // ✅ camelCase
  title: string;                // ✅ OK
  description: string | null;   // ✅ OK (nullable)
  topicSource: 'manual' | 'llm' | 'search';  // ✅ camelCase
  isUsed: boolean;              // ✅ camelCase
  usedInEpisodeId: number | null; // ✅ camelCase
  status: 'active' | 'used' | 'archived';  // ✅ camelCase
  relevanceScore: number | null;  // ✅ camelCase
  sourceArticleCount: number;   // ✅ camelCase
  createdDate: string;          // ✅ camelCase (ISO 8601)
  // Note: research_sources is NOT in the Topics API contract
  // This appears to be from a different endpoint (Episode Details API)
}
```

**Impact**: 🔴 CRITICAL
- Frontend cannot use contract-generated types
- Manual type definitions will drift from API contract
- All future API calls will fail validation

**Affected Components**:
- `frontend/components/episodes/TopicsOverview.tsx` (line 62)
- `frontend/components/episodes/TopicSummary.tsx` (line 32)
- `frontend/components/episodes/TopicResearchModal.tsx` (uses EpisodeTopic)

---

## HIGH Issues (Missing Fields)

### Issue 2: EpisodeTopic Missing 6 Required Fields

**Missing Fields** (present in contract, missing in frontend):
1. `podcastId` - Parent podcast ID
2. `topicSource` - How topic was created ('manual' | 'llm' | 'search')
3. `isUsed` - Whether topic has been used in an episode
4. `usedInEpisodeId` - Episode ID if used
5. `status` - Topic status ('active' | 'used' | 'archived')
6. `relevanceScore` - Topic relevance score (0-100)
7. `sourceArticleCount` - Number of source articles
8. `createdDate` - Topic creation timestamp

**Impact**: 🟠 HIGH
- Frontend cannot display all topic metadata
- Cannot filter by topic source or status
- Cannot track topic usage across episodes

**Recommendation**:
Use auto-generated types from OpenAPI contract instead of manual definitions.

---

## MEDIUM Issues

### Issue 3: No Topics API Endpoints Defined

**File**: `frontend/lib/api/endpoints.ts`

**Current**: No `TOPIC_ENDPOINTS` constant defined

**Required Addition**:
```typescript
export const TOPIC_ENDPOINTS = {
  CREATE: (podcastId: number) => `/api/v1/podcasts/${podcastId}/topics`,
  LIST: (podcastId: number) => `/api/v1/podcasts/${podcastId}/topics`,
  DETAIL: (podcastId: number, topicId: number) => `/api/v1/podcasts/${podcastId}/topics/${topicId}`,
  UPDATE: (podcastId: number, topicId: number) => `/api/v1/podcasts/${podcastId}/topics/${topicId}`,
  DELETE: (podcastId: number, topicId: number) => `/api/v1/podcasts/${podcastId}/topics/${topicId}`,
} as const;
```

**Impact**: 🟡 MEDIUM
- Frontend cannot make Topics API calls
- No centralized endpoint management

---

## Additional Findings

### Finding 1: ResearchSource Type Also Uses snake_case

**File**: `frontend/lib/types/episode.ts:54`

```typescript
export interface ResearchSource {
  source_id: number;        // ❌ snake_case
  url: string;              // ✅ OK
  title: string;            // ✅ OK
  description: string;      // ✅ OK
  retrieved_at: string;     // ❌ snake_case
}
```

**Note**: This type is NOT part of the Topics API contract. It appears to be from the Episode Details API, which should have its own contract extraction process.

---

## Immediate Actions (CRITICAL Fixes)

### 1. Fix Field Name Mismatches

**Priority**: 🔴 CRITICAL
**Effort**: Low (if using generated types)
**Files to Update**:
- `frontend/lib/types/episode.ts` - Update EpisodeTopic interface

**Steps**:
1. Run type generation (after contract validation)
2. Replace manual `EpisodeTopic` definition with generated type
3. Update all component references

**Search Command**:
```bash
# Find all usages of snake_case fields
rg "topic_id|is_manual|research_sources" frontend/src/ --type ts --type tsx
```

**Files Affected** (7 components):
1. `frontend/components/episodes/TopicsOverview.tsx`
2. `frontend/components/episodes/TopicSummary.tsx`
3. `frontend/components/episodes/TopicResearchModal.tsx`
4. `frontend/components/episodes/EpisodeDetailDrawer.tsx`
5. `frontend/components/episodes/EpisodeGenerationProgress.tsx`
6. `frontend/components/episodes/EpisodeTimeline.tsx`
7. `frontend/lib/mock-data/episodes.ts`

---

### 2. Backend Pydantic Adaptation Required

**Priority**: 🔴 CRITICAL
**Effort**: Medium
**Reason**: Backend must accept camelCase from frontend

**Before (snake_case only)**:
```python
# backend/app/schemas/topic.py
class TopicResponse(BaseModel):
    topic_id: int
    podcast_id: int
    topic_title: str  # Note: aliased to "title" in response
    topic_description: Optional[str]  # Note: aliased to "description"
    topic_source: str
    is_used: bool
    used_in_episode_id: Optional[int]
    status: str
    relevance_score: Optional[int]
    source_article_count: int
    created_date: datetime
```

**After (supports camelCase from frontend)**:
```python
from pydantic import Field, ConfigDict

class TopicResponse(BaseModel):
    topic_id: int = Field(..., alias="topicId")
    podcast_id: int = Field(..., alias="podcastId")
    topic_title: str = Field(..., alias="title")  # Keep existing alias
    topic_description: Optional[str] = Field(None, alias="description")  # Keep existing alias
    topic_source: str = Field(..., alias="topicSource")
    is_used: bool = Field(..., alias="isUsed")
    used_in_episode_id: Optional[int] = Field(None, alias="usedInEpisodeId")
    status: str
    relevance_score: Optional[int] = Field(None, alias="relevanceScore")
    source_article_count: int = Field(0, alias="sourceArticleCount")
    created_date: datetime = Field(..., alias="createdDate")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True  # Accept both snake_case and camelCase
    )
```

**Benefits**:
- ✅ Backend accepts camelCase: `{ "topicId": 123 }`
- ✅ Backend works internally with snake_case: `topic_id`
- ✅ Contract uses camelCase: `topicId`
- ✅ TypeScript types match contract: `topicId: number`
- ✅ Eliminates field name mismatches

---

### 3. Define Topics API Endpoints

**Priority**: 🟡 MEDIUM
**Effort**: Low

**Action**: Add to `frontend/lib/api/endpoints.ts`:
```typescript
export const TOPIC_ENDPOINTS = {
  CREATE: (podcastId: number) => `/api/v1/podcasts/${podcastId}/topics`,
  LIST: (podcastId: number) => `/api/v1/podcasts/${podcastId}/topics`,
  DETAIL: (podcastId: number, topicId: number) =>
    `/api/v1/podcasts/${podcastId}/topics/${topicId}`,
  UPDATE: (podcastId: number, topicId: number) =>
    `/api/v1/podcasts/${podcastId}/topics/${topicId}`,
  DELETE: (podcastId: number, topicId: number) =>
    `/api/v1/podcasts/${podcastId}/topics/${topicId}`,
} as const;
```

---

## Type Generation Preview

**After running** `./scripts/validate-and-generate-types.sh`:

### Generated TypeScript (`frontend/src/types/api.generated.ts`):

```typescript
// Auto-generated from api-contracts/v1/topics-api.yaml
// DO NOT EDIT MANUALLY

export interface TopicCreateRequest {
  title: string;
  description?: string | null;
}

export interface TopicUpdateRequest {
  title?: string | null;
  description?: string | null;
  status?: 'active' | 'used' | 'archived' | null;
}

export interface TopicResponse {
  topicId: number;                              // ✅ camelCase
  podcastId: number;                            // ✅ camelCase
  title: string;
  description: string | null;
  topicSource: 'manual' | 'llm' | 'search';     // ✅ camelCase
  isUsed: boolean;                              // ✅ camelCase
  usedInEpisodeId: number | null;               // ✅ camelCase
  status: 'active' | 'used' | 'archived';
  relevanceScore: number | null;                // ✅ camelCase
  sourceArticleCount: number;                   // ✅ camelCase
  createdDate: string;                          // ✅ camelCase (ISO 8601)
}

export interface TopicListResponse {
  topics: TopicResponse[];
  total: number;
  page: number;
  pageSize: number;                             // ✅ camelCase
}

export interface ErrorResponse {
  detail: string;
}
```

### Usage in Frontend:

```typescript
import {
  TopicCreateRequest,
  TopicResponse,
  TopicListResponse
} from '@/types/api.generated';
import { TOPIC_ENDPOINTS } from '@/lib/api/endpoints';

// Create topic
async function createTopic(
  podcastId: number,
  data: TopicCreateRequest
): Promise<TopicResponse> {
  const response = await fetch(TOPIC_ENDPOINTS.CREATE(podcastId), {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    },
    body: JSON.stringify(data), // TypeScript validates camelCase fields
  });

  if (!response.ok) {
    throw new Error(`Failed to create topic: ${response.statusText}`);
  }

  return response.json(); // Returns TopicResponse with camelCase
}

// List topics
async function listTopics(
  podcastId: number,
  filters?: {
    status?: 'active' | 'used' | 'archived';
    source?: 'manual' | 'llm' | 'search';
    page?: number;
    pageSize?: number;  // ✅ camelCase parameter
  }
): Promise<TopicListResponse> {
  const params = new URLSearchParams();
  if (filters?.status) params.append('status', filters.status);
  if (filters?.source) params.append('source', filters.source);
  if (filters?.page) params.append('page', filters.page.toString());
  if (filters?.pageSize) params.append('pageSize', filters.pageSize.toString());

  const url = `${TOPIC_ENDPOINTS.LIST(podcastId)}?${params}`;
  const response = await fetch(url, {
    headers: { 'Authorization': `Bearer ${token}` }
  });

  if (!response.ok) {
    throw new Error(`Failed to list topics: ${response.statusText}`);
  }

  return response.json(); // Returns TopicListResponse with camelCase
}

// Update component to use generated types
export function TopicsOverview({ topics }: { topics: TopicResponse[] }) {
  return (
    <div>
      {topics.map((topic) => (
        <div key={topic.topicId}>  {/* ✅ camelCase */}
          <h3>{topic.title}</h3>
          <p>{topic.description}</p>
          <Badge>{topic.topicSource}</Badge>  {/* ✅ camelCase */}
          <span>Relevance: {topic.relevanceScore}</span>  {/* ✅ camelCase */}
        </div>
      ))}
    </div>
  );
}
```

---

## Migration Path

### Phase 1: Backend Adaptation (REQUIRED FIRST)
1. ✅ Update `backend/app/schemas/topic.py` with Field aliases
2. ✅ Add `model_config = ConfigDict(populate_by_name=True)`
3. ✅ Test backend accepts camelCase in requests
4. ✅ Verify backend returns camelCase in responses

### Phase 2: Contract Validation
1. ✅ Validate contract: `openapi-spec-validator api-contracts/v1/topics-api.yaml`
2. ✅ Fix any validation errors
3. ✅ Commit contract to repository

### Phase 3: Type Generation
1. ✅ Run type generator: `./scripts/validate-and-generate-types.sh`
2. ✅ Verify generated types in `frontend/src/types/api.generated.ts`
3. ✅ Review for correctness

### Phase 4: Frontend Updates
1. ✅ Add TOPIC_ENDPOINTS to `frontend/lib/api/endpoints.ts`
2. ✅ Replace manual EpisodeTopic with generated TopicResponse
3. ✅ Update all 7 affected components:
   - Replace `topic_id` → `topicId`
   - Replace `is_manual` → Check `topicSource === 'manual'`
   - Remove `research_sources` (not in Topics API)
4. ✅ Create Topics API client functions
5. ✅ Test all CRUD operations

### Phase 5: Testing
1. ✅ Unit tests for API client functions
2. ✅ Integration tests for Topics CRUD
3. ✅ E2E tests for topic management UI
4. ✅ Verify camelCase in network requests

---

## Contract-First Development Checklist

For all **NEW** endpoints going forward:

- [ ] Write OpenAPI contract FIRST (with camelCase)
- [ ] Validate contract with `openapi-spec-validator`
- [ ] Generate TypeScript types
- [ ] Add Pydantic schemas with Field aliases
- [ ] Implement backend endpoint
- [ ] Write backend tests
- [ ] Implement frontend API client
- [ ] Write frontend tests
- [ ] Contract is single source of truth

---

## Summary & Recommendations

### Critical Path (Do This First):
1. ✅ **Update backend Pydantic models** with Field aliases (1-2 hours)
2. ✅ **Validate OpenAPI contract** (5 minutes)
3. ✅ **Generate TypeScript types** (5 minutes)
4. ✅ **Update frontend type definitions** (30 minutes)
5. ✅ **Update 7 frontend components** (2-3 hours)
6. ✅ **Test end-to-end** (1 hour)

**Total Effort**: ~5-7 hours

### Long-term Standardization:
- ✅ Establish camelCase as field naming standard
- ✅ Use OpenAPI contracts as single source of truth
- ✅ Auto-generate types for all APIs
- ✅ Never write manual type definitions again
- ✅ Backend always uses Field(alias="camelCase")

### Next APIs to Extract:
1. Episodes API
2. Podcasts API (if not already done)
3. Casters API
4. Authentication API
5. User Profile API

---

**Report Status**: COMPLETE
**Version**: 1.0
**Last Updated**: 2025-11-14

---

## Appendix: File Locations

### Contract
- `api-contracts/v1/topics-api.yaml` - OpenAPI 3.0 contract (NEW)

### Backend Files
- `backend/app/api/v1/topics.py` - API endpoints (5 endpoints)
- `backend/app/schemas/topic.py` - Pydantic schemas (NEEDS UPDATE)

### Frontend Files (Affected)
- `frontend/lib/api/endpoints.ts` - API endpoint constants (NEEDS UPDATE)
- `frontend/lib/types/episode.ts` - Type definitions (NEEDS UPDATE)
- `frontend/components/episodes/TopicsOverview.tsx` - Uses EpisodeTopic
- `frontend/components/episodes/TopicSummary.tsx` - Uses EpisodeTopic
- `frontend/components/episodes/TopicResearchModal.tsx` - Uses EpisodeTopic
- `frontend/components/episodes/EpisodeDetailDrawer.tsx` - Uses EpisodeTopic
- `frontend/components/episodes/EpisodeGenerationProgress.tsx` - Uses EpisodeTopic
- `frontend/components/episodes/EpisodeTimeline.tsx` - Uses EpisodeTopic
- `frontend/lib/mock-data/episodes.ts` - Mock data (NEEDS UPDATE)

### Reports
- `docs/reports/contract-extraction/topics-frontend-mismatches.md` (THIS FILE)
- `docs/reports/contract-extraction/topics-backend-updates.md` (NEXT)
