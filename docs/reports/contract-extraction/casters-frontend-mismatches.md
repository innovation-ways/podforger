# Casters API - Frontend Compliance Report

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/casters-api.yaml`
**Frontend Scanned**: `frontend/`
**Analyzer**: Contract Extractor Agent

---

## Executive Summary

- **Total Endpoints in Contract**: 13
- **Frontend API Calls Found**: 5
- **CRITICAL Issues (Field Name Mismatches)**: 14 fields
- **HIGH Issues (Missing Fields)**: 3 fields
- **MEDIUM Issues**: 0
- **Compliance Status**: ❌ **FAILING** - Critical snake_case/camelCase mismatch

---

## Critical Finding

**⚠️ CRITICAL: Backend returns snake_case, Frontend expects camelCase**

The backend Pydantic models (CasterResponse, CasterReferenceSummary) currently return **snake_case** field names, but the contract specifies **camelCase**, and the frontend TypeScript types expect **camelCase**.

This mismatch will cause:
1. **Runtime errors** when frontend tries to access fields
2. **Type safety violations** (TypeScript types won't match actual data)
3. **Data loss** (frontend ignores fields it doesn't recognize)

**Resolution Required**: Update backend Pydantic models to support camelCase via Field aliases.

---

## CRITICAL Issues - Field Name Mismatches

### Issue 1: CasterResponse - All fields use snake_case

**Backend File**: `backend/app/api/v1/casters.py:29-47`

**Current Backend Schema** (snake_case):
```python
class CasterResponse(BaseModel):
    caster_id: int
    caster_name: str
    caster_bio: str
    role: str
    voice_file: Optional[str] = None
    voice_provider: Optional[str] = None
    voice_filename: Optional[str] = None
    voice_speed: int
    voice_pitch: int
    language_code: str
    personality_traits: Optional[str] = None
    expertise_areas: Optional[list[str]] = None
    is_active: bool
    created_date: datetime
```

**Contract Specification** (camelCase):
```yaml
CasterResponse:
  properties:
    casterId: integer           # ❌ Backend: caster_id
    casterName: string          # ❌ Backend: caster_name
    casterBio: string           # ❌ Backend: caster_bio
    role: string                # ✅ Match
    voiceFile: string           # ❌ Backend: voice_file
    voiceProvider: string       # ❌ Backend: voice_provider
    voiceFilename: string       # ❌ Backend: voice_filename
    voiceSpeed: integer         # ❌ Backend: voice_speed
    voicePitch: integer         # ❌ Backend: voice_pitch
    languageCode: string        # ❌ Backend: language_code
    personalityTraits: string   # ❌ Backend: personality_traits
    expertiseAreas: array       # ❌ Backend: expertise_areas
    isActive: boolean           # ❌ Backend: is_active
    createdDate: string         # ❌ Backend: created_date
```

**Frontend Type** (camelCase - from `frontend/lib/types/wizard.ts:454-469`):
```typescript
export interface Caster {
  casterId: number;             // ✅ Expects camelCase
  name: string;                 // ⚠️ Different field name (should be casterName)
  bio?: string;                 // ⚠️ Different field name (should be casterBio)
  personalityTraits?: string;   // ✅ Expects camelCase
  personalityPrompt?: string;
  expertiseAreas?: string[];    // ✅ Expects camelCase
  voiceId?: string;
  voiceProvider?: string;       // ✅ Expects camelCase
  voiceFilename: string;        // ✅ Expects camelCase
  languageCode: string;         // ✅ Expects camelCase
  isActive: boolean;            // ✅ Expects camelCase
  avatarUrl?: string;
  voiceSampleUrl?: string;
  sampleAudioUrl?: string;
}
```

**Mismatch Count**: 14 fields with snake_case vs camelCase
**Impact**: 🔴 CRITICAL - Frontend will receive null/undefined for all mismatched fields
**Severity**: Blocks all caster functionality

**Required Backend Fix**:
```python
from pydantic import Field, ConfigDict

