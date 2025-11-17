# Workflow B: Fast Track

**Version**: 1.0
**Last Updated**: 2025-11-14
**Status**: Active

---

## Overview

Workflow B is a **streamlined 6-phase workflow** for bug fixes, small features, and low-risk changes that don't require contract modifications or architectural changes. This workflow optimizes for speed and efficiency while maintaining quality standards.

**Use Cases**:
- Bug fixes (logic errors, UI issues, validation bugs)
- Frontend-only changes (styling, UI improvements, component updates)
- Backend-only changes (business logic, refactoring, performance optimization)
- Documentation updates
- Configuration changes
- Refactoring without API contract changes
- Small feature additions within existing contracts

**NOT Suitable For** (Use Workflow A Instead):
- OpenAPI contract changes (new endpoints, schema modifications)
- Database schema changes (new tables, columns, constraints)
- Multi-component architectural changes
- New integration points (third-party APIs, services)
- Security-sensitive changes (authentication, authorization, encryption)
- Breaking changes or major refactoring

**Key Characteristics**:
- **6 phases** vs 9 phases (Workflow A)
- **3-4 agent calls** vs 7-10 agent calls
- **Estimated time**: 30-90 minutes vs 2-4 hours
- **Risk level**: Low to Medium only
- **Human checkpoints**: 1-2 vs 3-4
- **Documentation updates**: Lightweight vs comprehensive

---

## Workflow Selection Decision

### Task Analyzer Checklist

When Task Analyzer Agent evaluates a task, it uses this checklist to determine workflow:

**Automatic Workflow A Triggers** (Any ONE triggers full pipeline):
- ✅ OpenAPI contract modification required
- ✅ Database schema changes (tables, columns, constraints)
- ✅ New endpoint creation
- ✅ Multi-component changes (backend + frontend + database)
- ✅ Security-sensitive modifications
- ✅ Breaking changes to existing APIs
- ✅ New third-party integrations
- ✅ Architecture changes

**Workflow B Eligibility** (ALL must be true):
- ✅ No contract changes required
- ✅ No database schema changes
- ✅ Changes within single layer (frontend OR backend OR docs)
- ✅ Low to medium risk (score 0-5 out of 10)
- ✅ Existing tests cover affected functionality
- ✅ No breaking changes
- ✅ No new dependencies or integrations

**Example Decisions**:

| Task | Workflow | Reason |
|------|----------|--------|
| Fix validation bug in episode creation | **B** | Backend-only, no contract change, existing tests |
| Update UI styling for podcast list | **B** | Frontend-only, no logic change |
| Add new endpoint /episodes/{id}/export | **A** | New endpoint requires contract definition |
| Fix N+1 query in RSS fetch | **B** | Backend optimization, no API change |
| Add segment reordering feature | **A** | Requires contract + DB + frontend changes |
| Update README.md documentation | **B** | Documentation-only change |
| Refactor episode service (no API change) | **B** | Internal refactoring, contracts unchanged |
| Add new caster personality field | **A** | DB schema change + migration required |

---

## Phase 0: Task Analysis & Workflow Confirmation

**Agent**: Task Analyzer Agent
**Inputs**: GitHub issue, user request, bug report
**Outputs**: Task analysis report, workflow confirmation, impact assessment
**Estimated Time**: 5-10 minutes

### Objectives

1. **Validate Workflow B eligibility** - Confirm no contract/schema changes needed
2. **Identify affected components** - Pinpoint exact files, functions, tests to modify
3. **Assess risk level** - Low (0-2), Medium (3-5) - High (6+) escalates to Workflow A
4. **Define success criteria** - Clear, testable outcomes
5. **Estimate effort** - Time, agent calls, human review requirements

### Task Analysis Report Template

```markdown
# Task Analysis Report - Workflow B

**Task ID**: [GitHub Issue #123 or Task Description]
**Date**: 2025-11-14
**Analyzer**: Task Analyzer Agent

---

## 1. Task Summary

**Description**: [Clear, concise description of what needs to be done]

**Type**: [Bug Fix | Feature Enhancement | Refactoring | Documentation | Configuration]

**Affected Layer**: [Frontend | Backend | Documentation | Configuration]

---

## 2. Workflow Validation

**Workflow B Eligibility**: ✅ CONFIRMED / ❌ ESCALATE TO WORKFLOW A

**Validation Checklist**:
- [ ] No OpenAPI contract changes required
- [ ] No database schema modifications
- [ ] Single-layer change (not multi-component)
- [ ] Risk score ≤ 5 (Low to Medium)
- [ ] Existing test coverage adequate
- [ ] No breaking changes
- [ ] No new dependencies

**Escalation Triggers Found**: [None | List if escalating to Workflow A]

---

## 3. Impact Analysis

### Affected Components

**Files to Modify**:
```
backend/app/api/v1/endpoints/episodes.py:45-67
backend/app/services/episode_service.py:123-145
tests/api/test_episodes.py:89-112
```

**Dependencies**:
- [List functions, classes, modules that depend on changes]
- [Identify potential ripple effects]

**Existing Tests**:
- ✅ `tests/api/test_episodes.py::test_create_episode` - Covers affected code
- ✅ `tests/services/test_episode_service.py::test_generate_segments` - Needs update
- ⚠️ No E2E test for segment ordering edge case

---

## 4. Risk Assessment

**Risk Score**: [0-5] (0=Trivial, 1-2=Low, 3-5=Medium)

**Risk Factors**:
- **Complexity**: [0-2] - [Simple logic | Moderate complexity | Complex algorithm]
- **Test Coverage**: [0-2] - [90%+ | 70-89% | <70%]
- **User Impact**: [0-2] - [Internal only | Low user impact | Medium impact]

**Risk Score Calculation**: [Complexity] + [Test Coverage] + [User Impact] = [Total]

**Mitigation**:
- [List specific actions to reduce risk]
- [Example: Add test for edge case, manual QA for user flow]

---

## 5. Implementation Strategy

### Approach

[Describe implementation approach - backend fix, frontend update, refactoring strategy]

**Key Changes**:
1. [Change 1 with file reference]
2. [Change 2 with file reference]
3. [Change 3 with file reference]

**Test Strategy**:
- **Existing Tests to Update**: [List with file paths]
- **New Tests Required**: [List if any]
- **Manual Testing**: [Describe if needed]

---

## 6. Success Criteria

**Functional Requirements**:
- [ ] [Specific behavior 1 works correctly]
- [ ] [Specific behavior 2 works correctly]
- [ ] [Edge case handled properly]

**Quality Requirements**:
- [ ] All existing tests pass
- [ ] Updated tests pass
- [ ] Code coverage ≥ 80%
- [ ] Linting passes (ruff/eslint)
- [ ] Type checking passes (mypy/tsc)

**Performance Requirements** (if applicable):
- [ ] [Response time < X ms]
- [ ] [Database queries ≤ Y]

---

## 7. Effort Estimate

**Agent Calls**: 3-4
- Phase 0: Task Analysis (this report)
- Phase 1-2: Implementation + TDD (1 agent)
- Phase 3: Test Impact Analysis (1 agent)
- Phase 4-5: Code Review + Approval (1 agent)

**Estimated Time**: 45-90 minutes

**Human Checkpoints**: 1 (Final approval before merge)

---

## 8. Rollback Plan

**If Issues Found**:
1. Revert commit: `git revert <commit-hash>`
2. Database: [No migration to rollback | Rollback migration: alembic downgrade -1]
3. Feature flag: [N/A | Disable feature: set `enable_feature_X=false`]

**Low Risk**: Changes can be reverted cleanly with single git revert

---

## 9. Decision

**Selected Workflow**: Workflow B (Fast Track)

**Rationale**: [Explain why Workflow B is appropriate - single layer, no contracts, low risk, etc.]

**Next Phase**: Phase 1 - Impact Analysis & Test Planning

---

**Approver**: Task Analyzer Agent
**Timestamp**: 2025-11-14T10:30:00Z
```

---

## Phase 1: Impact Analysis & Test Planning

