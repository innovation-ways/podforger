# F032-Part1 Implementation Prompt: Episode Bookmarking Backend API

**Agent Type**: Developer Agent
**Feature**: F032-Part1 - Episode Bookmarking/Favorites - Backend API
**Design Document**: `docs/design/F032-Part1-Backend-API.md`
**Estimated Time**: 1-2 days
**Implementation Mode**: TDD (Test-Driven Development)

---

## Instructions for AI Developer Agent

You are an AI Developer Agent implementing the backend API for episode bookmarking (F032-Part1). You must follow Test-Driven Development (TDD) strictly and adhere to all PodForger coding guidelines.

---

## Prerequisites

Before starting implementation, read these documents completely:

1. **Design Document**: `docs/design/F032-Part1-Backend-API.md` (PRIMARY REFERENCE)
2. **Project Guidelines**: `CLAUDE.md` (coding standards, TDD requirements)
3. **Database Schema**: `docs/db_datamodel.md` (understand existing schema)
4. **API Standards**: `docs/api-design.md` (API conventions)
5. **Development Guideline**: `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality gates)

---

## Development Workflow: RED-GREEN-REFACTOR

You MUST follow strict TDD discipline:

### 🔴 RED Phase
1. Write a failing test first
2. Test must fail for the right reason (function doesn't exist or returns wrong value)
3. Test must be specific and descriptive

### 🟢 GREEN Phase
1. Write minimal code to make the test pass
2. Don't add extra features not covered by the test
3. Get to green as quickly as possible

### 🔵 REFACTOR Phase
1. Clean up code without changing behavior
2. All tests must still pass
3. Improve naming, extract functions, reduce duplication

---

## Implementation Order (MANDATORY SEQUENCE)

Follow this exact sequence to minimize integration issues:

### Phase 1: Database Layer (TDD)

**Step 1.1**: Create Alembic Migration
- 🔴 RED: No test needed (migration is declarative)
- 🟢 GREEN: Create migration file
  - File: `backend/alembic/versions/YYYY_MM_DD_HHMM_f032_part1_episode_bookmarks.py`
  - Use template from design document
  - Set correct `down_revision` (run `alembic current` to find it)
- ✅ TEST: Run `alembic upgrade head` (must succeed)
- ✅ TEST: Run `alembic downgrade -1` (must succeed)
- ✅ TEST: Run `alembic upgrade head` again (idempotent)

**Step 1.2**: Create SQLAlchemy Model
- 🔴 RED: Write model instantiation test
  ```python
  # backend/tests/unit/models/test_episode_bookmark.py
  def test_episode_bookmark_creation():
      """Should create EpisodeBookmark instance with correct attributes"""
      bookmark = EpisodeBookmark(
          user_id=123,
          episode_id=456
      )
      assert bookmark.user_id == 123
      assert bookmark.episode_id == 456
      assert bookmark.bookmarked_at is None  # Not set until DB insert
  ```
- 🟢 GREEN: Create model file `backend/app/models/episode_bookmark.py`
  - Copy exact model code from design document
  - Import model in `backend/app/models/__init__.py`
- 🔵 REFACTOR: Add docstrings if missing
- ✅ TEST: Run unit tests (`pytest tests/unit/models/test_episode_bookmark.py`)

**Step 1.3**: Update Existing Models with Relationships
- 🔴 RED: Write relationship test
  ```python
  # backend/tests/unit/models/test_user.py
  def test_user_bookmarks_relationship():
      """User model should have bookmarks relationship"""
      assert hasattr(User, 'bookmarks')
  ```
- 🟢 GREEN: Add `bookmarks` relationship to `User` model
- 🟢 GREEN: Add `bookmarks` relationship to `Episode` model
- ✅ TEST: Run relationship tests

### Phase 2: Schemas Layer (TDD)

**Step 2.1**: Create Pydantic Schemas
- 🔴 RED: Write schema validation tests
  ```python
  # backend/tests/unit/schemas/test_bookmark_schemas.py
  def test_bookmark_create_request_validation():
      """Should validate BookmarkCreateRequest schema"""
      data = {"episode_id": 123}
      request = BookmarkCreateRequest(**data)
      assert request.episode_id == 123

  def test_bookmark_create_request_rejects_invalid_episode_id():
      """Should reject negative episode_id"""
      with pytest.raises(ValidationError):
          BookmarkCreateRequest(episode_id=-1)
  ```
- 🟢 GREEN: Create `backend/app/schemas/bookmark.py`
  - Copy exact schema code from design document
  - All 5 schemas: `BookmarkCreateRequest`, `BookmarkResponse`, `BookmarkWithEpisodeResponse`, `BookmarkListResponse`, `BookmarkStatusResponse`
- 🔵 REFACTOR: Verify camelCase aliases work correctly
- ✅ TEST: Run schema tests (`pytest tests/unit/schemas/test_bookmark_schemas.py`)

**Target: 8-10 schema tests**

### Phase 3: Service Layer (TDD - CRITICAL)

This is the most important phase. Write tests FIRST for every method.

**Step 3.1**: Create BookmarkService - `create_bookmark()` Method

- 🔴 RED: Write test for successful bookmark creation
  ```python
  # backend/tests/unit/services/test_bookmark_service.py
  @pytest.mark.asyncio
  async def test_create_bookmark_success(test_db, test_user, test_episode):
      """Should create bookmark and return correct response"""
      service = BookmarkService(test_db)

      result = await service.create_bookmark(
          user_id=test_user.user_id,
          episode_id=test_episode.episode_id
      )

      assert result.user_id == test_user.user_id
      assert result.episode_id == test_episode.episode_id
      assert result.bookmark_id is not None
  ```
- 🟢 GREEN: Implement minimal `create_bookmark()` method
- 🔴 RED: Write test for episode not found
- 🟢 GREEN: Add episode existence check
- 🔴 RED: Write test for duplicate bookmark
- 🟢 GREEN: Add duplicate check
- 🔵 REFACTOR: Add logging, improve error messages
- ✅ TEST: Run all create_bookmark tests (should be 8 tests)

**Step 3.2**: BookmarkService - `delete_bookmark()` Method

- 🔴 RED: Write test for successful deletion
- 🟢 GREEN: Implement minimal `delete_bookmark()` method
- 🔴 RED: Write test for bookmark not found
- 🟢 GREEN: Add bookmark existence check
- 🔴 RED: Write test for unauthorized deletion
- 🟢 GREEN: Add authorization check
- 🔵 REFACTOR: Add logging
- ✅ TEST: Run all delete_bookmark tests (should be 6 tests)

**Step 3.3**: BookmarkService - `list_user_bookmarks()` Method

- 🔴 RED: Write test for listing bookmarks with pagination
- 🟢 GREEN: Implement basic list method
- 🔴 RED: Write test for empty list
- 🟢 GREEN: Handle empty case
- 🔴 RED: Write test for ordering (DESC by bookmarked_at)
- 🟢 GREEN: Add ORDER BY clause
- 🔴 RED: Write test for episode/podcast details included
- 🟢 GREEN: Add joinedload for relationships
- 🔵 REFACTOR: Optimize query
- ✅ TEST: Run all list_user_bookmarks tests (should be 7 tests)

**Step 3.4**: BookmarkService - `check_bookmark_status()` Method

- 🔴 RED: Write test for bookmarked episode
- 🟢 GREEN: Implement status check
- 🔴 RED: Write test for not bookmarked episode
- 🟢 GREEN: Handle not found case
- ✅ TEST: Run all check_bookmark_status tests (should be 3 tests)

**Target: 24 unit tests, 90%+ coverage for BookmarkService**

### Phase 4: API Layer (TDD)

**Step 4.1**: Create API Router

- 🔴 RED: Write integration test for POST /api/v1/bookmarks
  ```python
  # backend/tests/integration/api/test_bookmarks_api.py
  @pytest.mark.asyncio
  async def test_create_bookmark_success(client, auth_headers, test_episode):
      """Should create bookmark via API and return 201"""
      response = await client.post(
          "/api/v1/bookmarks",
          json={"episode_id": test_episode.episode_id},
          headers=auth_headers
      )

      assert response.status_code == 201
      data = response.json()
      assert data["episodeId"] == test_episode.episode_id
  ```
- 🟢 GREEN: Create router file `backend/app/api/v1/bookmarks.py`
- 🟢 GREEN: Implement POST endpoint
- 🔴 RED: Write test for 401 unauthorized
- 🟢 GREEN: Ensure authentication required
- 🔴 RED: Write test for 404 episode not found
- 🟢 GREEN: Handle not found error
- 🔴 RED: Write test for 409 duplicate
- 🟢 GREEN: Handle duplicate error
- ✅ TEST: Run POST endpoint tests (should be 6 tests)

**Step 4.2**: Implement DELETE Endpoint

- 🔴 RED: Write test for successful deletion (204)
- 🟢 GREEN: Implement DELETE endpoint
- 🔴 RED: Write test for 403 forbidden
- 🟢 GREEN: Handle authorization error
- 🔴 RED: Write test for 404 not found
- 🟢 GREEN: Handle not found error
- ✅ TEST: Run DELETE endpoint tests (should be 5 tests)

**Step 4.3**: Implement GET List Endpoint

- 🔴 RED: Write test for successful list (200)
- 🟢 GREEN: Implement GET list endpoint
- 🔴 RED: Write test for pagination
- 🟢 GREEN: Add pagination params
- 🔴 RED: Write test for empty list
- 🟢 GREEN: Handle empty case
- ✅ TEST: Run GET list tests (should be 7 tests)

**Step 4.4**: Implement GET Status Endpoint

- 🔴 RED: Write test for bookmarked status
- 🟢 GREEN: Implement GET status endpoint
- 🔴 RED: Write test for not bookmarked status
- 🟢 GREEN: Handle not bookmarked case
- ✅ TEST: Run GET status tests (should be 3 tests)

**Step 4.5**: Register Router

- 🟢 GREEN: Add router to `backend/app/api/v1/__init__.py`
- ✅ TEST: Start FastAPI app and verify endpoints appear in `/docs`

**Target: 21 integration tests, 85%+ coverage for API endpoints**

### Phase 5: Error Handling

**Step 5.1**: Create Custom Exceptions
- 🟢 GREEN: Create exceptions in `backend/app/core/exceptions.py`
  - `ResourceNotFoundError`
  - `DuplicateResourceError`
  - `UnauthorizedError`
- 🟢 GREEN: Add exception handlers to FastAPI app

**Step 5.2**: Test Error Responses
- ✅ TEST: Verify 404 error format
- ✅ TEST: Verify 409 error format
- ✅ TEST: Verify 403 error format

### Phase 6: Documentation Updates

**Step 6.1**: Update Database Documentation
- 📝 Update `docs/db_datamodel.md`
  - Add `episode_bookmarks` table to appropriate section
  - Update table count in header: 42 → 43 tables
  - Add to "Referenced By" sections for `users` and `episodes` tables
  - Follow exact format from existing table documentation

**Step 6.2**: Update API Documentation
- 📝 Update `docs/api-design.md`
  - Add new section for Bookmark endpoints
  - Document all 4 endpoints with examples
  - Add to endpoint summary table
- ✅ Verify OpenAPI docs at `http://localhost:8000/docs`

