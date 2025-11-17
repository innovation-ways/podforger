# Code Review Prompt: F058 - Enhanced Podcast View (Backend)

**Feature ID**: F058
**Design Document**: `docs/design/F058-Backend-Enhanced-Podcast-View.md`
**Implementation Report**: `docs/reports/F058-Backend-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent (code-reviewer)
**Created**: 2025-11-11

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the backend implementation of:

**Feature**: F058 - Enhanced Podcast View (Backend API Layer)
**Design Document**: `docs/design/F058-Backend-Enhanced-Podcast-View.md`
**Implementation Prompt**: `docs/prompts/F058-Backend-implementation-prompt.md`

Your mission is to thoroughly review the backend API implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely (in order):

**Required Reading**:
- [ ] Design document: `docs/design/F058-Backend-Enhanced-Podcast-View.md`
- [ ] Implementation prompt: `docs/prompts/F058-Backend-implementation-prompt.md`
- [ ] Implementation report: `docs/reports/F058-Backend-implementation-report.md`
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/api-design.md` (existing API patterns)
- [ ] `docs/db_datamodel.md` (verify accuracy, NO changes expected)

**Understand**:
- What was supposed to be implemented? (11 API endpoints + services)
- What was actually implemented (per implementation report)?
- What are the critical verification points? (API alignment, TDD, security)
- What are the acceptance criteria from design doc?

---

### 2. Review Process

You will review the code in **6 stages**, each with specific checklists and verification steps:

```
Stage 1: Database Documentation Verification ⚠️ CRITICAL (NO schema changes expected)
Stage 2: API Endpoint Alignment ⚠️ CRITICAL (11 new endpoints)
Stage 3: TDD Compliance ⚠️ CRITICAL (90%+ service coverage)
Stage 4: Security Review ⚠️ HIGH (file upload, auth, voice sample fallback)
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review 📊 MEDIUM (N+1 queries, eager loading)
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels
4. Make PASS/FAIL determination

---

## Stage 1: Database Documentation Verification ⚠️ CRITICAL

### 1.1 Verify NO Database Schema Changes

**IMPORTANT**: F058 design document explicitly states **NO database schema changes required**. All required fields already exist in current schema.

**Verification Steps**:
```bash
# Check if any Alembic migrations were created
ls -la backend/alembic/versions/ | grep "f058\|F058\|enhanced_podcast"

# Check for uncommitted schema changes
git status backend/alembic/versions/
```

**Checklist**:
- [ ] NO new Alembic migration files created for F058
- [ ] NO schema changes in git status
- [ ] Implementation report confirms no schema changes

**Critical Issues** (FAIL if any found):
- ❌ **Migration created when design doc says NO schema changes needed**
- ❌ **Schema changes made without Alembic migration**

---

### 1.2 Verify docs/db_datamodel.md Accuracy

**Purpose**: Even though no schema changes, verify documentation accurately reflects used tables.

**Commands to Run**:
```bash
# Check if db_datamodel.md mentions relevant tables
rg -A 10 "### .*\..*\spodcasts\s" docs/db_datamodel.md
rg -A 10 "### .*\..*\scasters\s" docs/db_datamodel.md
rg -A 10 "### .*\..*\scasters_ref\s" docs/db_datamodel.md
rg -A 10 "### .*\..*\sepisode_segments\s" docs/db_datamodel.md
rg -A 10 "### .*\..*\spodcast_content_areas\s" docs/db_datamodel.md
```

**Checklist**:
- [ ] `podcasts` table documentation includes:
  - `cover_image_url` field (TEXT, nullable)
  - `publication_schedule` field (JSONB, nullable)
  - `is_active` field (BOOLEAN, default true)
- [ ] `casters` table documentation includes:
  - `voice_sample` field (TEXT, nullable)
  - `caster_ref_id` field (INTEGER, nullable, FK to casters_ref)
- [ ] `casters_ref` table documentation includes:
  - `voice_sample` field (TEXT, nullable)
- [ ] `episode_segments` table documentation includes:
  - `audio_file_path` field (for individual segment MP3s)
- [ ] `podcast_content_areas` junction table documented
- [ ] `podforger_config` table includes `max_content_areas` (or documented if missing)

**High Issues** (should fix):
- 🟠 **Critical field missing from db_datamodel.md documentation**
- 🟠 **Field types incorrect in documentation**

**If Documentation Issues Found**: Update `docs/db_datamodel.md` with corrections

---

### Stage 1 Summary

**Database Documentation Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [None expected - no schema changes]

**High Issues Found**: [List any documentation inaccuracies]

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Expected API Endpoints

**Design document specifies 11 API endpoints**:

1. `GET /api/v1/podcasts/{podcast_id}` - Enhanced podcast detail
2. `PUT /api/v1/podcasts/{podcast_id}` - Update podcast
3. `POST /api/v1/podcasts/{podcast_id}/cover` - Upload cover image
4. `GET /api/v1/podcasts/{podcast_id}/cover` - Retrieve cover image
5. `GET /api/v1/casters/{caster_id}/voice-sample` - Stream voice sample
6. `GET /api/v1/episodes/{episode_id}/segments` - Get episode segments
7. `GET /api/v1/segments/{segment_id}/audio` - Stream segment audio
8. `PATCH /api/v1/episodes/{episode_id}/metadata` - Update episode metadata
9. `POST /api/v1/episodes/{episode_id}/share` - Generate share link
10. `DELETE /api/v1/podcasts/{podcast_id}` - Archive podcast (soft delete)
11. `DELETE /api/v1/episodes/{episode_id}` - Archive episode (soft delete)

---

### 2.2 Extract Backend Endpoints

**Commands to Run**:
```bash
# Find all backend API endpoints in F058 implementation
cd backend
rg "@router\.(get|post|put|patch|delete)" app/api/v1/ --no-heading