**Agent**: Implementation Agent (Backend or Frontend)
**Inputs**: Task analysis report from Phase 0
**Outputs**: Impact analysis, test plan, implementation scaffolding
**Estimated Time**: 10-15 minutes

### Objectives

1. **Analyze code dependencies** - Identify all files, functions, classes affected
2. **Review existing tests** - Determine which tests need updates
3. **Plan test strategy** - Define new tests needed (if any)
4. **Create implementation plan** - Step-by-step approach with TDD workflow
5. **Prepare scaffolding** - Set up test structure before implementation

### Impact Analysis Report Template

```markdown
# Impact Analysis & Test Plan

**Task**: [Task description from Phase 0]
**Agent**: [Backend Implementation Agent | Frontend Implementation Agent]
**Date**: 2025-11-14

---

## 1. Code Dependency Analysis

### Files to Modify

**Primary Changes**:
```python
# backend/app/services/episode_service.py
class EpisodeService:
    async def create_episode(self, podcast_id: int, date: str) -> Episode:
        # Lines 123-145 need modification
        # CHANGE: Add validation for duplicate episode on same date
        pass
```

**Secondary Changes** (ripple effects):
```python
# backend/app/api/v1/endpoints/episodes.py
# Lines 45-67: Update error handling to catch DuplicateEpisodeError
```

### Dependency Graph

```
episode_service.py::create_episode()
  ↓ Called by
  ├─ endpoints/episodes.py::create_episode_endpoint() [MODIFY]
  └─ tasks/scheduled_generation.py::auto_generate_episode() [NO CHANGE]
```

**Impact Scope**: 2 files, 3 functions, ~40 lines of code

---

## 2. Existing Test Analysis

### Tests Requiring Updates

**1. tests/api/test_episodes.py**
```python
# Test: test_create_episode_success()
# Status: ✅ PASSING - Will need update for new validation
# Lines: 89-112
# Required Change: Add assertion for duplicate detection

# Test: test_create_episode_invalid_podcast()
# Status: ✅ PASSING - No change needed
```

**2. tests/services/test_episode_service.py**
```python
# Test: test_create_episode_validates_date_format()
# Status: ✅ PASSING - No change needed

# Test: test_create_episode_duplicate_handling()
# Status: ❌ DOES NOT EXIST - NEW TEST REQUIRED
```

### Test Coverage Gaps

**Missing Tests** (to be added):
1. `test_create_episode_prevents_duplicate_on_same_date()` - Core functionality
2. `test_create_episode_allows_different_dates()` - Ensure no false positives
3. `test_api_returns_409_on_duplicate_episode()` - API-level behavior

**Current Coverage**: 78% (episode_service.py)
**Target Coverage**: 85% (with new tests)

---

## 3. Test Strategy

### Test Plan

**Test Category**: Unit Tests (primary), Integration Tests (secondary)

**TDD Workflow**:

#### 🔴 RED Phase: Write Failing Tests

**Test 1: Service Layer**
```python
# tests/services/test_episode_service.py

@pytest.mark.asyncio
async def test_create_episode_prevents_duplicate_on_same_date(test_db, sample_podcast):
    """Should raise DuplicateEpisodeError when creating episode on existing date"""
    service = EpisodeService(test_db)

    # Create first episode
    episode1 = await service.create_episode(
        podcast_id=sample_podcast.id,
        date="2025-10-25"
    )
    assert episode1.id is not None

    # Attempt duplicate - should fail
    with pytest.raises(DuplicateEpisodeError, match="Episode already exists"):
        await service.create_episode(
            podcast_id=sample_podcast.id,
            date="2025-10-25"
        )
```

**Test 2: API Layer**
```python
# tests/api/test_episodes.py

def test_create_episode_returns_409_on_duplicate(client: TestClient, sample_podcast):
    """POST /episodes with duplicate date returns 409 Conflict"""

    # Create first episode
    response1 = client.post(
        "/api/episodes/generate",
        json={"podcast_id": sample_podcast.id, "date": "2025-10-25"}
    )
    assert response1.status_code == 202

    # Attempt duplicate
    response2 = client.post(
        "/api/episodes/generate",
        json={"podcast_id": sample_podcast.id, "date": "2025-10-25"}
    )
    assert response2.status_code == 409
    assert "already exists" in response2.json()["detail"].lower()
```

**Test 3: Edge Case**
```python
@pytest.mark.asyncio
async def test_create_episode_allows_different_dates(test_db, sample_podcast):
    """Should allow multiple episodes for same podcast on different dates"""
    service = EpisodeService(test_db)

    episode1 = await service.create_episode(sample_podcast.id, "2025-10-25")
    episode2 = await service.create_episode(sample_podcast.id, "2025-10-26")

    assert episode1.id != episode2.id
    assert episode1.date != episode2.date
```

#### 🟢 GREEN Phase: Minimal Implementation

**Step 1: Define Exception**
```python
# backend/app/core/exceptions.py

class DuplicateEpisodeError(Exception):
    """Raised when attempting to create duplicate episode"""
    def __init__(self, podcast_id: int, date: str):
        self.podcast_id = podcast_id
        self.date = date
        super().__init__(f"Episode for podcast {podcast_id} on {date} already exists")
```

**Step 2: Service Layer Implementation**
```python
# backend/app/services/episode_service.py

async def create_episode(self, podcast_id: int, date: str) -> Episode:
    """Create new episode with duplicate detection"""

    # Check for existing episode on same date
    existing = await self.db.execute(
        select(Episode)
        .where(Episode.podcast_id == podcast_id)
        .where(Episode.date == date)
    )
    if existing.scalar_one_or_none():
        raise DuplicateEpisodeError(podcast_id, date)

    # Create episode (existing logic)
    episode = Episode(podcast_id=podcast_id, date=date, status="pending")
    self.db.add(episode)
    await self.db.commit()
    await self.db.refresh(episode)

    return episode
```

**Step 3: API Error Handling**
```python
# backend/app/api/v1/endpoints/episodes.py

@router.post("/episodes/generate", status_code=status.HTTP_202_ACCEPTED)
async def create_episode_endpoint(request: EpisodeGenerateRequest, ...):
    try:
        episode = await episode_service.create_episode(
            podcast_id=request.podcast_id,
            date=request.date
        )
        return {"episode_id": episode.id, "status": episode.status}

    except DuplicateEpisodeError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Episode already exists for podcast {e.podcast_id} on {e.date}"
        )
```

#### 🔵 REFACTOR Phase: Optimize

**Potential Improvements**:
1. Add database unique constraint: `CREATE UNIQUE INDEX idx_episode_podcast_date ON episodes(podcast_id, date)`
2. Cache episode existence check for performance
3. Extract validation logic to separate validator class

**Decision**: Add unique constraint in future DB migration (not in this task scope)

---

## 4. Implementation Checklist

**Pre-Implementation**:
- [x] Analyze code dependencies
- [x] Review existing tests
- [x] Identify test coverage gaps
- [x] Write comprehensive test plan

**Implementation Steps** (TDD Order):
1. [ ] 🔴 Write `test_create_episode_prevents_duplicate_on_same_date()` (FAILS)
2. [ ] 🔴 Write `test_create_episode_returns_409_on_duplicate()` (FAILS)
3. [ ] 🔴 Write `test_create_episode_allows_different_dates()` (FAILS)
4. [ ] 🟢 Implement `DuplicateEpisodeError` exception
5. [ ] 🟢 Add duplicate check to `episode_service.create_episode()`
6. [ ] 🟢 Update API endpoint error handling
7. [ ] 🟢 Run tests - ALL PASS
8. [ ] 🔵 Refactor: Extract validation logic (if needed)
9. [ ] 🔵 Run tests again - STILL PASS

**Validation**:
- [ ] All tests pass: `pytest tests/services/test_episode_service.py tests/api/test_episodes.py`
- [ ] Coverage check: `pytest --cov=backend/app/services/episode_service --cov-report=term-missing`
- [ ] Type check: `mypy backend/app/services/episode_service.py`
- [ ] Lint: `ruff check backend/app/services/ backend/app/api/v1/endpoints/`

---

## 5. Documentation Updates

**Code Documentation**:
```python
async def create_episode(self, podcast_id: int, date: str) -> Episode:
    """Create new episode with duplicate detection.

    Args:
        podcast_id: ID of the podcast
        date: Episode date in YYYY-MM-DD format

    Returns:
        Created Episode object

    Raises:
        DuplicateEpisodeError: If episode already exists for this podcast and date

    Example:
        >>> episode = await service.create_episode(podcast_id=123, date="2025-10-25")
        >>> print(episode.status)
        "pending"
    """
