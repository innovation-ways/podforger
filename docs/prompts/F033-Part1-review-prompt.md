# Code Review Prompt: F033-Part1 - Listen Later Queue (Backend)

**Feature**: Listen Later Queue - Backend Implementation
**Reviewer Role**: Backend Code Reviewer
**Review Type**: Comprehensive Quality Gate
**Estimated Time**: 2-3 hours

---

## 🎯 Review Objective

Perform a comprehensive, systematic review of F033-Part1 backend implementation to ensure:
- ✅ All acceptance criteria met
- ✅ Code quality standards satisfied
- ✅ Security vulnerabilities prevented
- ✅ Performance requirements met
- ✅ Test coverage >= 85%
- ✅ Documentation complete and accurate

**Your Role**: You are the final quality gate before this code goes to production. Be thorough, be critical, be constructive.

---

## 📋 7-Stage Review Process

### Stage 1: Pre-Review Checklist (5 minutes)

**Objective**: Verify implementation is complete and ready for review

**Checklist**:
- [ ] Pull request created with clear description
- [ ] All CI/CD checks passing (linting, type checking, tests)
- [ ] Test coverage report available (>= 85% target)
- [ ] Migration file present and tested
- [ ] Documentation updated (API, database)
- [ ] No WIP commits or debug code

**Actions**:
```bash
# Checkout feature branch
git checkout feature/f033-part1-listen-later-backend

# Verify tests pass
pytest backend/tests/ -v

# Check coverage
pytest backend/tests/ --cov=backend/app --cov-report=term

# Verify linting
ruff check backend/

# Verify type checking
mypy backend/
```

**Pass Criteria**: All checks passing, coverage >= 85%

**If Failed**: Request developer to fix issues before continuing review.

---

### Stage 2: Database Review (15 minutes)

**Objective**: Verify database schema, migration, constraints

**Files to Review**:
- `backend/alembic/versions/2025_11_09_*_f033_part1_listen_later_queue.py`
- `backend/app/models/listen_later_queue.py`
- `docs/db_datamodel.md`

**Review Checklist**:

#### 2.1 Migration Quality
- [ ] Migration file naming follows convention (`YYYY_MM_DD_HHMM_description`)
- [ ] `upgrade()` creates table with all required fields
- [ ] `downgrade()` properly drops table and dependent objects
- [ ] Indexes created on lookup columns (user_id, episode_id, user_id+position)
- [ ] Unique constraint on (user_id, episode_id) enforced
- [ ] Foreign keys with CASCADE delete behavior
- [ ] Check constraint on position (>= 0)
- [ ] Trigger created for `updated_at` auto-update

#### 2.2 Test Migration
```bash
# Apply migration
alembic upgrade head

# Verify table structure
psql -d podforger_dev -c "\d listen_later_queue"

# Check expected columns, types, constraints

# Test downgrade
alembic downgrade -1

# Verify table dropped
psql -d podforger_dev -c "\d listen_later_queue"
# Should error: relation does not exist

# Re-apply
alembic upgrade head
```

#### 2.3 Model Quality
- [ ] SQLAlchemy model matches migration schema
- [ ] Relationships defined (`user`, `episode`)
- [ ] Reverse relationships added to User and Episode models
- [ ] `__repr__` method provides useful debugging info
- [ ] No hardcoded magic values
- [ ] Field types match database types (DateTime with timezone=True)

#### 2.4 Documentation
- [ ] `docs/db_datamodel.md` updated with listen_later_queue table
- [ ] Table description clear and accurate
- [ ] All fields documented with types and purpose
- [ ] Indexes and constraints documented
- [ ] Foreign key relationships documented

**Red Flags**:
- ❌ Missing indexes on frequently queried columns
- ❌ No CASCADE on foreign keys (orphaned data risk)
- ❌ Missing unique constraint (duplicate entries possible)
- ❌ No check constraint on position (negative positions allowed)
- ❌ Migration downgrade doesn't clean up properly

**Pass Criteria**: All checklist items satisfied, migration tested successfully.

---

### Stage 3: Service Layer Review (30 minutes)

**Objective**: Verify business logic correctness, error handling, performance

**Files to Review**:
- `backend/app/services/listen_later_service.py`
- `backend/tests/unit/services/test_listen_later_service.py`

**Review Checklist**:

#### 3.1 Code Structure
- [ ] Class follows single responsibility principle
- [ ] Methods have clear, descriptive names
- [ ] Docstrings present for all public methods
- [ ] Type hints used for parameters and return types
- [ ] Error handling consistent (HTTPException with appropriate status codes)

