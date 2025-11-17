# Schedules API Contract Extraction - Summary

**Extraction Date**: 2025-11-14
**API**: PodForger Schedules API
**Status**: ✅ **COMPLETE**

---

## Overview

Successfully extracted a complete, camelCase-standardized OpenAPI 3.0 contract from the PodForger Schedules API, identified frontend compliance issues, and documented backend adaptation requirements.

---

## Deliverables

### 1. OpenAPI Contract ✅

**File**: `api-contracts/v1/schedules-api.yaml`

- **Total Endpoints**: 14 (7 podcast schedules + 7 admin schedules)
- **Field Naming**: camelCase (standardized for frontend compatibility)
- **Validation**: ✅ PASSED (`openapi-spec-validator`)
- **Schemas**: 8 request/response schemas with complete field definitions
- **Error Responses**: 400, 401, 403, 404 documented
- **Examples**: Comprehensive examples for all endpoints

**Endpoints Documented**:

#### Podcast Schedules (User-level)
- `POST /api/v1/podcasts/{podcastId}/schedules` - Create schedule
- `GET /api/v1/podcasts/{podcastId}/schedules` - List schedules
- `GET /api/v1/podcasts/{podcastId}/schedules/{scheduleId}` - Get schedule
- `PATCH /api/v1/podcasts/{podcastId}/schedules/{scheduleId}` - Update schedule
- `DELETE /api/v1/podcasts/{podcastId}/schedules/{scheduleId}` - Delete schedule
- `POST /api/v1/podcasts/{podcastId}/schedules/{scheduleId}/activate` - Activate
- `POST /api/v1/podcasts/{podcastId}/schedules/{scheduleId}/deactivate` - Deactivate

#### Admin Schedules (System-level)
- `POST /api/v1/admin/schedules` - Create system schedule
- `GET /api/v1/admin/schedules` - List schedules (with filters)
- `GET /api/v1/admin/schedules/{scheduleId}` - Get schedule
- `PATCH /api/v1/admin/schedules/{scheduleId}` - Update schedule
- `DELETE /api/v1/admin/schedules/{scheduleId}` - Delete schedule
- `POST /api/v1/admin/schedules/{scheduleId}/activate` - Activate
- `POST /api/v1/admin/schedules/{scheduleId}/deactivate` - Deactivate

### 2. Frontend Mismatch Report ✅

**File**: `docs/reports/contract-extraction/schedules-frontend-mismatches.md`

**Findings**:
- **CRITICAL Issues**: 11 snake_case fields requiring conversion
- **HIGH Issues**: No API integration implemented yet
- **MEDIUM Issues**: 1 UI component using inconsistent naming
- **Compliance Status**: ❌ FAILING (0% integration, 100% naming mismatches)

**Key Mismatches Identified**:
- `task_type` → `taskType`
- `cron_expression` → `cronExpression`
- `is_active` → `isActive`
- `next_run_at` → `nextRun`
- `last_run_at` → `lastRun`
- `run_count` → `runCount`
- `last_task_id` → `lastTaskId`
- `page_size` → `pageSize`
- `queued_task_id` → `queuedTaskId`
- `day_of_week` → `dayOfWeek`
- `time_of_day` → `timeOfDay`

**Files Requiring Updates**:
- `frontend/src/admin/resources/task-queue/types.ts`
- `frontend/components/podcasts/ScheduleSelector.tsx`
- `frontend/lib/api/endpoints.ts` (add endpoints)
- `frontend/lib/api/types.ts` (add types)
- `frontend/lib/api/schedules.ts` (new file - API client)

### 3. Backend Adaptation Plan ✅

**File**: `docs/reports/contract-extraction/schedules-backend-updates.md`

**Required Changes**:
- **File**: `backend/app/schemas/scheduled_task.py`
- **Models to Update**: 6 Pydantic models
- **Field Aliases Required**: 27 field aliases
- **Estimated Effort**: 2-3 hours