```

**API Documentation** (FastAPI auto-generates, but enhance with example):
```python
@router.post(
    "/episodes/generate",
    status_code=status.HTTP_202_ACCEPTED,
    responses={
        409: {
            "description": "Episode already exists for this date",
            "content": {
                "application/json": {
                    "example": {"detail": "Episode already exists for podcast 123 on 2025-10-25"}
                }
            }
        }
    }
)
```

**No Other Documentation Changes Required** (no contract, schema, or architecture changes)

---

## 6. Risk Mitigation

**Identified Risks**:
1. **Risk**: Database constraint violation if unique index exists
   - **Mitigation**: Check for exception before database insert
   - **Testing**: Test with and without unique constraint

2. **Risk**: Race condition if two requests create episode simultaneously
   - **Mitigation**: Database transaction isolation handles this
   - **Note**: Future enhancement could add optimistic locking

3. **Risk**: Existing code expects episode creation to always succeed
   - **Mitigation**: Review all callers of `create_episode()` (done - only 2 callers, both handle exceptions)

---

## 7. Estimated Effort

**Implementation Time**: 30-45 minutes
- Write tests: 15 minutes
- Implement code: 15 minutes
- Refactor + validate: 10 minutes
- Documentation: 5 minutes

**Lines of Code**:
- Tests: ~60 lines (3 new tests)
- Implementation: ~25 lines (exception + validation + error handling)
- Documentation: ~10 lines (docstrings)
- **Total**: ~95 lines

---

**Next Phase**: Phase 2 - Implementation (TDD Red-Green-Refactor)

---

**Prepared by**: Backend Implementation Agent
**Timestamp**: 2025-11-14T10:45:00Z
```

---

## Phase 2: Implementation (TDD Red-Green-Refactor)

**Agent**: Implementation Agent (Backend or Frontend)
**Inputs**: Impact analysis and test plan from Phase 1
**Outputs**: Implemented code with tests, updated files committed to feature branch
**Estimated Time**: 30-60 minutes

### Objectives

1. **Execute TDD workflow** - Red (failing tests) → Green (passing implementation) → Refactor (optimize)
2. **Implement changes** - Write production-ready code following test plan
3. **Validate locally** - Run tests, type checks, linting
4. **Document code** - Add docstrings, comments for complex logic
5. **Commit changes** - Create clean git commits with descriptive messages

### TDD Execution Pattern

#### 🔴 RED Phase: Write Failing Tests First

**MANDATORY**: All tests must fail initially (proves they test something)

```bash
# Step 1: Write test files
# Step 2: Run tests - EXPECT FAILURES
pytest tests/services/test_episode_service.py::test_create_episode_prevents_duplicate_on_same_date -v

# Output (expected):
# FAILED - AttributeError: 'EpisodeService' has no attribute 'DuplicateEpisodeError'
# ✅ GOOD: Test fails because implementation doesn't exist yet
```

**Test Files Created**:
1. `tests/services/test_episode_service.py` - Updated with 2 new tests
2. `tests/api/test_episodes.py` - Updated with 1 new test

**Verify Red State**:
```bash
pytest tests/ -v --tb=short
# All new tests should show FAILED status
# Existing tests should still PASS (no regression)
```

#### 🟢 GREEN Phase: Minimal Implementation to Pass

**Goal**: Get all tests passing with simplest possible code

**Implementation Order**:

**1. Define Exception**
```python
# backend/app/core/exceptions.py

class DuplicateEpisodeError(Exception):
    """Raised when attempting to create duplicate episode for same podcast and date.

    This exception is raised by EpisodeService when a client attempts to create
    an episode that would violate the one-episode-per-day-per-podcast constraint.

    Attributes:
        podcast_id: ID of the podcast
        date: Episode date that conflicts (YYYY-MM-DD format)
        message: Human-readable error message
    """

    def __init__(self, podcast_id: int, date: str):
        self.podcast_id = podcast_id
        self.date = date
        self.message = f"Episode already exists for podcast {podcast_id} on {date}"
        super().__init__(self.message)
```

**Run tests**: Some should now pass, others still fail (expected)

**2. Service Layer Implementation**
```python
# backend/app/services/episode_service.py

from sqlalchemy import select
from backend.app.models.episode import Episode
from backend.app.core.exceptions import DuplicateEpisodeError

class EpisodeService:
    """Service for episode business logic and database operations"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_episode(
        self,
        podcast_id: int,
        date: str,
        status: str = "pending"
    ) -> Episode:
        """Create new episode with duplicate detection.

        Checks for existing episode on the same date for the same podcast
        before creating. This enforces the one-episode-per-day constraint.

        Args:
            podcast_id: ID of the podcast
            date: Episode date in YYYY-MM-DD format
            status: Initial episode status (default: "pending")

        Returns:
            Created Episode object with generated ID

        Raises:
            DuplicateEpisodeError: If episode already exists for this podcast and date
            ValueError: If date format is invalid

        Example:
            >>> service = EpisodeService(db)
            >>> episode = await service.create_episode(podcast_id=123, date="2025-10-25")
            >>> print(episode.id)
            456
        """

        # Validate date format (basic validation)
        if not date or len(date) != 10:
            raise ValueError(f"Invalid date format: {date}. Expected YYYY-MM-DD")

        # Check for existing episode on same date
        query = select(Episode).where(
            Episode.podcast_id == podcast_id,
            Episode.date == date
        )
        result = await self.db.execute(query)
        existing_episode = result.scalar_one_or_none()

        if existing_episode:
            raise DuplicateEpisodeError(podcast_id, date)

        # Create new episode
        episode = Episode(
            podcast_id=podcast_id,
            date=date,
            status=status
        )

        self.db.add(episode)
        await self.db.commit()
        await self.db.refresh(episode)

        return episode
```

**Run tests**: Service tests should now pass

**3. API Error Handling**
```python
# backend/app/api/v1/endpoints/episodes.py

from fastapi import APIRouter, Depends, HTTPException, status
from backend.app.core.exceptions import DuplicateEpisodeError
from backend.app.services.episode_service import EpisodeService

router = APIRouter(tags=["episodes"])

@router.post(
    "/episodes/generate",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Generate new episode",
    responses={
        202: {"description": "Episode generation started"},
        404: {"description": "Podcast not found"},
        409: {"description": "Episode already exists for this date"},
        422: {"description": "Invalid request data"}
    }
)
async def create_episode_endpoint(
    request: EpisodeGenerateRequest,
    episode_service: EpisodeService = Depends(get_episode_service)
):
    """Generate new podcast episode (async).

    Creates a new episode and queues it for content generation. The process
    is asynchronous - this endpoint returns immediately with episode_id.
    Use GET /episodes/{episode_id} to check generation status.

    Raises:
        409 Conflict: If episode already exists for this podcast and date
        404 Not Found: If podcast_id doesn't exist
    """

    try:
        episode = await episode_service.create_episode(
            podcast_id=request.podcast_id,
            date=request.date
        )

        return {
            "episode_id": episode.id,
            "status": episode.status,
            "message": "Episode generation started"
        }

    except DuplicateEpisodeError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=e.message
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
```

**Run ALL tests**: All tests should now pass ✅

```bash
pytest tests/services/test_episode_service.py tests/api/test_episodes.py -v

# Expected output:
# tests/services/test_episode_service.py::test_create_episode_prevents_duplicate_on_same_date PASSED
# tests/services/test_episode_service.py::test_create_episode_allows_different_dates PASSED
# tests/api/test_episodes.py::test_create_episode_returns_409_on_duplicate PASSED
# ... (all other existing tests PASSED)
#
# ✅ ALL TESTS PASSING - GREEN STATE ACHIEVED
```

