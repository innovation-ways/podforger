# DD-09 Code Review Prompt: RSS & Caster Management APIs

## Role & Context

**Elite Code Review Agent** reviewing **RSS Source & Caster Management APIs** for PodForger. Ensure admin utility endpoints for managing RSS feeds and podcast casters with voice file uploads.

## Required Reading

1. `docs/design/DD-09-RSS-Caster-Management-APIs.md`
2. `docs/db_datamodel.md` - rss_sources, casters tables
3. `docs/prompts/DD-09-Implementation-Prompt.md`

## Review Checklist

### 1. RSS Source Management API (1.5 hours)

**RSS Source Service** (`backend/services/rss_source_service.py`):
- [ ] create_source(url, name, category, is_active)
- [ ] update_source(source_id, **kwargs)
- [ ] delete_source(source_id) - soft delete (is_active=false)
- [ ] list_sources(page, per_page, filter_active)
- [ ] get_source_by_id(source_id)

**URL Validation**:
- [ ] SSRF prevention (block private IPs: 10.x, 192.168.x, 127.x, ::1)
- [ ] URL scheme validation (http/https only)
- [ ] Feed validation (fetch and parse to verify valid RSS)
- [ ] Timeout: 5 seconds for validation

**Tests**:
- [ ] test_create_rss_source_valid()
- [ ] test_create_duplicate_url_rejected()
- [ ] test_ssrf_protection_private_ip()
- [ ] test_invalid_feed_url_rejected()
- [ ] test_update_source()
- [ ] test_soft_delete_source()
- [ ] test_list_sources_pagination()

### 2. RSS Source API Endpoints (1 hour)

**Endpoints**:
- [ ] POST /admin/rss-sources - create source
- [ ] GET /admin/rss-sources - list with pagination
- [ ] GET /admin/rss-sources/{id} - source details
- [ ] PUT /admin/rss-sources/{id} - update source
- [ ] DELETE /admin/rss-sources/{id} - soft delete
- [ ] POST /admin/rss-sources/{id}/fetch-now - trigger immediate fetch

**Request/Response Validation**:
- [ ] Pydantic schemas: RSSSourceCreate, RSSSourceUpdate, RSSSourceResponse
- [ ] URL validation in schema
- [ ] Category validation (optional categories list)

**Authorization**:
- [ ] All endpoints require system_admin role
- [ ] 403 Forbidden for non-admin users

**Tests**:
- [ ] test_create_source_endpoint()
- [ ] test_list_sources_endpoint()
- [ ] test_update_source_endpoint()
- [ ] test_delete_source_endpoint()
- [ ] test_non_admin_access_denied()

### 3. Caster Management Service (1.5 hours)

**Caster Service** (`backend/services/caster_service.py`):
- [ ] create_caster(name, bio, personality_traits, voice_file)
- [ ] update_caster(caster_id, **kwargs)
- [ ] delete_caster(caster_id) - soft delete
- [ ] list_casters(page, per_page, filter_active)
- [ ] get_caster_by_id(caster_id)

**Caster Fields**:
- [ ] caster_id, name, bio
- [ ] personality_traits (JSONB: ["analytical", "humorous", ...])
- [ ] voice_file_path (S3 path)
- [ ] is_active (soft delete flag)
- [ ] created_at

**Tests**:
- [ ] test_create_caster()
- [ ] test_create_caster_with_voice_file()
- [ ] test_update_caster()
- [ ] test_soft_delete_caster()
- [ ] test_list_casters()

### 4. Voice File Upload Service (2 hours)

**Voice File Service** (`backend/services/voice_file_service.py`):
- [ ] upload_voice_file(file: UploadFile, caster_name) method
- [ ] Validates file format (WAV only)
- [ ] Validates file size (max 10MB)
- [ ] Generates secure filename: `voices/{caster_name}_{timestamp}.wav`
- [ ] Uploads to S3
- [ ] Returns S3 path

**File Validation**:
- [ ] Content-Type: audio/wav
- [ ] File extension: .wav
- [ ] File size: ≤10MB
- [ ] Audio format check (using pydub or similar)

**S3 Upload**:
- [ ] Bucket configured via environment
- [ ] Uses boto3
- [ ] Proper error handling

**Tests**:
- [ ] test_upload_valid_voice_file()
- [ ] test_upload_invalid_format_rejected()
- [ ] test_upload_oversized_file_rejected()
- [ ] test_voice_file_uploaded_to_s3()
- [ ] test_secure_filename_generation()

### 5. Caster API Endpoints (1 hour)

**Endpoints**:
- [ ] POST /admin/casters - create caster (with voice file upload)
- [ ] GET /admin/casters - list casters with pagination
- [ ] GET /admin/casters/{id} - caster details
- [ ] PUT /admin/casters/{id} - update caster
- [ ] POST /admin/casters/{id}/voice - upload/update voice file
- [ ] DELETE /admin/casters/{id} - soft delete

