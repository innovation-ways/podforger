# Implementation Prompt: F031-Part1 - Playback History Database & Services

**Feature ID**: F031-Part1
**Design Document**: `docs/design/F031-Part1-Database-Services.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing Part 1 of F031: Playback History and Resume.

**Feature**: Playback History and Resume - Part 1: Database Schema & Backend Core Services
**Design Document**: `docs/design/F031-Part1-Database-Services.md`

Your mission is to implement the foundational database schema and service layer for playback tracking following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F031-Part1-Database-Services.md`

**Required Reading**:
- [x] Design document (every section)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/db_datamodel.md` (current database schema)
- [x] `docs/architecture.md` (system architecture)

**Verify Understanding**:
- What is Part 1 trying to achieve? (Database schema + service layer for playback tracking)
- What modules are affected? (Backend, Database)
- What are the acceptance criteria? (See design doc Section 10)
- What are the critical verification points? (Migration, tests, documentation)

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write test BEFORE implementation
def test_record_playback_creates_history_entry():
    """Test that record_playback creates a new history entry"""
    # Arrange
    user_id = 1
    episode_id = 1
    podcast_id = 1

    # Act
    result = await playback_service.record_playback(
        user_id=user_id,
        episode_id=episode_id,
        podcast_id=podcast_id,
        listen_time_seconds=120,
        completion_percentage=25
    )

    # Assert
    assert result.user_id == user_id
    assert result.episode_id == episode_id
    assert result.listen_count == 1
    assert result.total_listen_time_seconds == 120
    assert result.completion_percentage == 25
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tests/unit/services/test_playback_history_service.py -v`
- Verify test fails with expected error

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation to make test pass
async def record_playback(
    user_id: int,
    episode_id: int,
    podcast_id: int,
    listen_time_seconds: int,
    completion_percentage: int
) -> PlaybackHistory:
    history = PlaybackHistory(
        user_id=user_id,
        episode_id=episode_id,
        podcast_id=podcast_id,
        listen_count=1,
        total_listen_time_seconds=listen_time_seconds,
        completion_percentage=completion_percentage
    )
    self.db.add(history)
    await self.db.commit()
    await self.db.refresh(history)
    return history
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/unit/services/test_playback_history_service.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Refactored implementation with upsert logic, error handling
async def record_playback(
    self,
    user_id: int,
    episode_id: int,
    podcast_id: int,
    listen_time_seconds: int,
    completion_percentage: int
) -> PlaybackHistory:
    """
    Record or update playback history entry

    Args:
        user_id: User ID
        episode_id: Episode ID
        podcast_id: Podcast ID
        listen_time_seconds: Time spent listening in this session
        completion_percentage: Current completion percentage (0-100)

    Returns:
        Updated or created PlaybackHistory record

    Raises:
        ValueError: If completion_percentage not in 0-100 range
    """
    # Validation
    if not 0 <= completion_percentage <= 100:
        raise ValueError("completion_percentage must be between 0 and 100")

    # Check if history entry exists (upsert pattern)
    stmt = select(PlaybackHistory).where(
        PlaybackHistory.user_id == user_id,
        PlaybackHistory.episode_id == episode_id
    )
    result = await self.db.execute(stmt)
    history = result.scalar_one_or_none()

    if history:
        # Update existing entry
        history.last_played_at = datetime.utcnow()
        history.listen_count += 1
        history.total_listen_time_seconds += listen_time_seconds
        history.completion_percentage = completion_percentage
        history.is_completed = (completion_percentage >= 95)
    else:
        # Create new entry
        history = PlaybackHistory(
            user_id=user_id,
            episode_id=episode_id,
            podcast_id=podcast_id,
            listen_count=1,
            total_listen_time_seconds=listen_time_seconds,
            completion_percentage=completion_percentage,
            is_completed=(completion_percentage >= 95)
        )
        self.db.add(history)

    await self.db.commit()
    await self.db.refresh(history)
    return history
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Extract functions, reduce duplication
- Add documentation (docstrings)

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Create Alembic migration in `backend/alembic/versions/`
  - File name: `2025_11_09_1400_f031_part1_playback_tracking.py`
  - Complete `upgrade()` function with both tables + indexes + trigger
  - Complete `downgrade()` function (for rollback)
- [x] Test migration: `alembic upgrade head`
- [x] Test rollback: `alembic downgrade -1`
- [x] Update `docs/db_datamodel.md`:
  - Update table count in header (+2 tables)
  - Document `playback_history` table (all fields, indexes, FKs, constraints, trigger)
  - Document `playback_progress` table (all fields, indexes, FKs, constraints)
  - Update "Referenced By" sections for users, episodes, podcasts tables
- [x] Update test database:
  - Modify `backend/tests/conftest.py` to include new models
  - Create test fixtures: `PlaybackHistoryFactory`, `PlaybackProgressFactory`
  - Verify tests run against new schema

