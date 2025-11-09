# Code Review Prompt: F029-Part2 - Direct Share Links (Public Episode API & Player Metadata)

**Feature ID**: F029-Part2
**Design Document**: `docs/design/F029-Part2-Public-API-Metadata.md`
**Implementation Report**: `docs/reports/F029-Part2-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: Direct Share Links for Episodes - Part 2: Public Episode API & Player Metadata
**Design Document**: `docs/design/F029-Part2-Public-API-Metadata.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [ ] Design document: `docs/design/F029-Part2-Public-API-Metadata.md`
- [ ] Implementation report: `docs/reports/F029-Part2-implementation-report.md`
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/design/F029-Part1-Share-Links-Database.md` (Part 1 dependency)
- [ ] `docs/api-design.md` (verify public endpoints documented)

**Understand**:
- What was supposed to be implemented?
  - Create 3 public API endpoints for unauthenticated access
  - Create OpenGraphService for metadata generation
  - Configure CORS for iframe embedding
  - 85%+ test coverage (23+ tests)
- What was actually implemented (per implementation report)?
- What are the critical verification points?
  - Part 1 MUST be complete (share_token field exists)
  - Public endpoints work without authentication
  - Metadata includes Open Graph and Twitter Card tags
  - HTML entities escaped (XSS prevention)
  - View count increments atomically
  - Metadata requests don't increment view count
- What are the acceptance criteria?
  - All tests pass with 85%+ coverage
  - docs/api-design.md updated
  - No security vulnerabilities (XSS, bandit scan clean)

---

### 2. Review Process

You will review the code in **6 stages**, each with specific checklists and verification steps:

```
Stage 1: Part 1 Dependency Verification ⚠️ CRITICAL
Stage 2: API Endpoint Alignment ⚠️ CRITICAL
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security Review ⚠️ HIGH
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review 📊 MEDIUM
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels
4. Make PASS/FAIL determination

---

## Stage 1: Part 1 Dependency Verification ⚠️ CRITICAL

### 1.1 Verify Part 1 Completion

**Question**: Does Part 2 depend on Part 1?

- [x] **YES** - Part 2 requires Part 1 schema changes → Verify Part 1 complete

**Part 1 Requirements**:
- Share link fields in episodes table (share_token, share_enabled, etc.)
- ShareLinkService methods (get_episode_by_share_token, track_share_view)

**Commands to Run**:
```bash
# Check if Part 1 migration applied
cd backend
alembic current

# Verify episodes table has share link fields
psql -U postgres -d podforger -c "\d episodes" | grep "share_"

# Check ShareLinkService exists
ls -la backend/app/services/share_link_service.py
```

**Checklist**:
- [ ] Part 1 Alembic migration applied (alembic current shows f029_part1_share_links or later)
- [ ] episodes table has share_token column
- [ ] episodes table has share_enabled column
- [ ] episodes table has share_view_count column
- [ ] ShareLinkService exists: `backend/app/services/share_link_service.py`
- [ ] ShareLinkService has `get_episode_by_share_token()` method
- [ ] ShareLinkService has `track_share_view()` method

**Critical Issues** (FAIL if any found):
- ❌ **Part 1 migration NOT applied (missing share_token field)**
- ❌ **ShareLinkService does not exist**
- ❌ **ShareLinkService missing required methods**

---

### 1.2 Database Schema Verification (No Changes Expected)

**Question**: Does Part 2 modify the database schema?

- [x] **NO** - Part 2 uses Part 1 schema → Skip database changes verification

**Checklist**:
- [ ] No new Alembic migrations created for Part 2
- [ ] docs/db_datamodel.md NOT modified in Part 2 (only modified in Part 1)

**Critical Issues** (FAIL if any found):
- ❌ **Unexpected database migration created in Part 2**

---

### Stage 1 Summary

**Part 1 Dependency Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Check If API Changes Were Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [x] **YES** - API changes expected → Proceed with verification below

