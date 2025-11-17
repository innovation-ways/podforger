# Articles API - Frontend Compliance Report

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/articles-api.yaml`
**Frontend Scanned**: `frontend/`

---

## Summary

- **Total Endpoints in Contract**: 1
- **Frontend API Calls Found**: 0
- **CRITICAL Issues (Field Name Mismatches)**: 0 (API not currently used)
- **HIGH Issues (Missing Fields)**: 0
- **MEDIUM Issues**: 0
- **Compliance Status**: ⚠️ NOT IMPLEMENTED YET

---

## Current Status

**Finding**: The Articles API endpoint `/api/v1/articles/unclassified/count` is **NOT currently used by the frontend**.

**Impact**: No immediate compliance issues, but when implementing this endpoint in the frontend, developers MUST follow the camelCase naming convention specified in the contract.

---

## Future Implementation Requirements

When the frontend implements calls to the Articles API, the following standards MUST be followed:

### Endpoint: GET /api/v1/articles/unclassified/count

**Contract Specification (camelCase)**:
```yaml
Query Parameters:
  - podcastId (integer, required)

Response:
  - count (integer)
```

---

## ✅ CORRECT Implementation (camelCase)

**TypeScript Type** (to be generated):
```typescript
// frontend/src/types/api.generated.ts
export interface UnclassifiedCountResponse {
  count: number;
}

export interface GetUnclassifiedCountParams {
  podcastId: number;
}
```

**API Client Implementation**:
```typescript
// frontend/lib/api/articles.ts
import { apiClient } from './client';
import type { UnclassifiedCountResponse, GetUnclassifiedCountParams } from '@/types/api.generated';

export const articlesApi = {
  /**
   * Get count of unclassified articles for a podcast
   */
  getUnclassifiedCount: async (
    params: GetUnclassifiedCountParams
  ): Promise<UnclassifiedCountResponse> => {
    // ✅ Using camelCase in query parameter
    const response = await apiClient.get('/api/v1/articles/unclassified/count', {
      params: {
        podcastId: params.podcastId, // ✅ camelCase
      },
    });
    return response.data;
  },
};
```

**React Hook Implementation**:
```typescript
// frontend/lib/hooks/useUnclassifiedCount.ts
import { useQuery } from '@tanstack/react-query';
import { articlesApi } from '@/lib/api/articles';

export function useUnclassifiedCount(podcastId: number) {
  return useQuery({
    queryKey: ['articles', 'unclassified-count', podcastId],
    queryFn: () => articlesApi.getUnclassifiedCount({ podcastId }), // ✅ camelCase
    enabled: !!podcastId,
  });
}
```

**Component Usage**:
```typescript
// frontend/components/podcasts/UnclassifiedBadge.tsx
import { useUnclassifiedCount } from '@/lib/hooks/useUnclassifiedCount';

export function UnclassifiedBadge({ podcastId }: { podcastId: number }) {
  const { data, isLoading } = useUnclassifiedCount(podcastId);

  if (isLoading) return <span>Loading...</span>;

  return (
    <span className="badge">
      {data?.count ?? 0} unclassified articles
    </span>
  );
}
```

---

## ❌ INCORRECT Implementation (snake_case)

**DO NOT DO THIS**:
```typescript
// ❌ WRONG: Using snake_case
const response = await apiClient.get('/api/v1/articles/unclassified/count', {
  params: {
    podcast_id: podcastId, // ❌ snake_case (backend will reject this)
  },
});

// ❌ WRONG: Manual type with snake_case
interface UnclassifiedCountResponse {
  count: number; // This is OK
}

interface GetUnclassifiedCountParams {
  podcast_id: number; // ❌ snake_case (doesn't match contract)
}
```

---

## Existing Frontend Pattern (snake_case)

**Finding**: The frontend currently uses **snake_case** throughout the codebase for API responses.

**Examples from existing code**:
```typescript
// frontend/lib/types/episode.ts (lines 70-80)
export interface SourceArticle {
  article_id: number;        // ❌ snake_case
  title: string;
  url: string;
  summary: string;
  published_at: string;      // ❌ snake_case
  rss_source: {              // ❌ snake_case
    source_id: number;       // ❌ snake_case
    name: string;
  };
}