---

## Critical Verification Checklist (MUST COMPLETE)

Before marking this implementation as complete, verify ALL items:

### ✅ Database Migration Verification

- [ ] Alembic migration file created
- [ ] Migration runs successfully: `alembic upgrade head`
- [ ] Migration rolls back successfully: `alembic downgrade -1`
- [ ] Table `episode_bookmarks` exists in database
- [ ] Unique constraint `uq_episode_bookmarks_user_episode` exists
- [ ] Foreign keys created with ON DELETE CASCADE
- [ ] Indexes created: `idx_episode_bookmarks_user_time`, `idx_episode_bookmarks_episode`

### ✅ Model Verification

- [ ] `EpisodeBookmark` model created
- [ ] Relationships added to `User` model
- [ ] Relationships added to `Episode` model
- [ ] Model tests pass
- [ ] Relationships work correctly (can access `user.bookmarks`, `episode.bookmarks`)

### ✅ Schema Verification

- [ ] All 5 Pydantic schemas created
- [ ] Schema validation tests pass
- [ ] CamelCase aliasing works correctly
- [ ] `from_attributes=True` enables ORM conversion

### ✅ Service Layer Verification

- [ ] `BookmarkService` class created
- [ ] All 4 methods implemented:
  - [ ] `create_bookmark()`
  - [ ] `delete_bookmark()`
  - [ ] `list_user_bookmarks()`
  - [ ] `check_bookmark_status()`
