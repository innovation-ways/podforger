# Podcasts Core API - Contract Extraction Summary

**Generated**: 2025-11-14
**Project**: PodForger
**API**: Podcasts Core API (v1)

---

## Overview

This directory contains the complete OpenAPI contract extraction for the PodForger Podcasts Core API, including frontend compliance analysis and backend update requirements.

**Mission**: Extract a complete, **camelCase-standardized** OpenAPI 3.0 contract from existing backend implementation and identify all frontend compliance issues.

---

## Deliverables

### 1. OpenAPI Contract ✅

**File**: `/home/user/podforger/api-contracts/v1/podcasts-core-api.yaml`

**Contents**:
- **21 endpoints** across 4 API groups:
  - Core Podcasts API (10 endpoints)
  - User Podcasts API (8 endpoints)
  - Public Podcasts API (2 endpoints)
  - User Dashboard (1 endpoint)
- **All field names in camelCase** (e.g., `podcastId`, `languageCode`, `targetDurationMinutes`)
- Complete request/response schemas
- Error responses (400, 401, 403, 404, 422, 500)
- Security schemes (JWT Bearer authentication)
- Full documentation and examples

**Validation**: ✅ **PASSED** - `openapi-spec-validator api-contracts/v1/podcasts-core-api.yaml: OK`

**Key Features**:
- Contract-first design ready
- Type generation compatible
- Frontend-backend alignment standardized
- Single source of truth for API behavior

---

### 2. Frontend Compliance Report ✅

**File**: `podcasts-core-frontend-mismatches.md`

**Contents**:
- **Executive Summary** - Compliance status and issue counts
- **Critical Issues** (3) - Backend rejecting camelCase requests
  - POST /api/v1/podcasts - Podcast creation fails
  - PUT /api/v1/podcasts/{id} - Podcast updates fail
  - User management endpoints - Collaboration features fail
- **High Issues** - Response field mismatches
- **Frontend Code Analysis** - TypeScript types and API calls
- **Detailed Recommendations** - Step-by-step fixes with code examples

**Key Findings**:
- ✅ **Response (Output)**: Backend `PodcastResponse` already has `serialization_alias` for camelCase
- ❌ **Request (Input)**: Backend `PodcastCreate`/`PodcastUpdate` missing `alias` for camelCase input
- ⚠️ **Status**: PARTIAL COMPLIANCE - Output works, input needs fixes

**Impact**:
- 🔴 **BLOCKER**: Podcast creation and updates completely broken with frontend
- 🟠 **HIGH**: User collaboration features fail
- 🟡 **MEDIUM**: Some responses return snake_case (inconsistent)

---

### 3. Backend Update Plan ✅

**File**: `podcasts-core-backend-updates.md`

**Contents**:
- **Complete code updates** for all 13 schemas in 3 files
- **Before/After examples** for each schema
- **Testing strategies** - Unit tests and integration tests
- **Deployment checklist** - Pre and post-deployment steps
- **Rollback plan** - Safety measures

**Update Summary**:
| File | Schemas | Fields | Time |
|------|---------|--------|------|
| `backend/app/schemas/podcast.py` | 3 | ~15 | 30 min |
| `backend/app/schemas/user_podcast.py` | 7 | ~25 | 45 min |
| `backend/app/schemas/public_podcast.py` | 3 | ~20 | 30 min |
| **Total** | **13** | **~60** | **1.5 hrs** |

**Key Changes**:
1. Add `alias="camelCase"` to all request schemas for input
2. Add `serialization_alias="camelCase"` to all response schemas for output
3. Add `model_config = ConfigDict(populate_by_name=True)` for backward compatibility
4. Update all examples to use camelCase

---

## Extracted Endpoints (21 Total)

### Core Podcasts API (`/api/v1/podcasts`)

| Method | Path | Summary | Auth |
|--------|------|---------|------|
| POST | `/api/v1/podcasts` | Create podcast | ✅ |
| GET | `/api/v1/podcasts` | List podcasts | ✅ |
| GET | `/api/v1/podcasts/{podcastId}` | Get podcast | ✅ |
| PUT | `/api/v1/podcasts/{podcastId}` | Update podcast | ✅ |
| DELETE | `/api/v1/podcasts/{podcastId}` | Delete podcast | ✅ |
| GET | `/api/v1/podcasts/{podcastId}/stats` | Get statistics | ✅ |
| POST | `/api/v1/podcasts/{podcastId}/users` | Add user | ✅ |
| DELETE | `/api/v1/podcasts/{podcastId}/users/{userId}` | Remove user | ✅ |
| POST | `/api/v1/podcasts/{podcastId}/classify-articles` | Classify articles | ✅ |
| GET | `/api/v1/podcasts/count` | Get count | ✅ |

