# TTS Jobs API - Contract Extraction Summary

**Date**: 2025-11-14
**API**: TTS Jobs API
**Service**: TTS Service (`tts_service`)
**Contract Version**: v1.0.0

---

## Executive Summary

✅ **Contract Extraction**: COMPLETE
✅ **OpenAPI Validation**: PASSED
✅ **Frontend Compliance**: N/A (No frontend code exists yet)
✅ **Backend Adaptation Plan**: DOCUMENTED

The TTS Jobs API contract has been successfully extracted from the existing backend implementation and standardized to use **camelCase field naming** for frontend compatibility.

---

## Deliverables

### 1. OpenAPI Contract ✅

**File**: `api-contracts/v1/tts-jobs-api.yaml`

**Specifications**:
- OpenAPI Version: 3.0.0
- Total Endpoints: 4
- Total Schemas: 6 (5 data models + 1 error model)
- Field Naming: camelCase (standardized)
- Validation Status: ✅ PASSED (`openapi-spec-validator`)

**Endpoints Documented**:
1. `POST /jobs` - Submit TTS job (202 Accepted)
2. `GET /jobs/{jobId}` - Get job status (200 OK)
3. `GET /jobs` - List jobs with filtering (200 OK)
4. `POST /jobs/{jobId}/retry` - Retry failed job (200 OK)

**Schemas Extracted**:
- `CreateTTSJobRequest` (5 fields, all camelCase)
- `CreateTTSJobResponse` (3 fields)
- `TTSJobResponse` (13 fields, all camelCase)
- `RetryJobResponse` (3 fields)
- `ListTTSJobsResponse` (5 fields, includes pagination)
- `ErrorResponse` (1 field)

---

### 2. Frontend Compliance Report ✅

**File**: `docs/reports/contract-extraction/tts-jobs-frontend-mismatches.md`

**Key Findings**:
- ✅ **No frontend implementation found** (good news!)
- ✅ **Zero technical debt** - No existing mismatches to fix
- ✅ **Clean slate** - Can implement correctly from the start
- ✅ **Ready for type generation** - TypeScript types can be generated immediately

**Included**:
- Frontend implementation examples (React components, API client)
- TypeScript type generation instructions
- Field naming compliance checklist
- Complete usage examples with type safety

---

### 3. Backend Adaptation Plan ✅

**File**: `docs/reports/contract-extraction/tts-jobs-backend-updates.md`

**Required Changes**:
- **File**: `tts_service/api/tts_jobs.py`
- **Models to Update**: 5 Pydantic models
- **Total Aliases**: 21 field aliases to add
- **Import Update**: Add `ConfigDict` to imports

**Models Requiring Updates**:
1. `CreateTTSJobRequest` - 5 aliases
2. `TTSJobResponse` - 12 aliases
3. `CreateTTSJobResponse` - 1 alias
4. `RetryJobResponse` - 1 alias
5. `ListTTSJobsResponse` - 2 aliases

**Benefits**:
- ✅ Frontend can use camelCase (JavaScript convention)
- ✅ Backend still uses snake_case internally (Python convention)
- ✅ Backward compatible (accepts both formats)
- ✅ Database unchanged (no schema migration needed)

---

## Field Name Conversions

All snake_case field names converted to camelCase in the contract:

| Backend (snake_case) | Contract (camelCase) | Type |
|---------------------|---------------------|------|
| `segment_id` | `segmentId` | integer |
| `script_text` | `scriptText` | string |
| `voice_files` | `voiceFiles` | array |
| `num_speakers` | `numSpeakers` | integer |
| `language_code` | `languageCode` | string |
| `job_id` | `jobId` | integer |
| `audio_file_path` | `audioFilePath` | string (nullable) |
| `audio_duration_seconds` | `audioDurationSeconds` | number (nullable) |
| `audio_file_size_bytes` | `audioFileSizeBytes` | integer (nullable) |
| `error_message` | `errorMessage` | string (nullable) |
| `retry_count` | `retryCount` | integer |
| `max_retries` | `maxRetries` | integer |
| `submitted_at` | `submittedAt` | string (date-time) |
| `started_at` | `startedAt` | string (date-time, nullable) |
| `completed_at` | `completedAt` | string (date-time, nullable) |
| `processing_time_seconds` | `processingTimeSeconds` | number (nullable) |
| `page_size` | `pageSize` | integer |
| `total_pages` | `totalPages` | integer |