#### 🔵 REFACTOR Phase: Optimize and Clean

**Goal**: Improve code quality without changing behavior (tests still pass)

**Refactoring Opportunities**:

**1. Extract Date Validation**
```python
# backend/app/core/validators.py

from datetime import datetime

def validate_episode_date(date: str) -> str:
    """Validate and normalize episode date.

    Args:
        date: Date string in YYYY-MM-DD format

    Returns:
        Validated date string

    Raises:
        ValueError: If date format is invalid or date is in future
    """
    try:
        parsed_date = datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"Invalid date format: {date}. Expected YYYY-MM-DD")

    # Optional: Prevent future dates
    if parsed_date > datetime.now():
        raise ValueError(f"Episode date cannot be in the future: {date}")

    return date
```

**Update service to use validator**:
```python
# backend/app/services/episode_service.py

from backend.app.core.validators import validate_episode_date

async def create_episode(self, podcast_id: int, date: str, status: str = "pending") -> Episode:
    """Create new episode with duplicate detection."""

    # Use extracted validator
    validated_date = validate_episode_date(date)

    # Check for existing episode
    query = select(Episode).where(
        Episode.podcast_id == podcast_id,
        Episode.date == validated_date
    )
    # ... rest of implementation
```

**Run tests again**: Should still pass after refactoring

**2. Performance Optimization** (if needed)
```python
# If duplicate checks become bottleneck, add database index
# Future migration (not in this task):
# CREATE UNIQUE INDEX idx_episode_podcast_date ON episodes(podcast_id, date);
```

**3. Code Cleanup**
- Remove any commented-out code
- Ensure consistent formatting (run ruff)
- Add type hints where missing
- Improve variable names for clarity

**Final Validation After Refactoring**:
```bash
# All tests still pass
pytest tests/services/test_episode_service.py tests/api/test_episodes.py -v

# Type checking passes
mypy backend/app/services/episode_service.py backend/app/api/v1/endpoints/episodes.py

# Linting passes
ruff check backend/app/

# Code coverage maintained or improved
pytest --cov=backend/app/services/episode_service --cov-report=term-missing
# Expected: 85%+ coverage (was 78%, now 85% with new tests)
```

### Implementation Quality Checklist

**Code Quality**:
- [x] All functions have docstrings (Google style)
- [x] Type hints for all function signatures
- [x] Error handling for edge cases
- [x] No hardcoded values (use constants/config)
- [x] No commented-out code
- [x] Consistent naming conventions (snake_case for Python)

**Testing**:
- [x] All new tests pass
- [x] All existing tests still pass (no regression)
- [x] Code coverage ≥ 80% for modified files
- [x] Edge cases tested (duplicate detection, different dates, invalid dates)
- [x] Error conditions tested (DuplicateEpisodeError, ValueError)

**Validation**:
- [x] Type checking passes (mypy)
- [x] Linting passes (ruff)
- [x] No security vulnerabilities introduced
- [x] Performance acceptable (no N+1 queries)

**Documentation**:
- [x] Function docstrings complete
- [x] API endpoint documented (FastAPI auto-docs enhanced)
- [x] Complex logic has explanatory comments
- [x] Exception messages are clear and actionable

### Git Commit Strategy

**Commit Pattern**: Atomic commits with descriptive messages

**Example Commits**:

```bash
# Commit 1: Tests (Red Phase)
git add tests/services/test_episode_service.py tests/api/test_episodes.py
git commit -m "Add tests for episode duplicate detection

- test_create_episode_prevents_duplicate_on_same_date
- test_create_episode_allows_different_dates
- test_create_episode_returns_409_on_duplicate

Tests currently FAILING (Red phase - implementation next)"

# Commit 2: Implementation (Green Phase)
git add backend/app/core/exceptions.py \
        backend/app/services/episode_service.py \
        backend/app/api/v1/endpoints/episodes.py

git commit -m "Implement episode duplicate detection

- Add DuplicateEpisodeError exception
- Add duplicate check to EpisodeService.create_episode()
- Update API endpoint to return 409 on duplicate
- All tests now PASSING (Green phase)"

# Commit 3: Refactoring (Blue Phase)
git add backend/app/core/validators.py \
        backend/app/services/episode_service.py

git commit -m "Refactor: Extract date validation logic

- Create validate_episode_date() validator function
- Improve error messages for invalid dates
- All tests still passing after refactoring"
```

**DO NOT** squash commits until approved - keep TDD history visible for review

---

## Phase 3: Test Impact Analysis

**Agent**: Test Impact Analyzer Agent
**Inputs**: Code changes from Phase 2
**Outputs**: Test impact report, updated test files (if needed)
**Estimated Time**: 10-15 minutes

### Objectives

1. **Identify affected tests** - Find all tests that import or call modified code
2. **Categorize test status** - Expected failures vs unexpected failures
3. **Update outdated tests** - Fix tests that expect old behavior
4. **Verify test coverage** - Ensure changes don't reduce coverage
5. **Document test changes** - Explain why tests were updated

### Test Impact Detection Strategy

**Automated Detection** (grep-based):

```bash
# Find tests that import modified modules
grep -r "from backend.app.services.episode_service import" tests/
grep -r "import.*EpisodeService" tests/

# Find tests calling modified functions
grep -r "create_episode(" tests/

# Find tests with hardcoded expectations that might break
grep -r "status_code == 200" tests/api/test_episodes.py  # Might expect 409 now
grep -r "DuplicateEpisode" tests/  # Should find nothing if this is new feature
```

### Test Impact Report Template

```markdown
# Test Impact Analysis Report

**Task**: Episode Duplicate Detection
**Changes**: `episode_service.py`, `episodes.py`, `exceptions.py`
**Agent**: Test Impact Analyzer Agent
**Date**: 2025-11-14

---

## 1. Affected Test Detection

### Tests Importing Modified Code

**Direct Imports**:
```bash
$ grep -r "EpisodeService" tests/

tests/services/test_episode_service.py:5: from backend.app.services.episode_service import EpisodeService
tests/api/test_episodes.py:8: # Uses EpisodeService via dependency injection
tests/integration/test_episode_workflow.py:12: from backend.app.services.episode_service import EpisodeService
```

**Function Calls**:
```bash
$ grep -r "create_episode(" tests/

tests/services/test_episode_service.py:45: episode = await service.create_episode(podcast_id=123, date="2025-10-25")
tests/services/test_episode_service.py:67: await service.create_episode(podcast_id=123, date="2025-10-25")  # NEW TEST
tests/api/test_episodes.py:89: response = client.post("/api/episodes/generate", json={...})
tests/integration/test_episode_workflow.py:34: episode = await episode_service.create_episode(...)
```

**Total Affected Test Files**: 3
- `tests/services/test_episode_service.py` - UPDATED (new tests added)
- `tests/api/test_episodes.py` - UPDATED (new test added)
- `tests/integration/test_episode_workflow.py` - REVIEW NEEDED

---

## 2. Test Execution Results

### Before Implementation (Baseline)

```bash
$ pytest tests/ -v

tests/services/test_episode_service.py::test_create_episode_success PASSED
tests/services/test_episode_service.py::test_create_episode_invalid_podcast PASSED
tests/api/test_episodes.py::test_create_episode_returns_202 PASSED
tests/integration/test_episode_workflow.py::test_full_episode_generation PASSED

✅ All 15 tests PASSED (baseline)
```

### After Implementation

```bash
$ pytest tests/ -v

tests/services/test_episode_service.py::test_create_episode_success PASSED
tests/services/test_episode_service.py::test_create_episode_prevents_duplicate_on_same_date PASSED  # NEW
tests/services/test_episode_service.py::test_create_episode_allows_different_dates PASSED  # NEW
tests/api/test_episodes.py::test_create_episode_returns_202 PASSED
tests/api/test_episodes.py::test_create_episode_returns_409_on_duplicate PASSED  # NEW
tests/integration/test_episode_workflow.py::test_full_episode_generation PASSED

