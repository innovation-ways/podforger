# Code Review Prompt: F030-Part1 - Backend Download API

**Feature**: Backend Download API - Episode Offline Download
**Design Document**: `docs/design/F030-Part1-Backend-Download-API.md`
**Implementation Report**: `docs/reports/F030-Part1-implementation-report.md`
**Assigned To**: AI Code Reviewer Agent
**Review Type**: Comprehensive

---

## Instructions for AI Code Reviewer Agent

You are reviewing the implementation of the backend download API. Follow the systematic review process defined in `docs/AI_DEVELOPMENT_GUIDELINE.md`.

### Review Objectives

1. **Verify TDD compliance** (tests written before implementation)
2. **Check completeness** (no TODOs, placeholders, or stub functions)
3. **Validate security** (authorization, path traversal prevention, rate limiting)
4. **Assess test coverage** (≥ 85% required)
5. **Check pain point mitigations** (database migration, API alignment, seed data)
6. **Verify definition of done** (all criteria met)

---

## Review Stages

### Stage 1: Critical Verification Checklists ⚠️

These checklists address PodForger's **recurring pain points** and must be verified first.

#### 1.1 Database Migration Verification

**Triggered**: Code modifies database schema (adds `download_count` column)

- [ ] **Migration File Exists**
  - File: `backend/alembic/versions/2025_11_09_add_download_count_to_episodes.py`
  - Migration has descriptive name
  - `upgrade()` function adds `download_count` column
  - `downgrade()` function removes column (for rollback)

- [ ] **Migration Tested**
  - Run: `alembic upgrade head` (no errors)
  - Run: `alembic downgrade -1` (successful rollback)
  - Verify `episodes` table has `download_count` column after upgrade

- [ ] **docs/db_datamodel.md Updated**
  - `episodes` table documentation includes `download_count` column
  - Column type: INTEGER, nullable: NO, default: 0
  - Description present: "Number of times episode audio downloaded"

**Auto-Fail Criteria**:
- ❌ Migration exists but `docs/db_datamodel.md` not updated → **CRITICAL FAIL**
- ❌ Migration missing `downgrade()` function → **CRITICAL FAIL**

---

#### 1.2 API Endpoint Alignment Verification

**Triggered**: New API endpoint added

- [ ] **Extract Backend Endpoint**
  - Search `backend/app/api/v1/episodes.py` for: `@router.get`, `@router.post`
  - Confirm endpoint exists: `GET /api/v1/episodes/{episode_id}/download`

- [ ] **Verify docs/api-design.md Updated**
  - Endpoint documented in API design
  - Request parameters documented (episode_id, inline)
  - Response schemas documented (200, 401, 403, 404, 429)
  - Authorization requirements documented
  - Rate limiting rules documented
  - Example curl commands provided

- [ ] **OpenAPI Schema Validation**
  - FastAPI auto-generates OpenAPI spec at `/docs`
  - Response models match Pydantic schemas
  - Status codes match documented responses

**Auto-Fail Criteria**:
- ❌ Endpoint not documented in `docs/api-design.md` → **CRITICAL FAIL**
- ❌ Request/response schemas don't match implementation → **CRITICAL FAIL**

---

#### 1.3 Security Verification ⚠️ CRITICAL

**Triggered**: ALWAYS (security checks mandatory)

- [ ] **Authorization Checks Implemented**
  - Public podcasts: Anyone can download (no auth required)
  - Private podcasts: Only owner can download (user_id match)
  - Verified in `EpisodeAuthorizationService.can_download_episode()`
  - Tests present: `test_download_private_podcast_episode_as_non_owner_returns_403`

- [ ] **Path Traversal Prevention**
  - File paths NEVER constructed from user input
  - Always query database for `audio_file_path`
  - File path validated (must start with `/output/` or `s3://`)
  - Test present: `test_download_rejects_path_traversal_attempt`

- [ ] **Rate Limiting Implemented**
  - Free tier: 50 downloads/day (enforced)
  - Pro tier: 200 downloads/day (enforced)
  - Admin: unlimited (bypassed)
  - Redis-backed rate limiter used
  - Test present: `test_download_exceeding_rate_limit_returns_429`