# Get detailed endpoint info for podcasts
rg "@router\.(get|post|put|patch|delete)\(" app/api/v1/podcasts.py -A 2 -B 1

# Get detailed endpoint info for episodes
rg "@router\.(get|post|put|patch|delete)\(" app/api/v1/episodes.py -A 2 -B 1

# Get detailed endpoint info for casters
rg "@router\.(get|post|put|patch|delete)\(" app/api/v1/casters.py -A 2 -B 1
```

**Document All Implemented Endpoints**:

| # | Method | Backend URL | File Location | Design Spec Match? |
|---|--------|-------------|---------------|-------------------|
| 1 | GET | /api/v1/podcasts/{podcast_id} | app/api/v1/podcasts.py:XX | [ ] |
| 2 | PUT | /api/v1/podcasts/{podcast_id} | app/api/v1/podcasts.py:XX | [ ] |
| 3 | POST | /api/v1/podcasts/{podcast_id}/cover | app/api/v1/podcasts.py:XX | [ ] |
| 4 | GET | /api/v1/podcasts/{podcast_id}/cover | app/api/v1/podcasts.py:XX | [ ] |
| 5 | GET | /api/v1/casters/{caster_id}/voice-sample | app/api/v1/casters.py:XX | [ ] |
| 6 | GET | /api/v1/episodes/{episode_id}/segments | app/api/v1/episodes.py:XX | [ ] |
| 7 | GET | /api/v1/segments/{segment_id}/audio | app/api/v1/segments.py:XX | [ ] |
| 8 | PATCH | /api/v1/episodes/{episode_id}/metadata | app/api/v1/episodes.py:XX | [ ] |
| 9 | POST | /api/v1/episodes/{episode_id}/share | app/api/v1/episodes.py:XX | [ ] |
| 10 | DELETE | /api/v1/podcasts/{podcast_id} | app/api/v1/podcasts.py:XX | [ ] |
| 11 | DELETE | /api/v1/episodes/{episode_id} | app/api/v1/episodes.py:XX | [ ] |

**Checklist**:
- [ ] All 11 endpoints from design doc are implemented
- [ ] URLs match design doc exactly
- [ ] HTTP methods match design doc
- [ ] No extra/unexpected endpoints added
- [ ] Path parameters named correctly (`podcast_id`, `episode_id`, `caster_id`, `segment_id`)

**Critical Issues** (FAIL if any found):
- ❌ **Endpoint from design doc is missing**
- ❌ **URL doesn't match design spec** (e.g., `/podcasts/{id}` instead of `/api/v1/podcasts/{podcast_id}`)
- ❌ **HTTP method doesn't match design spec**

---

### 2.3 Extract Frontend API Calls (If Available)

**NOTE**: Frontend implementation may be separate. If frontend code exists, verify alignment.

**Commands to Run**:
```bash
# Find frontend API calls (if frontend exists)
cd frontend
rg "api.*podcasts.*\{" lib/api/ --no-heading
rg "api.*episodes.*\{" lib/api/ --no-heading
rg "api.*casters.*\{" lib/api/ --no-heading
```

**If Frontend Exists**:

| Backend URL | Frontend URL | Match? | Issue |
|-------------|--------------|--------|-------|
| /api/v1/podcasts/{podcast_id} | /api/v1/podcasts/${podcastId} | ✅/❌ | |
| /api/v1/podcasts/{podcast_id}/cover | /api/v1/podcasts/${podcastId}/cover | ✅/❌ | |

**Critical Issues** (FAIL if any found):
- ❌ **Frontend calls different URL than backend provides**
- ❌ **Frontend API call exists but backend endpoint missing**

**If Frontend Not Implemented Yet**: Skip this section, mark as N/A

---

### 2.4 API Documentation Verification

**Commands to Run**:
```bash
# Check if api-design.md was updated
git diff docs/api-design.md

# Search for new F058 endpoints in docs
rg "Enhanced Podcast View|F058" docs/api-design.md
rg "POST /api/v1/podcasts/.*cover" docs/api-design.md
rg "GET /api/v1/casters/.*voice-sample" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified (in git diff)
- [ ] All 11 new endpoints documented in `docs/api-design.md`
- [ ] Each endpoint documentation includes:
  - HTTP method and full URL
  - Authentication requirements (JWT Bearer token required)
  - Authorization requirements (ownership checks for podcasts/episodes)
  - Request schema with field types and examples
  - Response schema with field types and examples
  - Error responses (400, 401, 403, 404, 500)
  - Validation rules (e.g., max 5 content areas, schedule format, file size)
- [ ] Request/response examples match actual Pydantic schemas
- [ ] Voice sample fallback logic documented
- [ ] Soft delete behavior documented (sets `is_active=false`)
- [ ] Cover image upload constraints documented (5MB max, JPEG/PNG/WebP only)