- [ ] Structured logging in all methods
- [ ] Error handling for all edge cases
- [ ] 24 unit tests written and passing
- [ ] Unit test coverage ≥90%

### ✅ API Endpoint Verification

- [ ] Router created in `backend/app/api/v1/bookmarks.py`
- [ ] All 4 endpoints implemented:
  - [ ] `POST /api/v1/bookmarks`
  - [ ] `DELETE /api/v1/bookmarks/{bookmark_id}`
  - [ ] `GET /api/v1/bookmarks`
  - [ ] `GET /api/v1/bookmarks/status/{episode_id}`
- [ ] Router registered in app
- [ ] OpenAPI documentation complete for all endpoints
- [ ] 21 integration tests written and passing
- [ ] Integration test coverage ≥85%

### ✅ Error Handling Verification

- [ ] Custom exceptions created
- [ ] Exception handlers registered
- [ ] Error responses match expected format
- [ ] HTTP status codes correct for all error cases

### ✅ Documentation Verification

- [ ] `docs/db_datamodel.md` updated with `episode_bookmarks` table
- [ ] Table count updated in header (42 → 43)
- [ ] `docs/api-design.md` updated with 4 new endpoints
- [ ] OpenAPI docs accessible at `/docs`
- [ ] All code has docstrings

### ✅ Code Quality Verification