#### 3.2 Method: `add_to_queue`
- [ ] Episode existence verified before adding
- [ ] Duplicate check prevents adding same episode twice
- [ ] Position calculated correctly (max + 1 or 0 if empty)
- [ ] Database transaction committed
- [ ] HTTPException 404 for non-existent episode
- [ ] HTTPException 409 for duplicate episode
- [ ] No SQL injection vulnerabilities (parameterized queries)

**Test Coverage**:
```python
# Verify tests exist for:
- [ ] test_add_to_queue_success_first_episode (position 0)
- [ ] test_add_to_queue_success_second_episode (position 1)
- [ ] test_add_duplicate_episode_raises_conflict (409)
- [ ] test_add_nonexistent_episode_raises_not_found (404)
- [ ] test_add_to_queue_sets_timestamps (added_date populated)
```

#### 3.3 Method: `remove_from_queue`
- [ ] Episode removed from queue
- [ ] Positions reordered after deletion (shift down to fill gap)
- [ ] HTTPException 404 for non-existent episode
- [ ] Database transaction committed
- [ ] Edge case: removing last item (no reorder needed)
- [ ] Edge case: removing middle item (correct reordering)

**Test Coverage**:
```python
- [ ] test_remove_from_queue_success
- [ ] test_remove_reorders_positions (gap filled)
- [ ] test_remove_nonexistent_episode_raises_not_found (404)
- [ ] test_remove_from_middle_reorders_correctly
- [ ] test_remove_from_end_no_reorder
```

#### 3.4 Method: `get_queue`
- [ ] Returns items ordered by position (ASC)
- [ ] Pagination works (limit, offset)
- [ ] Filter by listened status works (show_listened parameter)
- [ ] Joins with episodes and podcasts tables (avoid N+1 queries)
- [ ] Returns total count and unlistened count
- [ ] Empty queue returns empty list (not error)

**Test Coverage**:
```python
- [ ] test_get_queue_empty (returns [])
- [ ] test_get_queue_with_items (sorted by position)
- [ ] test_get_queue_pagination (limit, offset)
- [ ] test_get_queue_filter_listened (show_listened=false)
- [ ] test_get_queue_counts (total, unlistened_count correct)
```

#### 3.5 Method: `reorder_queue`
- [ ] Validates episode_order matches queue (same episode IDs)
- [ ] Detects duplicate episode IDs in request
- [ ] Detects missing episodes in request
- [ ] Updates positions correctly (first=0, second=1, etc.)
- [ ] Uses database transaction for atomicity
- [ ] HTTPException 400 for mismatched episodes
- [ ] No-op if order unchanged (optimization)

**Test Coverage**:
```python
- [ ] test_reorder_queue_success (positions updated)
- [ ] test_reorder_mismatched_episodes_raises_error (400)
- [ ] test_reorder_duplicate_episodes_raises_error (400)
```

#### 3.6 Method: `mark_listened`
- [ ] Updates is_listened field
- [ ] Sets listened_date when marking listened (timestamp)
- [ ] Clears listened_date when marking unlistened (NULL)
- [ ] HTTPException 404 for non-existent episode
- [ ] Database transaction committed

**Test Coverage**:
```python
- [ ] test_mark_listened_sets_timestamp (listened_date != null)
- [ ] test_mark_unlistened_clears_timestamp (listened_date = null)
```

#### 3.7 Performance Review
- [ ] No N+1 query problems (JOINs used instead of loops)
- [ ] Database indexes utilized (user_id, episode_id)
- [ ] Batch updates used where possible (reorder)
- [ ] No unnecessary database round trips

**Code Smell Check**:
- ❌ Raw SQL strings (use SQLAlchemy ORM)
- ❌ Catch-all exception handlers (hide real errors)
- ❌ Hardcoded values (magic numbers)
- ❌ Overly complex methods (> 50 lines, refactor)
- ❌ Missing error handling (uncaught exceptions)

**Pass Criteria**: All methods implemented correctly, 20+ unit tests pass, coverage >= 90% for service layer.

---

### Stage 4: API Layer Review (30 minutes)

**Objective**: Verify API endpoints, authentication, authorization, error responses

**Files to Review**:
- `backend/app/api/v1/listen_later.py`
- `backend/tests/integration/api/test_listen_later_api.py`
- `backend/app/schemas/listen_later.py`

**Review Checklist**:

#### 4.1 API Design Quality
- [ ] RESTful design principles followed
- [ ] HTTP methods appropriate (POST=create, DELETE=remove, GET=list, PATCH=update)
- [ ] Status codes correct (201=created, 204=no content, 200=ok, 400/401/404/409/422)
- [ ] Request/response schemas use Pydantic models
- [ ] OpenAPI documentation generated (Swagger UI)

#### 4.2 Endpoint: POST `/listen-later`
- [ ] Returns 201 Created with queue entry
- [ ] Requires authentication (JWT Bearer token)
- [ ] Validates episode_id (Pydantic schema)
- [ ] Returns 409 for duplicate episode
- [ ] Returns 404 for non-existent episode
- [ ] Returns 422 for validation errors
- [ ] Response includes episode details (nested object)

**Integration Tests**:
```python
- [ ] test_add_to_queue_authenticated_success (201)
- [ ] test_add_to_queue_unauthenticated (401)
- [ ] test_add_duplicate_episode_returns_409
- [ ] test_add_invalid_episode_id_validation_error (422)
```

#### 4.3 Endpoint: DELETE `/listen-later/{episode_id}`
- [ ] Returns 204 No Content on success
- [ ] Requires authentication
- [ ] Returns 404 for non-existent episode
- [ ] Correctly identifies episode from path parameter

**Integration Tests**:
```python
- [ ] test_remove_from_queue_authenticated_success (204)
- [ ] test_remove_from_queue_unauthenticated (401)
- [ ] test_remove_nonexistent_episode_returns_404
```

#### 4.4 Endpoint: GET `/listen-later`
- [ ] Returns 200 OK with queue list
- [ ] Requires authentication
- [ ] Supports pagination (limit, offset query params)
- [ ] Supports filtering (show_listened query param)
- [ ] Response includes total and unlistened_count
- [ ] Default values for optional params (limit=20, offset=0, show_listened=false)

**Integration Tests**:
```python
- [ ] test_list_queue_authenticated_success (200)
- [ ] test_list_queue_unauthenticated (401)
- [ ] test_list_queue_pagination (limit, offset work)
```

#### 4.5 Endpoint: PATCH `/listen-later/reorder`
- [ ] Returns 200 OK with updated_count
- [ ] Requires authentication
- [ ] Validates episode_order (Pydantic schema)
- [ ] Returns 400 for mismatched episodes

**Integration Tests**:
```python
- [ ] test_reorder_queue_authenticated_success (200)
- [ ] test_reorder_invalid_order_returns_400
```

#### 4.6 Endpoint: PATCH `/listen-later/{episode_id}/mark-listened`
- [ ] Returns 200 OK with updated queue entry
- [ ] Requires authentication
- [ ] Validates is_listened (Pydantic schema)
- [ ] Returns 404 for non-existent episode

**Integration Tests**:
```python
- [ ] test_mark_listened_authenticated_success (200)
- [ ] test_mark_listened_nonexistent_episode_returns_404
```

#### 4.7 Security Review
- [ ] **CRITICAL**: Authentication enforced on ALL endpoints
- [ ] **CRITICAL**: user_id extracted from JWT (not from request body)
- [ ] **CRITICAL**: Users can ONLY access their own queue
- [ ] No user_id in request schemas (prevent spoofing)
- [ ] No SQL injection vulnerabilities (ORM used)
- [ ] Input validation via Pydantic (prevent malformed data)
- [ ] Rate limiting considered (recommend 30 req/min for add)

**Example of SECURE pattern**:
```python
# ✅ GOOD - user_id from authenticated context
async def add_to_listen_later(
    request: ListenLaterAddRequest,
    current_user: User = Depends(get_current_user),  # JWT validated
    db: AsyncSession = Depends(get_db)
):
    service = ListenLaterService(db)
    return await service.add_to_queue(
        user_id=current_user.user_id,  # From JWT, not request
        episode_id=request.episode_id
    )
```

**Example of INSECURE pattern** (should NOT exist):
```python
# ❌ BAD - user_id from request (allows spoofing)
class ListenLaterAddRequest(BaseModel):
    user_id: int  # NEVER DO THIS
    episode_id: int

async def add_to_listen_later(request: ListenLaterAddRequest, ...):
    # Attacker can set user_id to any value!
```

#### 4.8 Pydantic Schema Review
- [ ] Request schemas validate all inputs
- [ ] Field constraints defined (Field with gt, min_items, etc.)
- [ ] Response schemas use `from_attributes = True` for ORM compatibility
- [ ] No sensitive fields exposed (e.g., hashed passwords)
- [ ] Optional fields correctly marked (Optional[...])

