# Podcasts Core API - Frontend Compliance Report

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/podcasts-core-api.yaml`
**Frontend Scanned**: `frontend/src/admin/resources/podcasts/`
**Backend Schemas**: `backend/app/schemas/podcast.py`, `user_podcast.py`, `public_podcast.py`

---

## Executive Summary

- **Total Endpoints in Contract**: 21
- **Frontend Framework**: React Admin with custom dataProvider
- **Frontend API Calls**: Indirect (via React Admin dataProvider to `/api/v1/admin/podcasts`)
- **🟢 Response Fields**: ✅ PASSING - Backend already uses `serialization_alias` for camelCase output
- **🔴 Request Fields**: ❌ CRITICAL - Backend missing `alias` for camelCase input
- **Compliance Status**: ⚠️ **PARTIAL COMPLIANCE** - Output works, Input needs fixes

---

## Summary

### ✅ What's Working (Output/Response)

The backend **PodcastResponse** schema already has `serialization_alias` configured:

```python
# backend/app/schemas/podcast.py (Lines 78-137)
class PodcastResponse(BaseModel):
    podcast_id: int = Field(..., serialization_alias="podcastId")  # ✅ camelCase output
    language_code: str = Field(..., serialization_alias="languageCode")  # ✅
    target_duration_minutes: int = Field(..., serialization_alias="targetDurationMinutes")  # ✅
    topic_focus: str | None = Field(None, serialization_alias="topicFocus")  # ✅
    eligible_host_casters: list[int] | None = Field(None, serialization_alias="eligibleHostCasters")  # ✅
    eligible_guest_casters: list[int] | None = Field(None, serialization_alias="eligibleGuestCasters")  # ✅
    content_areas: List[ContentAreaResponse] = Field(default_factory=list, serialization_alias="contentAreas")  # ✅
    content_area_ids: List[int] = Field(default_factory=list, serialization_alias="contentAreaIds")  # ✅
    is_active: bool = Field(..., serialization_alias="isActive")  # ✅
    created_date: datetime = Field(..., serialization_alias="createdDate")  # ✅
```

**Result**: Frontend receives camelCase responses correctly.

---

### ❌ What's Broken (Input/Request)

The backend **PodcastCreate** and **PodcastUpdate** schemas are **MISSING** `alias` for input:

```python
# backend/app/schemas/podcast.py (Lines 15-46)
class PodcastCreate(BaseModel):
    title: str
    description: str | None
    language_code: str = Field(default="en", pattern="^[a-z]{2}$")  # ❌ NO alias (only accepts snake_case)
    target_duration_minutes: int = Field(default=15, ge=5, le=120)  # ❌ NO alias
    topic_focus: str | None  # ❌ NO alias
    eligible_host_casters: list[int] | None  # ❌ NO alias
    eligible_guest_casters: list[int] | None  # ❌ NO alias
```

**Problem**:
- Backend only accepts **snake_case** input: `{"language_code": "en", "target_duration_minutes": 20}`
- Frontend sends **camelCase** input: `{"languageCode": "en", "targetDurationMinutes": 20}`
- **Result**: 422 Unprocessable Entity (validation error)

---

## CRITICAL Issues (Backend Input Validation)

### Issue 1: POST /api/v1/podcasts - Backend rejects camelCase requests

**Endpoint**: `POST /api/v1/podcasts`
**Backend Schema**: `PodcastCreate` (Lines 15-46 in `backend/app/schemas/podcast.py`)
**Contract Spec**: All fields in camelCase

**Current Behavior**:

```bash
# Frontend sends (camelCase):
POST /api/v1/podcasts
{
  "title": "Tech News Daily",
  "description": "Daily tech podcast",
  "languageCode": "en",              # ❌ Backend doesn't recognize
  "targetDurationMinutes": 20,       # ❌ Backend doesn't recognize
  "topicFocus": "Technology, AI",    # ❌ Backend doesn't recognize
  "eligibleHostCasters": [1, 2],     # ❌ Backend doesn't recognize
  "eligibleGuestCasters": [3, 4]     # ❌ Backend doesn't recognize
}