class CasterResponse(BaseModel):
    """Response schema for caster."""

    caster_id: int = Field(..., alias="casterId")
    caster_name: str = Field(..., alias="casterName")
    caster_bio: str = Field(..., alias="casterBio")
    role: str
    voice_file: Optional[str] = Field(None, alias="voiceFile")
    voice_provider: Optional[str] = Field(None, alias="voiceProvider")
    voice_filename: Optional[str] = Field(None, alias="voiceFilename")
    voice_speed: int = Field(..., alias="voiceSpeed")
    voice_pitch: int = Field(..., alias="voicePitch")
    language_code: str = Field(..., alias="languageCode")
    personality_traits: Optional[str] = Field(None, alias="personalityTraits")
    expertise_areas: Optional[list[str]] = Field(None, alias="expertiseAreas")
    is_active: bool = Field(..., alias="isActive")
    created_date: datetime = Field(..., alias="createdDate")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True  # Accept both snake_case and camelCase
    )
```

---

### Issue 2: CasterReferenceSummary - All fields use snake_case

**Backend File**: `backend/app/schemas/caster_reference.py:12-31`

**Current Backend Schema** (snake_case):
```python
class CasterReferenceSummary(BaseModel):
    caster_ref_id: int
    caster_name: str
    voice_provider: str
    voice_model: str | None
    voice_filename: str | None
    personality_traits: str | None
    speaking_style: str | None
    bio: str | None
    gender: str | None
    age_range: str | None
    accent: str | None
    language: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
```

**Contract Specification** (camelCase):
```yaml
CasterReferenceSummary:
  properties:
    casterRefId: integer        # ❌ Backend: caster_ref_id
    casterName: string          # ❌ Backend: caster_name
    voiceProvider: string       # ❌ Backend: voice_provider
    voiceModel: string          # ❌ Backend: voice_model
    voiceFilename: string       # ❌ Backend: voice_filename
    personalityTraits: string   # ❌ Backend: personality_traits
    speakingStyle: string       # ❌ Backend: speaking_style
    bio: string                 # ✅ Match
    gender: string              # ✅ Match
    ageRange: string            # ❌ Backend: age_range
    accent: string              # ✅ Match
    language: string            # ✅ Match
    isActive: boolean           # ❌ Backend: is_active
    createdAt: string           # ❌ Backend: created_at
    updatedAt: string           # ❌ Backend: updated_at
```

**Frontend Type** (camelCase - from `frontend/lib/types/wizard.ts:107-120`):
```typescript
export interface CasterReference {
  casterRefId: number;          // ✅ Expects camelCase
  contentAreaSlug: string;
  casterName: string;           // ✅ Expects camelCase
  casterBio: string;
  personalityTraits?: string;   // ✅ Expects camelCase
  expertiseAreas?: string[];    // ✅ Expects camelCase
  voiceFilename: string;        // ✅ Expects camelCase
  languageCode: string;         // ✅ Expects camelCase
  isActive: boolean;            // ✅ Expects camelCase
  avatarUrl?: string;
  voiceSampleUrl?: string;
  createdAt: string;            // ✅ Expects camelCase
}
```

**Mismatch Count**: 11 fields with snake_case vs camelCase
**Impact**: 🔴 CRITICAL - Caster reference browsing broken
**Severity**: Blocks caster selection in wizard

**Required Backend Fix**:
```python
from pydantic import Field, ConfigDict

class CasterReferenceSummary(BaseModel):
    """Schema for caster reference in list view."""

    caster_ref_id: int = Field(..., alias="casterRefId")
    caster_name: str = Field(..., alias="casterName")
    voice_provider: str = Field(..., alias="voiceProvider")
    voice_model: str | None = Field(None, alias="voiceModel")
    voice_filename: str | None = Field(None, alias="voiceFilename")
    personality_traits: str | None = Field(None, alias="personalityTraits")
    speaking_style: str | None = Field(None, alias="speakingStyle")
    bio: str | None
    gender: str | None
    age_range: str | None = Field(None, alias="ageRange")
    accent: str | None
    language: str
    is_active: bool = Field(..., alias="isActive")
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )
```

---

### Issue 3: CasterList - Pagination fields use snake_case

**Backend File**: `backend/app/api/v1/casters.py:50-56`

**Current Backend Schema** (snake_case):
```python
class CasterList(BaseModel):
    items: list[CasterResponse]
    total_count: int
    page: int
    page_size: int
