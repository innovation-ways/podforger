# Podcasts Core API - Frontend Compliance Report

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/podcasts-core-api.yaml`
**Frontend Scanned**: `frontend/src/`
**Backend Analyzed**: `backend/app/api/v1/podcasts*.py`, `backend/app/schemas/podcast*.py`

---

## Executive Summary

- **Total Endpoints in Contract**: 21
- **Frontend API Calls Found**: None (frontend uses React-Admin with generic dataProvider)
- **CRITICAL Issues (Field Name Mismatches)**: **High Priority** - Backend partially supports camelCase
- **Frontend Framework**: React-Admin (admin panel only)
- **Compliance Status**: ⚠️ **PARTIAL** - Response serialization ready, request deserialization needs work

---

## Key Findings

### 1. Backend Partial camelCase Support

The backend **already supports camelCase in responses** via Pydantic's `serialization_alias`, but **does NOT accept camelCase in requests**.

#### ✅ What Works (Response Serialization)

`backend/app/schemas/podcast.py` line 78-118:

```python
class PodcastResponse(BaseModel):
    podcast_id: int = Field(..., serialization_alias="podcastId")
    language_code: str = Field(..., serialization_alias="languageCode")
    target_duration_minutes: int = Field(..., serialization_alias="targetDurationMinutes")
    topic_focus: str | None = Field(..., serialization_alias="topicFocus")
    eligible_host_casters: list[int] | None = Field(..., serialization_alias="eligibleHostCasters")
    eligible_guest_casters: list[int] | None = Field(..., serialization_alias="eligibleGuestCasters")
    content_areas: List[ContentAreaResponse] = Field(..., serialization_alias="contentAreas")
    content_area_ids: List[int] = Field(..., serialization_alias="contentAreaIds")
    is_active: bool = Field(..., serialization_alias="isActive")
    created_date: datetime = Field(..., serialization_alias="createdDate")
```

**Impact**: Backend already sends camelCase in GET responses (e.g., `{"podcastId": 1, "languageCode": "en"}`).

#### ❌ What Doesn't Work (Request Deserialization)

`backend/app/schemas/podcast.py` line 15-46:

```python
class PodcastCreate(BaseModel):
    title: str = Field(...)
    description: str | None = Field(None)
    language_code: str = Field(default="en")  # ❌ No alias for "languageCode"
    target_duration_minutes: int = Field(default=15)  # ❌ No alias
    topic_focus: str | None = Field(None)  # ❌ No alias
    eligible_host_casters: list[int] | None = Field(default=None)  # ❌ No alias
    eligible_guest_casters: list[int] | None = Field(default=None)  # ❌ No alias
```

**Impact**: Backend rejects camelCase in POST/PUT requests:
```json
// ❌ This will FAIL
POST /api/v1/podcasts
{
  "title": "My Podcast",
  "languageCode": "en",  // ❌ Backend expects "language_code"
  "targetDurationMinutes": 20  // ❌ Backend expects "target_duration_minutes"
}
```

### 2. Frontend Current State

#### React-Admin DataProvider (Generic)

`frontend/src/admin/dataProvider.ts` lines 44-53:

```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rss_id',
  'casters': 'caster_id',
  'podcasts': 'podcast_id',  // ✅ Aware of snake_case IDs
  'episodes': 'episode_id',
  'users': 'user_id',
  'llm-configs': 'llm_config_id',
  'task-queue': 'task_id',
  'scheduled-tasks': 'schedule_id',
};
```

**Analysis**:
- Frontend expects snake_case field names (e.g., `podcast_id`, `language_code`)
- React-Admin maps `id` → `podcast_id` for backend compatibility
- **No direct podcast CRUD forms found** - likely uses generic React-Admin components

#### No Custom Podcast API Clients Found

Search Results:
```bash
$ grep -r "fetch.*podcasts" frontend/src/
# No matches

$ grep -r "axios.*podcasts" frontend/src/
# No matches

