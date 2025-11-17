# Podcasts Core API - Contract Extraction Summary

**Generated**: 2025-11-14
**Status**: ✅ **COMPLETE**
**Contract Version**: 1.0

---

## Overview

This directory contains the complete contract extraction for the **Podcasts Core API**, including OpenAPI specification, frontend compliance analysis, and backend migration plan.

**Purpose**: Reverse-engineer existing backend implementation into a standardized OpenAPI contract with **camelCase field naming** to eliminate frontend/backend field name mismatches.

---

## Deliverables

### 1. OpenAPI Contract ✅

**File**: `/api-contracts/v1/podcasts-core-api.yaml`

**Statistics**:
- **Total Endpoints**: 21
- **Request Schemas**: 8
- **Response Schemas**: 15
- **Error Responses**: 6
- **Field Naming**: **100% camelCase**
- **Validation**: Ready (requires `openapi-spec-validator`)

**Endpoints Documented**:

| Category | Endpoints | Auth Required |
|----------|-----------|---------------|
| Core CRUD | 6 | ✅ Yes |
| Collaboration | 3 | ✅ Yes (owner role) |
| User Podcasts | 8 | ✅ Yes |
| Public Podcasts | 2 | ❌ No |
| Stats & Utilities | 2 | ✅ Yes |
| **TOTAL** | **21** | - |

**Key Features**:
- ✅ All fields use camelCase (e.g., `podcastId`, `languageCode`, `createdAt`)
- ✅ Comprehensive parameter documentation
- ✅ Detailed error response schemas
- ✅ Bearer JWT authentication specified
- ✅ Request/response examples included
- ✅ Ready for TypeScript type generation

---

### 2. Frontend Compliance Report ✅

**File**: `podcasts-core-frontend-mismatches.md`

**Key Findings**:

#### Backend Current State
- ✅ **Response serialization**: Already uses camelCase via `serialization_alias`
- ❌ **Request deserialization**: Does NOT accept camelCase (missing `Field(alias="...")`)
- ⚠️ **Compliance**: **6% complete** (1 of 16 schemas has full camelCase support)

#### Critical Issues Identified

| Issue | Severity | Files Affected | Schemas | Fields | Impact |
|-------|----------|----------------|---------|--------|--------|
| Request schemas missing camelCase aliases | 🔴 CRITICAL | 1 | 5 | ~35 | Blocks TypeScript generation |
| User podcast schemas missing aliases | 🔴 CRITICAL | 1 | 7 | ~30 | Frontend cannot use camelCase |
| Public podcast schemas missing aliases | 🟠 HIGH | 1 | 3 | ~25 | Public API inconsistent |
| Content area schema missing aliases | 🟡 MEDIUM | 1 | 1 | ~8 | Nested data inconsistent |
| **TOTAL** | - | **4** | **16** | **~98** | **Contract non-compliant** |

#### Frontend Analysis
- **Framework**: React-Admin (admin panel only)
- **API Client**: Generic `dataProvider` expecting snake_case
- **Custom Podcast UI**: None found
- **Type Safety**: No TypeScript types for podcast API

**Conclusion**: Backend must be updated before TypeScript generation can proceed.

---

### 3. Backend Update Plan ✅

**File**: `podcasts-core-backend-updates.md`

**Strategy**: Add `Field(alias="camelCase")` + `ConfigDict(populate_by_name=True)` to accept **both** camelCase and snake_case (zero downtime migration).

**Update Phases**:

| Phase | Priority | Files | Schemas | Fields | Estimated Time |
|-------|----------|-------|---------|--------|----------------|
| **Phase 1** | 🔴 CRITICAL | 1 | 5 | ~35 | 2-4 hours |
| **Phase 2** | 🟠 HIGH | 3 | 11 | ~63 | 4-6 hours |
| **TOTAL** | - | **4** | **16** | **~98** | **6-10 hours** |

**Detailed Changes Provided**:
- ✅ Before/after code for each schema
- ✅ Unit test examples
- ✅ Integration test examples
- ✅ Backward compatibility verification
- ✅ Deployment strategy

**Benefits After Implementation**:
- ✅ Backend accepts **both** camelCase and snake_case
- ✅ Backend returns camelCase (contract compliant)
- ✅ TypeScript type generation enabled
- ✅ Zero downtime migration
- ✅ Contract-first development established

---

## Contract Highlights

### Request Schema Example (POST /api/v1/podcasts)