**Pass Criteria**: All 5 endpoints work correctly, 15+ integration tests pass, security patterns enforced.

---

### Stage 5: Test Quality Review (20 minutes)

**Objective**: Verify test coverage, quality, edge cases

**Files to Review**:
- `backend/tests/unit/services/test_listen_later_service.py` (20+ tests)
- `backend/tests/integration/api/test_listen_later_api.py` (15+ tests)
- Coverage report (`htmlcov/index.html`)

**Review Checklist**:

#### 5.1 Test Coverage
```bash
# Generate coverage report
pytest backend/tests/ --cov=backend/app --cov-report=html

# Open report
open htmlcov/index.html

# Verify coverage
- [ ] Overall coverage >= 85%
- [ ] listen_later_service.py >= 90%
- [ ] listen_later.py (API) >= 85%
- [ ] listen_later_queue.py (model) >= 80%
```

#### 5.2 Test Quality
- [ ] Tests follow TDD RED-GREEN-REFACTOR pattern (tests written first)
- [ ] Test names descriptive (test_method_scenario_expected_result)
- [ ] One assertion per test (or related assertions)
- [ ] Tests isolated (no dependencies between tests)
- [ ] Fixtures used for setup (pytest fixtures in conftest.py)
- [ ] No hardcoded test data (use fixtures)
- [ ] Async tests use `@pytest.mark.asyncio`

#### 5.3 Edge Cases Covered
- [ ] Empty queue scenarios
- [ ] Single item scenarios
- [ ] Large queue scenarios (100+ items)
- [ ] Concurrent operations (reordering while adding)
- [ ] Boundary conditions (position=0, negative episode_id)
- [ ] Error conditions (404, 409, 400, 422)
- [ ] Authentication/authorization failures (401, 403)

#### 5.4 Test Data Quality
- [ ] Fixtures create realistic test data
- [ ] Database cleaned up after each test (rollback or delete)
- [ ] No flaky tests (tests pass consistently)
- [ ] No skipped tests (or documented reason for skip)

**Pass Criteria**: Coverage >= 85%, all tests pass, edge cases covered.

---

### Stage 6: Documentation Review (15 minutes)

**Objective**: Verify all documentation updated and accurate

**Files to Review**:
- `docs/api-design.md`
- `docs/db_datamodel.md`
- OpenAPI spec (Swagger UI at `/docs`)
- Code comments and docstrings

**Review Checklist**:

#### 6.1 API Documentation (`docs/api-design.md`)
- [ ] Section added for "Listen Later Queue"
- [ ] All 5 endpoints documented with:
  - HTTP method and URL
  - Authentication requirements
  - Request body schema
  - Response schema (success and errors)
  - Error codes (400, 401, 404, 409, 422)
  - Example requests and responses

#### 6.2 Database Documentation (`docs/db_datamodel.md`)
- [ ] listen_later_queue table added to table list
- [ ] Table documented with:
  - Purpose/description
  - All fields with types and descriptions
  - Primary key, foreign keys
  - Indexes
  - Unique constraints
  - Check constraints
  - Relationships to other tables

#### 6.3 OpenAPI Documentation (Swagger UI)
```bash
# Start server
uvicorn app.main:app --reload

# Open Swagger UI
open http://localhost:8000/docs

# Verify:
- [ ] Listen Later endpoints visible in UI
- [ ] Request schemas documented
- [ ] Response schemas documented
- [ ] Try it out feature works (can test endpoints)
```

#### 6.4 Code Documentation
- [ ] All public methods have docstrings
- [ ] Docstrings follow Google style (Args, Returns, Raises)
- [ ] Complex logic has explanatory comments
- [ ] No TODO or FIXME comments (resolve before merge)

**Pass Criteria**: All documentation complete and accurate.

---

### Stage 7: Integration & Manual Testing (30 minutes)

**Objective**: Verify end-to-end functionality via manual testing

**Setup**:
```bash
# Start backend server
cd backend
uvicorn app.main:app --reload

# Start frontend (if available for testing)
cd frontend
npm run dev
```

**Manual Test Scenarios**:

#### 7.1 Happy Path Test
```bash
# 1. Authenticate
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password"}'

# Save access_token from response

# 2. Add episode to queue
curl -X POST http://localhost:8000/api/v1/listen-later \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"episode_id":101}'

# Expected: 201 Created, position=0

# 3. Add another episode
curl -X POST http://localhost:8000/api/v1/listen-later \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"episode_id":102}'

# Expected: 201 Created, position=1

# 4. List queue
curl -X GET http://localhost:8000/api/v1/listen-later \
  -H "Authorization: Bearer $TOKEN"

# Expected: 200 OK, items=[{position:0,...}, {position:1,...}], total=2

# 5. Reorder queue (reverse)
curl -X PATCH http://localhost:8000/api/v1/listen-later/reorder \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"episode_order":[102,101]}'

# Expected: 200 OK, updated_count=2

# 6. Mark as listened
curl -X PATCH http://localhost:8000/api/v1/listen-later/101/mark-listened \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"is_listened":true}'

# Expected: 200 OK, is_listened=true, listened_date!=null

# 7. Remove from queue
curl -X DELETE http://localhost:8000/api/v1/listen-later/102 \
  -H "Authorization: Bearer $TOKEN"

# Expected: 204 No Content

# 8. List queue again (verify removal)
curl -X GET http://localhost:8000/api/v1/listen-later \
  -H "Authorization: Bearer $TOKEN"

# Expected: 200 OK, items=[{episode_id:101}], total=1
```

#### 7.2 Error Scenario Tests
- [ ] Add duplicate episode (expect 409)
- [ ] Add non-existent episode (expect 404)
- [ ] Remove without auth (expect 401)
- [ ] Reorder with invalid episode IDs (expect 400)
- [ ] Mark listened for episode not in queue (expect 404)

#### 7.3 Database Verification
```bash
psql -d podforger_dev

-- Verify queue entries created
SELECT * FROM listen_later_queue WHERE user_id = 1;

-- Verify positions correct after reorder
SELECT episode_id, position FROM listen_later_queue WHERE user_id = 1 ORDER BY position;

-- Verify listened_date set when marked
SELECT episode_id, is_listened, listened_date FROM listen_later_queue WHERE user_id = 1;
```

**Pass Criteria**: All manual tests work as expected, database state correct.

---

## 🎯 Final Review Decision

### Approval Criteria

**APPROVE** if ALL of the following are true:
- ✅ All automated tests pass (35+ tests)
- ✅ Test coverage >= 85%
- ✅ No security vulnerabilities (authentication/authorization enforced)
- ✅ All 5 endpoints work correctly (manual testing)
- ✅ Database migration tested (upgrade + downgrade)
- ✅ Documentation complete and accurate
- ✅ No code smells or red flags
- ✅ Performance acceptable (no N+1 queries)

### Request Changes If

**REQUEST CHANGES** if ANY of the following are true:
- ❌ Test coverage < 85%
- ❌ Security vulnerabilities exist (missing auth, user_id spoofing)
- ❌ Tests failing or flaky
- ❌ Missing error handling (uncaught exceptions)
- ❌ N+1 query problems
- ❌ Documentation incomplete or inaccurate
- ❌ Migration fails to upgrade or downgrade
- ❌ Code quality issues (linting errors, type errors)

### Reject If

**REJECT** if ANY critical issues:
- 🛑 SQL injection vulnerabilities
- 🛑 Authentication bypass possible
- 🛑 Data corruption possible (missing constraints)
- 🛑 Code doesn't run (import errors, syntax errors)
- 🛑 Migration destroys data (missing CASCADE on downgrade)

---

## 📝 Review Report Template

**Reviewer**: [Your Name]
**Date**: [YYYY-MM-DD]
**Review Duration**: [Hours]
**Decision**: [APPROVE / REQUEST CHANGES / REJECT]

### Summary
[1-2 paragraph summary of review findings]

### Test Coverage
- Overall: [X]%
- Service layer: [X]%
- API layer: [X]%
- Pass: [YES/NO]

### Issues Found

#### Critical (Must Fix)
1. [Issue description]
   - **Severity**: Critical
   - **File**: [filename:line]
   - **Fix**: [Suggested fix]

#### Major (Should Fix)
1. [Issue description]
   - **Severity**: Major
   - **File**: [filename:line]
   - **Fix**: [Suggested fix]

#### Minor (Nice to Have)
1. [Issue description]
   - **Severity**: Minor
   - **File**: [filename:line]
   - **Fix**: [Suggested fix]

### Recommendations
- [Recommendation 1]
- [Recommendation 2]

### Next Steps
- [ ] Developer addresses feedback
- [ ] Re-review after changes
- [ ] Merge to main branch

---

**Good luck with your review! Be thorough, be fair, be constructive. 🔍**