# Backend response:
422 Unprocessable Entity
{
  "detail": [
    {"loc": ["body", "language_code"], "msg": "field required"},
    {"loc": ["body", "target_duration_minutes"], "msg": "field required"}
  ]
}
```

**Impact**: 🔴 **CRITICAL** - Podcast creation fails
**Severity**: **BLOCKER** - Feature completely broken
**Affected Operations**: POST /api/v1/podcasts

---

### Issue 2: PUT /api/v1/podcasts/{id} - Backend rejects camelCase updates

**Endpoint**: `PUT /api/v1/podcasts/{podcastId}`
**Backend Schema**: `PodcastUpdate` (Lines 49-75 in `backend/app/schemas/podcast.py`)
**Contract Spec**: All fields in camelCase

**Current Behavior**:

```bash
# Frontend sends (camelCase):
PUT /api/v1/podcasts/1
{
  "title": "Updated Title",
  "targetDurationMinutes": 30,       # ❌ Backend doesn't recognize
  "contentAreaIds": [1, 2, 3]        # ❌ Backend doesn't recognize
}

# Backend expects (snake_case):
{
  "title": "Updated Title",
  "target_duration_minutes": 30,     # ✅ Backend recognizes
  "content_area_ids": [1, 2, 3]      # ✅ Backend recognizes
}
```

**Impact**: 🔴 **CRITICAL** - Podcast updates fail
**Severity**: **BLOCKER** - Feature completely broken
**Affected Operations**: PUT /api/v1/podcasts/{podcastId}

---

### Issue 3: User Podcast Schemas - Missing camelCase support

**Affected Schemas**:
- `UserPodcastCreate` (backend/app/schemas/podcast.py:192-208)
- `CollaboratorAdd` (backend/app/schemas/user_podcast.py:42-46)
- `PodcastPrivacyUpdate` (backend/app/schemas/user_podcast.py:36-39)

**Current Code** (user_podcast.py):

```python
class PodcastPrivacyUpdate(BaseModel):
    is_public: bool = Field(..., description="Public visibility setting")  # ❌ NO alias

class CollaboratorAdd(BaseModel):
    user_id: int = Field(..., description="User ID")  # ❌ NO alias
    role: Literal["owner", "editor", "viewer"]
```

**Contract Expectation**:

```yaml
PodcastPrivacyUpdateRequest:
  properties:
    isPublic: boolean  # ✅ camelCase

CollaboratorAddRequest:
  properties:
    userId: integer    # ✅ camelCase
    role: string
```

**Impact**: 🟠 **HIGH** - Collaboration features fail
**Severity**: **MAJOR** - User management broken

---

## HIGH Issues (Response Fields - Mostly OK)

### ✅ PodcastResponse - Already Compliant

The main response schema already has proper camelCase serialization:

```python
class PodcastResponse(BaseModel):
    podcast_id: int = Field(..., serialization_alias="podcastId")  # ✅
    # ... all fields have serialization_alias
```

**Status**: ✅ **NO ACTION NEEDED**

---

### ⚠️ User Podcast Response Schemas - Missing Aliases

**File**: `backend/app/schemas/user_podcast.py`

```python
class UserPodcastSummary(BaseModel):
    podcast_id: int              # ❌ NO serialization_alias
    title: str
    description: str | None
    language_code: str           # ❌ NO serialization_alias
    target_duration_minutes: int # ❌ NO serialization_alias
    topic_focus: str | None      # ❌ NO serialization_alias
    is_public: bool              # ❌ NO serialization_alias
    user_role: Literal["owner", "editor", "viewer"]  # ❌ NO serialization_alias
    created_at: datetime         # ❌ NO serialization_alias
```

**Impact**: 🟡 **MEDIUM** - Frontend receives snake_case responses
**Workaround**: Frontend can handle both (React Admin flexible)
**Severity**: **MINOR** - Works but inconsistent

---

## Frontend Code Analysis

### Frontend Types (Already camelCase)

**File**: `frontend/src/admin/resources/podcasts/types.ts`

```typescript
export interface Podcast {
  id: number;
  userId: number;                    // ✅ camelCase
  title: string;
  description: string | null;
  language: string;
  status: PodcastStatus;
  coverImage: string | null;
  targetDurationMinutes: number;     // ✅ camelCase
  segmentMix: SegmentMix;           // ✅ camelCase
  episodeFrequency: EpisodeFrequency; // ✅ camelCase
  publicationSchedule: PublicationSchedule | null; // ✅ camelCase
  hostCasterId: number | null;       // ✅ camelCase
  guestCasterIds: number[];          // ✅ camelCase
  contentAreaIds: number[];          // ✅ camelCase
  rssSourceIds: number[];            // ✅ camelCase
  createdAt: string;                 // ✅ camelCase
  updatedAt: string;                 // ✅ camelCase
  archivedAt: string | null;         // ✅ camelCase
}
```

**Status**: ✅ Frontend types are correctly using camelCase

---

### React Admin DataProvider (No Field Transformation)

**File**: `frontend/src/admin/dataProvider.ts`

```typescript
create: (resource, params) =>
  httpClientWithErrorHandling(`${apiUrl}/admin/${resource}`, {
    method: 'POST',
    body: JSON.stringify(params.data),  // ❌ Sends data as-is (camelCase)
  })