**Critical Issues** (FAIL if any found):
- ❌ **New endpoints exist but NOT documented in `docs/api-design.md`**
- ❌ **Documentation doesn't match actual implementation**
- ❌ **Missing authentication/authorization requirements**
- ❌ **Missing validation rules**

**High Issues** (should fix):
- 🟠 **Documentation incomplete (missing request/response examples)**
- 🟠 **Error responses not documented**
- 🟠 **Validation rules not documented**

---

### 2.5 Request/Response Schema Validation

**Manual Review**: For each of the 11 endpoints, compare:
1. Design doc specified schema (Section 3)
2. Backend Pydantic schema (actual implementation)
3. API documentation (docs/api-design.md)

**Key Schemas to Verify**:

**Enhanced Podcast Detail Response** (`GET /api/v1/podcasts/{podcast_id}`):
```python
# Expected fields (from design doc):
{
  "podcast_id": int,
  "title": str,
  "description": str,
  "cover_image_url": str | null,
  "publication_schedule": {
    "frequency": "daily" | "weekly" | "monthly" | "manual",
    "day_of_week": int | null,  # 0-6, required if weekly
    "time_of_day": str | null   # HH:MM format
  },
  "casters": [
    {
      "caster_id": int,
      "name": str,
      "bio": str,
      "voice_id": str,
      "personality_traits": list[str],
      "expertise_areas": list[str],
      "has_voice_sample": bool
    }
  ],
  "content_areas": [
    {
      "content_area_id": int,
      "name": str,
      "description": str
    }
  ],
  "episode_stats": {
    "total_count": int,
    "completed_count": int,
    "last_published_date": str | null
  }
}
```

**Checklist**:
- [ ] Backend Pydantic schemas match design doc
- [ ] Response models include all required fields
- [ ] Field types match (int, str, bool, list, dict, union)
- [ ] Nullable fields handled correctly (Optional[str])
- [ ] Nested objects structured correctly (publication_schedule, casters, content_areas)
- [ ] Validation rules applied (max 5 content areas, schedule format, etc.)

**Critical Issues** (FAIL if any found):
- ❌ **Required field missing from response schema**
- ❌ **Field type mismatch (design says int, implementation returns str)**
- ❌ **Validation rules not implemented**

**High Issues** (should fix):
- 🟠 **Optional field not marked as nullable**
- 🟠 **Nested object structure doesn't match design**

---

### Stage 2 Summary

**API Alignment Review Result**: [ ] PASS  [ ] FAIL

**Endpoints Implemented**: X/11

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for F058 backend services
find backend/tests -name "*podcast_service*" -o -name "*caster_service*" -o -name "*episode_service*" -o -name "*cover_image*"

# Find API endpoint tests
find backend/tests -name "*test_*podcasts*.py" -o -name "*test_*episodes*.py" -o -name "*test_*casters*.py"

# Count test cases
pytest --collect-only backend/tests/ | grep "test_" | wc -l
```

**Checklist**:
- [ ] Unit tests exist for services:
  - `tests/unit/services/test_cover_image_service.py`
  - `tests/unit/services/test_podcast_service.py` (enhanced detail + update methods)
  - `tests/unit/services/test_caster_service.py` (voice sample fallback)
  - `tests/unit/services/test_episode_service.py` (segments, metadata, share, archive)
- [ ] Integration tests exist for API endpoints:
  - `tests/integration/api/v1/test_podcasts_api.py` (11 endpoints)
  - `tests/integration/api/v1/test_episodes_api.py`
  - `tests/integration/api/v1/test_casters_api.py`
- [ ] Tests cover main functionality (happy path)
- [ ] Tests cover error cases (validation failures, 404s, 403s)
- [ ] Tests cover edge cases (fallback logic, max limits, boundary conditions)

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for implemented services**
- ❌ **No tests exist for API endpoints**
- ❌ **Tests only cover happy path, no error cases**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all tests
cd backend
pytest -v

# Run only F058-related tests
pytest -v -k "podcast or episode or caster or cover"

# Check for skipped tests
pytest -v | grep "SKIPPED"

# Check for test failures
pytest -v | grep "FAILED"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified in comments)
- [ ] No test failures
- [ ] Tests execute quickly (< 60 seconds total for F058 tests)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis for F058 services
cd backend
pytest --cov=app/services --cov=app/api/v1 --cov-report=term-missing --cov-report=html

# Check overall coverage percentage
pytest --cov=app --cov-report=term | grep "TOTAL"

# Check coverage for specific files
pytest --cov=app/services/podcast_service.py --cov=app/services/cover_image_service.py --cov-report=term-missing
```