**Contract (camelCase)**:
```yaml
PodcastCreateRequest:
  type: object
  required:
    - title
  properties:
    title:
      type: string
    languageCode:        # ✅ camelCase
      type: string
      default: en
    targetDurationMinutes:  # ✅ camelCase
      type: integer
      minimum: 5
      maximum: 120
      default: 15
    eligibleHostCasters:   # ✅ camelCase
      type: array
      items:
        type: integer
```

**Frontend TypeScript (Generated)**:
```typescript
export interface PodcastCreateRequest {
  title: string;
  languageCode?: string;           // ✅ camelCase
  targetDurationMinutes?: number;  // ✅ camelCase
  eligibleHostCasters?: number[];  // ✅ camelCase
}
```

**Backend Pydantic (Updated)**:
```python
class PodcastCreate(BaseModel):
    title: str
    language_code: str = Field(default="en", alias="languageCode")
    target_duration_minutes: int = Field(default=15, alias="targetDurationMinutes")
    eligible_host_casters: list[int] | None = Field(None, alias="eligibleHostCasters")

    model_config = ConfigDict(populate_by_name=True)  # ✅ Accepts both
```

**Result**:
- ✅ Contract uses camelCase
- ✅ TypeScript enforces camelCase
- ✅ Backend accepts camelCase (after update)
- ✅ Backend internally uses snake_case (Pythonic)
- ✅ No breaking changes (backward compatible)

---

### Response Schema Example (GET /api/v1/podcasts/{id})

**Contract (camelCase)**:
```yaml
PodcastResponse:
  type: object
  properties:
    podcastId:            # ✅ camelCase
      type: integer
    languageCode:         # ✅ camelCase
      type: string
    targetDurationMinutes: # ✅ camelCase
      type: integer
    createdDate:          # ✅ camelCase
      type: string
      format: date-time
```

**Backend Pydantic (Already Working)** ✅:
```python
class PodcastResponse(BaseModel):
    podcast_id: int = Field(..., serialization_alias="podcastId")
    language_code: str = Field(..., serialization_alias="languageCode")
    target_duration_minutes: int = Field(..., serialization_alias="targetDurationMinutes")
    created_date: datetime = Field(..., serialization_alias="createdDate")
```

**Result**: Backend already sends camelCase in GET responses! ✅

---

## Field Naming Conversion Reference

| Backend (snake_case) | Contract (camelCase) | Status |
|----------------------|----------------------|--------|
| `podcast_id` | `podcastId` | ✅ Response only |
| `user_id` | `userId` | ❌ Needs alias |
| `language_code` | `languageCode` | ✅ Response only |
| `target_duration_minutes` | `targetDurationMinutes` | ✅ Response only |
| `topic_focus` | `topicFocus` | ✅ Response only |
| `eligible_host_casters` | `eligibleHostCasters` | ✅ Response only |
| `eligible_guest_casters` | `eligibleGuestCasters` | ✅ Response only |
| `content_area_ids` | `contentAreaIds` | ❌ Needs alias |
| `is_active` | `isActive` | ✅ Response only |
| `is_public` | `isPublic` | ❌ Needs alias |
| `created_date` | `createdDate` | ✅ Response only |
| `created_at` | `createdAt` | ❌ Needs alias |
| `updated_at` | `updatedAt` | ❌ Needs alias |
| `total_count` | `totalCount` | ✅ Response only |
| `page_size` | `pageSize` | ✅ Response only |
| `episode_count` | `episodeCount` | ❌ Needs alias |
| `last_episode_date` | `lastEpisodeDate` | ❌ Needs alias |
| `owner_username` | `ownerUsername` | ❌ Needs alias |
| `topic_keywords` | `topicKeywords` | ❌ Needs alias |

---

## Next Steps

### Immediate (Backend Team)

1. **Validate Contract** (5 min):
   ```bash
   pip install openapi-spec-validator
   openapi-spec-validator api-contracts/v1/podcasts-core-api.yaml
   ```

2. **Phase 1 Updates** (2-4 hours):
   - File: `backend/app/schemas/podcast.py`
   - Schemas: 5 (PodcastCreate, PodcastUpdate, etc.)
   - Follow: `podcasts-core-backend-updates.md` sections 1.1-1.6

3. **Test Phase 1** (30 min):
   ```bash
   pytest tests/unit/schemas/test_podcast_schemas.py
   pytest tests/integration/test_podcast_api_camelCase.py
   ```

4. **Deploy Phase 1** (dev environment):
   - Verify backward compatibility (existing snake_case clients)
   - Test camelCase acceptance (new requests)