**VERIFICATION**:
```bash
# Test migration
cd backend
alembic upgrade head
alembic current

# Test rollback
alembic downgrade -1
alembic current

# Verify docs updated
git diff docs/db_datamodel.md | grep -E "playback_history|playback_progress"
```

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

**NOT APPLICABLE** - Part 1 has no API endpoints (handled in Part 2).

---

#### 3.3 Seed Data Checklist ⚠️

**NOT APPLICABLE** - Part 1 has no seed data (user-generated data only).

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Achieve ≥ 85% test coverage
- [x] Test happy path (valid input, expected output)
- [x] Test error cases (invalid input, exceptions)
- [x] Test edge cases (boundary values, null, empty)
- [x] Test upsert behavior (update existing vs create new)
- [x] Test cascade deletes (user deletion, episode deletion)
- [x] Test database constraints (completion 0-100, position >= 0, unique constraint)
- [x] No skipped tests (unless explicitly justified)

**Test Files to Create**:
1. `backend/tests/unit/services/test_playback_history_service.py` (15+ tests)
2. `backend/tests/unit/services/test_playback_progress_service.py` (15+ tests)
3. `backend/tests/integration/test_playback_tracking_integration.py` (10+ tests)

**VERIFICATION**:
```bash
# Run tests with coverage
cd backend
pytest --cov=app/services/playback_history_service --cov=app/services/playback_progress_service --cov-report=term-missing --cov-report=html

# Check coverage percentage (must be ≥ 85%)
```

---

#### 3.5 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Use parameterized queries (SQLAlchemy ORM)
- [x] Validate all input (user_id, episode_id, position, percentage)
- [x] No hardcoded secrets
- [x] Run security scan: `bandit -r backend/app/`

**Example Secure Code**:
```python
# GOOD: SQLAlchemy ORM (parameterized)
stmt = select(PlaybackHistory).where(
    PlaybackHistory.user_id == user_id,
    PlaybackHistory.episode_id == episode_id
)

# BAD: String interpolation (SQL injection risk)
query = f"SELECT * FROM playback_history WHERE user_id = {user_id}"
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
# Branch already exists: claude/f031-playback-history-docs-011CUxyzSMWPMHthdarXhryZ
git status  # Verify on correct branch
```

#### Step 2: Create Database Models (TDD - Models First)

**RED**: Write test for PlaybackHistory model
```python
# tests/unit/models/test_playback_history_model.py
def test_create_playback_history():
    history = PlaybackHistory(
        user_id=1,
        episode_id=1,
        podcast_id=1,
        listen_count=1,
        total_listen_time_seconds=120,
        completion_percentage=25
    )
    db.add(history)
    db.commit()
    assert history.history_id is not None
```

**GREEN**: Create minimal model
```python
# app/models/playback_history.py
class PlaybackHistory(Base):
    __tablename__ = "playback_history"
    history_id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.user_id"))
    # ... minimal fields
```

**REFACTOR**: Add full model with relationships, constraints
- Repeat for PlaybackProgress model

#### Step 3: Create Alembic Migration

```bash
# Generate migration
cd backend
alembic revision -m "F031-Part1: Add playback tracking tables"

# Edit migration file: backend/alembic/versions/2025_11_09_XXXX_*.py
# Copy SQL from design doc Section 2.1

# Test migration
alembic upgrade head

# Test rollback
alembic downgrade -1

# Re-apply
alembic upgrade head
```

#### Step 4: Create Service Layer (TDD - Service Methods)

**For PlaybackHistoryService**:

1. RED: Write test for `record_playback()`
2. GREEN: Implement minimal version
3. REFACTOR: Add upsert logic, validation
4. Repeat for: `get_user_history()`, `mark_as_completed()`, `toggle_favorite()`

**For PlaybackProgressService**:

1. RED: Write test for `update_progress()`
2. GREEN: Implement minimal version
3. REFACTOR: Add upsert logic, validation
4. Repeat for: `get_resume_position()`, `delete_progress()`

#### Step 5: Integration Tests

Write integration tests for:
- Cascade delete behavior
- Unique constraint enforcement
- Check constraint enforcement
- Trigger behavior (updated_at)
- Index usage (query performance)

#### Step 6: Verify Coverage
```bash
pytest --cov=app/models/playback_history --cov=app/models/playback_progress \
       --cov=app/services/playback_history_service --cov=app/services/playback_progress_service \
       --cov-report=term-missing
# Must show ≥ 85% coverage
```

#### Step 7: Run Linting & Type Checking
```bash
ruff check backend/app/models/playback_*.py
ruff check backend/app/services/playback_*.py
mypy backend/app/models/playback_*.py
mypy backend/app/services/playback_*.py
```

#### Step 8: Run Security Scan
```bash
bandit -r backend/app/models/playback_*.py
bandit -r backend/app/services/playback_*.py
# Must show no HIGH or CRITICAL issues
```

#### Step 9: Update Documentation
- [x] Update `docs/db_datamodel.md`:
  - Increment table count in header by 2
  - Add "Playback Tracking Tables" section
  - Document `playback_history` table (copy from design doc Section 2.3)
  - Document `playback_progress` table (copy from design doc Section 2.3)
  - Update "Referenced By" for users, episodes, podcasts