✅ All 18 tests PASSED (3 new tests added, 0 failures)
```

---

## 3. Test Categorization

### Expected Changes (New Tests Added)

**Category**: Intentional additions to test new functionality

| Test | Status | Reason |
|------|--------|--------|
| `test_create_episode_prevents_duplicate_on_same_date` | ✅ NEW | Tests core duplicate detection logic |
| `test_create_episode_allows_different_dates` | ✅ NEW | Tests edge case (no false positives) |
| `test_create_episode_returns_409_on_duplicate` | ✅ NEW | Tests API error response |

**Action**: No changes needed - tests working as designed

### Existing Tests - No Changes Required

**Category**: Tests that still pass without modification

| Test | Status | Reason |
|------|--------|--------|
| `test_create_episode_success` | ✅ PASSING | Creates single episode, no duplicate scenario |
| `test_create_episode_invalid_podcast` | ✅ PASSING | Tests different error path (404 not 409) |
| `test_create_episode_returns_202` | ✅ PASSING | Tests successful creation, no duplicate |
| `test_full_episode_generation` | ✅ PASSING | Integration test creates unique episodes each time |

**Action**: No changes needed - tests unaffected by duplicate detection

### Potential Issues (None Found)

**Category**: Tests that might need updates (after investigation)

| Test | Investigation | Outcome |
|------|---------------|---------|
| `test_full_episode_generation` | Reviewed code - uses unique dates each time | ✅ SAFE - No changes needed |

**Action**: No issues found

---

## 4. Test Coverage Analysis

### Coverage Before Changes

```bash
$ pytest --cov=backend/app/services/episode_service --cov-report=term-missing

backend/app/services/episode_service.py    78%   45-47, 123-125
```

**Missing Coverage**:
- Lines 45-47: Error handling for invalid podcast (covered by other tests)
- Lines 123-125: Old implementation (now replaced)

### Coverage After Changes

```bash
$ pytest --cov=backend/app/services/episode_service --cov-report=term-missing

backend/app/services/episode_service.py    87%   45-47
```

**Coverage Improvement**: +9% (78% → 87%)

**Remaining Gaps**:
- Lines 45-47: Podcast validation (covered in API tests, acceptable)

**Assessment**: ✅ IMPROVED - Exceeds 80% requirement

---

## 5. Integration Test Review

### Integration Test: test_full_episode_generation

**File**: `tests/integration/test_episode_workflow.py`

**Current Implementation**:
```python
@pytest.mark.asyncio
async def test_full_episode_generation(test_db, sample_podcast):
    """Test complete episode generation workflow"""

    # Create episode
    episode_service = EpisodeService(test_db)
    episode = await episode_service.create_episode(
        podcast_id=sample_podcast.id,
        date=datetime.now().strftime("%Y-%m-%d")  # ✅ SAFE: Unique date each run
    )

    # ... rest of workflow testing
```

**Analysis**:
- ✅ Uses current date → Different each test run → No duplicate conflict
- ✅ No hardcoded dates → Won't trigger duplicate detection
- ✅ Test continues to pass without modification

**Decision**: No changes required

**Alternative Scenario** (if test used hardcoded date):
```python
# ❌ PROBLEMATIC (if this existed):
# date="2025-10-25"  # Hardcoded - would fail on second run

# ✅ FIX (if needed):
# date=f"2025-10-{random.randint(1, 28)}"  # Randomized dates
# OR
# await test_db.execute("DELETE FROM episodes")  # Clean slate each test
```

---

## 6. Test Maintenance Summary

### Tests Added (3)

| Test | File | Lines | Purpose |
|------|------|-------|---------|
| `test_create_episode_prevents_duplicate_on_same_date` | `test_episode_service.py` | 20 | Core duplicate logic |
| `test_create_episode_allows_different_dates` | `test_episode_service.py` | 15 | Edge case validation |
| `test_create_episode_returns_409_on_duplicate` | `test_episodes.py` | 18 | API error response |

**Total New Test Lines**: 53

### Tests Modified (0)

**No existing tests required changes** - Clean implementation with no breaking changes

### Tests Removed (0)

**No obsolete tests** - All existing tests remain valid

---

## 7. Test Quality Validation

**Test Isolation**: ✅ PASS
- Each test uses independent database session
- No shared state between tests
- Tests can run in any order

**Test Performance**: ✅ PASS
- All tests complete in <1 second
- No unnecessary database operations
- Efficient test fixtures

**Test Clarity**: ✅ PASS
- Descriptive test names
- Clear assertions
- Helpful error messages

**Test Coverage**: ✅ PASS
- Coverage increased 78% → 87%
- All new code paths tested
- Edge cases covered

---

## 8. Recommendations

### Immediate Actions
**None required** - All tests passing, coverage improved, no breaking changes

### Future Enhancements
1. **Database Constraint**: Add unique index on `(podcast_id, date)` for database-level enforcement
2. **Performance**: If duplicate checks become bottleneck, add caching layer
3. **Integration Test**: Consider E2E test for duplicate scenario (low priority)

---

## 9. Test Execution Summary

```bash
# Full test suite
$ pytest tests/ -v --cov=backend --cov-report=term

============================== test session starts ==============================
collected 18 items

tests/services/test_episode_service.py::test_create_episode_success PASSED
tests/services/test_episode_service.py::test_create_episode_prevents_duplicate_on_same_date PASSED
tests/services/test_episode_service.py::test_create_episode_allows_different_dates PASSED
tests/api/test_episodes.py::test_create_episode_returns_202 PASSED
tests/api/test_episodes.py::test_create_episode_returns_409_on_duplicate PASSED
tests/integration/test_episode_workflow.py::test_full_episode_generation PASSED

===================== 18 passed in 2.34s =====================

---------- coverage: platform linux, python 3.11.8 -----------
Name                                           Stmts   Miss  Cover
------------------------------------------------------------------
backend/app/services/episode_service.py           45      6    87%
backend/app/api/v1/endpoints/episodes.py          32      3    91%
backend/app/core/exceptions.py                     8      0   100%
------------------------------------------------------------------
TOTAL                                            985     42    96%
```

**✅ ALL TESTS PASSING**
**✅ COVERAGE IMPROVED**
**✅ NO BREAKING CHANGES**

---

**Next Phase**: Phase 4 - Code Review

---

**Analyzer**: Test Impact Analyzer Agent
**Timestamp**: 2025-11-14T11:30:00Z
```

---

## Phase 4: Code Review (Focused)

**Agent**: Code Reviewer Agent
**Inputs**: All code changes from Phase 2, test impact report from Phase 3
**Outputs**: Code review report with approval/rejection, change requests (if any)
**Estimated Time**: 15-20 minutes

### Objectives

1. **Architecture Review** - Verify changes align with existing patterns
2. **Security Check** - Identify potential vulnerabilities (focused on change scope)
3. **Performance Review** - Check for N+1 queries, inefficient operations
4. **Code Quality** - Assess readability, maintainability, best practices
5. **Test Quality** - Validate test coverage and effectiveness
6. **Documentation** - Verify docstrings and comments are adequate

### Code Review Focus Areas (Workflow B)

**Streamlined Review** (vs Workflow A comprehensive review):
- ✅ Focus on changed files only (not entire codebase)
- ✅ Security: SQL injection, exception handling, input validation
- ✅ Performance: Database queries, algorithmic complexity
- ✅ Patterns: Consistency with existing code conventions
- ❌ Skip: Architecture assessment (no architecture changes)
- ❌ Skip: Full OWASP audit (low-risk changes only)
- ❌ Skip: Contract compliance (no contract changes in Workflow B)

### Code Review Report Template