### User Podcasts API (`/api/v1/users/me/podcasts`)

| Method | Path | Summary | Auth |
|--------|------|---------|------|
| GET | `/api/v1/users/me/podcasts` | List user's podcasts | ✅ |
| GET | `/api/v1/users/me/podcasts/{podcastId}` | Get user podcast | ✅ |
| PATCH | `/api/v1/users/me/podcasts/{podcastId}/privacy` | Set privacy | ✅ |
| GET | `/api/v1/users/me/podcasts/{podcastId}/collaborators` | List collaborators | ✅ |
| POST | `/api/v1/users/me/podcasts/{podcastId}/collaborators` | Add collaborator | ✅ |
| PATCH | `/api/v1/users/me/podcasts/{podcastId}/collaborators/{collaboratorId}` | Update collaborator | ✅ |
| DELETE | `/api/v1/users/me/podcasts/{podcastId}/collaborators/{collaboratorId}` | Remove collaborator | ✅ |
| GET | `/api/v1/users/me/podcasts/{podcastId}/stats` | Get stats | ✅ |

### Public Podcasts API (`/api/v1/public/podcasts`)

| Method | Path | Summary | Auth |
|--------|------|---------|------|
| GET | `/api/v1/public/podcasts` | List public podcasts | ❌ |
| GET | `/api/v1/public/podcasts/{podcastId}` | Get public podcast | ❌ |

### User Dashboard (`/api/v1/users/me`)

| Method | Path | Summary | Auth |
|--------|------|---------|------|
| GET | `/api/v1/users/me/dashboard` | Get dashboard | ✅ |

---

## Field Naming Standard: camelCase

All fields in the contract use **camelCase** for frontend compatibility:

### Examples

| Backend (snake_case) | Contract (camelCase) | TypeScript |
|---------------------|---------------------|------------|
| `podcast_id` | `podcastId` | `podcastId: number` |
| `language_code` | `languageCode` | `languageCode: string` |
| `target_duration_minutes` | `targetDurationMinutes` | `targetDurationMinutes: number` |
| `topic_focus` | `topicFocus` | `topicFocus: string` |
| `eligible_host_casters` | `eligibleHostCasters` | `eligibleHostCasters: number[]` |
| `content_area_ids` | `contentAreaIds` | `contentAreaIds: number[]` |
| `is_active` | `isActive` | `isActive: boolean` |
| `created_date` | `createdDate` | `createdDate: string` |

**Conversion Rule**: `snake_case` → `camelCase`

---

## Critical Issues Summary

### Issue 1: POST /api/v1/podcasts - Backend rejects camelCase

**Current Behavior**:
```bash
# Frontend sends (camelCase):
{
  "languageCode": "en",
  "targetDurationMinutes": 20
}

# Backend response:
422 Unprocessable Entity
{
  "detail": [
    {"loc": ["body", "language_code"], "msg": "field required"}
  ]
}
```

**Fix Required**:
```python
class PodcastCreate(BaseModel):
    language_code: str = Field(..., alias="languageCode")
    target_duration_minutes: int = Field(..., alias="targetDurationMinutes")

    model_config = ConfigDict(populate_by_name=True)
```

**After Fix**:
```bash
# Frontend sends (camelCase):
{
  "languageCode": "en",
  "targetDurationMinutes": 20
}

# Backend response:
201 Created
{
  "podcastId": 1,
  "languageCode": "en",
  "targetDurationMinutes": 20
}
```

---

## Implementation Roadmap

### Phase 1: Backend Fixes (CRITICAL - 1.5 hours)

**Priority**: 🔴 **BLOCKER** - Must fix before frontend can work

1. ✅ Update `backend/app/schemas/podcast.py`
   - PodcastCreate (5 fields) - Add `alias`
   - PodcastUpdate (8 fields) - Add `alias`
   - UserPodcastCreate (1 field) - Add `alias`

2. ✅ Update `backend/app/schemas/user_podcast.py`
   - UserPodcastSummary (7 fields) - Add `serialization_alias`
   - PodcastPrivacyUpdate (1 field) - Add `alias`
   - CollaboratorAdd (1 field) - Add `alias`
   - Collaborator (1 field) - Add `serialization_alias`
   - PodcastStats (4 fields) - Add `serialization_alias`
   - UserDashboard (4 fields) - Add `serialization_alias`

3. ✅ Update `backend/app/schemas/public_podcast.py`
   - PublicPodcastSummary (7 fields) - Add `serialization_alias`
   - PublicPodcastDetail (10 fields) - Add `serialization_alias`

### Phase 2: Testing (1 hour)

4. ✅ Write unit tests for camelCase input/output
5. ✅ Write integration tests for POST/PUT/PATCH requests
6. ✅ Test backward compatibility with snake_case