**Expected Endpoints** (from design doc):
1. `GET /api/v1/public/episodes/share/{share_token}` - Get shared episode
2. `GET /api/v1/public/episodes/share/{share_token}/metadata` - Get OG/Twitter metadata
3. `GET /api/v1/public/episodes/share/{share_token}/audio` - Stream audio file

---

### 2.2 Extract Backend Endpoints

**Commands to Run**:
```bash
# Find all backend public share endpoints
cd backend
rg "@router\.get.*public.*episodes.*share" app/api/v1/public/ -A 2

# Get detailed endpoint info
rg "async def.*(shared_episode|share_metadata|shared_audio)" app/api/v1/public/episodes.py -A 5
```

**Document All Endpoints**:
Create a table of all backend public share endpoints:

| Method | Backend URL | File Location | Auth Required |
|--------|-------------|---------------|---------------|
| GET | /api/v1/public/episodes/share/{share_token} | app/api/v1/public/episodes.py:XXX | NO (public) |
| GET | /api/v1/public/episodes/share/{share_token}/metadata | app/api/v1/public/episodes.py:XXX | NO (public) |
| GET | /api/v1/public/episodes/share/{share_token}/audio | app/api/v1/public/episodes.py:XXX | NO (public) |

**Checklist**:
- [ ] All 3 endpoints exist in backend
- [ ] Endpoints use correct HTTP method (GET for all)
- [ ] Endpoints use consistent path parameter: `{share_token}`
- [ ] All endpoints are PUBLIC (no Depends(get_current_user))
- [ ] All endpoints have proper response schemas
- [ ] Endpoints are in `app/api/v1/public/` directory (not in authenticated endpoints)

**Critical Issues** (FAIL if any found):
- ❌ **Missing endpoint (expected 3, found fewer)**
- ❌ **Wrong HTTP method (e.g., POST instead of GET)**
- ❌ **Inconsistent path parameter (e.g., {token} instead of {share_token})**
- ❌ **Endpoints require authentication (should be public)**
- ❌ **Endpoints in wrong directory (in authenticated API, not public)**

---

### 2.3 API Documentation Verification

**Commands to Run**:
```bash
# Check if api-design.md was updated
git diff docs/api-design.md

# Search for new endpoints in docs
rg "GET.*public.*episodes.*share|Public Episode Sharing" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified (in git diff)
- [ ] All 3 new endpoints documented in `docs/api-design.md`
- [ ] Section titled "Public Episode Sharing (F029-Part2)" exists
- [ ] Endpoint documentation includes:
  - HTTP method and URL (GET /api/v1/public/episodes/share/{share_token})
  - Authentication requirements (None - public endpoint)
  - Path parameters ({share_token})
  - Response schema with examples (200 OK)
  - Error responses (404, 429)
  - Business logic description
- [ ] Request/response schemas match actual implementation
- [ ] Metadata endpoint documented with OG and Twitter Card examples
- [ ] Audio endpoint documented with Content-Type and range request support

**Critical Issues** (FAIL if any found):
- ❌ **New endpoints exist but NOT documented in `docs/api-design.md`**
- ❌ **Documentation doesn't match actual implementation (status codes differ)**
- ❌ **Missing error response documentation**

---

### 2.4 Request/Response Schema Validation

**Manual Review**:
For each endpoint, compare:
1. Design doc specified schema (Section 3.1)
2. Backend Pydantic schema (PublicEpisodeResponse, ShareMetadataResponse in public_episode_sharing.py)
3. API documentation (docs/api-design.md examples)

**Checklist**:
- [ ] Backend PublicEpisodeResponse schema matches design doc
- [ ] PublicEpisodeResponse includes all required fields:
  - episode_id (int)
  - title (str)
  - description (str)
  - podcast (PublicPodcastInfo)
  - audio_file_url (str)
  - duration_seconds (int)
  - published_at (datetime)
  - casters (List[PublicCasterInfo])
  - share_view_count (int)
  - share_created_at (datetime)
- [ ] ShareMetadataResponse includes all required fields:
  - open_graph (dict[str, str])
  - twitter_card (dict[str, str])
  - canonical_url (str)
- [ ] docs/api-design.md examples match actual schemas
- [ ] Required vs optional fields consistent everywhere

**High Issues** (should fix):
- 🟠 **Backend schema doesn't match design doc (missing fields)**
- 🟠 **API docs examples don't match actual schemas**

---

### 2.5 CORS Configuration Verification

**Commands to Run**:
```bash
# Check CORS configuration
cat backend/app/core/cors.py

