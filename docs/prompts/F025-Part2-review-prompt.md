# Code Review Prompt: F025-Part2 - Episode Publishing Control (Backend API & Business Logic)

**For**: AI Code Reviewer Agent
**Feature**: F025-Part2 - Backend API & Business Logic
**Design Document**: `docs/design/F025-Part2-Backend-API-Business-Logic.md`
**Implementation Report**: `docs/reports/F025-Part2-implementation-report.md`

---

## Review Checklist (7 Stages)

### Stage 1: Service Layer Verification ⚠️ CRITICAL

```markdown
[ ] 1. Service Exists
    - File: backend/app/services/episode_visibility_service.py
    - Class: EpisodeVisibilityService
    - All methods implemented (no TODOs/placeholders)

[ ] 2. Business Logic Correct
    - toggle_episode_visibility:
      * Checks ownership
      * Checks Pro tier ONLY when making public
      * Allows free users to make private
      * Updates is_public field
      * Commits to database
      * Returns updated episode
    - can_make_episode_public:
      * Returns user.is_pro
    - get_episode_with_ownership_check:
      * Public episodes: anyone can view
      * Private episodes: only owner can view
      * Raises 403 for unauthorized access
    - get_public_episodes:
      * Filters WHERE is_public = true
      * Pagination works
    - get_user_episodes_by_visibility:
      * Filters by ownership
      * Filters by visibility if specified
      * Pagination works

[ ] 3. Permission Checks Implemented
    - Pro tier check for making public
    - Ownership check before modify
    - Privacy check before view

[ ] 4. Error Handling
    - 404 for episode not found
    - 403 for permission denied
    - 403 for subscription tier required
    - Error messages clear and actionable

[ ] 5. Service Tests
    - 30+ unit tests exist
    - All permission scenarios tested
    - All error cases tested
    - Tests follow TDD (written before implementation)
```

**Auto-Fail Criteria** ❌:
- Service missing critical methods
- Pro tier check missing (allows free users to make public)
- Ownership check missing (allows non-owners to modify)
- Test coverage < 85%

---

### Stage 2: API Layer Verification ⚠️ CRITICAL

```markdown
[ ] 1. Endpoint Exists
    - PATCH /api/v1/episodes/{id}/visibility
    - Router: backend/app/api/v1/episode_visibility.py
    - Authentication required (get_current_user)

[ ] 2. Request/Response Schemas
    - EpisodeVisibilityRequest defined
    - EpisodeVisibilityResponse defined
    - Validation rules correct
    - Examples provided

[ ] 3. Error Responses
    - 403 response includes:
      * Clear error message
      * required_tier field
      * current_tier field
      * upgrade_url field
    - 404 response for not found
    - 401 response for unauthorized

[ ] 4. Updated Existing Endpoints
    - GET /api/v1/episodes:
      * visibility parameter added
      * Filtering works
    - GET /api/v1/community/episodes:
      * Only returns public episodes
      * No override possible
    - GET /api/v1/episodes/{id}:
      * Privacy check enforced
      * Owner can view private
      * Non-owner blocked from private

[ ] 5. API Tests
    - 25+ integration tests exist
    - All permission scenarios tested
    - All error responses tested
    - Tests verify HTTP status codes
    - Tests verify response schemas
```

**Auto-Fail Criteria** ❌:
- Endpoint missing authentication
- Free users can make episodes public (permission bypass)
- Community endpoint returns private episodes
- Error response missing upgrade info
- Test coverage < 85%

---

### Stage 3: TDD Compliance ⚠️ CRITICAL

```markdown
[ ] 1. Tests Written Before Implementation
    - Service tests written first
    - API tests written before endpoints
    - Can verify via git commits or comprehensive coverage

[ ] 2. Test Coverage ≥ 85%
    - pytest --cov=backend/app/services/episode_visibility_service
    - pytest --cov=backend/app/api/v1/episode_visibility
    - Coverage report shows ≥ 85%

[ ] 3. All Tests Pass
    - 100% pass rate
    - No skipped tests
    - No flaky tests

[ ] 4. Test Quality
    - AAA pattern (Arrange, Act, Assert)
    - Descriptive test names
    - Tests isolated (don't depend on each other)
    - Covers happy path + error cases + edge cases
```