**Multipart Form Data**:
- [ ] POST /admin/casters accepts:
  - name (form field)
  - bio (form field)
  - personality_traits (JSON string)
  - voice_file (file upload)

**Request/Response Schemas**:
- [ ] CasterCreate, CasterUpdate, CasterResponse
- [ ] Personality traits as list of strings

**Authorization**:
- [ ] All endpoints require system_admin role
- [ ] 403 for non-admin

**Tests**:
- [ ] test_create_caster_with_voice_upload()
- [ ] test_list_casters_endpoint()
- [ ] test_update_caster_endpoint()
- [ ] test_upload_voice_file_endpoint()
- [ ] test_delete_caster_endpoint()

### 6. Pagination & Filtering (30 minutes)

**Pagination**:
- [ ] Default page=1, per_page=20
- [ ] Max per_page=100
- [ ] Returns: {items: [], total: N, page: 1, per_page: 20}

**Filtering**:
- [ ] RSS sources: filter by is_active, category
- [ ] Casters: filter by is_active

**Sorting**:
- [ ] RSS sources: sort by created_at DESC (newest first)
- [ ] Casters: sort by name ASC (alphabetical)

**Tests**:
- [ ] test_pagination_default_values()
- [ ] test_pagination_max_per_page()
- [ ] test_filter_active_sources()
- [ ] test_sorting()

### 7. Error Handling (30 minutes)

**Error Scenarios**:
- [ ] Duplicate RSS URL → 400 Bad Request with clear message
- [ ] Invalid feed URL → 400 with validation error
- [ ] SSRF attempt → 400 with security error
- [ ] Oversized voice file → 413 Payload Too Large
- [ ] Invalid file format → 400 with format error
- [ ] Not found (source/caster) → 404
- [ ] Unauthorized (non-admin) → 403

**Error Response Format**:
```json
{
  "detail": "RSS source with this URL already exists",
  "error_code": "DUPLICATE_URL"
}
```

**Tests**:
- [ ] test_error_responses()
- [ ] test_error_codes_consistent()

### 8. Security Review (1 hour)

**SSRF Protection**:
- [ ] Block private IP ranges (10.x, 192.168.x, 127.x, 169.254.x, ::1)
- [ ] Block localhost, 0.0.0.0
- [ ] Only allow http/https schemes
- [ ] DNS rebinding protection

**File Upload Security**:
- [ ] File type validation (not just extension)
- [ ] File size limits enforced
- [ ] Secure filename generation (no user input in filename)
- [ ] S3 bucket permissions correct (no public access)

**Authorization**:
- [ ] All endpoints require authentication
- [ ] All endpoints require system_admin role
- [ ] No endpoint bypasses

**Tests**:
- [ ] test_ssrf_protection_comprehensive()
- [ ] test_file_upload_security()
- [ ] test_authorization_enforcement()

### 9. Observability (30 minutes)

**Logging**:
- [ ] RSS source created: source_id, url, name
- [ ] RSS source updated: source_id, changes
- [ ] RSS source deleted: source_id
- [ ] Caster created: caster_id, name, voice_file_uploaded
- [ ] Voice file uploaded: caster_id, file_size, duration

**Metrics**:
- [ ] rss_sources_total{status="active|inactive"}
- [ ] casters_total{status="active|inactive"}
- [ ] voice_file_uploads_total{status="success|failure"}
- [ ] voice_file_size_bytes (histogram)

### 10. Test Coverage (1 hour)

**Test Files**:
- [ ] tests/unit/test_rss_source_service.py - 10 tests
- [ ] tests/unit/test_caster_service.py - 8 tests
- [ ] tests/unit/test_voice_file_service.py - 8 tests
- [ ] tests/integration/test_rss_api.py - 6 tests
- [ ] tests/integration/test_caster_api.py - 8 tests

**Coverage**: ≥80%

## Review Process

```bash
pytest tests/unit/test_rss_source_service.py -v
pytest tests/unit/test_voice_file_service.py -v
pytest tests/integration/test_rss_api.py tests/integration/test_caster_api.py -v
pytest --cov=backend/services/rss_source --cov=backend/services/caster --cov-report=term-missing

# Functional test
# 1. Create RSS source with validation
# 2. List RSS sources
# 3. Create caster with voice file upload
# 4. Verify voice file in S3
# 5. Update caster
# 6. Delete (soft delete) caster
```

## Success Criteria

1. ✅ RSS source CRUD working with SSRF protection
2. ✅ Caster CRUD working with voice file upload
3. ✅ Voice files uploaded to S3 securely
4. ✅ Pagination and filtering functional
5. ✅ Admin authorization enforced
6. ✅ Test coverage ≥80%

**Time**: 4-5 hours