---

## Endpoint Details

### 1. POST /jobs - Submit TTS Job

**Request**: `CreateTTSJobRequest`
```json
{
  "segmentId": 123,
  "scriptText": "Welcome to Tech News Daily...",
  "voiceFiles": ["voice_alex.wav", "voice_sam.wav"],
  "numSpeakers": 2,
  "languageCode": "en"
}
```

**Response**: `CreateTTSJobResponse` (202 Accepted)
```json
{
  "jobId": 456,
  "status": "pending",
  "message": "Job created successfully"
}
```

---

### 2. GET /jobs/{jobId} - Get Job Status

**Parameters**: `jobId` (path, integer)

**Response**: `TTSJobResponse` (200 OK)
```json
{
  "jobId": 456,
  "segmentId": 123,
  "status": "completed",
  "audioFilePath": "/output/episodes/1/segment_123.wav",
  "audioDurationSeconds": 45.3,
  "audioFileSizeBytes": 2500000,
  "errorMessage": null,
  "retryCount": 0,
  "maxRetries": 3,
  "submittedAt": "2025-10-30T14:30:00Z",
  "startedAt": "2025-10-30T14:30:05Z",
  "completedAt": "2025-10-30T14:31:20Z",
  "processingTimeSeconds": 75.5
}
```

---

### 3. GET /jobs - List Jobs

**Query Parameters**:
- `status` (optional): pending, processing, completed, failed
- `segmentId` (optional): integer
- `page` (optional): integer (default: 1)
- `pageSize` (optional): integer (default: 20, max: 100)

**Response**: `ListTTSJobsResponse` (200 OK)
```json
{
  "jobs": [ /* array of TTSJobResponse */ ],
  "total": 42,
  "page": 1,
  "pageSize": 20,
  "totalPages": 3
}
```

---

### 4. POST /jobs/{jobId}/retry - Retry Failed Job

**Parameters**: `jobId` (path, integer)

**Response**: `RetryJobResponse` (200 OK)
```json
{
  "jobId": 456,
  "status": "pending",
  "message": "Job reset for retry"
}
```

---

## Error Responses

All endpoints return consistent error responses:

**400 Bad Request** - Validation error
```json
{
  "detail": "scriptText must not be empty"
}
```

**404 Not Found** - Resource not found
```json
{
  "detail": "TTS job 456 not found"
}
```

**500 Internal Server Error** - Server error
```json
{
  "detail": "Failed to create TTS job: database connection error"
}
```

**503 Service Unavailable** - Database not initialized
```json
{
  "detail": "Database not initialized"
}
```

---

## Next Steps

### Immediate Actions

1. **Review Contract** ✅ DONE
   - Contract validated with `openapi-spec-validator`
   - All endpoints documented
   - All schemas complete

2. **Update Backend** ⚠️ PENDING
   - Apply Pydantic alias updates (see `tts-jobs-backend-updates.md`)
   - Test camelCase requests
   - Verify backward compatibility

3. **Generate Frontend Types** ⚠️ PENDING (when frontend work begins)
   ```bash
   npx openapi-typescript api-contracts/v1/tts-jobs-api.yaml \
     --output frontend/src/types/tts-jobs-api.generated.ts
   ```

4. **Implement Frontend** ⚠️ PENDING (when frontend work begins)
   - Use generated types
   - Follow examples in compliance report
   - Ensure type safety

---

### Future Enhancements

**Phase 1: Backend Compliance** (1-2 hours)
- [ ] Update Pydantic models with aliases
- [ ] Test camelCase and snake_case requests
- [ ] Update integration tests
- [ ] Deploy updated backend

