# Code Review Prompt: F036-Part2 - RSS Feed Generation Service & API Endpoints

**Feature ID**: F036-Part2
**Design Document**: `docs/design/F036-Part2-RSS-Generation-API.md`
**Implementation Report**: `docs/reports/F036-Part2-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: RSS Feed Generation per Podcast - Part 2: RSS Generation Service & API Endpoints
**Design Document**: `docs/design/F036-Part2-RSS-Generation-API.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [ ] Design document: `docs/design/F036-Part2-RSS-Generation-API.md`
- [ ] Implementation report: `docs/reports/F036-Part2-implementation-report.md`
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/api-design.md` (API design reference)
- [ ] Part 1 design: `docs/design/F036-Part1-Database-RSS-Metadata.md`

**Understand**:
- What was supposed to be implemented?
- What was actually implemented (per implementation report)?
- What are the critical verification points?
- What are the acceptance criteria?

---

### 2. Review Process

You will review the code in **6 stages**, each with specific checklists and verification steps:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL (N/A for Part 2)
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

## Stage 1: Database Changes Verification ⚠️ CRITICAL

### 1.1 Check If Database Changes Were Expected

**Question**: Does the design document (Section 2) indicate database schema changes?

- [ ] **YES** - Database changes expected → Proceed with verification below
- [X] **NO** - No database changes expected → Skip to Stage 2

**Note**: Design doc Section 2 states "No new tables required" and "No table modifications required". Part 2 uses Part 1 schema.

---

### Stage 1 Summary

**Database Changes Review Result**: [X] N/A  [ ] PASS  [ ] FAIL

**Reason**: Part 2 has no database changes. Uses existing `podcast_rss_config` from Part 1.

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Check If API Changes Were Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [X] **YES** - API changes expected → Proceed with verification below
- [ ] **NO** - No API changes expected → Skip to Stage 3

**Expected Changes**:
- 4 new API endpoints (1 public, 3 authenticated)
- docs/api-design.md updated

---

### 2.2 Extract Backend Endpoints

**Commands to Run**:
```bash
# Find RSS feed endpoints
cd backend
grep -rn "@router\.(get|post|patch)" app/api/v1/rss_feeds.py

# Check endpoint details
cat app/api/v1/rss_feeds.py | grep -A 5 "@router"
```

**Document All Endpoints**:
Create a table of all backend endpoints:

| Method | Backend URL | File Location | Auth Required |
|--------|-------------|---------------|---------------|
| GET | /api/v1/public/podcasts/{podcast_id}/feed | app/api/v1/rss_feeds.py | No |
| GET | /api/v1/podcasts/{podcast_id}/rss-config | app/api/v1/rss_feeds.py | Yes |
| PATCH | /api/v1/podcasts/{podcast_id}/rss-config | app/api/v1/rss_feeds.py | Yes |
| POST | /api/v1/podcasts/{podcast_id}/rss-config/validate | app/api/v1/rss_feeds.py | Yes |

**Checklist**:
- [ ] All 4 endpoints implemented
- [ ] Public feed endpoint has NO authentication
- [ ] Other 3 endpoints require authentication
- [ ] All endpoints use correct HTTP methods
- [ ] Path parameters match design doc

**Critical Issues** (FAIL if any found):
- ❌ **Missing endpoint (< 4 endpoints implemented)**
- ❌ **Public endpoint requires authentication**
- ❌ **Authenticated endpoints don't check authorization**

---

### 2.3 Test Endpoint Responses

**Commands to Run**:
```bash
# Start server (in background)
cd backend
uvicorn app.main:app --reload &

# Test public feed endpoint
curl -I http://localhost:8000/api/v1/public/podcasts/1/feed

# Test authenticated endpoints (without auth - should fail)
curl -I http://localhost:8000/api/v1/podcasts/1/rss-config

# Test authenticated endpoints (with auth)
curl -H "Authorization: Bearer test-token" http://localhost:8000/api/v1/podcasts/1/rss-config
```

**Checklist**:
- [ ] Public feed endpoint returns 200 OK
- [ ] Public feed Content-Type is `application/rss+xml`
- [ ] Authenticated endpoints return 401 without token
- [ ] Authenticated endpoints return 200 with valid token
- [ ] ETag header present in public feed response
- [ ] Cache-Control header present in public feed response

**Critical Issues** (FAIL if any found):
- ❌ **Public endpoint doesn't work**
- ❌ **Authenticated endpoints don't require authentication**
- ❌ **Wrong Content-Type (not application/rss+xml)**

---

### 2.4 Validate RSS Feed XML

**Commands to Run**:
```bash
# Get RSS feed and validate XML syntax
curl http://localhost:8000/api/v1/public/podcasts/1/feed > feed.xml
xmllint --format feed.xml