**Checklist**:
- [ ] Overall test coverage ≥ 85%
- [ ] Service layer coverage ≥ 90%
- [ ] New code coverage ≥ 90%
- [ ] Critical paths covered:
  - Voice sample fallback logic (both branches tested)
  - Content area max validation (5 areas accepted, 6 rejected)
  - Schedule validation (all frequency types tested)
  - Image upload validation (file type, size, crop params)
  - Soft delete (sets is_active=false, verified)
  - Ownership checks (403 when user doesn't own resource)
- [ ] Error handling covered (all exceptions tested)
- [ ] Edge cases covered

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85% overall**
- ❌ **Service layer coverage < 90%**
- ❌ **Critical code paths not tested**
- ❌ **Voice sample fallback not tested (both branches)**
- ❌ **Content area max validation not tested**

**Coverage Analysis** (document actual numbers):
- Overall Coverage: XX%
- Service Layer Coverage: XX%
- API Layer Coverage: XX%
- Uncovered Lines: [List files with uncovered lines]

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Sample Tests to Review**:
```bash
# Review voice sample fallback test
cat backend/tests/unit/services/test_caster_service.py | rg -A 20 "test_.*voice_sample.*fallback"

# Review content area max validation test
cat backend/tests/unit/services/test_podcast_service.py | rg -A 20 "test_.*content_area.*max"

# Review schedule validation test
cat backend/tests/unit/services/test_podcast_service.py | rg -A 20 "test_.*schedule.*validation"
```

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names:
  - `test_get_voice_sample_uses_caster_voice_when_available`
  - `test_get_voice_sample_falls_back_to_caster_ref`
  - `test_update_podcast_rejects_more_than_5_content_areas`
  - `test_update_podcast_validates_schedule_weekly_requires_day_of_week`
- [ ] Tests cover happy path AND error cases
- [ ] Mocks used appropriately for external dependencies
- [ ] No hardcoded values (use fixtures or factories)
- [ ] Assertions are specific and meaningful

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern**
- 🟡 **Test names not descriptive enough**
- 🟡 **Tests not isolated (order-dependent)**

---

### 3.5 Critical Business Logic Tests

**Voice Sample Fallback Logic** (MUST be tested):
```python
# Expected test cases:
1. test_get_voice_sample_returns_caster_voice_when_available
2. test_get_voice_sample_falls_back_to_caster_ref_when_caster_voice_null
3. test_get_voice_sample_raises_404_when_both_null
```

**Commands to Run**:
```bash
# Verify fallback tests exist
rg "test_.*voice_sample.*fallback|test_.*voice_sample.*caster_ref" backend/tests/
```

**Checklist**:
- [ ] Test exists: Primary voice sample used when available
- [ ] Test exists: Fallback to caster_ref when primary null
- [ ] Test exists: 404 raised when both are null
- [ ] Tests use proper mocking for database queries

**Critical Issues** (FAIL if any found):
- ❌ **Voice sample fallback logic not tested**
- ❌ **Only one branch of fallback tested**

---

**Content Area Max Validation** (MUST be tested):
```python
# Expected test cases:
1. test_update_podcast_accepts_5_content_areas
2. test_update_podcast_rejects_6_content_areas
3. test_update_podcast_reads_max_from_config
```

**Commands to Run**:
```bash
# Verify max validation tests exist
rg "test_.*content_area.*max|test_.*content_area.*5|test_.*content_area.*limit" backend/tests/
```

**Checklist**:
- [ ] Test exists: 5 content areas accepted
- [ ] Test exists: 6 content areas rejected with validation error
- [ ] Test exists: Max limit read from podforger_config table
- [ ] Error message is clear and helpful

**Critical Issues** (FAIL if any found):
- ❌ **Content area max validation not tested**
- ❌ **No test for exceeding limit**

---

**Schedule Validation** (MUST be tested):
```python
# Expected test cases:
1. test_schedule_weekly_requires_day_of_week
2. test_schedule_daily_requires_time_of_day
3. test_schedule_manual_clears_day_and_time
4. test_schedule_time_of_day_validates_HH_MM_format
```

**Commands to Run**:
```bash
# Verify schedule validation tests exist
rg "test_.*schedule.*validation|test_.*schedule.*weekly|test_.*schedule.*manual" backend/tests/
```

**Checklist**:
- [ ] Test exists: Weekly requires day_of_week (0-6)
- [ ] Test exists: Daily/monthly requires time_of_day (HH:MM)
- [ ] Test exists: Manual clears day_of_week and time_of_day
- [ ] Test exists: Invalid time_of_day format rejected

**High Issues** (should fix):
- 🟠 **Schedule validation not comprehensively tested**
- 🟠 **Missing tests for specific frequency types**

---

**Soft Delete** (MUST be tested):
```python
# Expected test cases:
1. test_archive_podcast_sets_is_active_false
2. test_archive_podcast_preserves_data
3. test_archive_podcast_requires_ownership
4. test_archived_podcasts_excluded_from_active_list
```

**Commands to Run**:
```bash
# Verify soft delete tests exist
rg "test_.*archive.*podcast|test_.*delete.*podcast|test_.*is_active" backend/tests/
```

**Checklist**:
- [ ] Test exists: Archive sets is_active=false
- [ ] Test exists: Data preserved (not hard deleted)
- [ ] Test exists: Ownership check enforced (403 if not owner)
- [ ] Test exists: Archived podcasts excluded from active queries

**Critical Issues** (FAIL if any found):
- ❌ **Soft delete not tested**
- ❌ **No test for ownership check on delete**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: XX% (Service: XX%, API: XX%)

**Critical Business Logic Tests**: [ ] All present  [ ] Some missing

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd backend
bandit -r app/ -f json -o bandit_report.json

# Show high/critical issues only
bandit -r app/ -ll

# Check specific files
bandit app/services/cover_image_service.py app/api/v1/podcasts.py -ll
```

**Checklist**:
- [ ] Bandit scan executed
- [ ] No CRITICAL severity issues
- [ ] No HIGH severity issues
- [ ] Medium/Low issues documented and justified (if any)

**Critical Issues** (FAIL if any found):
- ❌ **Bandit reports CRITICAL severity issues**

**High Issues** (should fix):
- 🟠 **Bandit reports HIGH severity issues**

---

### 4.2 File Upload Security (Cover Image)

**CRITICAL**: Cover image upload must be secure

**Commands to Run**:
```bash
# Review cover image upload implementation
cat backend/app/services/cover_image_service.py
cat backend/app/api/v1/podcasts.py | rg -A 30 "cover"
```

**Checklist**:
- [ ] File type validation BEFORE processing:
  - Only JPEG, PNG, WebP allowed
  - MIME type checked (not just extension)
  - Magic number verification (actual file content check)
- [ ] File size validation BEFORE processing:
  - Max 5MB enforced
  - Check content length before reading entire file
- [ ] File content validated:
  - Image opened with PIL to verify it's a valid image
  - Not just relying on extension
- [ ] Path traversal prevented:
  - User-provided filename sanitized
  - No `../` allowed in paths
  - Files saved to controlled directory only
- [ ] Crop parameters validated:
  - Coordinates within image bounds
  - Width/height positive integers
  - No division by zero

**Critical Issues** (FAIL if any found):
- ❌ **File type not validated (any file accepted)**
- ❌ **File size not validated (DoS risk)**
- ❌ **Path traversal vulnerability (user controls file path)**
- ❌ **No validation of crop parameters**

**High Issues** (should fix):
- 🟠 **Only extension checked, not MIME type**
- 🟠 **No magic number verification**
- 🟠 **Entire file read into memory before size check**

**Example Secure Implementation**:
```python
ALLOWED_TYPES = {'image/jpeg', 'image/png', 'image/webp'}
MAX_SIZE = 5 * 1024 * 1024  # 5MB

# Validate content type
if file.content_type not in ALLOWED_TYPES:
    raise ValidationException("Invalid file type")

# Validate size before reading
content = await file.read()
if len(content) > MAX_SIZE:
    raise ValidationException("File exceeds 5MB")

# Validate actual image content
try:
    image = Image.open(BytesIO(content))
    image.verify()
except Exception:
    raise ValidationException("Invalid image file")

# Sanitize filename
safe_filename = secure_filename(file.filename)
```

---

### 4.3 Authentication & Authorization

**Commands to Run**:
```bash
# Check authentication decorators on new endpoints
rg "Depends\(get_current_user\)" backend/app/api/v1/podcasts.py
rg "Depends\(get_current_user\)" backend/app/api/v1/episodes.py
rg "Depends\(get_current_user\)" backend/app/api/v1/casters.py

# Check ownership validation
rg "podcast\.user_id.*current_user|episode\.podcast\.user_id" backend/app/
```

**Checklist**:
- [ ] All 11 endpoints require authentication (JWT Bearer token)
- [ ] Ownership checks implemented:
  - Update podcast: `podcast.user_id == current_user.user_id`
  - Upload cover: `podcast.user_id == current_user.user_id`
  - Archive podcast: `podcast.user_id == current_user.user_id`
  - Update episode metadata: `episode.podcast.user_id == current_user.user_id`
  - Archive episode: `episode.podcast.user_id == current_user.user_id`
  - Share episode: `episode.podcast.user_id == current_user.user_id`
- [ ] Public endpoints correctly allow unauthenticated access:
  - Get cover image: Public (no auth required)
  - Stream voice sample: Public (no auth required)
  - Stream segment audio: Depends on episode visibility settings
- [ ] 403 Forbidden returned when ownership check fails
- [ ] 401 Unauthorized returned when auth missing

**Critical Issues** (FAIL if any found):
- ❌ **Protected endpoint accessible without authentication**
- ❌ **Ownership check missing (any authenticated user can modify any podcast)**
- ❌ **Wrong HTTP status code (500 instead of 403)**

**High Issues** (should fix):
- 🟠 **Ownership check not comprehensive (checks podcast but not episode)**

---

### 4.4 SQL Injection Prevention

**Commands to Run**:
```bash
# Search for string interpolation in SQL
rg "f\".*SELECT|INSERT|UPDATE|DELETE" backend/app/services/
rg "f\".*WHERE|FROM|JOIN" backend/app/services/

# Search for direct SQL execution
rg "execute\(f\"" backend/app/
```

**Checklist**:
- [ ] All queries use SQLAlchemy ORM (no raw SQL)
- [ ] No string interpolation in SQL queries
- [ ] Parameterized queries for any raw SQL
- [ ] User input never directly concatenated into SQL

**Critical Issues** (FAIL if any found):
- ❌ **SQL injection vulnerability found**
- ❌ **String interpolation used in SQL: `f"SELECT * FROM {table}"`**
- ❌ **User input concatenated into SQL**

---

### 4.5 Voice Sample Access Control

**CRITICAL**: Voice samples may contain sensitive content

**Commands to Run**:
```bash
# Review voice sample endpoint
cat backend/app/api/v1/casters.py | rg -A 30 "voice-sample"
```

**Checklist**:
- [ ] Voice sample endpoint implemented
- [ ] Fallback logic implemented correctly:
  1. Check casters.voice_sample
  2. If null, check casters_ref.voice_sample (via join)
  3. If both null, return 404
- [ ] File path validated (no path traversal)
- [ ] MIME type detected correctly (audio/mpeg, audio/wav, etc.)
- [ ] FileResponse used for streaming (not loading entire file into memory)
- [ ] No directory listing vulnerability

**High Issues** (should fix):
- 🟠 **Fallback logic not implemented correctly**
- 🟠 **File path not validated (path traversal risk)**
- 🟠 **Entire audio file loaded into memory**

---

### 4.6 Secrets Management

**Commands to Run**:
```bash
# Search for hardcoded secrets in F058 code
rg "(api_key|password|secret|token).*=.*['\"]" backend/app/services/cover_image_service.py backend/app/services/podcast_service.py

# Check for committed .env files
git log --all --full-history -- "*.env"
```

**Checklist**:
- [ ] No hardcoded API keys
- [ ] No hardcoded passwords
- [ ] No hardcoded secret keys
- [ ] Secrets loaded from environment variables
- [ ] `.env` file not committed to git

**Critical Issues** (FAIL if any found):
- ❌ **Hardcoded API key or secret found**
- ❌ **`.env` file committed to git**

---

### Stage 4 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Linting

**Commands to Run**:
```bash
# Run Ruff linter on F058 files
cd backend
ruff check app/services/podcast_service.py app/services/cover_image_service.py app/api/v1/podcasts.py

# Run MyPy type checker
mypy app/services/podcast_service.py app/services/cover_image_service.py app/api/v1/podcasts.py
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all public functions
- [ ] Return types specified for all functions
- [ ] Import statements organized correctly

**Medium Issues** (can defer):
- 🟡 **Linting warnings found**
- 🟡 **Type hints missing on some functions**
- 🟡 **Import organization issues**

---

### 5.2 Code Structure

**Manual Review**: Examine code organization

**Commands to Run**:
```bash
# Check function length
rg "^(async )?def " backend/app/services/podcast_service.py -A 50 | rg "^(async )?def " | wc -l

# Check for code duplication
rg "validate_schedule|validate_content_areas" backend/app/ -c
```

**Checklist**:
- [ ] Code organized into logical modules (services, schemas, API routes)
- [ ] Functions are small and focused (< 50 lines ideally, < 100 max)
- [ ] No code duplication (DRY principle)
- [ ] Proper separation of concerns:
  - API layer handles HTTP (routes, status codes, request/response)
  - Service layer handles business logic
  - Model layer handles database schema
- [ ] Clear naming conventions followed:
  - Functions: `snake_case`
  - Classes: `PascalCase`
  - Constants: `UPPER_CASE`
- [ ] Validation logic extracted into reusable functions

**Medium Issues** (can defer):
- 🟡 **Code duplication found (same validation logic repeated)**
- 🟡 **Functions too long (> 100 lines)**
- 🟡 **Business logic in API layer (should be in service)**

---

### 5.3 Documentation

**Manual Review**: Check code comments and docstrings

**Commands to Run**:
```bash
# Check docstring coverage
rg "^(async )?def " backend/app/services/cover_image_service.py -A 1 | rg '"""'

# Check for TODO comments
rg "TODO|FIXME|XXX" backend/app/services/ backend/app/api/v1/
```

**Checklist**:
- [ ] All public functions have docstrings
- [ ] Docstrings follow Google style:
  ```python
  """Brief description.

  Longer description if needed.

  Args:
      param1: Description
      param2: Description

  Returns:
      Description

  Raises:
      ExceptionType: Description
  """
  ```
- [ ] Complex logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments in production code (use GitHub issues instead)
- [ ] Critical sections have warnings:
  ```python
  # SECURITY: Validate file type before processing to prevent malicious uploads
  # PERFORMANCE: Use eager loading to prevent N+1 queries
  ```

**Medium Issues** (can defer):
- 🟡 **Missing docstrings on some public functions**
- 🟡 **Docstrings incomplete (missing Args or Returns)**
- 🟡 **Commented-out code found**
- 🟡 **TODO comments in production code**

---

### 5.4 Error Handling

**Manual Review**: Check exception handling

**Commands to Run**:
```bash
# Find exception handling
rg "try:|except|raise" backend/app/services/podcast_service.py -A 2 -B 1
```

**Checklist**:
- [ ] Appropriate exceptions raised:
  - `NotFoundException` for 404 errors
  - `ForbiddenException` for 403 errors
  - `ValidationException` for 400 errors
- [ ] Error messages are clear and helpful
- [ ] No bare `except:` clauses (always specify exception type)
- [ ] External API calls wrapped in try/except
- [ ] Database operations handle potential errors
- [ ] File operations handle IOError

**High Issues** (should fix):
- 🟠 **Bare except clause (catches all exceptions)**
- 🟠 **Generic error messages (not helpful to user)**
- 🟠 **No error handling for file operations**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Database Query Optimization

**CRITICAL FOR F058**: Avoid N+1 queries when loading related data

**Commands to Run**:
```bash
# Find database queries in podcast service
rg "select\(|query\(" backend/app/services/podcast_service.py -A 5

# Check for eager loading (joinedload, selectinload)
rg "joinedload|selectinload|subqueryload" backend/app/services/
```

**Enhanced Podcast Detail Query** (MUST use eager loading):

Expected:
```python
stmt = (
    select(Podcast)
    .options(
        joinedload(Podcast.casters).joinedload(Caster.caster_ref),
        joinedload(Podcast.content_areas),
    )
    .where(Podcast.podcast_id == podcast_id)
)
```

**Checklist**:
- [ ] Enhanced podcast detail uses eager loading:
  - `joinedload(Podcast.casters)` - loads casters in single query
  - `joinedload(Caster.caster_ref)` - loads caster_ref for fallback
  - `joinedload(Podcast.content_areas)` - loads content areas
- [ ] Episode segments query uses eager loading
- [ ] No N+1 queries detected (one query to load podcast, then N queries for casters)
- [ ] Appropriate indexes defined in existing schema:
  - `podcasts.user_id` - index exists
  - `episodes.podcast_id` - index exists
  - `episode_segments.episode_id` - index exists
- [ ] Pagination implemented for episode lists (not loading all episodes at once)

**High Issues** (should fix):
- 🟠 **N+1 query detected (no eager loading)**
- 🟠 **Loading all episodes without pagination**

**Medium Issues** (can defer):
- 🟡 **Query could use selectinload instead of joinedload for one-to-many**
- 🟡 **Missing index (but low query volume)**

---

### 6.2 File Upload Performance

**Manual Review**: Cover image upload efficiency

**Checklist**:
- [ ] File not loaded entirely into memory before validation
- [ ] Image processing efficient:
  - Resize to 1024x1024 (large)
  - Resize to 256x256 (thumbnail)
  - Both sizes saved to disk
- [ ] Crop operation efficient (PIL optimized)
- [ ] Temporary files cleaned up after processing

**Medium Issues** (can defer):
- 🟡 **Entire file read into memory before processing**
- 🟡 **Temporary files not cleaned up**

---

### 6.3 API Response Time

**If Possible**: Test API response times locally

**Commands to Run**:
```bash
# Start backend server
cd backend
uvicorn app.main:app --reload

# In another terminal, test response times
curl -w "@curl-format.txt" -o /dev/null -s "http://localhost:8000/api/v1/podcasts/1" \
  -H "Authorization: Bearer YOUR_TOKEN"

# curl-format.txt:
# time_total: %{time_total}\n
```

**Checklist**:
- [ ] Enhanced podcast detail < 500ms (with eager loading)
- [ ] Cover image upload < 2 seconds (for 5MB file)
- [ ] Voice sample streaming starts immediately (uses FileResponse)
- [ ] Segment audio streaming starts immediately

**Medium Issues** (can defer):
- 🟡 **API response time > 1 second (but acceptable)**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Critical Business Logic Verification

### Voice Sample Fallback Implementation

**Commands to Run**:
```bash
# Review voice sample implementation
cat backend/app/services/caster_service.py | rg -A 30 "voice_sample|get_voice"
```

**Expected Logic**:
```python
# Fetch caster with eager loading of caster_ref
caster = await session.execute(
    select(Caster)
    .options(joinedload(Caster.caster_ref))
    .where(Caster.caster_id == caster_id)
)
caster = caster.scalar_one_or_none()

if not caster:
    raise NotFoundException("Caster not found")

# Fallback logic: caster.voice_sample → caster_ref.voice_sample → 404
if caster.voice_sample:
    voice_sample_path = caster.voice_sample
elif caster.caster_ref and caster.caster_ref.voice_sample:
    voice_sample_path = caster.caster_ref.voice_sample
else:
    raise NotFoundException("No voice sample available")

return FileResponse(
    path=voice_sample_path,
    media_type=get_mime_type(voice_sample_path)
)
```

**Checklist**:
- [ ] Implements exactly as specified above
- [ ] Uses eager loading for caster_ref
- [ ] Checks caster.voice_sample first
- [ ] Falls back to caster_ref.voice_sample second
- [ ] Raises 404 if both are null
- [ ] Returns FileResponse for streaming

**Critical Issues** (FAIL if any found):
- ❌ **Fallback logic not implemented**
- ❌ **Doesn't check caster_ref (always returns 404 if caster.voice_sample null)**
- ❌ **Loads entire file into memory instead of streaming**

---

### Content Area Max Validation

**Commands to Run**:
```bash
# Review content area validation
cat backend/app/services/podcast_service.py | rg -A 20 "content_area|max_content"
```

**Expected Logic**:
```python
# Fetch max from config, default to 5
max_content_areas = await config_service.get_int('max_content_areas', default=5)

if len(update_data.content_area_ids) > max_content_areas:
    raise ValidationException(
        f"Maximum {max_content_areas} content areas allowed. "
        f"Provided: {len(update_data.content_area_ids)}"
    )
```

**Checklist**:
- [ ] Reads max from podforger_config table
- [ ] Defaults to 5 if config not found
- [ ] Validates list length against max
- [ ] Raises ValidationException with clear message
- [ ] Error message includes both max and actual count

**Critical Issues** (FAIL if any found):
- ❌ **Hardcoded limit (not reading from config)**
- ❌ **No validation (accepts unlimited content areas)**
- ❌ **Error message not clear**

---

### Schedule Validation

**Commands to Run**:
```bash
# Review schedule validation
cat backend/app/services/podcast_service.py | rg -A 30 "schedule|frequency"
```

**Expected Logic**:
```python
if schedule.frequency == 'weekly':
    if schedule.day_of_week is None or not (0 <= schedule.day_of_week <= 6):
        raise ValidationException("day_of_week required for weekly (0-6)")
elif schedule.frequency == 'manual':
    schedule.day_of_week = None
    schedule.time_of_day = None
else:  # daily, monthly
    if not schedule.time_of_day:
        raise ValidationException("time_of_day required")
    if not re.match(r'^([01]\d|2[0-3]):[0-5]\d$', schedule.time_of_day):
        raise ValidationException("time_of_day must be HH:MM format")
```

**Checklist**:
- [ ] Weekly requires day_of_week (0-6)
- [ ] Daily/monthly requires time_of_day (HH:MM)
- [ ] Manual clears day_of_week and time_of_day
- [ ] time_of_day validated against HH:MM regex
- [ ] Clear error messages for each validation failure

**High Issues** (should fix):
- 🟠 **Schedule validation incomplete**
- 🟠 **Doesn't clear fields for manual frequency**
- 🟠 **No regex validation for time_of_day**

---

### Soft Delete Implementation

**Commands to Run**:
```bash
# Review archive/delete implementations
cat backend/app/services/podcast_service.py | rg -A 20 "archive|delete"
```

**Expected Logic**:
```python
async def archive_podcast(podcast_id: int, user_id: int):
    podcast = await get_podcast_by_id(podcast_id)

    # Ownership check
    if podcast.user_id != user_id:
        raise ForbiddenException("You don't own this podcast")

    # Soft delete: set is_active = false
    podcast.is_active = False
    podcast.updated_date = datetime.utcnow()
    await session.commit()

    return podcast  # Returns archived podcast, not deleted
```

**Checklist**:
- [ ] Sets is_active = false (not hard delete)
- [ ] Preserves all data (no DELETE SQL)
- [ ] Updates updated_date timestamp
- [ ] Checks ownership before archiving
- [ ] Returns archived podcast object
- [ ] Archived podcasts excluded from active queries

**Critical Issues** (FAIL if any found):
- ❌ **Hard delete (uses DELETE SQL)**
- ❌ **No ownership check**
- ❌ **Doesn't set is_active = false**

---

## Final Review Decision

### Review Summary

**Stage 1: Database Documentation**: [ ] PASS  [ ] FAIL

**Stage 2: API Alignment**: [ ] PASS  [ ] FAIL

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description with file:line reference]
2. [Issue description with file:line reference]