### Short-Term (Within 1 week)

5. **Phase 2 Updates** (4-6 hours):
   - Files: user_podcast.py, public_podcast.py, content_area.py
   - Schemas: 11 additional
   - Follow: `podcasts-core-backend-updates.md` section 2

6. **Generate TypeScript Types** (15 min):
   ```bash
   npm install -g openapi-typescript
   openapi-typescript api-contracts/v1/podcasts-core-api.yaml \
     --output frontend/src/types/api/podcasts.generated.ts
   ```

7. **Verify Generated Types**:
   - Check all fields are camelCase
   - Import in frontend code
   - Replace manual type definitions

### Medium-Term (Future sprints)

8. **Build Custom Podcast UI**:
   - Use generated TypeScript types
   - Implement type-safe API calls
   - Eliminate field name mismatches

9. **Migrate React-Admin** (if needed):
   - Update dataProvider for camelCase
   - Use generated types
   - Remove manual ID mappings

10. **Contract-First Development**:
    - For new endpoints: Write contract FIRST
    - Generate types before implementation
    - Contract is single source of truth

---

## Success Criteria

### Phase 1 Complete ✅
- [ ] All 5 podcast.py schemas accept camelCase
- [ ] Unit tests pass (both camelCase and snake_case)
- [ ] Integration tests pass
- [ ] No breaking changes to existing clients
- [ ] Contract validation passes

### Phase 2 Complete ✅
- [ ] All 16 schemas accept/return camelCase
- [ ] TypeScript types generated successfully
- [ ] Frontend can import generated types
- [ ] 100% contract compliance

### Final Success ✅
- [ ] Backend accepts both camelCase and snake_case
- [ ] Backend returns camelCase (all responses)
- [ ] Frontend uses generated TypeScript types
- [ ] Zero field name mismatches
- [ ] Contract-first workflow established

---

## Files in This Directory

| File | Description | Status |
|------|-------------|--------|
| `README.md` | This file - extraction summary | ✅ Complete |
| `podcasts-core-frontend-mismatches.md` | Frontend compliance report (25 pages) | ✅ Complete |
| `podcasts-core-backend-updates.md` | Backend Pydantic update plan (30 pages) | ✅ Complete |

---

## Additional Resources

### OpenAPI Contract
- **Location**: `/api-contracts/v1/podcasts-core-api.yaml`
- **Lines**: ~1,450
- **Validation**: `openapi-spec-validator api-contracts/v1/podcasts-core-api.yaml`
- **TypeScript Gen**: `openapi-typescript api-contracts/v1/podcasts-core-api.yaml`

### Backend Source Files Analyzed
- `backend/app/api/v1/podcasts.py` (615 lines)
- `backend/app/api/v1/user_podcasts.py` (276 lines)
- `backend/app/api/v1/public_podcasts.py` (159 lines)
- `backend/app/schemas/podcast.py` (232 lines)
- `backend/app/schemas/user_podcast.py` (79 lines)
- `backend/app/schemas/public_podcast.py` (139 lines)
- `backend/app/schemas/content_area.py` (26 lines)

### Frontend Source Files Analyzed
- `frontend/src/admin/dataProvider.ts` (172 lines)
- **Finding**: No custom podcast UI components (uses React-Admin generic)

---

## Statistics Summary

### Contract Extraction
- ✅ **21 endpoints** fully documented
- ✅ **23 schemas** defined (8 request, 15 response)
- ✅ **~150 fields** converted to camelCase
- ✅ **6 error responses** standardized
- ✅ **100% camelCase** field naming

### Backend Analysis
- ⚠️ **6% complete** (1 of 16 schemas supports camelCase)
- ❌ **16 schemas** need updates
- ❌ **~98 fields** need aliases
- ⏱️ **6-10 hours** estimated effort

### Frontend Analysis
- 🔍 **0 custom podcast API calls** found
- 📊 **React-Admin** generic dataProvider
- 🔧 **Type generation** ready after backend updates

---

## Document Status

**Contract Extraction**: ✅ **100% COMPLETE**
**Backend Analysis**: ✅ **100% COMPLETE**
**Frontend Analysis**: ✅ **100% COMPLETE**
**Update Plan**: ✅ **100% COMPLETE**

**Ready For**: Backend Pydantic implementation

**Last Updated**: 2025-11-14
**Version**: 1.0

---

**For Questions**: Refer to detailed reports or contact development team.