- [ ] All tests pass: `pytest backend/tests/`
- [ ] Overall coverage ≥85%: `pytest --cov=backend --cov-report=term-missing`
- [ ] Linting passes: `ruff check backend/`
- [ ] Type checking passes: `mypy backend/`
- [ ] No security issues: `bandit -r backend/`

---

## Pain Point Mitigations (CRITICAL)

### 🚨 Pain Point 1: Database Changes Without Documentation

**MITIGATION**:
- ❌ NEVER create a migration without updating `docs/db_datamodel.md`
- ✅ Update documentation BEFORE committing migration
- ✅ Follow exact format from existing table entries
- ✅ Update table count in header
- ✅ Update "Referenced By" sections in related tables

### 🚨 Pain Point 2: Tests Written After Implementation

**MITIGATION**:
- ❌ NEVER write implementation code before tests
- ✅ Follow RED-GREEN-REFACTOR strictly
- ✅ Write the test, watch it fail, then implement
- ✅ If you wrote implementation first, DELETE IT and start over with tests

### 🚨 Pain Point 3: Missing Error Handling

**MITIGATION**:
- ❌ NEVER assume operations will succeed
- ✅ Add try/except blocks for database operations
- ✅ Test all error cases with dedicated tests
- ✅ Return proper HTTP status codes
- ✅ Include helpful error messages

### 🚨 Pain Point 4: Missing Authorization Checks

**MITIGATION**:
- ❌ NEVER allow users to access other users' data
- ✅ Check `user_id` matches `current_user.user_id` in all operations
- ✅ Write tests for unauthorized access attempts
- ✅ Return 403 Forbidden, not 404 Not Found

### 🚨 Pain Point 5: Missing Logging

**MITIGATION**:
- ❌ NEVER implement operations without logging
- ✅ Use structlog for structured logging
- ✅ Log: attempt, success, failure, authorization failures
- ✅ Include context: user_id, episode_id, bookmark_id

---

## Test Coverage Requirements

### Minimum Coverage Targets

- **Unit Tests**: 90%+ coverage for `BookmarkService`
- **Integration Tests**: 85%+ coverage for API endpoints
- **Overall**: 85%+ coverage for all new code

### Coverage Report

After implementation, generate coverage report:

```bash
cd backend
pytest --cov=app/services/bookmark_service --cov=app/api/v1/bookmarks --cov-report=html --cov-report=term-missing
```

View HTML report:
```bash
open htmlcov/index.html
```

### Coverage Enforcement

- ❌ DO NOT commit code with coverage <85%
- ✅ If coverage is low, write more tests before continuing
- ✅ Aim for 90%+ coverage on service layer

---

## Common Mistakes to Avoid

### ❌ MISTAKE 1: Skipping TDD
```python
# WRONG: Writing implementation first
def create_bookmark(user_id, episode_id):
    # Implementation here...
    pass

# Then writing tests later
def test_create_bookmark():
    # Test here...
```