### Phase 3: Deployment (30 minutes)

7. ✅ Deploy to staging
8. ✅ Test frontend integration
9. ✅ Deploy to production
10. ✅ Monitor error logs

### Phase 4: Type Generation (Optional - 1 hour)

11. ✅ Generate TypeScript types from contract
12. ✅ Replace manual type definitions
13. ✅ Add CI/CD contract validation

---

## Success Criteria

### Contract Quality ✅

- [x] All 21 endpoints documented
- [x] All schemas complete with types, descriptions, examples
- [x] All fields use camelCase naming
- [x] Contract validates with openapi-spec-validator
- [x] Security schemes documented
- [x] Error responses (400-500) documented

### Frontend Compliance

After backend fixes:

- [ ] POST /api/v1/podcasts with camelCase → 201 Created ✅
- [ ] PUT /api/v1/podcasts/{id} with camelCase → 200 OK ✅
- [ ] GET /api/v1/podcasts → Returns camelCase ✅
- [ ] All user management endpoints work with camelCase ✅
- [ ] Public endpoints return camelCase ✅

### Backend Adaptation

- [ ] All request schemas accept camelCase input
- [ ] All response schemas output camelCase
- [ ] Backward compatible with snake_case input
- [ ] Internal code still uses snake_case (Python convention)
- [ ] Tests pass for both formats

---

## Files Structure

```
/home/user/podforger/
├── api-contracts/
│   └── v1/
│       └── podcasts-core-api.yaml          # ✅ OpenAPI 3.0 contract (21 endpoints)
│
├── docs/
│   └── reports/
│       └── contract-extraction/
│           ├── README.md                    # ✅ This file (summary)
│           ├── podcasts-core-frontend-mismatches.md  # ✅ Frontend compliance report
│           └── podcasts-core-backend-updates.md       # ✅ Backend update plan
│
└── backend/
    └── app/
        └── schemas/
            ├── podcast.py                   # ❌ Needs updates (3 schemas)
            ├── user_podcast.py              # ❌ Needs updates (7 schemas)
            └── public_podcast.py            # ❌ Needs updates (3 schemas)
```

---

## Quick Reference

### Validate Contract

```bash
openapi-spec-validator api-contracts/v1/podcasts-core-api.yaml
```

### Generate TypeScript Types

```bash
npx openapi-typescript api-contracts/v1/podcasts-core-api.yaml -o frontend/src/types/api.generated.ts
```

### Test Backend API

```bash
# Test camelCase POST
curl -X POST http://localhost:8000/api/v1/podcasts \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "Test", "languageCode": "en", "targetDurationMinutes": 20}'
```

### Run Backend Tests

```bash
pytest tests/test_schemas.py -v
pytest tests/integration/test_podcast_api.py -v
```

---

## Next Steps

### Immediate (Do First)

1. **Review** all 3 deliverables:
   - OpenAPI contract
   - Frontend mismatch report
   - Backend update plan

2. **Apply** backend Pydantic schema updates:
   - Follow `podcasts-core-backend-updates.md` step-by-step
   - Estimated time: 1.5 hours

3. **Test** locally:
   - Run unit tests
   - Run integration tests
   - Test with frontend

### Short-term (After Backend Fixes)

4. **Deploy** to staging environment
5. **Validate** frontend integration
6. **Deploy** to production
7. **Monitor** for issues

### Long-term (Recommended)

8. **Generate** TypeScript types from contract
9. **Replace** manual type definitions
10. **Add** contract validation to CI/CD
11. **Establish** contract-first workflow for new endpoints

---

## Support & Documentation

### Questions?

- Contract specification: `api-contracts/v1/podcasts-core-api.yaml`
- Frontend issues: `podcasts-core-frontend-mismatches.md`
- Backend changes: `podcasts-core-backend-updates.md`
- Project docs: `docs/`

### Additional Resources

- OpenAPI 3.0 Spec: https://swagger.io/specification/
- Pydantic Field Aliases: https://docs.pydantic.dev/latest/concepts/fields/#field-aliases
- React Admin: https://marmelab.com/react-admin/

---

## Conclusion

**Status**: ✅ **EXTRACTION COMPLETE**

**Contract**: ✅ Valid OpenAPI 3.0 specification with 21 endpoints and camelCase standardization

**Compliance**: ⚠️ **PARTIAL** - Backend needs updates to accept camelCase input

**Blockers**: 🔴 **3 CRITICAL** - Podcast creation, updates, and user management fail with frontend

**Action Required**: Apply backend Pydantic schema updates (~1.5 hours)

**After Fixes**: ✅ **FULL COMPLIANCE** - Frontend and backend will communicate seamlessly with camelCase standard

---

**Generated**: 2025-11-14
**Contract Version**: 1.0
**Status**: Ready for Implementation