# Check for required RSS 2.0 elements
grep -c "<rss version=\"2.0\"" feed.xml
grep -c "xmlns:itunes" feed.xml
grep -c "<channel>" feed.xml
grep -c "<item>" feed.xml
```

**Checklist**:
- [ ] XML is well-formed (xmllint succeeds)
- [ ] RSS version 2.0 declared
- [ ] iTunes namespace declared
- [ ] Required channel elements present (title, link, description, language)
- [ ] iTunes elements present (author, category, explicit, owner)
- [ ] Episode items present
- [ ] Enclosure elements have url, length, type
- [ ] Special characters properly escaped (`&` → `&amp;`, `<` → `&lt;`)

**Critical Issues** (FAIL if any found):
- ❌ **XML not well-formed (xmllint fails)**
- ❌ **Missing RSS 2.0 version declaration**
- ❌ **Missing iTunes namespace**
- ❌ **Special characters not escaped (XSS vulnerability)**

---

### 2.5 Test ETag Conditional GET

**Commands to Run**:
```bash
# Get feed and extract ETag
etag=$(curl -I http://localhost:8000/api/v1/public/podcasts/1/feed | grep -i etag | cut -d' ' -f2 | tr -d '\r\n')

echo "ETag: $etag"

# Test conditional GET
curl -I -H "If-None-Match: $etag" http://localhost:8000/api/v1/public/podcasts/1/feed
```

**Checklist**:
- [ ] First request returns 200 OK with ETag header
- [ ] ETag value is non-empty
- [ ] Conditional GET with matching ETag returns 304 Not Modified
- [ ] 304 response includes ETag header
- [ ] 304 response has no body

**High Issues** (should fix):
- 🟠 **ETag missing from response**
- 🟠 **Conditional GET doesn't work (returns 200 instead of 304)**

---

### 2.6 API Documentation Verification

**Commands to Run**:
```bash
# Check if api-design.md was updated
git diff docs/api-design.md

# Search for new endpoints in docs
grep -n "public/podcasts/{podcast_id}/feed" docs/api-design.md
grep -n "podcasts/{podcast_id}/rss-config" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified (in git diff)
- [ ] All 4 new endpoints documented in `docs/api-design.md`
- [ ] Endpoint documentation includes:
  - HTTP method and URL
  - Authentication requirements (Yes/No)
  - Authorization requirements (podcast owner)
  - Request schema with examples
  - Response schema with examples
  - Error responses (404, 403, 422)
- [ ] ETag caching behavior documented
- [ ] RSS XML structure documented

**Critical Issues** (FAIL if any found):
- ❌ **New endpoints exist but NOT documented in `docs/api-design.md`**
- ❌ **Documentation doesn't match actual implementation**
- ❌ **Missing authentication/authorization requirements in docs**

---

### 2.7 Request/Response Schema Validation

**Manual Review**:
For each endpoint, compare:
1. Design doc specified schema (Section 3)
2. Backend Pydantic schema (actual implementation)
3. API documentation (docs/api-design.md)

**Checklist**:
- [ ] Public feed returns XML (not JSON)
- [ ] GET /rss-config returns RSSConfigResponse schema
- [ ] PATCH /rss-config accepts RSSConfigUpdate schema
- [ ] POST /validate returns FeedValidationResponse schema
- [ ] Response field names use camelCase (podcastId, itunesAuthor, etc.)
- [ ] All required fields documented
- [ ] Optional fields marked as optional

**High Issues** (should fix):
- 🟠 **Response schema doesn't match design doc**
- 🟠 **Field naming inconsistent (snake_case vs camelCase)**
- 🟠 **API docs examples don't match actual schemas**

---

### Stage 2 Summary

**API Alignment Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

**Endpoints Verified**: ___ / 4

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for RSS feed feature
find backend/tests -name "*rss_feed*.py" -o -name "*rss_api*.py"

# Count test cases
pytest --collect-only backend/tests/ | grep -i "rss" | grep "test_"
```

**Expected Test Files**:
- `backend/tests/unit/services/test_rss_feed_generation_service.py` (25+ tests)
- `backend/tests/unit/api/test_rss_api.py` (20+ tests)
- `backend/tests/integration/test_rss_feed_integration.py` (8+ tests)

**Checklist**:
- [ ] All 3 test files exist
- [ ] Service tests exist (25+ tests)
- [ ] API tests exist (20+ tests)
- [ ] Integration tests exist (8+ tests)
- [ ] Tests cover RSS XML generation
- [ ] Tests cover all 4 endpoints
- [ ] Tests cover XML escaping
- [ ] Tests cover ETag generation
- [ ] Tests cover authorization checks
- [ ] Tests cover error cases

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for implemented code**
- ❌ **Missing test files (< 3 files created)**
- ❌ **No tests for XML escaping (security issue)**
- ❌ **No tests for authorization**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all RSS-related tests
cd backend
pytest -v tests/unit/services/test_rss_feed_generation_service.py
pytest -v tests/unit/api/test_rss_api.py
pytest -v tests/integration/test_rss_feed_integration.py

# Check for skipped tests
pytest -v | grep "SKIPPED"

# Check for test failures
pytest -v | grep "FAILED"
```

**Checklist**:
- [ ] All service tests pass (100% pass rate)
- [ ] All API tests pass (100% pass rate)
- [ ] All integration tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified)
- [ ] No test failures
- [ ] Tests execute in reasonable time (< 60 seconds total)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis for RSS components
cd backend
pytest --cov=backend/app/services/rss_feed_generation_service \
       --cov=backend/app/api/v1/rss_feeds \
       --cov-report=term-missing --cov-report=html