```

**Contract Specification** (camelCase):
```yaml
CasterList:
  properties:
    items: array
    totalCount: integer         # ❌ Backend: total_count
    page: integer               # ✅ Match
    pageSize: integer           # ❌ Backend: page_size
```

**Required Backend Fix**:
```python
class CasterList(BaseModel):
    """Response schema for paginated caster list."""

    items: list[CasterResponse]
    total_count: int = Field(..., alias="totalCount")
    page: int
    page_size: int = Field(..., alias="pageSize")

    model_config = ConfigDict(populate_by_name=True)
```

---

### Issue 4: CasterReferenceStatistics - All fields use snake_case

**Backend File**: `backend/app/schemas/caster_reference.py:41-48`

**Current Backend Schema** (snake_case):
```python
class CasterReferenceStatistics(BaseModel):
    total_casters: int
    active_casters: int
    languages: list[str]
    voice_providers: list[str]
```

**Contract Specification** (camelCase):
```yaml
CasterReferenceStatistics:
  properties:
    totalCasters: integer       # ❌ Backend: total_casters
    activeCasters: integer      # ❌ Backend: active_casters
    languages: array            # ✅ Match
    voiceProviders: array       # ❌ Backend: voice_providers
```

**Required Backend Fix**:
```python
class CasterReferenceStatistics(BaseModel):
    """Schema for caster reference statistics."""

    total_casters: int = Field(..., alias="totalCasters")
    active_casters: int = Field(..., alias="activeCasters")
    languages: list[str]
    voice_providers: list[str] = Field(..., alias="voiceProviders")

    model_config = ConfigDict(populate_by_name=True)