// frontend/lib/types/episode.ts (lines 25-36)
export interface EpisodeListItem {
  episode_id: number;        // ❌ snake_case
  episode_number: number;    // ❌ snake_case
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

---

## Critical Decision Required

**Issue**: The entire frontend codebase uses **snake_case** for API field names, but the new contract standard is **camelCase**.

**Two Options**:

### Option 1: Update Backend to Accept Both (RECOMMENDED for transition)

**Approach**: Update backend Pydantic models to accept **camelCase from frontend** while keeping internal **snake_case**.

**Benefits**:
- ✅ New endpoints follow camelCase standard from day one
- ✅ Gradual migration of existing endpoints
- ✅ Frontend can transition incrementally
- ✅ No breaking changes to existing endpoints

**Implementation**: See "Backend Adaptation Plan" section below

### Option 2: Continue Using snake_case (NOT RECOMMENDED)

**Approach**: Update the contract to use snake_case to match existing frontend.

**Drawbacks**:
- ❌ Violates contract-first development principles
- ❌ Inconsistent with modern frontend conventions
- ❌ Technical debt for future migration
- ❌ Harder to integrate with TypeScript tooling

**Recommendation**: **Option 1** - Backend adaptation with Field aliases

---

## Backend Adaptation Required

To support camelCase from frontend while keeping backend snake_case:

**Current Backend Implementation**:
```python
# backend/app/api/v1/articles.py (line 30)
async def get_unclassified_count(
    podcast_id: int = Query(..., description="Podcast ID to check unclassified articles for"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, int]:
```

**Required Change**:
```python
# backend/app/api/v1/articles.py
from pydantic import Field

async def get_unclassified_count(
    podcast_id: int = Query(
        ...,
        alias="podcastId",  # ✅ Accept camelCase from frontend
        description="Podcast ID to check unclassified articles for"
    ),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, int]:
    # Backend code continues to use podcast_id (snake_case)
    logger.debug(
        "api_get_unclassified_count",
        podcast_id=podcast_id,  # ✅ Internal snake_case
        user_id=current_user.user_id,
    )
    # ... rest of implementation
```

**Response Serialization** (already correct):
```python
return {"count": count}  # ✅ Already camelCase
```

---

## Type Generation Preview

**After running** `./scripts/validate-and-generate-types.sh`:

**Generated TypeScript** (`frontend/src/types/api.generated.ts`):
```typescript
// Auto-generated from api-contracts/v1/articles-api.yaml
// DO NOT EDIT MANUALLY

/**
 * GET /api/v1/articles/unclassified/count
 * Get count of unclassified articles for a podcast
 */
export interface GetUnclassifiedCountParams {
  podcastId: number; // ✅ camelCase from contract
}

export interface UnclassifiedCountResponse {
  count: number;
}

/**
 * Error response schema
 */
export interface ErrorResponse {
  detail: string;
}

/**
 * Validation error response
 */
export interface ValidationErrorResponse {
  detail: Array<{
    loc: string[];
    msg: string;
    type: string;
  }>;
}
```

**Usage in Frontend**:
```typescript
import type {
  GetUnclassifiedCountParams,
  UnclassifiedCountResponse,
} from '@/types/api.generated';

// TypeScript enforces camelCase
const params: GetUnclassifiedCountParams = {
  podcastId: 123, // ✅ Correct
  // podcast_id: 123, // ❌ TypeScript error: Property 'podcast_id' does not exist
};
```

---

## Recommendations

### Immediate Actions (Before Frontend Implementation)

1. **Update Backend Query Parameter**:
   - File: `backend/app/api/v1/articles.py:30`
   - Add `alias="podcastId"` to Query parameter
   - Test with camelCase query parameter

2. **Create Frontend API Client**:
   - File: `frontend/lib/api/articles.ts` (new file)
   - Implement `getUnclassifiedCount()` function
   - Use generated types

3. **Create Frontend Hook**:
   - File: `frontend/lib/hooks/useUnclassifiedCount.ts` (new file)
   - Implement React Query hook
   - Export for component usage

4. **Add Endpoint to Frontend Constants**:
   - File: `frontend/lib/api/endpoints.ts:55` (append)
   - Add `ARTICLE_ENDPOINTS` constant

### After Contract Validation

5. **Generate TypeScript Types**:
   ```bash
   ./scripts/validate-and-generate-types.sh
   ```

6. **Test Backend with camelCase**:
   ```bash
   curl -X GET "http://localhost:8000/api/v1/articles/unclassified/count?podcastId=123" \
     -H "Authorization: Bearer <token>"
   ```

7. **Implement Frontend Component**:
   - Create badge/counter component showing unclassified count
   - Integrate with podcast dashboard
   - Show before episode generation

---

## Testing Checklist

Before deploying frontend changes:

- [ ] Backend accepts `podcastId` query parameter (camelCase)
- [ ] Backend still works internally with `podcast_id` (snake_case)
- [ ] Response returns `count` field (camelCase)
- [ ] TypeScript types generated successfully
- [ ] Frontend API client uses generated types
- [ ] React hook properly typed
- [ ] Component displays correct count
- [ ] Error handling for 401, 422, 500 responses
- [ ] Loading states implemented
- [ ] No snake_case field names in new code

---

## Migration Strategy

**For New APIs** (like Articles API):
1. ✅ Write contract FIRST with camelCase
2. ✅ Generate TypeScript types
3. ✅ Implement backend with Field aliases
4. ✅ Implement frontend with generated types
5. ✅ No migration needed - correct from day one

**For Existing APIs**:
1. Extract contracts from current implementation
2. Convert field names to camelCase in contract
3. Add Field aliases to backend Pydantic models
4. Regenerate TypeScript types
5. Gradually update frontend to use generated types
6. Support both snake_case and camelCase during transition
7. Deprecate snake_case after full migration

---

## Success Criteria

✅ **Contract-First Development**:
- Contract written before implementation
- camelCase naming standard enforced
- Contract validated with openapi-spec-validator

✅ **Backend Compatibility**:
- Accepts camelCase from frontend
- Uses snake_case internally
- Field(alias="...") for all camelCase fields

✅ **Frontend Type Safety**:
- Generated types from contract
- No manual type definitions
- TypeScript enforces camelCase

✅ **No Breaking Changes**:
- Backend migration transparent to existing consumers
- Gradual frontend migration path
- Backward compatibility during transition

---

## Next Steps

1. **Validate this contract**: `openapi-spec-validator api-contracts/v1/articles-api.yaml`
2. **Update backend**: Add `alias="podcastId"` to Query parameter
3. **Generate types**: Run `./scripts/validate-and-generate-types.sh`
4. **Implement frontend**: Use generated types for all API calls
5. **Test end-to-end**: Verify camelCase works across full stack

---

**END OF REPORT**

**Document Status**: COMPLETE
**Version**: 1.0
**Frontend Compliance**: ⚠️ NOT IMPLEMENTED (no current usage)
**Backend Adaptation**: REQUIRED (add Field alias for podcastId)