# Check for CORS middleware
rg "CORSMiddleware|allow_origins" backend/app/main.py backend/app/core/cors.py
```

**Checklist**:
- [ ] CORS configured to allow public access to /api/v1/public/episodes/share/*
- [ ] CORS allows GET requests from all origins (allow_origins includes "*" or is permissive)
- [ ] CORS headers set appropriately (Access-Control-Allow-Origin, etc.)
- [ ] Iframe embedding allowed (no X-Frame-Options restriction for public endpoints)

**High Issues** (should fix):
- 🟠 **CORS not configured for public endpoints (iframe embedding won't work)**
- 🟠 **CORS too restrictive (blocks legitimate access)**

---

### Stage 2 Summary

**API Alignment Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for Part 2
find backend/tests -name "*opengraph*.py"
find backend/tests -name "*public_episode*.py"

# Count test cases
pytest --collect-only backend/tests/unit/services/test_opengraph_service.py backend/tests/integration/api/test_public_episode_sharing_api.py | grep "test_"
```

**Checklist**:
- [ ] Unit test file exists: `backend/tests/unit/services/test_opengraph_service.py`
- [ ] Integration test file exists: `backend/tests/integration/api/test_public_episode_sharing_api.py`
- [ ] Unit tests exist for OpenGraphService (expected 8+ tests)
- [ ] Integration tests exist for public API endpoints (expected 15+ tests)
- [ ] Tests cover main functionality (get episode, metadata, audio streaming)
- [ ] Tests cover error cases (invalid token, disabled share)
- [ ] Tests cover edge cases (metadata doesn't increment views, concurrent access)
- [ ] Tests verify NO authentication required

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for OpenGraphService**
- ❌ **No integration tests for public API endpoints**
- ❌ **Tests only cover happy path, no error cases**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all Part 2 tests
cd backend
pytest tests/unit/services/test_opengraph_service.py tests/integration/api/test_public_episode_sharing_api.py -v

# Check for skipped tests
pytest tests/unit/services/test_opengraph_service.py tests/integration/api/test_public_episode_sharing_api.py -v | grep "SKIPPED"

# Check for test failures
pytest tests/unit/services/test_opengraph_service.py tests/integration/api/test_public_episode_sharing_api.py -v | grep "FAILED"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified)
- [ ] No test failures
- [ ] Tests execute quickly (< 10 seconds total)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis
cd backend
pytest --cov=app/services/opengraph_service --cov=app/api/v1/public --cov-report=term-missing --cov-report=html