**Models Requiring Updates**:
1. `PodcastScheduleCreateRequest` (2 aliases)
2. `PodcastScheduleUpdateRequest` (1 alias)
3. `PodcastScheduleResponse` (9 aliases)
4. `AdminScheduleCreateRequest` (4 aliases)
5. `AdminScheduleUpdateRequest` (2 aliases)
6. `AdminScheduleResponse` (10 aliases)

**Key Changes**:
- Add `Field(alias="camelCase")` to all snake_case fields
- Add `model_config = ConfigDict(populate_by_name=True)` to all models
- Update examples to use camelCase
- Change `created_date` alias to `createdAt` for consistency

---

## Field Naming Standard: camelCase

**Rationale**:
- Frontend uses TypeScript (camelCase standard)
- JSON APIs conventionally use camelCase
- Backend uses Python (snake_case standard internally)
- Pydantic aliases bridge the gap seamlessly

**Benefits**:
- ✅ Frontend-backend consistency
- ✅ No manual type definitions needed (auto-generated)
- ✅ Backward compatible with existing snake_case
- ✅ Industry best practice

---

## Contract Validation Results

```bash
$ openapi-spec-validator api-contracts/v1/schedules-api.yaml
api-contracts/v1/schedules-api.yaml: OK
```

**Schema Quality**:
- ✅ Valid OpenAPI 3.0 specification
- ✅ All required fields documented
- ✅ Field types and constraints defined
- ✅ Error responses documented
- ✅ Authentication requirements specified
- ✅ Request/response examples provided

---

## Backend Source Analysis

**Files Analyzed**:
- `backend/app/api/v1/podcast_schedules.py` (496 lines)
- `backend/app/api/v1/admin_schedules.py` (430 lines)
- `backend/app/schemas/scheduled_task.py` (202 lines)

**Pydantic Models Extracted**:
- Request models: 4 (Create/Update for both user and admin)
- Response models: 2 (User and admin responses)
- Total schemas: 6

**Error Handling**:
- 400 Bad Request: Invalid cron expression, validation errors
- 401 Unauthorized: Missing/invalid auth token
- 403 Forbidden: Insufficient permissions, ownership validation
- 404 Not Found: Schedule or podcast not found

---

## Frontend Source Analysis

**Files Analyzed**:
- `frontend/src/admin/resources/task-queue/types.ts`
- `frontend/components/podcasts/ScheduleSelector.tsx`
- `frontend/lib/api/endpoints.ts`
- `frontend/lib/api/types.ts`

**Findings**:
- ❌ No API integration implemented yet
- ❌ All frontend types use snake_case (incompatible)
- ⚠️ Type definitions exist but don't match contract
- ✅ UI components exist (ScheduleSelector)

---

## Next Steps

### Immediate (Backend)

1. **Update Pydantic Models** (2-3 hours)
   - File: `backend/app/schemas/scheduled_task.py`
   - Add all Field(alias="...") as documented
   - Add ConfigDict(populate_by_name=True)
   - Run tests to ensure backward compatibility

2. **Manual API Testing** (1 hour)
   - Test all 14 endpoints with camelCase requests
   - Verify camelCase responses
   - Test backward compatibility

### Follow-up (Frontend)

3. **Update Frontend Types** (2 hours)
   - Convert all snake_case to camelCase
   - Add missing fields (scheduleId, createdAt)
   - Fix incorrect fields in update requests

4. **Add API Integration** (4 hours)
   - Add endpoint constants
   - Create API client functions
   - Implement all 14 endpoints

5. **Type Generation** (1 hour)
   - Install openapi-typescript
   - Generate types from contract
   - Replace manual type definitions

6. **Integration Testing** (2 hours)
   - Test all endpoints end-to-end
   - Verify camelCase throughout
   - Test error handling

**Total Estimated Effort**: ~12 hours (backend + frontend)

---

## Success Criteria

### Contract Quality ✅
- [x] All endpoints documented
- [x] All schemas complete with types, descriptions, examples
- [x] All fields use camelCase naming
- [x] Contract validates with openapi-spec-validator

### Frontend Compliance 🔄
- [ ] All API calls use camelCase
- [ ] All types match contract
- [ ] No manual type definitions (auto-generated)
- [ ] Integration tests passing