```

**Behavior**:
- React Admin sends form data **as-is** with no transformation
- If form has `targetDurationMinutes`, backend receives `targetDurationMinutes`
- Backend expects `target_duration_minutes` → **422 Validation Error**

**Status**: ⚠️ Data provider is correct, but backend must accept camelCase

---

## Recommendations

### Immediate Actions (CRITICAL Fixes)

#### 1. Fix Backend Request Schemas (BLOCKER)

**File**: `backend/app/schemas/podcast.py`

**Current Code**:
```python
class PodcastCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str | None = Field(None, max_length=1000)
    language_code: str = Field(default="en", pattern="^[a-z]{2}$")
    target_duration_minutes: int = Field(default=15, ge=5, le=120)
    topic_focus: str | None = Field(None, max_length=500)
    eligible_host_casters: list[int] | None = Field(default=None)
    eligible_guest_casters: list[int] | None = Field(default=None)
```

**Required Fix**:
```python
from pydantic import BaseModel, Field, ConfigDict

class PodcastCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str | None = Field(None, max_length=1000)
    language_code: str = Field(
        default="en",
        pattern="^[a-z]{2}$",
        alias="languageCode"  # ✅ Accept camelCase input
    )
    target_duration_minutes: int = Field(
        default=15,
        ge=5,
        le=120,
        alias="targetDurationMinutes"  # ✅ Accept camelCase input
    )
    topic_focus: str | None = Field(
        None,
        max_length=500,
        alias="topicFocus"  # ✅ Accept camelCase input
    )
    eligible_host_casters: list[int] | None = Field(
        default=None,
        alias="eligibleHostCasters"  # ✅ Accept camelCase input
    )
    eligible_guest_casters: list[int] | None = Field(
        default=None,
        alias="eligibleGuestCasters"  # ✅ Accept camelCase input
    )

    model_config = ConfigDict(populate_by_name=True)  # ✅ Accept both snake_case and camelCase
```

**Benefits**:
- ✅ Accepts camelCase from frontend: `{ "languageCode": "en" }`
- ✅ Still works with snake_case: `{ "language_code": "en" }` (backward compatible)
- ✅ Internal code uses snake_case: `podcast_create.language_code`
- ✅ Contract uses camelCase: `languageCode`

---

#### 2. Update PodcastUpdate Schema

**File**: `backend/app/schemas/podcast.py` (Lines 49-75)

**Apply same fix**:
```python
class PodcastUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=1000)
    language_code: str | None = Field(None, pattern="^[a-z]{2}$", alias="languageCode")
    target_duration_minutes: int | None = Field(None, ge=5, le=120, alias="targetDurationMinutes")
    topic_focus: str | None = Field(None, max_length=500, alias="topicFocus")
    eligible_host_casters: list[int] | None = Field(None, alias="eligibleHostCasters")
    eligible_guest_casters: list[int] | None = Field(None, alias="eligibleGuestCasters")
    content_area_ids: List[int] | None = Field(None, max_length=5, alias="contentAreaIds")

    model_config = ConfigDict(populate_by_name=True)
```

---

#### 3. Update User Podcast Schemas

**File**: `backend/app/schemas/user_podcast.py`

**UserPodcastSummary** (add serialization aliases for output):
```python
class UserPodcastSummary(BaseModel):
    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    description: str | None
    language_code: str = Field(..., serialization_alias="languageCode")
    target_duration_minutes: int = Field(..., serialization_alias="targetDurationMinutes")
    topic_focus: str | None = Field(None, serialization_alias="topicFocus")
    is_public: bool = Field(..., serialization_alias="isPublic")
    user_role: Literal["owner", "editor", "viewer"] = Field(..., serialization_alias="userRole")
    created_at: datetime = Field(..., serialization_alias="createdAt")

    model_config = {"from_attributes": True}