**Phase 2: Frontend Implementation** (when needed)
- [ ] Generate TypeScript types
- [ ] Create API client with type safety
- [ ] Build React components for job monitoring
- [ ] Implement polling logic
- [ ] Add retry functionality

**Phase 3: Integration Testing** (when frontend exists)
- [ ] Test frontend-backend integration
- [ ] Verify field name compatibility
- [ ] Test error handling
- [ ] Validate type safety

**Phase 4: Documentation Updates** (ongoing)
- [ ] Update API documentation
- [ ] Add frontend usage examples
- [ ] Document common patterns
- [ ] Create troubleshooting guide

---

## Success Metrics

✅ **Contract Quality**:
- All 4 endpoints documented
- All 6 schemas complete
- OpenAPI validation passed
- camelCase standardization complete

✅ **Frontend Readiness**:
- No existing mismatches (clean slate)
- Type generation ready
- Examples provided
- Best practices documented

✅ **Backend Adaptation**:
- Update plan complete
- Backward compatibility maintained
- Database unchanged
- Testing strategy defined

---

## Files Created

1. `api-contracts/v1/tts-jobs-api.yaml` (693 lines)
   - Complete OpenAPI 3.0 contract
   - All endpoints, schemas, examples
   - Validated with openapi-spec-validator

2. `docs/reports/contract-extraction/tts-jobs-frontend-mismatches.md` (490 lines)
   - Frontend compliance report
   - TypeScript type generation examples
   - React component examples
   - API client implementation

3. `docs/reports/contract-extraction/tts-jobs-backend-updates.md` (860 lines)
   - Pydantic model update instructions
   - Complete before/after code examples
   - Testing procedures
   - Migration checklist

4. `docs/reports/contract-extraction/tts-jobs-extraction-summary.md` (this file)
   - Executive summary
   - Deliverables overview
   - Next steps
   - Success metrics

---

## Validation Commands

```bash
# Validate OpenAPI contract
openapi-spec-validator api-contracts/v1/tts-jobs-api.yaml

# Generate TypeScript types (when frontend work begins)
npx openapi-typescript api-contracts/v1/tts-jobs-api.yaml \
  --output frontend/src/types/tts-jobs-api.generated.ts

# Test backend with camelCase request (after Pydantic updates)
curl -X POST http://localhost:8001/jobs \
  -H "Content-Type: application/json" \
  -d '{"segmentId":123,"scriptText":"Test","voiceFiles":["v.wav"],"numSpeakers":1}'

# Test backward compatibility (snake_case should still work)
curl -X POST http://localhost:8001/jobs \
  -H "Content-Type: application/json" \
  -d '{"segment_id":123,"script_text":"Test","voice_files":["v.wav"],"num_speakers":1}'
```

---

## Contract Standards Established

This extraction establishes the following standards for PodForger APIs:

1. **Field Naming**: camelCase in contracts (JavaScript/TypeScript convention)
2. **Pydantic Aliases**: Use `Field(alias="camelCase")` for snake_case Python fields
3. **Backward Compatibility**: Use `ConfigDict(populate_by_name=True)` to accept both formats
4. **Response Serialization**: Use `by_alias=True` to send camelCase to frontend
5. **Type Generation**: Auto-generate TypeScript types from OpenAPI contracts
6. **Contract-First**: Define contract before frontend implementation

---

## Conclusion

**Status**: ✅ CONTRACT EXTRACTION COMPLETE

The TTS Jobs API contract has been successfully extracted with camelCase standardization. The contract is:

- ✅ **Complete**: All endpoints and schemas documented
- ✅ **Validated**: Passes OpenAPI spec validation
- ✅ **Standardized**: camelCase field naming throughout
- ✅ **Ready for Frontend**: Type generation ready
- ⚠️ **Backend Update Needed**: Pydantic aliases required

**Recommended Next Step**: Apply backend Pydantic updates (see `tts-jobs-backend-updates.md`)

---

**Document Version**: 1.0
**Last Updated**: 2025-11-14
**Total Documentation**: ~2,043 lines across 3 documents