### Backend Adaptation 🔄
- [ ] All Pydantic models accept camelCase
- [ ] All responses return camelCase
- [ ] Backward compatibility maintained
- [ ] Tests updated and passing

### Documentation ✅
- [x] Contract extracted and validated
- [x] Frontend mismatches identified
- [x] Backend updates documented
- [x] Examples provided

---

## Files Created

### Contract
- `api-contracts/v1/schedules-api.yaml` (1,300+ lines)

### Reports
- `docs/reports/contract-extraction/README.md` (this file)
- `docs/reports/contract-extraction/schedules-frontend-mismatches.md` (900+ lines)
- `docs/reports/contract-extraction/schedules-backend-updates.md` (1,100+ lines)

---

## Testing Strategy

### Backend Testing
1. **Unit Tests**: Pydantic model validation (camelCase + snake_case)
2. **Integration Tests**: API endpoints with TestClient
3. **Manual Testing**: curl commands with camelCase

### Frontend Testing
1. **Type Safety**: TypeScript compilation
2. **Integration Tests**: API calls with mock backend
3. **E2E Tests**: Full user flows with real backend

---

## Rollback Plan

If issues occur during backend adaptation:

1. **Rollback Pydantic Changes**
   - Remove Field(alias="...") parameters
   - Remove or disable ConfigDict
   - Revert to previous git commit

2. **No Database Changes Required**
   - Pydantic aliases are code-only
   - No migrations needed
   - Safe to rollback anytime

3. **No Breaking Changes**
   - `populate_by_name=True` maintains backward compatibility
   - Existing snake_case requests still work
   - Frontend hasn't integrated yet (no deployed code)

---

## Key Insights

### What Went Well
- ✅ Backend API is well-structured with clear separation of concerns
- ✅ Pydantic schemas are comprehensive with good validation
- ✅ Error handling is thorough (400, 401, 403, 404)
- ✅ Contract extraction was straightforward
- ✅ No API integration means clean slate for camelCase

### Challenges
- ⚠️ Frontend types exist but don't match contract (requires updates)
- ⚠️ Multiple schedule-related types scattered across frontend
- ⚠️ Inconsistent naming (some camelCase, mostly snake_case)
- ⚠️ No API client implementation yet

### Lessons Learned
- 🎯 camelCase standardization prevents future mismatches
- 🎯 Contract-first development would have prevented these issues
- 🎯 Auto-generated types eliminate manual type definitions
- 🎯 Pydantic Field(alias="...") provides seamless bridge

---

## Contract Statistics

- **OpenAPI Version**: 3.0.0
- **Total Paths**: 8
- **Total Operations**: 14
- **Request Schemas**: 4
- **Response Schemas**: 2
- **Total Schemas**: 8
- **Security Schemes**: 1 (Bearer JWT)
- **Error Responses**: 4 types
- **Total Lines**: ~1,300

---

## Standardization Impact

### Before (snake_case)
```json
{
  "cron_expression": "0 9 * * *",
  "is_active": true,
  "next_run": "2025-11-15T09:00:00Z",
  "run_count": 5
}
```

### After (camelCase)
```json
{
  "cronExpression": "0 9 * * *",
  "isActive": true,
  "nextRun": "2025-11-15T09:00:00Z",
  "runCount": 5
}
```

**Impact**:
- Frontend TypeScript developers see familiar naming
- Auto-generated types match exactly
- No confusion about field names
- Aligns with JSON API best practices

---

## Contact & Questions

For questions about this extraction:
- **Contract**: See `api-contracts/v1/schedules-api.yaml`
- **Frontend Issues**: See `schedules-frontend-mismatches.md`
- **Backend Updates**: See `schedules-backend-updates.md`

---

## Version History

- **v1.0** (2025-11-14): Initial extraction complete
  - OpenAPI contract validated
  - Frontend mismatches identified
  - Backend adaptation plan documented

---

**Status**: ✅ **READY FOR IMPLEMENTATION**

**Next Action**: Begin backend Pydantic model updates (see schedules-backend-updates.md)