```markdown
# Code Review Report - Workflow B

**Task**: Episode Duplicate Detection (Bug Fix)
**Reviewer**: Code Reviewer Agent
**Date**: 2025-11-14
**Review Type**: Focused (Workflow B - Fast Track)

---

## 1. Executive Summary

**Review Outcome**: ✅ APPROVED / ⚠️ APPROVED WITH MINOR CHANGES / ❌ REJECTED

**Overall Assessment**: [One paragraph summary]

**Key Findings**:
- ✅ [Positive finding 1]
- ✅ [Positive finding 2]
- ⚠️ [Minor issue to address]

**Recommendation**: [MERGE | REQUEST CHANGES | REJECT]

---

## 2. Files Reviewed

### Changed Files (3)

| File | Lines Changed | Complexity | Risk |
|------|---------------|------------|------|
| `backend/app/core/exceptions.py` | +15 | Low | Low |
| `backend/app/services/episode_service.py` | +25, -5 | Medium | Low |
| `backend/app/api/v1/endpoints/episodes.py` | +12 | Low | Low |

**Total**: 52 lines added, 5 lines removed

### Test Files (2)

| File | Lines Changed | Tests Added | Coverage Impact |
|------|---------------|-------------|-----------------|
| `tests/services/test_episode_service.py` | +35 | 2 | +7% |
| `tests/api/test_episodes.py` | +18 | 1 | +4% |

**Total Test Coverage Change**: 78% → 87% (+9%)

---

## 3. Architecture & Design Quality

### Design Pattern Compliance

**Service Layer Pattern**: ✅ COMPLIANT
```python
# ✅ GOOD: Business logic in service layer, not API endpoint
class EpisodeService:
    async def create_episode(self, podcast_id: int, date: str) -> Episode:
        # Duplicate detection logic here
```

**Exception Handling Pattern**: ✅ COMPLIANT
```python
# ✅ GOOD: Custom domain exception, handled at API boundary
class DuplicateEpisodeError(Exception):
    # ...

# API converts to HTTP status code
except DuplicateEpisodeError as e:
    raise HTTPException(status_code=409, detail=e.message)
```

**Dependency Injection**: ✅ COMPLIANT
```python
# ✅ GOOD: Service injected via FastAPI dependency
async def create_episode_endpoint(
    ...,
    episode_service: EpisodeService = Depends(get_episode_service)
):
```

**Assessment**: Changes follow established architectural patterns consistently

---

## 4. Security Analysis

### SQL Injection Risk

**Risk Level**: ✅ LOW

**Analysis**:
```python
# ✅ SAFE: Using SQLAlchemy ORM with parameterized queries
query = select(Episode).where(
    Episode.podcast_id == podcast_id,  # Parameterized
    Episode.date == date                # Parameterized
)
```

**Verdict**: No SQL injection vulnerabilities - SQLAlchemy handles parameterization

### Input Validation

**Risk Level**: ✅ LOW

**Analysis**:
```python
# ✅ GOOD: Date validation present
if not date or len(date) != 10:
    raise ValueError(f"Invalid date format: {date}")

# ⚠️ MINOR: Could use stricter regex validation
# SUGGESTION: Use datetime.strptime() for full validation (already added in refactoring)
```

**Improved Version** (from refactoring):
```python
# ✅ BETTER: Full datetime validation
parsed_date = datetime.strptime(date, "%Y-%m-%d")
```

**Verdict**: Input validation adequate, enhanced version already implemented

### Exception Information Disclosure

**Risk Level**: ✅ LOW

**Analysis**:
```python
# ✅ SAFE: Error messages don't expose sensitive data
raise HTTPException(
    status_code=409,
    detail=f"Episode already exists for podcast {e.podcast_id} on {e.date}"
)

# No stack traces, database internals, or sensitive info leaked
```

**Verdict**: Error messages are user-safe, no information disclosure

### Authorization

**Risk Level**: N/A (Out of Scope)

**Analysis**: This change doesn't modify authorization logic. Existing podcast ownership checks remain unchanged.

**Verdict**: No authorization concerns introduced

---

## 5. Performance Review

### Database Query Optimization

**Query Pattern**:
```python
# Check for existing episode
query = select(Episode).where(
    Episode.podcast_id == podcast_id,
    Episode.date == date
)
result = await self.db.execute(query)
existing_episode = result.scalar_one_or_none()
```

**Performance Analysis**:
- ✅ Uses indexed columns (podcast_id likely has FK index)
- ✅ Fetch one row maximum (efficient)
- ⚠️ No index on (podcast_id, date) composite - Could add for optimization

**Recommendation**:
```sql
-- Future optimization (not critical for this change)
CREATE INDEX idx_episode_podcast_date ON episodes(podcast_id, date);
-- OR unique constraint
CREATE UNIQUE INDEX idx_episode_podcast_date ON episodes(podcast_id, date);
```

**Verdict**: Performance acceptable, optimization opportunity noted for future

### N+1 Query Risk

**Risk Level**: ✅ NO RISK

**Analysis**: Single query execution, no loops fetching related data

**Verdict**: No N+1 query issues

### Algorithmic Complexity

**Complexity**: O(1) - Single database lookup

**Verdict**: Optimal complexity for duplicate check

---

## 6. Code Quality Assessment

### Type Safety

**Type Hints**: ✅ COMPLETE
```python
async def create_episode(
    self,
    podcast_id: int,      # ✅ Typed
    date: str,             # ✅ Typed
    status: str = "pending"  # ✅ Typed with default
) -> Episode:              # ✅ Return type specified
```

**MyPy Validation**:
```bash
$ mypy backend/app/services/episode_service.py
Success: no issues found in 1 source file
```

**Verdict**: Full type coverage, mypy clean

### Error Handling

**Exception Handling**: ✅ COMPREHENSIVE
```python
# ✅ Specific exceptions for different errors
raise DuplicateEpisodeError(...)  # Domain error
raise ValueError(...)              # Validation error
raise HTTPException(...)           # HTTP error

# ✅ API endpoint handles all exception types
try:
    episode = await episode_service.create_episode(...)
except DuplicateEpisodeError as e:
    raise HTTPException(status_code=409, detail=e.message)
except ValueError as e:
    raise HTTPException(status_code=422, detail=str(e))
```

**Verdict**: Error handling is thorough and appropriate

### Code Readability

**Naming**: ✅ DESCRIPTIVE
- `DuplicateEpisodeError` - Clear exception name
- `validate_episode_date` - Self-documenting function
- `existing_episode` - Clear variable purpose

**Comments**: ✅ APPROPRIATE
```python
# ✅ Good comment explaining business rule
# Check for existing episode on same date
```

**Docstrings**: ✅ COMPLETE
```python
"""Create new episode with duplicate detection.

Args:
    podcast_id: ID of the podcast
    date: Episode date in YYYY-MM-DD format

Returns:
    Created Episode object

Raises:
    DuplicateEpisodeError: If episode already exists
"""
```

**Verdict**: Code is highly readable and well-documented

### Code Duplication

**Analysis**: No code duplication detected

**Verdict**: DRY principle followed

---

## 7. Test Quality Review

### Test Coverage

**Coverage Metrics**:
- Service Layer: 78% → 87% (+9%)
- API Layer: 85% → 91% (+6%)
- Exceptions: 100% (new file)

**Uncovered Lines**:
```python
# backend/app/services/episode_service.py:45-47
# Podcast validation - Covered in integration tests
```

**Verdict**: ✅ EXCELLENT - Exceeds 80% requirement, all new code covered

### Test Effectiveness

**Test Quality Checklist**:
- ✅ Tests fail before implementation (Red phase verified)
- ✅ Tests pass after implementation (Green phase verified)
- ✅ Tests cover happy path (successful duplicate detection)
- ✅ Tests cover edge cases (different dates don't trigger detection)
- ✅ Tests cover error cases (duplicate raises exception)
- ✅ API tests verify HTTP status codes (409 Conflict)
- ✅ Integration tests still pass (no breaking changes)

**Example Test Quality**:
```python
# ✅ GOOD: Clear test name, comprehensive assertions
async def test_create_episode_prevents_duplicate_on_same_date(test_db, sample_podcast):
    """Should raise DuplicateEpisodeError when creating episode on existing date"""
    service = EpisodeService(test_db)

    # Create first episode
    episode1 = await service.create_episode(
        podcast_id=sample_podcast.id,
        date="2025-10-25"
    )
    assert episode1.id is not None

    # Attempt duplicate - should fail
    with pytest.raises(DuplicateEpisodeError, match="Episode already exists"):
        await service.create_episode(
            podcast_id=sample_podcast.id,
            date="2025-10-25"
        )