```

---

## HIGH Issues - Missing Fields

### Issue 5: CasterCreateRequest - Missing podcastId in user-facing API

**Contract Expectation**: Admin API requires `podcastId` in CasterCreateRequest

**Current Implementation**: Main casters API (`/api/v1/casters`) uses multipart/form-data and doesn't include `podcastId`

**Frontend Impact**: Moderate - Only affects admin API, user-facing API uses different structure

**Recommendation**:
- Admin API: Keep `podcastId` required
- User API: Continue using multipart form without `podcastId`

---

### Issue 6: Frontend Caster type has extra fields not in backend

**Frontend Type** (`frontend/lib/types/wizard.ts:454-469`):
```typescript
export interface Caster {
  // Extra fields not in backend CasterResponse:
  personalityPrompt?: string;  // ❌ Not in backend
  voiceId?: string;            // ❌ Not in backend (backend has voice_file)
  avatarUrl?: string;          // ❌ Not in backend
  voiceSampleUrl?: string;     // ❌ Not in backend
  sampleAudioUrl?: string;     // ❌ Not in backend
}
```

**Impact**: 🟠 HIGH - Frontend expects fields that backend never returns
**Severity**: Data loss potential if frontend relies on these fields

**Recommendation**:
1. Add these fields to backend CasterResponse if needed
2. OR update frontend types to remove unused fields
3. OR mark as optional and document as "not currently supported"

---

## Frontend API Calls Analysis

### API Call 1: List Caster References

**File**: `frontend/lib/api/wizard-api.ts:152`
**Endpoint**: `GET /api/v1/casters/references`
**Contract Match**: ✅ Endpoint exists in contract

**Query Parameters**:
```typescript
{
  contentAreaSlugs?: string[];
  languageCode?: string;
  includeInactive?: boolean;
}
```

**Contract Parameters**:
```yaml
- language: string
- voiceProvider: string
- gender: string
- accent: string
- activeOnly: boolean
- search: string
```

**Mismatch**:
- Frontend uses `languageCode`, contract uses `language` ⚠️
- Frontend uses `includeInactive`, contract uses `activeOnly` ⚠️
- Frontend sends `contentAreaSlugs` which is not in contract ⚠️

**Impact**: 🟡 MEDIUM - Parameters may not work as expected

---

### API Call 2: Get Caster Reference by ID

**File**: `frontend/lib/api/wizard-api.ts:183`
**Endpoint**: `GET /api/v1/casters/references/{id}`
**Contract Match**: ✅ Endpoint exists
**Field Compliance**: ❌ Response uses snake_case, frontend expects camelCase

---

### API Call 3: Admin Voice Preview

**File**: `frontend/src/admin/resources/casters/VoicePreviewField.tsx:18`
**Endpoint**: `POST /api/v1/admin/casters/preview-voice`
**Contract Match**: ❌ Endpoint NOT in contract

**Impact**: 🔴 CRITICAL - Undocumented endpoint, needs to be added to contract

---

### API Call 4: List Casters (via useCasters hook)

**File**: `frontend/lib/hooks/useCasters.ts:17`
**Endpoint**: `/casters` (via CASTER_ENDPOINTS.LIST)
**Full Path**: `/api/v1/casters`
**Contract Match**: ✅ Endpoint exists
**Field Compliance**: ❌ Response uses snake_case, frontend expects camelCase

---

### API Call 5: Get Caster by ID

**File**: `frontend/lib/hooks/useCasters.ts:30`
**Endpoint**: `/casters/{id}` (via CASTER_ENDPOINTS.DETAIL)
**Full Path**: `/api/v1/casters/{casterId}`
**Contract Match**: ✅ Endpoint exists
**Field Compliance**: ❌ Response uses snake_case, frontend expects camelCase

---

## Recommendations

### Immediate Actions (CRITICAL Fixes)

#### 1. Fix Field Name Mismatches in Backend

**Files to Update**:
- `backend/app/api/v1/casters.py` - CasterResponse, CasterList
- `backend/app/schemas/caster_reference.py` - CasterReferenceSummary, CasterReferenceStatistics

**Update Pattern**:
```python
from pydantic import Field, ConfigDict

class MySchema(BaseModel):
    snake_case_field: int = Field(..., alias="camelCaseField")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True  # Critical: Accept both naming conventions
    )
```

**Test Command**:
```bash
# After updates, test that backend accepts camelCase
curl -X POST http://localhost:8000/api/v1/admin/casters \
  -H "Content-Type: application/json" \
  -d '{"casterName": "Test", "casterBio": "Bio", "role": "host", ...}'

# Verify response uses camelCase
curl http://localhost:8000/api/v1/casters/1 | jq '.casterId'
```

#### 2. Add Missing Endpoint to Contract

**Endpoint**: `POST /api/v1/admin/casters/preview-voice`
**Action**: Document in contract or remove frontend usage

#### 3. Align Query Parameters

**Update frontend wizard-api.ts**:
```typescript
// Change from:
languageCode?: string;
includeInactive?: boolean;

// To match contract:
language?: string;
activeOnly?: boolean;
```

### After Contract Validation

#### 4. Generate TypeScript Types

Once backend is updated and contract validated:

```bash
# Install type generator
npm install --save-dev openapi-typescript

# Generate types from contract
npx openapi-typescript api-contracts/v1/casters-api.yaml -o frontend/src/types/api.generated.ts

# Update imports to use generated types
```

#### 5. Update Frontend Type Definitions

**Replace manual types in** `frontend/lib/types/wizard.ts`:

```typescript
// Before (manual types):
export interface Caster {
  casterId: number;
  name: string;
  // ... manual definitions
}

// After (use generated types):
import type { CasterResponse } from '@/types/api.generated';
export type Caster = CasterResponse;
```

#### 6. Update All API Calls

Ensure all API calls use generated types:

```typescript
import type { CasterResponse, CasterList } from '@/types/api.generated';