#### Step 10: Commit Code
```bash
git add backend/app/models/playback_history.py
git add backend/app/models/playback_progress.py
git add backend/app/services/playback_history_service.py
git add backend/app/services/playback_progress_service.py
git add backend/alembic/versions/2025_11_09_*_f031_part1_*.py
git add backend/tests/unit/services/test_playback_*.py
git add backend/tests/integration/test_playback_tracking_integration.py
git add docs/db_datamodel.md

git commit -m "Implement F031-Part1: Playback tracking database & services

- Add playback_history table (history tracking)
- Add playback_progress table (resume positions)
- Create PlaybackHistory and PlaybackProgress models
- Implement PlaybackHistoryService with record/retrieve methods
- Implement PlaybackProgressService with upsert/get methods
- Add indexes for performance (user_id, episode_id, last_played_at)
- Add partial index for incomplete episodes
- Add trigger for auto-updating updated_at
- Add unit tests (30+ tests, 90%+ coverage)
- Add integration tests (10+ tests)
- Update docs/db_datamodel.md with new schema

Part 1 of 3 for F031: Playback History and Resume
Next: Part 2 (Backend API endpoints)

Tests: ✅ 40 passed, 90% coverage
Migration: ✅ Upgrade/downgrade tested
Security: ✅ Bandit scan clean"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for database operations
- **Error handling**: Use try/except, raise specific exceptions
- **Logging**: Use structlog for all logging (optional in Part 1, required in Part 2)
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

**Example**:
```python
async def record_playback(
    self,
    user_id: int,
    episode_id: int,
    podcast_id: int,
    listen_time_seconds: int,
    completion_percentage: int
) -> PlaybackHistory:
    """
    Record or update playback history entry.

    Creates a new history record if this is the first playback, otherwise
    updates the existing record by incrementing listen_count and updating
    total_listen_time_seconds.

    Args:
        user_id: User ID (must exist in users table)
        episode_id: Episode ID (must exist in episodes table)
        podcast_id: Podcast ID (must exist in podcasts table)
        listen_time_seconds: Time spent listening in this session (>= 0)
        completion_percentage: Current completion percentage (0-100)

    Returns:
        Updated or newly created PlaybackHistory record

    Raises:
        ValueError: If completion_percentage not in range 0-100
        ValueError: If listen_time_seconds < 0
        IntegrityError: If user_id, episode_id, or podcast_id don't exist

    Example:
        >>> service = PlaybackHistoryService(db)
        >>> history = await service.record_playback(
        ...     user_id=1,
        ...     episode_id=5,
        ...     podcast_id=2,
        ...     listen_time_seconds=180,
        ...     completion_percentage=30
        ... )
        >>> print(history.listen_count)
        1
    """
    # Implementation
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode values that should be config
- Use string interpolation for SQL queries
- Skip database migration
- Modify database without updating `docs/db_datamodel.md`
- Skip foreign key constraints
- Skip indexes on foreign keys

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F031-Part1-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (summary)
- Files created/modified (list all files)
- Database changes made (tables, indexes, constraints, trigger)
- Test coverage achieved (exact percentage)
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)
- Verification results (migration, tests, linting, security scan)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `backend/app/models/playback_history.py` (NEW)
   - `backend/app/models/playback_progress.py` (NEW)
   - `backend/app/services/playback_history_service.py` (NEW)
   - `backend/app/services/playback_progress_service.py` (NEW)
   - Migration file (NEW)
   - Test files (3 files, 40+ tests total)

2. **Documentation Updates**:
   - Updated `docs/db_datamodel.md` (table count, new tables, indexes, FKs)

3. **Implementation Report**:
   - File: `docs/reports/F031-Part1-implementation-report.md`
   - Documents what was built and decisions made

4. **Verification Results**:
   - Test results: `pytest --cov` output showing ≥85% coverage
   - Linting results: `ruff check` output (clean)
   - Type check results: `mypy` output (clean)
   - Security scan: `bandit` output (no HIGH/CRITICAL)
   - Migration test results (upgrade + downgrade successful)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate, 40+ tests)
✅ **Test coverage ≥ 85%** (target: 90%+)
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **Database migration works** (upgrade + downgrade)
✅ **Database docs updated** (table count, new tables, indexes)
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

---

## Summary

**Your Task**: Implement F031-Part1 (Database schema + services) following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD mandatory)
- ✅ 85%+ test coverage (40+ tests)
- ✅ Database migration + docs (migration + db_datamodel.md)
- ✅ No API endpoints (Part 1 is database + services only)
- ✅ No seed data (user-generated data)
- ✅ Security best practices (SQLAlchemy ORM, validation)
- ✅ Implementation report

**Success = All tests pass + Migration works + Coverage ≥85% + Docs updated**

Good luck! 🚀

---

**Prompt End**