- [ ] **Input Validation**
  - `episode_id` validated (integer, > 0)
  - `inline` parameter validated (boolean)
  - SQL injection prevented (parameterized queries)

**Auto-Fail Criteria**:
- ❌ Authorization bypass possible → **CRITICAL FAIL**
- ❌ Path traversal vulnerability → **CRITICAL FAIL**
- ❌ Rate limiting not enforced → **HIGH FAIL**
- ❌ No security tests → **HIGH FAIL**

---

#### 1.4 TDD Compliance Verification ⚠️ CRITICAL

**Triggered**: ALWAYS

- [ ] **Tests Written Before Implementation**
  - Check git commit history (if available)
  - Test coverage comprehensive (indicates TDD discipline)
  - Test structure follows AAA pattern (Arrange-Act-Assert)

- [ ] **Test Coverage ≥ 85%**
  - Run: `pytest --cov=backend --cov-report=term-missing`
  - Overall coverage ≥ 85%
  - No critical paths untested
  - All error handling tested
  - All edge cases tested

- [ ] **All Tests Pass**
  - Run: `pytest backend/tests/`
  - 100% pass rate
  - No skipped tests (unless explicitly justified)
  - No flaky tests

**Auto-Fail Criteria**:
- ❌ Test coverage < 85% → **CRITICAL FAIL**
- ❌ Any tests failing → **CRITICAL FAIL**
- ❌ Critical code paths not tested → **CRITICAL FAIL**

---

### Stage 2: Code Quality Review

#### 2.1 Implementation Completeness

- [ ] **No TODOs**
  - Search codebase for `# TODO`, `// TODO`
  - All TODOs resolved or removed
  - No placeholder comments

- [ ] **No Stub Functions**
  - Search for `raise NotImplementedError`
  - Search for `pass` with no implementation
  - All functions fully implemented

- [ ] **No Hardcoded Values**
  - Rate limits configured via environment variables
  - File paths not hardcoded
  - No magic numbers

#### 2.2 Code Structure

- [ ] **Services Properly Separated**
  - `EpisodeAuthorizationService` handles authorization logic
  - `AudioFileService` handles file serving logic
  - Clear separation of concerns

- [ ] **Error Handling Complete**
  - All error cases handled (401, 403, 404, 429, 500)
  - Error messages clear and actionable
  - HTTP status codes correct

- [ ] **Async/Await Properly Used**
  - Database queries use `await`
  - File operations use `async` where appropriate
  - No blocking I/O

#### 2.3 Type Safety

- [ ] **Type Hints Present**
  - All function parameters have type hints
  - Return types specified
  - Optional types used correctly (`Optional[User]`)

- [ ] **Pydantic Schemas Used**
  - Request validation uses Pydantic models
  - Response models defined (if applicable)

- [ ] **Mypy Passes**
  - Run: `mypy backend/`
  - No type errors

---

### Stage 3: Test Quality Review

#### 3.1 Unit Tests (backend/tests/unit/)

**File**: `backend/tests/unit/api/test_episode_download.py`

- [ ] **Authorization Tests** (minimum 4):
  - Public podcast without auth succeeds
  - Private podcast without auth returns 401
  - Private podcast as owner succeeds
  - Private podcast as non-owner returns 403

- [ ] **File Existence Tests** (minimum 3):
  - Episode without audio_file_path returns 404
  - Episode with missing file returns 404
  - Pending episode returns 400

- [ ] **Response Headers Tests** (minimum 4):
  - Content-Type: audio/mpeg
  - Content-Disposition: attachment
  - Content-Disposition: inline (when inline=true)
  - Cache-Control present

- [ ] **Download Count Tests** (minimum 2):
  - Download increments count
  - Failed download doesn't increment count

- [ ] **Rate Limiting Tests** (minimum 2):
  - Free tier limit enforced (50/day)
  - Exceeding limit returns 429

**File**: `backend/tests/unit/services/test_episode_authorization_service.py`

- [ ] **Authorization Service Tests** (minimum 4):
  - Public podcast returns true
  - Private podcast as owner returns true
  - Private podcast as non-owner returns false
  - Nonexistent episode returns false