# Check overall coverage percentage
pytest --cov=app/services/opengraph_service --cov=app/api/v1/public --cov-report=term | grep "TOTAL"
```

**Checklist**:
- [ ] Overall test coverage ≥ 85%
- [ ] OpenGraphService coverage ≥ 85%
- [ ] Public episode API endpoints coverage ≥ 85%
- [ ] Critical paths covered (get episode, metadata generation, audio streaming)
- [ ] Error handling covered (all exceptions tested)
- [ ] Edge cases covered (metadata doesn't increment views, disabled shares return 404)

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Critical code paths not tested (e.g., metadata generation)**

**Coverage Analysis**:
- Overall Coverage: XX%
- OpenGraphService Coverage: XX%
- Public Episode API Coverage: XX%
- Uncovered Lines: [List files with uncovered lines]

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names (`test_get_shared_episode_success`)
- [ ] Tests cover happy path AND error cases
- [ ] Mocks used appropriately (no real external dependencies)
- [ ] Test fixtures used correctly (sample_episode_with_share)

**Expected Unit Tests** (from design doc):
1. test_generate_og_tags_success
2. test_generate_og_tags_includes_audio
3. test_generate_twitter_card_tags_success
4. test_generate_twitter_card_includes_image
5. test_og_tags_truncate_long_description
6. test_twitter_card_truncate_long_description
7. test_og_tags_escape_html_entities
8. test_twitter_card_uses_site_twitter_handle

**Expected Integration Tests** (from design doc):
1. test_get_shared_episode_success
2. test_get_shared_episode_not_found_invalid_token
3. test_get_shared_episode_not_found_disabled_share
4. test_get_shared_episode_no_authentication_required
5. test_get_shared_episode_increments_view_count_atomically
6. test_get_shared_episode_updates_last_accessed
7. test_get_share_metadata_success
8. test_get_share_metadata_includes_og_tags
9. test_get_share_metadata_includes_twitter_card
10. test_get_share_metadata_not_found_invalid_token
11. test_get_share_metadata_does_not_increment_view_count
12. test_stream_shared_episode_audio_success
13. test_stream_shared_episode_audio_not_found_invalid_token
14. test_stream_shared_episode_audio_supports_range_requests
15. test_public_endpoints_respect_rate_limiting

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern**
- 🟡 **Test names not descriptive**
- 🟡 **Tests not isolated (order-dependent)**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: XX%

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd backend
bandit -r app/services/opengraph_service.py app/api/v1/public/ -f json -o bandit_report.json

# Show high/critical issues only
bandit -r app/services/opengraph_service.py app/api/v1/public/ -ll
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

### 4.2 XSS Prevention (HTML Entity Escaping)

**Manual Review**: Check metadata generation for XSS vulnerabilities

**Commands to Run**:
```bash
# Search for HTML escaping
rg "escape|html\.escape" backend/app/services/opengraph_service.py

# Search for unescaped user input in metadata
rg "episode\.title|episode\.description" backend/app/services/opengraph_service.py
```

**Checklist**:
- [ ] HTML entities escaped in Open Graph tags (og:title, og:description)
- [ ] HTML entities escaped in Twitter Card tags (twitter:title, twitter:description)
- [ ] `html.escape()` or equivalent used for user-generated content
- [ ] No raw user input inserted into metadata without escaping
- [ ] Truncated descriptions still have escaped HTML entities

**Critical Issues** (FAIL if any found):
- ❌ **XSS vulnerability: User input not escaped in metadata**
- ❌ **HTML entities not escaped in og:title or twitter:title**

**High Issues** (should fix):
- 🟠 **Partial HTML escaping (some fields escaped, others not)**

**Example Secure Code**:
```python
from html import escape

def _escape_html_entities(text: str) -> str:
    return escape(text, quote=True)

# Usage
"og:title": self._escape_html_entities(episode.title)
```

---

### 4.3 SQL Injection Prevention

**Manual Review**: Check database queries

**Commands to Run**:
```bash
# Search for string interpolation in SQL
rg "f\".*SELECT|INSERT|UPDATE|DELETE" backend/app/services/opengraph_service.py backend/app/api/v1/public/

# Search for direct SQL execution
rg "execute\(f\"" backend/app/services/opengraph_service.py backend/app/api/v1/public/
```

**Checklist**:
- [ ] All queries use SQLAlchemy ORM (parameterized) via ShareLinkService
- [ ] No string interpolation in SQL (`f"SELECT * FROM {table}"`)
- [ ] ORM used correctly (get, query, update)
- [ ] No raw SQL execution without parameters

**Critical Issues** (FAIL if any found):
- ❌ **SQL injection vulnerability found**
- ❌ **String interpolation used in SQL queries**

---

### 4.4 Share Token Validation

**Manual Review**: Check token validation

**Commands to Run**:
```bash
# Check for UUID4 validation
rg "UUID4_PATTERN|validate_share_token" backend/app/api/v1/public/episodes.py