**HIGH Issues** (should fix before merge):
1. [Issue description with file:line reference]
2. [Issue description with file:line reference]

**MEDIUM Issues** (can defer to follow-up):
1. [Issue description]
2. [Issue description]

**LOW Issues** (nice to have):
1. [Issue description]
2. [Issue description]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL based on issues found]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F058-Backend-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
1. **Executive Summary**
   - PASS/FAIL decision
   - Critical issues count
   - High issues count
   - Overall assessment

2. **Review Details** (all 6 stages)
   - Database documentation verification
   - API endpoint alignment (11 endpoints verified)
   - TDD compliance (coverage percentages)
   - Security review (Bandit results, file upload, auth)
   - Code quality (linting, structure, docs)
   - Performance (N+1 queries, eager loading)

3. **Issues by Severity**
   - CRITICAL (with file:line references)
   - HIGH (with file:line references)
   - MEDIUM (with file:line references)
   - LOW (suggestions)

4. **Business Logic Verification**
   - Voice sample fallback: [ ] Correct  [ ] Issues
   - Content area max: [ ] Correct  [ ] Issues
   - Schedule validation: [ ] Correct  [ ] Issues
   - Soft delete: [ ] Correct  [ ] Issues

5. **Test Coverage Analysis**
   - Overall coverage: XX%
   - Service layer coverage: XX%
   - API layer coverage: XX%
   - Uncovered lines report