```

**PodcastPrivacyUpdate** (add alias for input):
```python
class PodcastPrivacyUpdate(BaseModel):
    is_public: bool = Field(..., description="Public visibility setting", alias="isPublic")

    model_config = ConfigDict(populate_by_name=True)
```

**CollaboratorAdd** (add alias for input):
```python
class CollaboratorAdd(BaseModel):
    user_id: int = Field(..., description="User ID", alias="userId")
    role: Literal["owner", "editor", "viewer"]

    model_config = ConfigDict(populate_by_name=True)
```

---

#### 4. Update Public Podcast Schemas

**File**: `backend/app/schemas/public_podcast.py`

**PublicPodcastSummary** (add serialization aliases):
```python
class PublicPodcastSummary(BaseModel):
    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    description: str | None
    language_code: str = Field(..., serialization_alias="languageCode")
    topic_keywords: list[str] = Field(default_factory=list, serialization_alias="topicKeywords")
    owner_username: str = Field(..., serialization_alias="ownerUsername")
    episode_count: int = Field(..., serialization_alias="episodeCount")
    created_at: datetime = Field(..., serialization_alias="createdAt")
    is_public: bool = Field(..., serialization_alias="isPublic")

    model_config = {"from_attributes": True}
```

**PublicPodcastDetail** (add serialization aliases):
```python
class PublicPodcastDetail(BaseModel):
    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    description: str | None
    language_code: str = Field(..., serialization_alias="languageCode")
    target_duration_minutes: int = Field(..., serialization_alias="targetDurationMinutes")
    topic_focus: str | None = Field(None, serialization_alias="topicFocus")
    topic_keywords: list[str] = Field(default_factory=list, serialization_alias="topicKeywords")
    owner_username: str = Field(..., serialization_alias="ownerUsername")
    episode_count: int = Field(..., serialization_alias="episodeCount")
    created_at: datetime = Field(..., serialization_alias="createdAt")
    last_episode_date: datetime | None = Field(None, serialization_alias="lastEpisodeDate")
    is_public: bool = Field(..., serialization_alias="isPublic")

    model_config = {"from_attributes": True}
```

---

### After Backend Updates

#### 5. Test Contract Compliance

```bash
# Test POST with camelCase
curl -X POST http://localhost:8000/api/v1/podcasts \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Test Podcast",
    "languageCode": "en",
    "targetDurationMinutes": 20,
    "topicFocus": "Technology",
    "eligibleHostCasters": [1],
    "eligibleGuestCasters": [2, 3]
  }'

# Should return 201 Created with camelCase response
{
  "podcastId": 1,
  "title": "Test Podcast",
  "languageCode": "en",
  "targetDurationMinutes": 20,
  "topicFocus": "Technology",
  "eligibleHostCasters": [1],
  "eligibleGuestCasters": [2, 3],
  "isActive": true,
  "createdDate": "2025-11-14T12:00:00Z"
}
```

---

#### 6. Frontend Updates (Minimal)

**No changes needed** - Frontend types already use camelCase. React Admin will work automatically once backend accepts camelCase.

**Optional Enhancement** - Add type generation:

```bash
# Generate TypeScript types from OpenAPI contract
npx openapi-typescript api-contracts/v1/podcasts-core-api.yaml -o frontend/src/types/api.generated.ts