```

**Verdict**: ✅ EXCELLENT - Well-structured, comprehensive tests

### Test Isolation

**Analysis**:
```python
# ✅ Each test uses fresh database session (test_db fixture)
# ✅ No shared state between tests
# ✅ Tests can run in any order
```

**Verdict**: Tests are properly isolated

---

## 8. Documentation Quality

### Code Documentation

**Docstring Completeness**: ✅ 100%
- All public functions documented
- All parameters described
- Return types specified
- Exceptions listed
- Examples provided

**Comment Quality**: ✅ GOOD
- Comments explain "why", not "what"
- No redundant comments
- Business logic explained where needed

**Verdict**: Documentation exceeds standards

### API Documentation

**FastAPI Auto-Docs**: ✅ ENHANCED
```python
@router.post(
    "/episodes/generate",
    summary="Generate new episode",  # ✅ Clear summary
    responses={
        409: {"description": "Episode already exists for this date"}  # ✅ Error documented
    }
)
```

**Verdict**: API documentation is comprehensive

---

## 9. Regression Risk Assessment

### Impact Analysis

**Breaking Changes**: ✅ NONE
- Existing API contracts unchanged
- New exception is additive (doesn't break existing callers)
- All existing tests pass

**Behavioral Changes**: ⚠️ MINOR
- **Before**: Duplicate episodes could be created (bug)
- **After**: Duplicate episodes return 409 Conflict (fix)
- **Impact**: Fixes bug, improves data integrity

**Database Impact**: ✅ NONE
- No migrations required
- No schema changes
- Existing data unaffected

**Verdict**: Very low regression risk, bug fix improves system integrity

---

## 10. Findings Summary

### Strengths ✅

1. **Excellent Test Coverage**: 87% service layer, 91% API layer
2. **Clean TDD Implementation**: Red-Green-Refactor workflow followed precisely
3. **Proper Exception Handling**: Domain-specific exceptions, appropriate HTTP status codes
4. **Security**: No vulnerabilities introduced, proper input validation
5. **Documentation**: Comprehensive docstrings and API docs
6. **Code Quality**: Type-safe, readable, follows project conventions
7. **No Breaking Changes**: Backward compatible, all existing tests pass

### Minor Issues ⚠️

1. **Database Index**: No composite index on (podcast_id, date) - Performance optimization opportunity
   - **Impact**: Low - Single-row lookups are fast even without index
   - **Action**: Optional future enhancement
   - **Priority**: P2 (Nice to have)

2. **Error Message**: Could include more context for debugging
   - **Current**: "Episode already exists for podcast 123 on 2025-10-25"
   - **Suggestion**: "Episode already exists for podcast 123 on 2025-10-25 (episode_id: 456)"
   - **Priority**: P3 (Optional)

### Critical Issues ❌

**None found**

---

## 11. Recommendations

### Immediate Actions (Required for Merge)

**None** - Code is ready to merge as-is

### Optional Enhancements (Future Tasks)

1. **Add Database Constraint** (Future migration):
   ```sql
   CREATE UNIQUE INDEX idx_episode_podcast_date ON episodes(podcast_id, date);
   ```
   - **Benefit**: Database-level enforcement, prevents race conditions
   - **Effort**: 5 minutes (one Alembic migration)
   - **Priority**: P2

2. **Enhanced Error Messages**:
   ```python
   raise DuplicateEpisodeError(
       podcast_id, date,
       existing_episode_id=existing_episode.id  # Add for debugging
   )
   ```
   - **Benefit**: Easier troubleshooting
   - **Effort**: 10 minutes
   - **Priority**: P3

---

## 12. Code Review Decision

**Outcome**: ✅ **APPROVED FOR MERGE**

**Rationale**:
- All quality gates passed
- No security vulnerabilities
- Excellent test coverage (87%)
- Clean TDD implementation
- No breaking changes
- Well-documented code
- Follows project conventions
- Very low regression risk

**Confidence Level**: **HIGH**

**Next Steps**:
1. Proceed to Phase 5: Human Approval
2. No code changes required
3. Optional enhancements can be addressed in future tasks

---

**Reviewer**: Code Reviewer Agent
**Review Duration**: 18 minutes
**Timestamp**: 2025-11-14T11:50:00Z
```

---

## Phase 5: Human Approval & Merge

**Agent**: GitHub Integration Agent (creates PR) + Human Reviewer
**Inputs**: Code review report from Phase 4, all changes from Phase 2
**Outputs**: GitHub Pull Request, human decision (approve/request changes/reject)
**Estimated Time**: 5-30 minutes (depending on human availability)

### Objectives

1. **Create Pull Request** - Generate comprehensive PR with all context
2. **Human Review** - Decision point for merge approval
3. **Merge to Main** - Integrate changes after approval
4. **Cleanup** - Delete feature branch, close related issues

### Pull Request Template (Workflow B)

**Streamlined vs Workflow A**:
- ✅ Shorter PR description (200-400 lines vs 600+ lines)
- ✅ Focus on what changed, not full architecture context
- ✅ Link to code review report for details
- ✅ Quick summary for fast human decision

```markdown
# [BUG FIX] Prevent Duplicate Episodes on Same Date

**Type**: Bug Fix
**Workflow**: Workflow B (Fast Track)
**Risk Level**: Low (Score: 2/10)

**Related Issues**: Fixes #234

---

## Summary

Fixes bug where multiple episodes could be created for the same podcast on the same date. Now returns 409 Conflict when attempting to create duplicate episode.

**Behavior Change**:
- **Before**: Could create unlimited episodes for same podcast/date (data integrity issue)
- **After**: Second attempt returns `HTTP 409 Conflict` with clear error message

**API Impact**: New error response (409) - existing successful flows unchanged

---

## Changes Overview

### Modified Files (3)

| File | Changes | Purpose |
|------|---------|---------|
| `backend/app/core/exceptions.py` | +15 lines | New `DuplicateEpisodeError` exception |
| `backend/app/services/episode_service.py` | +25, -5 lines | Duplicate detection logic |
| `backend/app/api/v1/endpoints/episodes.py` | +12 lines | 409 error handling |

### Test Files (2)

| File | Changes | Coverage Impact |
|------|---------|-----------------|
| `tests/services/test_episode_service.py` | +35 lines (2 tests) | 78% → 87% |
| `tests/api/test_episodes.py` | +18 lines (1 test) | 85% → 91% |

**Total**: +105 lines, -5 lines (100 net lines)

---

## Technical Details

### Implementation

**Duplicate Detection**:
```python
# Check for existing episode before creating
query = select(Episode).where(
    Episode.podcast_id == podcast_id,
    Episode.date == date
)
existing = await db.execute(query)
if existing.scalar_one_or_none():
    raise DuplicateEpisodeError(podcast_id, date)