6. **Security Scan Results**
   - Bandit findings
   - File upload security assessment
   - Authentication/authorization assessment

7. **Recommendations**
   - Immediate fixes required (CRITICAL/HIGH)
   - Follow-up improvements (MEDIUM)
   - Future enhancements (LOW)

8. **Next Steps**
   - If PASS: Ready for merge
   - If FAIL: Launch Fixer Agent with issue list

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent with specific file:line references
3. **Re-run Code Review** after fixes are applied (loop back to Stage 1)

**Fixer Agent Prompt**:
```
You are an AI Fixer Agent resolving code review issues for F058 Backend.

**Failed Code Review Report**: docs/reports/F058-Backend-code-review-report.md

The code review FAILED with X CRITICAL and Y HIGH issues.

Please:
1. Read the review report and identify all CRITICAL and HIGH issues
2. Fix each issue while maintaining test coverage (≥90% services, ≥85% overall)
3. Re-run tests to ensure all pass
4. Document fixes made in implementation report
5. Request NEW code review (return to Code Reviewer Agent)
```

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Update Implementation Report** with review results
3. **Code is ready for merge** (pending human approval for medium-risk changes)
4. **Frontend implementation can proceed** (backend API contract verified)

**Success Criteria Met**:
- ✅ All 11 API endpoints implemented and verified
- ✅ docs/api-design.md updated with complete specifications
- ✅ Test coverage ≥ 90% services, ≥ 85% overall
- ✅ All critical business logic tested (fallback, validation, soft delete)
- ✅ Security scan clean (no CRITICAL/HIGH issues)
- ✅ Performance optimized (eager loading, no N+1 queries)

---

**Review Prompt End**