# Check overall coverage percentage
pytest --cov=backend/app/services/rss_feed_generation_service \
       --cov=backend/app/api/v1/rss_feeds \
       --cov-report=term | grep "TOTAL"
```

**Checklist**:
- [ ] Overall test coverage ≥ 85%
- [ ] Service coverage ≥ 85%
- [ ] API coverage ≥ 85%
- [ ] Critical paths covered (RSS generation, all endpoints)
- [ ] Error handling covered (all exceptions tested)
- [ ] XML escaping covered
- [ ] Authorization covered

**Coverage Analysis**:
Record coverage percentages:
- **Service Coverage**: ____%
- **API Coverage**: ____%
- **Overall Coverage**: ____%
- **Uncovered Lines**: [List files with uncovered lines]

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **XML escaping not tested**
- ❌ **Authorization not tested**

**High Issues** (should fix):
- 🟠 **Service coverage < 85%**
- 🟠 **Error handling not tested**

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Expected Test Cases** (from design doc Section 5.2):

**Service Tests** (25+):
- [ ] test_generate_rss_feed_with_complete_metadata
- [ ] test_generate_rss_feed_escapes_html_special_characters
- [ ] test_generate_rss_feed_includes_all_itunes_fields
- [ ] test_generate_rss_feed_includes_episode_items
- [ ] test_generate_rss_feed_sorts_episodes_by_publication_date_desc
- [ ] test_generate_rss_feed_raises_error_if_podcast_not_found
- [ ] test_generate_rss_feed_raises_error_if_rss_config_missing
- [ ] test_validate_feed_passes_with_complete_config
- [ ] test_validate_feed_fails_with_missing_required_fields
- [ ] test_generate_etag_for_feed
- [ ] test_generate_etag_changes_when_content_changes

**API Tests** (20+):
- [ ] test_get_public_feed_returns_xml
- [ ] test_get_public_feed_includes_etag_header
- [ ] test_get_public_feed_returns_304_when_etag_matches
- [ ] test_get_public_feed_returns_404_if_podcast_not_found
- [ ] test_get_rss_config_requires_authentication
- [ ] test_get_rss_config_returns_config
- [ ] test_get_rss_config_returns_403_if_not_owner
- [ ] test_update_rss_config_updates_fields
- [ ] test_update_rss_config_validates_email_format
- [ ] test_validate_feed_returns_validation_results

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names
- [ ] Tests cover happy path AND error cases
- [ ] Async tests use `@pytest.mark.asyncio` decorator
- [ ] XML validation tests exist (xmllint)

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern**
- 🟡 **Test names not descriptive**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: ____%

**Total Tests**: ___ (target: 53+)

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd backend
bandit -r app/services/rss_feed_generation_service.py app/api/v1/rss_feeds.py -ll
```

**Checklist**:
- [ ] Bandit scan executed
- [ ] No CRITICAL severity issues
- [ ] No HIGH severity issues

**Critical Issues** (FAIL if any found):
- ❌ **Bandit reports CRITICAL severity issues**

**High Issues** (should fix):
- 🟠 **Bandit reports HIGH severity issues**

---

### 4.2 XML Injection Prevention

**Manual Review**: Check XML generation

**Commands to Run**:
```bash
# Search for string concatenation in XML generation
grep -rn "f\"<" backend/app/services/rss_feed_generation_service.py

# Search for manual XML escaping
grep -rn "replace\|escape" backend/app/services/rss_feed_generation_service.py
```

**Checklist**:
- [ ] Uses ElementTree for XML generation (not string concat)
- [ ] User input properly escaped (ET handles automatically)
- [ ] No manual XML escaping (error-prone)
- [ ] Test exists for special characters (`<`, `>`, `&`, `"`, `'`)

**Expected Pattern** (GOOD):
```python
# Using ElementTree - SAFE
import xml.etree.ElementTree as ET
elem = ET.Element('title')
elem.text = user_input  # ET automatically escapes
```

**Forbidden Pattern** (BAD):
```python
# String concatenation - UNSAFE
xml = f"<title>{user_input}</title>"
```