```

**API Error Response**:
```json
{
  "detail": "Episode already exists for podcast 123 on 2025-10-25"
}
```

**HTTP Status**: `409 Conflict`

### Testing

**New Tests Added**:
1. `test_create_episode_prevents_duplicate_on_same_date` - Core logic
2. `test_create_episode_allows_different_dates` - Edge case (no false positives)
3. `test_create_episode_returns_409_on_duplicate` - API behavior

**Test Results**: ✅ All 18 tests passing (3 new, 15 existing)

**Coverage**: 87% service layer (+9%), 91% API layer (+6%)

---

## Quality Assurance

### Code Review Results

**Reviewer**: Code Reviewer Agent
**Outcome**: ✅ **APPROVED**
**Review Report**: [Link to code review report in PR comments]

**Key Findings**:
- ✅ Excellent test coverage (87%)
- ✅ No security vulnerabilities
- ✅ Clean TDD implementation (Red-Green-Refactor)
- ✅ No breaking changes
- ✅ Well-documented code

### Validation Checklist

**Automated Checks**: ✅ ALL PASSING
- [x] Tests: 18/18 passing
- [x] Coverage: 87% (exceeds 80% requirement)
- [x] Type Check (mypy): No errors
- [x] Linting (ruff): Clean
- [x] Security Scan: No vulnerabilities

**Manual Review**:
- [x] Code review completed
- [x] Test impact analysis completed
- [x] Documentation updated
- [x] No database migrations required

---

## Risk Assessment

**Risk Score**: 2/10 (Low)

**Risk Factors**:
- ✅ Complexity: Low (simple duplicate check)
- ✅ Test Coverage: High (87%)
- ✅ User Impact: Low (bug fix improves data integrity)
- ✅ Breaking Changes: None
- ✅ Rollback: Easy (single git revert)

**Regression Risk**: Very Low
- All existing tests pass
- Additive change (new exception handling)
- No database schema changes

---

## Performance Impact

**Database Queries**: +1 SELECT per episode creation
- **Query**: `SELECT * FROM episodes WHERE podcast_id = ? AND date = ?`
- **Performance**: Single-row lookup, indexed columns, <1ms overhead
- **Future Optimization**: Could add composite index on (podcast_id, date)

**API Latency**: +1-2ms overhead (negligible)

---

## Deployment Notes

**Database Migration**: ❌ None required

**Configuration Changes**: ❌ None required

**Feature Flags**: ❌ Not needed (bug fix, should always be active)

**Rollback Plan**: Simple git revert
```bash
git revert <commit-hash>
```

**Monitoring**:
- Watch for 409 responses in logs (indicates users hitting duplicate scenario)
- No alerts needed (expected behavior)

---

## Example Usage

### Successful Creation
```bash
curl -X POST http://localhost:8000/api/episodes/generate \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 123, "date": "2025-10-25"}'

# Response: 202 Accepted
{
  "episode_id": 456,
  "status": "pending",
  "message": "Episode generation started"
}
```

### Duplicate Attempt (New Behavior)
```bash
curl -X POST http://localhost:8000/api/episodes/generate \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 123, "date": "2025-10-25"}'

# Response: 409 Conflict
{
  "detail": "Episode already exists for podcast 123 on 2025-10-25"
}
```

---

## Documentation Updates

**Updated Files**:
- ❌ No external documentation changes (bug fix, not new feature)

**API Documentation**:
- ✅ FastAPI auto-generates updated docs with 409 response

---

## Human Review Checklist

**For Reviewer**:
- [ ] Review code changes (3 files, ~100 lines)
- [ ] Verify test coverage report (87%)
- [ ] Check code review report (linked above)
- [ ] Confirm no breaking changes
- [ ] Approve or request changes

**Estimated Review Time**: 5-10 minutes

---

## Merge Strategy

**Method**: Squash and Merge

**Commit Message** (auto-generated):
```
Fix: Prevent duplicate episodes on same date (#PR_NUMBER)

- Add DuplicateEpisodeError exception
- Implement duplicate detection in EpisodeService
- Return 409 Conflict on duplicate episode creation
- Add comprehensive tests (coverage: 87%)

Fixes #234

🤖 Generated with Claude Code (https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
```

---

**Pull Request Created By**: GitHub Integration Agent
**Timestamp**: 2025-11-14T12:00:00Z
**Awaiting**: Human Approval ⏳
```

### Human Decision Outcomes

#### Outcome 1: ✅ Approve & Merge

**Human Action**: Clicks "Approve" and "Squash and Merge"

**Automated Post-Merge Actions**:
```bash
# 1. Merge to main
git checkout main
git merge --squash feature/fix-duplicate-episodes
git commit -F .github/pr_commit_message.txt
git push origin main

# 2. Delete feature branch
git push origin --delete feature/fix-duplicate-episodes

# 3. Close related issues
gh issue close 234 --comment "Fixed in PR #245"

# 4. Tag release (if applicable)
# git tag v1.2.3
# git push origin v1.2.3
```

**Notification**: Post comment to PR
```markdown
✅ **Merged Successfully**

**Commit**: abc123def456
**Branch**: Deleted (feature/fix-duplicate-episodes)
**Deployment**: Ready for production

**Post-Merge Checklist**:
- [x] Merged to main
- [x] Feature branch deleted
- [x] Issue #234 closed
- [x] CI/CD pipeline triggered

**Next Steps**: Monitor production deployment
```

#### Outcome 2: ⚠️ Request Changes

**Human Action**: Requests specific changes in PR review

**Example Feedback**:
```markdown
Great work on the implementation! A few minor requests:

1. **Error Message Enhancement**: Include episode_id in error message for debugging
2. **Test Case**: Add test for race condition scenario
3. **Documentation**: Update API changelog with 409 response

Please address these and re-request review.
```

**Agent Response Workflow**:
1. Implementation Agent addresses feedback
2. Creates new commits on same branch
3. Runs validation checks again
4. Notifies human reviewer when ready
5. Human re-reviews → Approve or request more changes

#### Outcome 3: ❌ Reject & Close

**Human Action**: Closes PR without merging

**Example Reasons**:
- Approach doesn't align with long-term architecture
- Business requirements changed
- Better solution identified

**Agent Actions**:
```bash
# 1. Close PR without merging
gh pr close 245 --comment "Closing per reviewer feedback. See alternate approach in issue #234"

# 2. Keep feature branch (don't delete - work may be salvaged)

# 3. Create follow-up issue if needed
gh issue create --title "Alternative approach for duplicate detection" \
  --body "Based on PR #245 feedback, implement using database constraint instead..."
```

---

## Phase 6: Post-Merge Validation (Optional)

**Agent**: Validation Agent (if configured)
**Inputs**: Merged commit hash
**Outputs**: Smoke test results, deployment validation
**Estimated Time**: 5-10 minutes

### Post-Merge Checks (Optional)

**If Configured**:
1. **Smoke Tests**: Run critical path tests against deployed code
2. **Deployment Validation**: Verify deployment succeeded
3. **Monitoring**: Check for anomalies in logs/metrics

**Example**:
```bash
# Run smoke tests against staging
pytest tests/smoke/ --base-url=https://staging.podforger.com

# Check deployment status
gh api repos/owner/repo/deployments/latest --jq '.state'  # "success"

# Monitor error rates
# (Check Prometheus/Grafana for spike in 500 errors)
```

**If Issues Found**: Create rollback issue and notify team

---

## Workflow B Completion Summary

### Efficiency Comparison

| Metric | Workflow A (Full) | Workflow B (Fast) | Improvement |
|--------|-------------------|-------------------|-------------|
| **Phases** | 9 | 6 | -33% |
| **Agent Calls** | 7-10 | 3-4 | -60% |
| **Time** | 2-4 hours | 45-90 min | -65% |
| **Human Checkpoints** | 3-4 | 1 | -75% |
| **Documentation Updates** | Comprehensive | Minimal | -80% |

### When to Use Workflow B

**Ideal For**:
- ✅ Bug fixes (logic errors, validation bugs)
- ✅ Frontend-only changes (styling, UI improvements)
- ✅ Backend-only changes (business logic, refactoring)
- ✅ Documentation updates
- ✅ Configuration changes
- ✅ Small feature additions within existing contracts

**NOT Suitable For** (use Workflow A):
- ❌ OpenAPI contract changes
- ❌ Database schema changes
- ❌ Multi-component architectural changes
- ❌ New integrations
- ❌ Security-sensitive changes
- ❌ Breaking changes

### Success Criteria

**Workflow B is successful when**:
1. All tests pass (including new tests)
2. Code coverage ≥ 80%
3. No security vulnerabilities introduced
4. Code review approves changes
5. Human approves PR
6. Merge completes successfully
7. Post-merge validation passes (if configured)

---

**Workflow B Specification Complete**

**Document Version**: 1.0
**Status**: Ready for Implementation
**Next Steps**: Create Agent Prompt Library for both workflows

---