$ find frontend/src -name "*podcast*"
# No podcast-specific components found
```

**Conclusion**: Frontend uses React-Admin's generic CRUD interface, expecting snake_case from backend.

---

## CRITICAL Issues (Field Name Mismatches)

### Issue 1: POST /api/v1/podcasts - Request schema missing camelCase aliases

**File**: `backend/app/schemas/podcast.py:15-46`

**Problem**: `PodcastCreate` schema has NO `Field(alias="...")` for incoming camelCase fields.

**Current Backend Schema**:
```python
class PodcastCreate(BaseModel):
    title: str
    description: str | None
    language_code: str = Field(default="en")
    target_duration_minutes: int = Field(default=15)
    topic_focus: str | None = Field(None)
    eligible_host_casters: list[int] | None = Field(default=None)
    eligible_guest_casters: list[int] | None = Field(default=None)
```

**Required Fix** (Add `Field(alias="...")` + `ConfigDict(populate_by_name=True)`):
```python
from pydantic import Field, ConfigDict

class PodcastCreate(BaseModel):
    title: str = Field(...)
    description: str | None = Field(None)
    language_code: str = Field(default="en", alias="languageCode")
    target_duration_minutes: int = Field(default=15, alias="targetDurationMinutes")
    topic_focus: str | None = Field(None, alias="topicFocus")
    eligible_host_casters: list[int] | None = Field(default=None, alias="eligibleHostCasters")
    eligible_guest_casters: list[int] | None = Field(default=None, alias="eligibleGuestCasters")

    model_config = ConfigDict(populate_by_name=True)
```

**With `populate_by_name=True`**, Pydantic accepts **both**:
- ✅ camelCase from frontend: `{"languageCode": "en"}`
- ✅ snake_case internally: `{"language_code": "en"}`

**Impact**: 🔴 **CRITICAL** - Without this, frontend cannot send camelCase requests.
**Severity**: Blocks TypeScript type generation and contract compliance.
**Must Fix Before**: Generating TypeScript types from contract.

---

### Issue 2: PUT /api/v1/podcasts/{id} - Update schema missing camelCase aliases

**File**: `backend/app/schemas/podcast.py:49-76`

**Problem**: `PodcastUpdate` schema missing aliases.

**Current**:
```python
class PodcastUpdate(BaseModel):
    title: str | None = Field(None)
    description: str | None = Field(None)
    language_code: str | None = Field(None)
    target_duration_minutes: int | None = Field(None)
    topic_focus: str | None = Field(None)
    eligible_host_casters: list[int] | None = Field(None)
    eligible_guest_casters: list[int] | None = Field(None)
    content_area_ids: List[int] | None = Field(None)  # ❌ No alias
```

**Required Fix**:
```python
class PodcastUpdate(BaseModel):
    title: str | None = Field(None)
    description: str | None = Field(None)
    language_code: str | None = Field(None, alias="languageCode")
    target_duration_minutes: int | None = Field(None, alias="targetDurationMinutes")
    topic_focus: str | None = Field(None, alias="topicFocus")
    eligible_host_casters: list[int] | None = Field(None, alias="eligibleHostCasters")
    eligible_guest_casters: list[int] | None = Field(None, alias="eligibleGuestCasters")
    content_area_ids: List[int] | None = Field(None, alias="contentAreaIds")

    model_config = ConfigDict(populate_by_name=True)