**Critical Issues** (FAIL if any found):
- ❌ **XML injection vulnerability (string concatenation)**
- ❌ **Special characters not escaped**
- ❌ **No test for XML escaping**

---

### 4.3 Authorization Checks

**Manual Review**: Check protected endpoints

**Commands to Run**:
```bash
# Search for authorization checks
grep -rn "verify_podcast_ownership" backend/app/api/v1/rss_feeds.py

# Check dependency injection
grep -rn "get_current_user" backend/app/api/v1/rss_feeds.py
```

**Checklist**:
- [ ] GET /rss-config checks podcast ownership
- [ ] PATCH /rss-config checks podcast ownership
- [ ] POST /validate checks podcast ownership
- [ ] Public feed endpoint has NO auth check
- [ ] All auth checks before operations

**Critical Issues** (FAIL if any found):
- ❌ **Authorization bypass vulnerability**
- ❌ **Authenticated endpoints accessible without auth**
- ❌ **Ownership check missing (any authenticated user can access)**

**High Issues** (should fix):
- 🟠 **Authorization check after operation (security risk)**

---

### 4.4 Information Disclosure

**Manual Review**: Check error messages

**Checklist**:
- [ ] Error messages don't leak sensitive data
- [ ] 404 errors don't reveal if podcast exists
- [ ] 403 errors don't leak ownership info
- [ ] Stack traces not returned to client

**High Issues** (should fix):
- 🟠 **Error messages leak sensitive information**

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
ruff check app/services/rss_feed_generation_service.py
ruff check app/api/v1/rss_feeds.py

# Run MyPy type checker
mypy app/services/rss_feed_generation_service.py
mypy app/api/v1/rss_feeds.py
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Type hints present on all functions
- [ ] Imports organized correctly

**Medium Issues** (can defer):
- 🟡 **Linting errors found**
- 🟡 **Type hints missing**

---

### 5.2 Code Structure

**Manual Review**: Examine code organization

**Checklist**:
- [ ] Service logic in services/
- [ ] API logic in api/v1/
- [ ] Schemas in schemas/
- [ ] Functions are small and focused
- [ ] No code duplication
- [ ] Clear naming conventions
- [ ] Proper separation of concerns

**Medium Issues** (can defer):
- 🟡 **Code duplication found**
- 🟡 **Functions too long**

---

### 5.3 Documentation

**Manual Review**: Check docstrings

**Checklist**:
- [ ] All public functions have docstrings
- [ ] Docstrings follow Google style
- [ ] Complex logic has comments
- [ ] No commented-out code
- [ ] No TODO comments

**Medium Issues** (can defer):
- 🟡 **Missing docstrings**
- 🟡 **TODO comments in production code**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Database Query Analysis

**Manual Review**: Check for N+1 queries

**Commands to Run**:
```bash
# Find database queries
grep -n "select\|joinedload" backend/app/services/rss_feed_generation_service.py
```

**Checklist**:
- [ ] Uses joinedload to fetch podcast + rss_config + episodes
- [ ] No N+1 queries (all data loaded in single query)
- [ ] Query optimization present

**Expected Pattern** (GOOD):
```python
# Optimized query - GOOD
query = (
    select(Podcast)
    .options(
        joinedload(Podcast.rss_config),
        joinedload(Podcast.episodes)
    )
    .where(Podcast.id == podcast_id)
)
```

**High Issues** (should fix):
- 🟠 **N+1 query detected**

---

### 6.2 Caching Performance

**Manual Review**: Check ETag implementation

**Checklist**:
- [ ] ETag generated from content hash
- [ ] Conditional GET returns 304 (no body)
- [ ] Cache-Control headers set
- [ ] Feed generation < 500ms

**High Issues** (should fix):
- 🟠 **ETag not implemented**
- 🟠 **No caching headers**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [X] N/A  [ ] PASS  [ ] FAIL

**Stage 2: API Alignment**: [ ] PASS  [ ] FAIL

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description]

**HIGH Issues** (should fix before merge):
1. [Issue description]

**MEDIUM Issues** (can defer to follow-up):
1. [Issue description]

**LOW Issues** (nice to have):
1. [Issue description]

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

**File**: `docs/reports/F036-Part2-code-review-report.md`

**Report Must Include**:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Recommendations for next steps
- Verification commands used
- Test coverage results (percentage)
- Security scan results
- RSS feed validation results
- ETag caching verification

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent
3. **Re-run Code Review** after fixes are applied

**Fixer Agent Launch Prompt**: See `docs/prompts/F036-Part2-agent-launch.md` (Agent 3)

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Code is ready for merge** (pending human approval if needed)
3. **Proceed to Part 3** (F036-Part3: Frontend RSS UI)

---

**Review Prompt End**