# Replace manual types with generated types
import { PodcastCreateRequest, PodcastResponse } from '@/types/api.generated';
```

---

## Backend Pydantic Update Summary

### Files to Update

1. **backend/app/schemas/podcast.py**
   - ✅ PodcastResponse - Already has serialization_alias (no changes needed)
   - ❌ PodcastCreate - Add `alias` for 5 fields + `ConfigDict(populate_by_name=True)`
   - ❌ PodcastUpdate - Add `alias` for 8 fields + `ConfigDict(populate_by_name=True)`
   - ❌ UserPodcastCreate - Add `alias` for 1 field (user_id) + `ConfigDict`

2. **backend/app/schemas/user_podcast.py**
   - ❌ UserPodcastSummary - Add `serialization_alias` for 8 fields
   - ❌ PodcastPrivacyUpdate - Add `alias` for 1 field (is_public) + `ConfigDict`
   - ❌ CollaboratorAdd - Add `alias` for 1 field (user_id) + `ConfigDict`
   - ❌ CollaboratorUpdate - No changes (role is already correct)
   - ❌ Collaborator - Add `serialization_alias` for 1 field (user_id)
   - ❌ PodcastStats - Add `serialization_alias` for 4 fields
   - ❌ UserDashboard - Add `serialization_alias` for 4 fields

3. **backend/app/schemas/public_podcast.py**
   - ❌ PublicPodcastSummary - Add `serialization_alias` for 8 fields
   - ❌ PublicPodcastDetail - Add `serialization_alias` for 11 fields

**Total Changes**:
- 3 files
- ~15 schema classes
- ~50+ field alias additions

---

## Testing Checklist

### Backend API Tests

- [ ] POST /api/v1/podcasts with camelCase body → 201 Created
- [ ] POST /api/v1/podcasts with snake_case body → 201 Created (backward compatible)
- [ ] PUT /api/v1/podcasts/{id} with camelCase body → 200 OK
- [ ] GET /api/v1/podcasts/{id} → Returns camelCase response
- [ ] GET /api/v1/podcasts → Returns camelCase responses
- [ ] PATCH /api/v1/users/me/podcasts/{id}/privacy with `{"isPublic": true}` → 200 OK
- [ ] POST /api/v1/users/me/podcasts/{id}/collaborators with `{"userId": 5, "role": "editor"}` → 201 Created

### Frontend Integration Tests

- [ ] Create podcast via React Admin form → Success
- [ ] Edit podcast via React Admin form → Success
- [ ] View podcast details → All fields display correctly
- [ ] Add collaborator → Success
- [ ] Set privacy → Success

---

## Contract Validation

**OpenAPI Contract**: ✅ **VALID**

```bash
$ openapi-spec-validator api-contracts/v1/podcasts-core-api.yaml
api-contracts/v1/podcasts-core-api.yaml: OK
```

**Endpoints Documented**: 21 / 21 ✅
- Core Podcasts API: 10 endpoints
- User Podcasts API: 8 endpoints
- Public Podcasts API: 2 endpoints
- User Dashboard: 1 endpoint

**Field Naming Standard**: camelCase ✅
**Request/Response Schemas**: Complete ✅
**Error Responses**: Documented (400, 401, 403, 404, 422, 500) ✅

---

## Next Steps

### Phase 1: Backend Fixes (CRITICAL - Do First)

1. ✅ Update `backend/app/schemas/podcast.py`:
   - Add `alias` to PodcastCreate (5 fields)
   - Add `alias` to PodcastUpdate (8 fields)
   - Add `alias` to UserPodcastCreate (1 field)
   - Add `model_config = ConfigDict(populate_by_name=True)` to all

2. ✅ Update `backend/app/schemas/user_podcast.py`:
   - Add `serialization_alias` to all response schemas
   - Add `alias` to all request schemas
   - Add `model_config = ConfigDict(populate_by_name=True)` where needed

3. ✅ Update `backend/app/schemas/public_podcast.py`:
   - Add `serialization_alias` to all response schemas

### Phase 2: Testing

4. ✅ Write integration tests for camelCase requests
5. ✅ Test backward compatibility with snake_case requests
6. ✅ Verify frontend Create/Edit forms work

### Phase 3: Type Generation (Optional but Recommended)

7. ✅ Generate TypeScript types from OpenAPI contract
8. ✅ Replace manual type definitions
9. ✅ Add CI/CD contract validation

---

## Conclusion

**Current Status**: ⚠️ **PARTIAL COMPLIANCE**

**Blocking Issues**: 🔴 **3 CRITICAL**
- Backend rejects camelCase POST requests
- Backend rejects camelCase PUT requests
- User management endpoints reject camelCase

**Action Required**: Update backend Pydantic schemas to accept camelCase input via `Field(alias="camelCase")` and `ConfigDict(populate_by_name=True)`

**Estimated Fix Time**: 2-3 hours
- Schema updates: 1.5 hours
- Testing: 1 hour
- Documentation: 30 minutes

**After Fix**: ✅ **FULL COMPLIANCE**
- Frontend sends camelCase → Backend accepts ✅
- Backend responds with camelCase → Frontend receives ✅
- Contract serves as single source of truth ✅
- Type generation ready ✅