---

### Stage 4: Security Review ⚠️ CRITICAL

```markdown
[ ] 1. Authentication
    - All write operations require JWT
    - get_current_user dependency used

[ ] 2. Authorization
    - Ownership check before modify
    - Pro tier check before making public
    - Privacy check before viewing private

[ ] 3. Input Validation
    - Pydantic schemas validate input
    - episode_id validated as positive integer
    - is_public validated as boolean

[ ] 4. Error Message Security
    - Don't leak episode existence
    - Don't expose internal IDs
    - Don't reveal user emails
    - Generic 404 for unauthorized access

[ ] 5. SQL Injection Prevention
    - All queries use SQLAlchemy ORM
    - No raw SQL with user input
    - Parameterized queries
```

**Security Issues**:
- 🔴 CRITICAL: Free users can bypass Pro tier check
- 🔴 CRITICAL: Non-owners can modify episodes
- 🔴 CRITICAL: Private episodes leaked to non-owners
- 🟠 HIGH: Error messages leak sensitive info
- 🟡 MEDIUM: Missing input validation

---

### Stage 5: Performance Review

```markdown
[ ] 1. Query Optimization
    - Uses idx_episodes_is_public index
    - Eager loads podcast relationship (no N+1)
    - Pagination implemented

[ ] 2. Database Operations
    - Minimal queries per request
    - No unnecessary commits
    - Proper use of sessions
```

---

### Stage 6: Documentation Review

```markdown
[ ] 1. docs/api-design.md Updated
    - PATCH /episodes/{id}/visibility documented
    - Request/response examples provided
    - Error responses documented
    - Updated existing endpoint docs

[ ] 2. Docstrings
    - Service methods have docstrings
    - API endpoints have descriptions
    - Parameters documented
```

**Auto-Fail** ❌:
- docs/api-design.md not updated
- New endpoint not documented

---

### Stage 7: Observability Review

```markdown
[ ] 1. Structured Logging
    - Visibility changes logged
    - Permission denials logged
    - Log includes user_id, episode_id, action

[ ] 2. Log Security
    - No sensitive data in logs
    - No CAPTCHA tokens logged
    - No JWT tokens logged
```

---

## Review Decision Criteria

**PASS**:
- ✅ Zero CRITICAL issues
- ✅ Zero HIGH issues
- ✅ Test coverage ≥ 85%
- ✅ All tests passing
- ✅ Documentation updated

**FAIL**:
- ❌ Any CRITICAL issues
- ❌ Any unresolved HIGH issues
- ❌ Test coverage < 85%
- ❌ Tests failing
- ❌ Documentation not updated

---

## Common Issues

### Issue 1: Pro Tier Bypass
**Severity**: 🔴 CRITICAL
**Detection**:
```python
# Wrong: Allows free users to make public
episode.is_public = is_public

# Right: Checks tier first
if is_public and not user.is_pro:
    raise HTTPException(403, "Pro tier required")
```

### Issue 2: Privacy Leak
**Severity**: 🔴 CRITICAL
**Detection**:
```python
# Wrong: Leaks existence
raise HTTPException(403, "Episode is private")

# Right: Generic message
raise HTTPException(404, "Episode not found")
```

### Issue 3: Missing Ownership Check
**Severity**: 🔴 CRITICAL
**Detection**: Non-owners can modify episodes

### Issue 4: Community Endpoint Returns Private
**Severity**: 🔴 CRITICAL
**Detection**: GET /community/episodes includes private episodes

---

## Output Format

Generate review report: `docs/reports/F025-Part2-code-review-report.md`

**Include**:
1. Executive summary (PASS/FAIL)
2. Issue counts by severity
3. Findings for each stage
4. Fix instructions for CRITICAL/HIGH
5. Final decision

**Start reviewing!** 🔍