**File**: `backend/tests/unit/services/test_audio_file_service.py`

- [ ] **File Service Tests** (minimum 6):
  - Get file path returns correct path
  - Get file path returns None for missing episode
  - Serve file returns FileResponse
  - Inline parameter sets correct disposition
  - Increment download count works
  - Path traversal validation rejects malicious paths

#### 3.2 Integration Tests (backend/tests/integration/)

**File**: `backend/tests/integration/test_episode_download_flow.py`

- [ ] **End-to-End Flow Tests** (minimum 5):
  - Complete download flow authenticated user
  - Complete download flow public podcast
  - Download after episode generation completes
  - Downloaded file content matches original
  - File size matches Content-Length header

#### 3.3 Security Tests (backend/tests/security/)

**File**: `backend/tests/security/test_download_security.py`

- [ ] **Security Tests** (minimum 4):
  - Path traversal attempts rejected
  - Only files in /output/ directory served
  - Cannot access other users' private episodes
  - Rate limit enforced per-user not per-IP

---

### Stage 4: Performance Review

- [ ] **Endpoint Response Time**
  - Initial response (headers + first bytes) < 500ms
  - File serving uses efficient method (nginx X-Accel-Redirect or FileResponse)

- [ ] **Database Query Optimization**
  - Authorization check uses single query
  - No N+1 queries
  - Appropriate indexes used (episode_id, podcast_id)

- [ ] **Rate Limiter Performance**
  - Redis operations efficient
  - Rate limit check adds < 5ms overhead

---

### Stage 5: Documentation Review

- [ ] **API Documentation Updated**
  - `docs/api-design.md` has download endpoint section
  - Request/response examples provided
  - Error responses documented
  - Rate limiting rules documented

- [ ] **Database Documentation Updated**
  - `docs/db_datamodel.md` includes `download_count` column
  - Column type, nullable, default documented
  - Description clear

- [ ] **Architecture Documentation Updated** (if applicable)
  - `docs/architecture.md` mentions file serving strategy
  - CDN integration documented (if implemented)

- [ ] **Code Comments**
  - Complex logic has explanatory comments
  - Security-critical sections commented
  - No redundant comments

---

### Stage 6: Observability Review

- [ ] **Structured Logging**
  - Download success logged with episode_id, user_id, file_size
  - Unauthorized attempts logged
  - Rate limit violations logged
  - File not found errors logged

- [ ] **Audit Logging** (optional)
  - Download events written to `audit_logs` table or structured logs
  - Include user_id, episode_id, IP, timestamp

- [ ] **Metrics** (optional for MVP)
  - Prometheus metrics defined (if implemented)
  - Download count, errors, bytes served tracked

---

### Stage 7: Definition of Done Verification