```

**Impact**: 🔴 **CRITICAL**
**Files Affected**: 1 (podcast.py)

---

### Issue 3: User Podcast Schemas - NO camelCase support

**File**: `backend/app/schemas/user_podcast.py:13-79`

**Problem**: ALL user podcast schemas use snake_case without any aliases.

**Affected Schemas** (0/7 have camelCase support):
1. ❌ `UserPodcastSummary` - 9 snake_case fields (podcast_id, language_code, etc.)
2. ❌ `PodcastPrivacyUpdate` - 1 field (is_public)
3. ❌ `CollaboratorAdd` - 1 field (user_id)
4. ❌ `Collaborator` - 1 field (user_id)
5. ❌ `PodcastStats` - 3 fields (episode_count, total_duration_minutes, last_episode_date)
6. ❌ `UserDashboard` - 4 fields (total_podcasts, public_podcasts, total_episodes, recent_episodes)
7. ❌ `UserPodcastListResponse` - nested UserPodcastSummary

**Example Fix for `UserPodcastSummary`**:
```python
class UserPodcastSummary(BaseModel):
    podcast_id: int = Field(..., alias="podcastId")
    title: str
    description: str | None
    language_code: str = Field(..., alias="languageCode")
    target_duration_minutes: int = Field(..., alias="targetDurationMinutes")
    topic_focus: str | None = Field(None, alias="topicFocus")
    is_public: bool = Field(..., alias="isPublic")
    user_role: Literal["owner", "editor", "viewer"] = Field(..., alias="userRole")
    created_at: datetime = Field(..., alias="createdAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Impact**: 🔴 **CRITICAL**
**Files Affected**: 1 (user_podcast.py)
**Schemas Requiring Updates**: 7

---

### Issue 4: Public Podcast Schemas - NO camelCase support

**File**: `backend/app/schemas/public_podcast.py:13-139`

**Problem**: ALL public podcast schemas use snake_case without any aliases.

**Affected Schemas** (0/3 have camelCase support):
1. ❌ `PublicPodcastSummary` - 9 snake_case fields
2. ❌ `PublicPodcastDetail` - 11 snake_case fields
3. ❌ `PublicPodcastListResponse` - nested schemas

**Example Fix for `PublicPodcastSummary`**:
```python
class PublicPodcastSummary(BaseModel):
    podcast_id: int = Field(..., alias="podcastId")
    title: str
    description: str | None
    language_code: str = Field(..., alias="languageCode")
    topic_keywords: list[str] = Field(default_factory=list, alias="topicKeywords")
    owner_username: str = Field(..., alias="ownerUsername")
    episode_count: int = Field(..., alias="episodeCount")
    created_at: datetime = Field(..., alias="createdAt")
    is_public: bool = Field(..., alias="isPublic")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Impact**: 🟠 **HIGH** (public endpoints, no auth required)
**Files Affected**: 1 (public_podcast.py)
**Schemas Requiring Updates**: 3

---

### Issue 5: Collaboration Schemas - NO camelCase support

**File**: `backend/app/schemas/podcast.py:192-232`

**Problem**: Collaboration schemas missing aliases.

**Affected Schemas**:
1. ❌ `UserPodcastCreate` - `user_id` field
2. ❌ `UserPodcastResponse` - 5 fields (user_id, podcast_id, created_date, etc.)

**Example Fix**:
```python
class UserPodcastCreate(BaseModel):
    user_id: int = Field(..., gt=0, alias="userId")
    role: str = Field(...)

    model_config = ConfigDict(populate_by_name=True)

class UserPodcastResponse(BaseModel):
    id: int
    user_id: int = Field(..., alias="userId")
    podcast_id: int = Field(..., alias="podcastId")
    role: str
    created_date: datetime = Field(..., alias="createdDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

**Impact**: 🟠 **HIGH**
**Files Affected**: 1 (podcast.py)

---

## Summary of Required Backend Updates

### Files Requiring Changes

| File | Schemas Needing Updates | Total Fields | Status |
|------|-------------------------|--------------|--------|
| `backend/app/schemas/podcast.py` | 5 schemas | ~35 fields | ⚠️ Partial (PodcastResponse ✅) |
| `backend/app/schemas/user_podcast.py` | 7 schemas | ~30 fields | ❌ None |
| `backend/app/schemas/public_podcast.py` | 3 schemas | ~25 fields | ❌ None |
| `backend/app/schemas/content_area.py` | 1 schema | ~8 fields | ❌ None |
| **TOTAL** | **16 schemas** | **~98 fields** | **6% Complete** |

---

## Recommendations

### Phase 1: CRITICAL Fixes (Backend Request Schemas)

**Priority**: 🔴 **HIGHEST** - Blocks contract compliance

**Files to Update**:
1. `backend/app/schemas/podcast.py`
   - ✅ `PodcastResponse` (already has serialization_alias)
   - ❌ `PodcastCreate` - Add Field(alias="...") for all snake_case fields
   - ❌ `PodcastUpdate` - Add Field(alias="...") for all snake_case fields
   - ❌ `UserPodcastCreate` - Add Field(alias="userId")
   - ❌ `UserPodcastResponse` - Add Field(alias="...") for all fields
   - ❌ `PodcastList` - Add nested field aliases (totalCount, pageSize)

**Pattern to Apply**:
```python
from pydantic import Field, ConfigDict

class MySchema(BaseModel):
    snake_case_field: str = Field(..., alias="snakeCaseField")
    another_field: int = Field(..., alias="anotherField")

    model_config = ConfigDict(populate_by_name=True)
```

**Estimated Effort**: 2-4 hours
**Files**: 1 (podcast.py)
**Schemas**: 5
**Fields**: ~35

---

### Phase 2: HIGH Priority (User & Public Schemas)

**Priority**: 🟠 **HIGH** - Required for full contract compliance

**Files to Update**:
1. `backend/app/schemas/user_podcast.py` - 7 schemas, ~30 fields
2. `backend/app/schemas/public_podcast.py` - 3 schemas, ~25 fields

**Estimated Effort**: 3-5 hours
**Files**: 2
**Schemas**: 10
**Fields**: ~55

---

### Phase 3: Generate TypeScript Types

**After Backend Updates Complete**:

1. **Validate Contract**:
   ```bash
   pip install openapi-spec-validator
   openapi-spec-validator api-contracts/v1/podcasts-core-api.yaml
   ```

2. **Generate TypeScript Types**:
   ```bash
   npm install -g openapi-typescript
   openapi-typescript api-contracts/v1/podcasts-core-api.yaml \
     --output frontend/src/types/api/podcasts.generated.ts
   ```

3. **Generated Types Will Include** (example):
   ```typescript
   // frontend/src/types/api/podcasts.generated.ts
   export interface PodcastCreateRequest {
     title: string;
     description?: string | null;
     languageCode?: string;  // ✅ camelCase from contract
     targetDurationMinutes?: number;  // ✅ camelCase
     topicFocus?: string | null;
     eligibleHostCasters?: number[] | null;
     eligibleGuestCasters?: number[] | null;
   }

   export interface PodcastResponse {
     podcastId: number;  // ✅ camelCase
     title: string;
     description?: string | null;
     languageCode: string;
     targetDurationMinutes: number;
     topicFocus?: string | null;
     eligibleHostCasters?: number[] | null;
     eligibleGuestCasters?: number[] | null;
     contentAreas: ContentAreaResponse[];
     contentAreaIds: number[];
     isActive: boolean;
     createdDate: string;  // ISO 8601 date-time
   }
   ```

---

### Phase 4: Update Frontend (Future)

**When Custom Podcast UI is Built**:

1. **Import Generated Types**:
   ```typescript
   import { PodcastCreateRequest, PodcastResponse } from '@/types/api/podcasts.generated';
   ```

2. **Type-Safe API Calls**:
   ```typescript
   async function createPodcast(data: PodcastCreateRequest): Promise<PodcastResponse> {
     const response = await fetch('/api/v1/podcasts', {
       method: 'POST',
       headers: { 'Content-Type': 'application/json' },
       body: JSON.stringify(data), // TypeScript validates camelCase
     });
     return response.json();
   }
   ```

3. **React-Admin Integration** (if needed):
   - Update `dataProvider.ts` to use generated types
   - Add field name transformers if mixing snake_case and camelCase

---

## Testing Strategy

### 1. Backend Contract Compliance Tests

**After Pydantic Updates**:

```python
# tests/integration/test_podcast_api_contract.py
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_podcast_accepts_camelCase(client: AsyncClient, auth_headers):
    """Test POST /api/v1/podcasts accepts camelCase request."""
    request_data = {
        "title": "Test Podcast",
        "languageCode": "en",  # ✅ camelCase
        "targetDurationMinutes": 20,  # ✅ camelCase
        "topicFocus": "Technology",
        "eligibleHostCasters": [1, 2],
        "eligibleGuestCasters": [3],
    }

    response = await client.post(
        "/api/v1/podcasts",
        json=request_data,
        headers=auth_headers
    )

    assert response.status_code == 201
    data = response.json()

    # Verify response uses camelCase
    assert "podcastId" in data  # ✅ camelCase
    assert "languageCode" in data
    assert "targetDurationMinutes" in data
    assert "createdDate" in data

@pytest.mark.asyncio
async def test_create_podcast_accepts_snake_case_legacy(client: AsyncClient, auth_headers):
    """Test POST /api/v1/podcasts still accepts snake_case (backward compatibility)."""
    request_data = {
        "title": "Test Podcast",
        "language_code": "en",  # ✅ snake_case (legacy)
        "target_duration_minutes": 20,
    }

    response = await client.post(
        "/api/v1/podcasts",
        json=request_data,
        headers=auth_headers
    )

    # Should still work with populate_by_name=True
    assert response.status_code == 201
```

### 2. Frontend Type Safety Tests

**After TypeScript Generation**:

```typescript
// frontend/src/__tests__/api/podcasts.test.ts
import { PodcastCreateRequest } from '@/types/api/podcasts.generated';

describe('Podcast API Types', () => {
  it('should enforce camelCase field names', () => {
    const validRequest: PodcastCreateRequest = {
      title: 'My Podcast',
      languageCode: 'en',  // ✅ TypeScript accepts
      targetDurationMinutes: 20,  // ✅ TypeScript accepts
    };

    // @ts-expect-error - snake_case should not be allowed
    const invalidRequest: PodcastCreateRequest = {
      title: 'My Podcast',
      language_code: 'en',  // ❌ TypeScript error
      target_duration_minutes: 20,  // ❌ TypeScript error
    };
  });
});
```

---

## Migration Path (Zero Downtime)

### Step 1: Add Aliases (Backward Compatible)

```python
# Before (only snake_case)
class PodcastCreate(BaseModel):
    language_code: str

# After (accepts BOTH)
class PodcastCreate(BaseModel):
    language_code: str = Field(..., alias="languageCode")

    model_config = ConfigDict(populate_by_name=True)
```

**Result**:
- ✅ Old clients using snake_case: Still work
- ✅ New clients using camelCase: Work
- ✅ Zero downtime migration

### Step 2: Update Frontend Gradually

- Generate TypeScript types
- Update forms one at a time
- No breaking changes to existing admin panel

### Step 3: Deprecate snake_case (Future)

**After 6+ months**:
- Remove `populate_by_name=True`
- Only accept camelCase
- Announce deprecation in API changelog

---

## Conclusion

### Current State ✅
- ✅ OpenAPI contract extracted with camelCase (21 endpoints)
- ✅ Backend **responses** already use camelCase via `serialization_alias`
- ✅ Contract validation ready

### Blockers ❌
- ❌ Backend **requests** do NOT accept camelCase (missing `Field(alias="...")`)
- ❌ 16 Pydantic schemas need updates (~98 fields)
- ❌ TypeScript type generation blocked until backend updates complete

### Estimated Effort 📊
- **Phase 1 (CRITICAL)**: 2-4 hours (1 file, 5 schemas, ~35 fields)
- **Phase 2 (HIGH)**: 3-5 hours (2 files, 10 schemas, ~55 fields)
- **Phase 3 (Type Gen)**: 1 hour (validation + generation)
- **Total**: 6-10 hours

### Next Actions 🚀
1. **Immediate**: Update `backend/app/schemas/podcast.py` (Phase 1)
2. **Next Sprint**: Update user_podcast.py and public_podcast.py (Phase 2)
3. **After Backend**: Generate TypeScript types (Phase 3)
4. **Future**: Build custom podcast UI with type-safe API calls (Phase 4)

---

**Document Status**: COMPLETE
**Version**: 1.0
**Last Updated**: 2025-11-14
**Ready For**: Backend Pydantic updates