# Check token validation logic
rg "share_token.*UUID|uuid\.UUID" backend/app/api/v1/public/episodes.py
```

**Checklist**:
- [ ] Share token validated as UUID4 format
- [ ] Invalid tokens return 404 (not detailed error)
- [ ] Disabled shares (share_enabled=FALSE) return 404 (not 403 - avoid leaking info)
- [ ] Token validation regex correct (matches UUID4 format)

**High Issues** (should fix):
- 🟠 **Token validation error leaks information (e.g., "token exists but disabled")**
- 🟠 **No token format validation (accepts any string)**

**Example Secure Code**:
```python
import re
from fastapi import HTTPException

UUID4_PATTERN = re.compile(
    r'^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$',
    re.IGNORECASE
)

def validate_share_token(share_token: str) -> str:
    if not UUID4_PATTERN.match(share_token):
        raise HTTPException(404, "Invalid share token format")
    return share_token
```

---

### 4.5 Public Endpoint Security

**Manual Review**: Check public endpoints don't require authentication

**Checklist**:
- [ ] Public endpoints do NOT use Depends(get_current_user)
- [ ] Public endpoints are accessible without JWT token
- [ ] Public endpoints don't leak sensitive information (only share-enabled episodes)
- [ ] Disabled shares return 404 (not 403)
- [ ] Rate limiting configured (if F022 implemented)

**High Issues** (should fix):
- 🟠 **Public endpoints require authentication (should be public)**
- 🟠 **Error messages leak information about episode existence**

---

### 4.6 Audio File Security

**Manual Review**: Check audio streaming security

**Commands to Run**:
```bash
# Check audio file path handling
rg "audio_file_path|FileResponse" backend/app/api/v1/public/episodes.py
```

**Checklist**:
- [ ] Audio file path validated (no directory traversal)
- [ ] Audio file existence checked before streaming
- [ ] No arbitrary file access (only episode audio files)
- [ ] Range requests supported securely (HTTP 206 Partial Content)

**Critical Issues** (FAIL if any found):
- ❌ **Directory traversal vulnerability (arbitrary file access)**

**High Issues** (should fix):
- 🟠 **No file existence check (500 error if file missing)**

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
# Run Ruff linter
cd backend
ruff check app/services/opengraph_service.py app/api/v1/public/episodes.py app/schemas/public_episode_sharing.py

# Run MyPy type checker
mypy app/services/opengraph_service.py app/api/v1/public/episodes.py app/schemas/public_episode_sharing.py
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all functions

**Medium Issues** (can defer):
- 🟡 **Linting errors found**
- 🟡 **Type hints missing**

---

### 5.2 Code Structure

**Manual Review**: Examine code organization

**Checklist**:
- [ ] OpenGraphService is well-organized (all metadata methods related)
- [ ] Functions are small and focused (< 50 lines ideally)
- [ ] No code duplication
- [ ] Proper separation of concerns (Service layer has metadata logic, API layer has routing)
- [ ] Clear naming conventions followed (snake_case for functions)
- [ ] Helper methods extracted where appropriate (_escape_html_entities, _truncate_description)

**Medium Issues** (can defer):
- 🟡 **Code duplication found (e.g., token validation duplicated)**
- 🟡 **Functions too long (> 100 lines)**
- 🟡 **Poor separation of concerns (metadata generation in API layer)**

---

### 5.3 Documentation

**Manual Review**: Check code comments and docstrings

**Checklist**:
- [ ] All public functions have docstrings (Google-style)
- [ ] Docstrings include Args, Returns, Raises sections
- [ ] Complex logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments in production code

**Medium Issues** (can defer):
- 🟡 **Missing docstrings**
- 🟡 **Commented-out code found**
- 🟡 **TODO comments in production code**

---

### 5.4 Logging

**Manual Review**: Check logging usage

**Commands to Run**:
```bash
# Check for structlog usage
rg "structlog\.get_logger|logger\.(info|warning|error)" backend/app/services/opengraph_service.py backend/app/api/v1/public/
```

**Checklist**:
- [ ] Logging uses structlog (not print statements)
- [ ] Important operations logged (public episode access, metadata generation)
- [ ] Errors logged with context
- [ ] No sensitive data in logs (no full share tokens in logs)

**Medium Issues** (can defer):
- 🟡 **Print statements used instead of logger**
- 🟡 **Missing logging for important operations**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Database Query Analysis

**Manual Review**: Examine database queries

**Commands to Run**:
```bash
# Find database queries (via ShareLinkService)
rg "ShareLinkService|get_episode_by_share_token|track_share_view" backend/app/api/v1/public/episodes.py -A 3
```

**Checklist**:
- [ ] No N+1 queries (episode fetched with podcast and casters in single query via ShareLinkService)
- [ ] Indexes used (idx_episodes_share_token from Part 1)
- [ ] Atomic update for view count (via ShareLinkService.track_share_view)
- [ ] Metadata requests do NOT increment view count (no track_share_view call)

**High Issues** (should fix):
- 🟠 **N+1 query detected (fetching episode then podcast separately)**
- 🟠 **Metadata endpoint incorrectly increments view count**

**Medium Issues** (can defer):
- 🟡 **Query could be optimized (use selectinload for eager loading)**

---

### 6.2 Metadata Generation Performance

**Manual Review**: Check metadata generation efficiency

**Checklist**:
- [ ] Metadata generation is fast (< 50ms as per design doc)
- [ ] No unnecessary computations (descriptions truncated efficiently)
- [ ] HTML escaping efficient (using built-in html.escape)
- [ ] No external API calls during metadata generation

**Medium Issues** (can defer):
- 🟡 **Metadata generation could be cached (Redis)**

---

### 6.3 API Response Time

**Question**: Can you test API response times locally?

**If YES**:
```bash
# Use curl to measure response time
time curl "http://localhost:8000/api/v1/public/episodes/share/<token>"
```

**Checklist**:
- [ ] API responses < 300ms (p95 target from design doc)
- [ ] Metadata generation < 50ms
- [ ] No obvious performance bottlenecks

**Medium Issues** (can defer):
- 🟡 **API response time > 500ms**

---

### 6.4 Audio Streaming Performance

**Manual Review**: Check audio streaming implementation

**Checklist**:
- [ ] Audio streaming uses FileResponse (efficient)
- [ ] Range requests supported (HTTP 206 Partial Content for seeking)
- [ ] Appropriate headers set (Content-Type, Accept-Ranges, Cache-Control)
- [ ] Cache-Control header set (public, max-age=3600 as per design doc)

**Medium Issues** (can defer):
- 🟡 **No caching headers (inefficient for repeated access)**
- 🟡 **No range request support (seeking won't work)**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Final Review Decision

### Review Summary

**Stage 1: Part 1 Dependency**: [ ] PASS  [ ] FAIL

**Stage 2: API Alignment**: [ ] PASS  [ ] FAIL

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description]
2. [Issue description]

**HIGH Issues** (should fix before merge):
1. [Issue description]
2. [Issue description]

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

**Justification**: [Explain why PASS or FAIL]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F029-Part2-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Recommendations for next steps
- Verification commands used
- Test coverage results
- Security scan results
- XSS prevention verification (HTML entity escaping)
- CORS configuration verification

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent
3. **Re-run Code Review** after fixes are applied

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Code is ready for merge** (pending human approval if needed)
3. **Part 3 can now begin** (depends on Part 2 completion)

---

**Review Prompt End**