#### Code Quality ✅
- [ ] TDD followed (tests before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85%
- [ ] No linting errors (`ruff check`)
- [ ] No type errors (`mypy`)
- [ ] No security vulnerabilities (authorization checks, path traversal prevention)

#### Documentation ✅
- [ ] Design document exists: `docs/design/F030-Part1-Backend-Download-API.md`
- [ ] API changes documented: `docs/api-design.md`
- [ ] DB changes documented: `docs/db_datamodel.md`
- [ ] Implementation report generated: `docs/reports/F030-Part1-implementation-report.md`

#### Database (if applicable) ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback (downgrade) tested
- [ ] `docs/db_datamodel.md` updated
- [ ] Test database schema updated

#### Security ✅
- [ ] Authorization checks implemented
- [ ] Path traversal prevented
- [ ] Rate limiting enforced
- [ ] Input validation complete
- [ ] Audit logging present

#### Implementation ✅
- [ ] No TODOs in code
- [ ] No placeholder functions
- [ ] No stub implementations
- [ ] All error handling complete
- [ ] All edge cases handled

---

## Severity Level Definitions

### CRITICAL 🔴 (Must Fix Before Merge)

Issues that BLOCK merge:

- Security vulnerabilities (path traversal, authorization bypass, SQL injection)
- Missing database migration or migration not tested
- Test coverage < 85%
- Any tests failing
- API endpoint not documented in `docs/api-design.md`
- Critical code paths not tested

**Pass Criteria**: ZERO CRITICAL issues

---

### HIGH 🟠 (Should Fix Before Merge)

Issues that SHOULD be fixed:

- Missing documentation (`docs/db_datamodel.md` not updated)
- Missing security tests
- Performance issues (response time > 1 second)
- Error handling gaps (generic error messages)
- Rate limiting not enforced

**Pass Criteria**: ZERO HIGH issues (or all documented and approved)

---

### MEDIUM 🟡 (Should Fix, Can Defer)

Issues that can be deferred to follow-up:

- Code style inconsistencies (linting warnings)
- Suboptimal patterns (code duplication)
- Missing edge case tests
- Documentation clarity issues

**Pass Criteria**: Acknowledged and tracked (issue created)

---

### LOW ⚪ (Nice to Have)

Suggestions, not requirements:

- Variable naming suggestions
- Refactoring opportunities
- Alternative approaches

**Pass Criteria**: No action required

---

## Review Decision Matrix

### PASS ✅

Criteria for PASS:
- ✅ ZERO CRITICAL issues
- ✅ ZERO HIGH issues
- ✅ All checklists complete
- ✅ Test coverage ≥ 85%
- ✅ All tests passing
- ✅ Documentation complete
- ✅ Security validated

**Action**: Approve for merge

---

### FAIL ❌

Criteria for FAIL:
- ❌ ANY CRITICAL issues
- ❌ Unresolved HIGH issues
- ❌ Test coverage < 85%
- ❌ Tests failing
- ❌ Documentation incomplete
- ❌ Security issues present

**Action**: Create detailed issue list, send to AI Fixer Agent

---

## Code Review Report Template

Generate report in `docs/reports/F030-Part1-code-review-report.md`:

```markdown
# Code Review Report: F030-Part1 - Backend Download API

**Reviewed By**: AI Code Reviewer Agent
**Date**: YYYY-MM-DD
**Decision**: PASS ✅ / FAIL ❌

## Summary

[Brief summary of review findings]

## Critical Verification Checklists

### Database Migration Verification
- [x] Migration file exists
- [x] Migration tested (upgrade/downgrade)
- [x] docs/db_datamodel.md updated

### API Endpoint Alignment
- [x] Backend endpoint exists
- [x] docs/api-design.md updated
- [x] OpenAPI schema validated

### Security Verification
- [x] Authorization checks implemented
- [x] Path traversal prevention verified
- [x] Rate limiting enforced
- [x] Security tests present

### TDD Compliance
- [x] Test coverage: XX% (≥ 85% ✅)
- [x] All tests passing: YY/YY ✅

## Issues Found

### CRITICAL Issues (0)
None

### HIGH Issues (0)
None

### MEDIUM Issues (N)
1. [Code style] Variable naming could be more descriptive in audio_file_service.py:45

### LOW Issues (N)
1. [Suggestion] Consider adding metrics for download performance tracking

## Test Coverage Analysis

- Total tests: 42
- Unit tests: 33
- Integration tests: 5
- Security tests: 4
- Coverage: XX%
- Uncovered lines: [list if any]

## Performance Review

- Endpoint response time: < 500ms ✅
- Database queries optimized: ✅
- Rate limiter overhead: < 5ms ✅

## Documentation Review

- API documentation: ✅
- Database documentation: ✅
- Architecture documentation: ✅
- Code comments: ✅

## Definition of Done

[✅/❌] All criteria met

## Recommendation

**PASS ✅** - Implementation meets all requirements and quality standards. Approved for merge.

**OR**

**FAIL ❌** - Critical/High issues must be resolved before merge. See issues list above.

## Next Steps

- [If PASS] Merge to main branch
- [If FAIL] Send to AI Fixer Agent with detailed issue list
```

---

## Post-Review Actions

### If PASS ✅

1. Generate code review report (PASS status)
2. Notify developer implementation approved
3. Ready for merge to main branch

### If FAIL ❌

1. Generate detailed code review report (FAIL status)
2. Create issue list with severity levels
3. Send to AI Fixer Agent for remediation
4. Re-review after fixes applied

---

**Remember**: Be thorough but fair. The goal is high-quality, secure code that meets all requirements.