### ✅ CORRECT: TDD Approach
```python
# Step 1: Write test FIRST (RED)
def test_create_bookmark_success():
    service = BookmarkService(db)
    result = await service.create_bookmark(user_id=123, episode_id=456)
    assert result.bookmark_id is not None  # Test FAILS - function doesn't exist

# Step 2: Implement minimal code (GREEN)
async def create_bookmark(self, user_id: int, episode_id: int):
    bookmark = EpisodeBookmark(user_id=user_id, episode_id=episode_id)
    self.db.add(bookmark)
    await self.db.commit()
    await self.db.refresh(bookmark)
    return BookmarkResponse.model_validate(bookmark)  # Test PASSES

# Step 3: Add more tests for edge cases (RED again)
def test_create_bookmark_duplicate():
    # ... test duplicate handling
```

### ❌ MISTAKE 2: Missing Authorization Checks
```python
# WRONG: Allowing any user to delete any bookmark
async def delete_bookmark(self, bookmark_id: int):
    bookmark = await self.db.get(EpisodeBookmark, bookmark_id)
    await self.db.delete(bookmark)  # SECURITY ISSUE!
```

### ✅ CORRECT: With Authorization
```python
# RIGHT: Check ownership before deletion
async def delete_bookmark(self, user_id: int, bookmark_id: int):
    bookmark = await self.db.get(EpisodeBookmark, bookmark_id)
    if bookmark.user_id != user_id:
        raise UnauthorizedError("Not your bookmark")
    await self.db.delete(bookmark)
```

### ❌ MISTAKE 3: Missing Pagination Validation
```python
# WRONG: Not validating pagination params
async def list_bookmarks(self, user_id: int, page: int, page_size: int):
    offset = (page - 1) * page_size  # Could be negative!
    # ... query with offset
```

### ✅ CORRECT: With Validation
```python
# RIGHT: Validate and sanitize pagination
async def list_bookmarks(self, user_id: int, page: int, page_size: int):
    page = max(1, page)  # Minimum page 1
    page_size = min(max(1, page_size), 100)  # Between 1-100
    offset = (page - 1) * page_size
    # ... safe query
```

---

## Implementation Report Requirements

When implementation is complete, create a report:

**File**: `docs/reports/F032-Part1-implementation-report.md`

Include:

1. **Summary**:
   - What was implemented
   - Files created/modified
   - Test coverage achieved

2. **Database Changes**:
   - Migration file location
   - Tables added
   - Indexes created

3. **API Endpoints**:
   - List all 4 endpoints with URLs
   - Example requests/responses

4. **Test Results**:
   - Unit test count and coverage
   - Integration test count and coverage
   - Overall coverage percentage

5. **Challenges & Solutions**:
   - Any issues encountered
   - How they were resolved

6. **Next Steps**:
   - Ready for code review
   - Ready for Part 2 (Frontend) implementation

---

## Definition of Done

This implementation is COMPLETE when ALL of the following are true:

- ✅ All 24 unit tests pass
- ✅ All 21 integration tests pass
- ✅ Test coverage ≥85% overall, ≥90% for service layer
- ✅ Database migration tested (upgrade + downgrade)
- ✅ `docs/db_datamodel.md` updated
- ✅ `docs/api-design.md` updated
- ✅ OpenAPI docs accessible at `/docs`
- ✅ Linting passes (ruff)
- ✅ Type checking passes (mypy)
- ✅ Security scan passes (bandit)
- ✅ No TODO comments in code
- ✅ No placeholder/stub functions
- ✅ All functions have docstrings
- ✅ Implementation report created

---

## Final Reminders

### CRITICAL RULES

1. **TDD is MANDATORY**: Write tests BEFORE implementation, every time
2. **No Partial Work**: Complete everything, no TODOs, no stubs
3. **Document First**: Update docs BEFORE committing code
4. **Test Coverage**: 85%+ minimum, 90%+ for service layer
5. **Authorization**: Always check user owns the resource
6. **Logging**: Structured logging for all operations
7. **Error Handling**: Test all error cases

### SUCCESS CRITERIA

This implementation succeeds when:
- All tests pass with ≥85% coverage
- Documentation is complete and accurate
- Code follows PodForger standards
- No security vulnerabilities
- Ready for code review (Part 1 complete)
- Backend API ready for frontend integration (Part 2)

---

**Good luck with implementation! Follow TDD strictly and you'll succeed.**

---

**Document End - F032-Part1 Implementation Prompt**