export function useCasters() {
  return useQuery<CasterList>({
    queryKey: ['casters'],
    queryFn: async () => {
      return apiClient<CasterList>(CASTER_ENDPOINTS.LIST);
    },
  });
}
```

---

## Type Generation Preview

**After running** `npx openapi-typescript api-contracts/v1/casters-api.yaml`:

```typescript
// frontend/src/types/api.generated.ts
// Auto-generated from api-contracts/v1/casters-api.yaml
// DO NOT EDIT MANUALLY

export interface CasterResponse {
  casterId: number;           // ✅ camelCase from contract
  casterName: string;         // ✅ camelCase
  casterBio: string;          // ✅ camelCase
  role: "host" | "guest";
  voiceFile?: string | null;  // ✅ camelCase
  voiceProvider?: string | null;
  voiceFilename?: string | null;
  voiceSpeed: number;         // ✅ camelCase
  voicePitch: number;         // ✅ camelCase
  languageCode: string;       // ✅ camelCase
  personalityTraits?: string | null;
  expertiseAreas?: string[] | null;
  isActive: boolean;          // ✅ camelCase
  createdDate: string;        // ✅ camelCase (ISO 8601 datetime)
}

export interface CasterList {
  items: CasterResponse[];
  totalCount: number;         // ✅ camelCase
  page: number;
  pageSize: number;           // ✅ camelCase
}

export interface CasterReferenceSummary {
  casterRefId: number;        // ✅ camelCase
  casterName: string;         // ✅ camelCase
  voiceProvider: string;      // ✅ camelCase
  voiceModel?: string | null;
  voiceFilename?: string | null;
  personalityTraits?: string | null;
  speakingStyle?: string | null;
  bio?: string | null;
  gender?: string | null;
  ageRange?: string | null;   // ✅ camelCase
  accent?: string | null;
  language: string;
  isActive: boolean;          // ✅ camelCase
  createdAt: string;          // ✅ camelCase
  updatedAt: string;          // ✅ camelCase
}
```

---

## Testing Checklist

After implementing backend fixes and regenerating types:

### Backend Verification

- [ ] Backend accepts camelCase in request bodies
- [ ] Backend returns camelCase in responses
- [ ] Backend still accepts snake_case (backward compatibility)
- [ ] All existing tests pass
- [ ] New tests added for camelCase support

### Frontend Verification

- [ ] Generated types match contract exactly
- [ ] All caster API calls work without errors
- [ ] Caster list displays correctly
- [ ] Caster detail view shows all fields
- [ ] Wizard caster selection works
- [ ] Admin caster management works

### Integration Testing

- [ ] Create caster via API → verify frontend displays correctly
- [ ] Update caster via frontend → verify backend saves correctly
- [ ] List casters with filters → verify query params work
- [ ] Delete caster → verify both frontend and backend handle correctly

---

## Conclusion

**Current State**: ❌ **FAILING** - Critical field name mismatches block functionality

**Root Cause**: Backend uses snake_case, contract specifies camelCase, frontend expects camelCase

**Required Actions**:
1. ✅ Contract extracted with camelCase (DONE)
2. ⏳ Update backend Pydantic models with Field aliases (PENDING)
3. ⏳ Add missing endpoint to contract (PENDING)
4. ⏳ Generate TypeScript types from contract (PENDING)
5. ⏳ Update frontend to use generated types (PENDING)

**Estimated Effort**:
- Backend updates: 2-3 hours
- Type generation setup: 1 hour
- Frontend updates: 2-4 hours
- Testing: 2-3 hours
- **Total**: 7-11 hours

**Priority**: 🔴 **CRITICAL** - Must fix before frontend can properly communicate with Casters API

---

**Report End**

*This report was generated by analyzing backend implementation, OpenAPI contract, and frontend code.*
*Next step: Generate backend Pydantic update plan.*
