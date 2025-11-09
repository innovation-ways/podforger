# Code Review Prompt: F031-Part1 - Playback History Database & Services

**Feature ID**: F031-Part1
**Design Document**: `docs/design/F031-Part1-Database-Services.md`
**Implementation Report**: `docs/reports/F031-Part1-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: F031-Part1 - Playback History and Resume: Database Schema & Backend Core Services
**Design Document**: `docs/design/F031-Part1-Database-Services.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/F031-Part1-Database-Services.md`
- [x] Implementation report: `docs/reports/F031-Part1-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/db_datamodel.md` (database schema - verify updates)

**Understand**:
- What was supposed to be implemented? (2 tables, 2 models, 2 services, tests, migration)
- What was actually implemented (per implementation report)?
- What are the critical verification points? (Migration, tests, coverage, docs)
- What are the acceptance criteria? (See design doc Section 10)

---

### 2. Review Process

You will review the code in **6 stages**, each with specific checklists and verification steps:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL
Stage 2: API Endpoint Alignment ⚠️ CRITICAL (N/A for Part 1)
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

- [x] **YES** - Database changes expected (2 new tables) → Proceed with verification below

---

### 1.2 Alembic Migration Verification

**Commands to Run**:
```bash
# List recent migrations
ls -la backend/alembic/versions/ | tail -10

# Check current migration status
cd backend && alembic current

# Verify migration details
cat backend/alembic/versions/2025_11_09_*_f031_part1_*.py
```

**Checklist**:
- [ ] Migration file exists in `backend/alembic/versions/`
- [ ] Migration file named: `2025_11_09_XXXX_f031_part1_playback_tracking.py`
- [ ] Migration has descriptive name (contains "playback" or "tracking")
- [ ] `upgrade()` function creates both `playback_history` AND `playback_progress` tables
- [ ] `upgrade()` creates ALL indexes (9 indexes total):
  - [ ] idx_playback_history_user_id
  - [ ] idx_playback_history_episode_id
  - [ ] idx_playback_history_podcast_id
  - [ ] idx_playback_history_last_played
  - [ ] idx_playback_history_incomplete (partial index)
  - [ ] idx_playback_progress_user_id
  - [ ] idx_playback_progress_episode_id
  - [ ] idx_playback_progress_last_updated
- [ ] `upgrade()` creates trigger for auto-updating `updated_at`
- [ ] `downgrade()` function drops trigger, indexes, and tables (not just `pass`)
- [ ] Migration matches design document schema (Section 2.1)

**Critical Issues** (FAIL if any found):
- ❌ **Migration file does not exist**
- ❌ **Migration `downgrade()` is empty or just `pass`**
- ❌ **Missing playback_history table**
- ❌ **Missing playback_progress table**
- ❌ **Missing indexes** (partial index for incomplete episodes is CRITICAL)
- ❌ **Missing trigger for updated_at**

---

### 1.3 Migration Testing Verification

**Commands to Run**:
```bash
# Test upgrade
cd backend
alembic upgrade head

# Check current version
alembic current

# Verify tables exist
psql -d podforger -c "\dt playback_*"

# Verify indexes exist
psql -d podforger -c "\di playback_*"

# Test downgrade (rollback)
alembic downgrade -1

# Verify tables dropped
psql -d podforger -c "\dt playback_*"

# Check reverted version
alembic current

# Upgrade again
alembic upgrade head
```

**Checklist**:
- [ ] `alembic upgrade head` executes without errors
- [ ] Both tables created after upgrade
- [ ] All 9 indexes created after upgrade
- [ ] Trigger created after upgrade
- [ ] `alembic downgrade -1` executes without errors (rollback works)
- [ ] Both tables dropped after downgrade
- [ ] All indexes dropped after downgrade
- [ ] Trigger dropped after downgrade
- [ ] No orphaned tables or columns after rollback

**Critical Issues** (FAIL if any found):
- ❌ **Migration upgrade fails with error**
- ❌ **Migration downgrade fails (rollback broken)**
- ❌ **Tables not created after upgrade**
- ❌ **Indexes missing after upgrade**

---

### 1.4 docs/db_datamodel.md Update Verification

**Commands to Run**:
```bash
# Check if db_datamodel.md was modified
git diff docs/db_datamodel.md

# Search for new table documentation
rg "playback_history" docs/db_datamodel.md
rg "playback_progress" docs/db_datamodel.md

# Count tables mentioned in header
head -50 docs/db_datamodel.md | grep -i "table"
```

**Checklist**:
- [ ] `docs/db_datamodel.md` has been modified (in git diff)
- [ ] Table count in header updated (+2 tables)
- [ ] New section "Playback Tracking Tables" added
- [ ] `playback_history` table documented with:
  - [ ] All 12 fields with types, nullability, defaults
  - [ ] All 5 indexes documented
  - [ ] All 3 foreign keys documented (users, episodes, podcasts)
  - [ ] CHECK constraint for completion_percentage documented
  - [ ] Trigger documented (playback_history_updated_at_trigger)
- [ ] `playback_progress` table documented with:
  - [ ] All 7 fields with types, nullability, defaults
  - [ ] All 3 indexes documented
  - [ ] All 2 foreign keys documented (users, episodes)
  - [ ] UNIQUE constraint documented (user_id, episode_id)
  - [ ] CHECK constraint for current_position documented
- [ ] "Referenced By" sections updated:
  - [ ] users table: add "playback_history.user_id, playback_progress.user_id"
  - [ ] episodes table: add "playback_history.episode_id, playback_progress.episode_id"
  - [ ] podcasts table: add "playback_history.podcast_id"
- [ ] Documentation matches actual migration SQL

**Critical Issues** (FAIL if any found):
- ❌ **Migration exists but `docs/db_datamodel.md` NOT updated**
- ❌ **Table count not incremented**
- ❌ **playback_history table not documented**
- ❌ **playback_progress table not documented**
- ❌ **Missing fields in documentation**
- ❌ **Missing indexes in documentation**
- ❌ **Missing constraints in documentation**
- ❌ **Documentation doesn't match migration SQL**

---

### 1.5 Test Database Update Verification

**Commands to Run**:
```bash
# Run tests to see if they work with new schema
cd backend
pytest -v

# Check test coverage
pytest --cov=app/models/playback_history --cov=app/models/playback_progress \
       --cov=app/services/playback_history_service --cov=app/services/playback_progress_service \
       --cov-report=term-missing
```

**Checklist**:
- [ ] Tests run successfully against new schema
- [ ] `backend/tests/conftest.py` includes PlaybackHistory and PlaybackProgress models (if needed)
- [ ] Test fixtures compatible with new schema
- [ ] Test data factories exist (PlaybackHistoryFactory, PlaybackProgressFactory) - optional but recommended

**High Issues** (should fix):
- 🟠 **Tests fail due to schema incompatibility**
- 🟠 **Test fixtures not updated for new schema**

---

### 1.6 Seed Data Verification

**NOT APPLICABLE** - Design doc Section 4 indicates no seed data required (user-generated data).

---

### Stage 1 Summary

**Database Changes Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Check If API Changes Were Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [x] **NO** - No API changes expected (Part 1 is database + services only) → Skip to Stage 3

---

### Stage 2 Summary

**API Alignment Review Result**: [x] N/A - No API endpoints in Part 1

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for Part 1
find backend/tests -name "*playback*.py"

# Count test cases
pytest --collect-only backend/tests/ | grep "test_" | grep playback
```

**Checklist**:
- [ ] Test files exist for implemented code:
  - [ ] `backend/tests/unit/services/test_playback_history_service.py`
  - [ ] `backend/tests/unit/services/test_playback_progress_service.py`
  - [ ] `backend/tests/integration/test_playback_tracking_integration.py`
- [ ] Unit tests exist (≥30 tests total):
  - [ ] PlaybackHistoryService tests (≥15 tests)
  - [ ] PlaybackProgressService tests (≥15 tests)
- [ ] Integration tests exist (≥10 tests)
- [ ] Tests cover main functionality (record_playback, update_progress, get_user_history, etc.)
- [ ] Tests cover error cases (invalid user_id, invalid episode_id, constraint violations)
- [ ] Tests cover edge cases (zero duration, position exceeds duration, concurrent updates)

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for implemented code**
- ❌ **Tests only cover happy path, no error cases**
- ❌ **< 30 total tests (design doc requires 40+)**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all tests
cd backend
pytest -v tests/unit/services/test_playback_*.py tests/integration/test_playback_*.py

# Check for skipped tests
pytest -v | grep "SKIPPED"

# Check for test failures
pytest -v | grep "FAILED"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified)
- [ ] No test failures
- [ ] Tests execute quickly (< 10 seconds total for Part 1)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis
cd backend
pytest --cov=app/models/playback_history --cov=app/models/playback_progress \
       --cov=app/services/playback_history_service --cov=app/services/playback_progress_service \
       --cov-report=term-missing --cov-report=html

# Check overall coverage percentage
pytest --cov=app/models/playback_history --cov=app/models/playback_progress \
       --cov=app/services/playback_history_service --cov=app/services/playback_progress_service \
       --cov-report=term | grep "TOTAL"
```

**Checklist**:
- [ ] Overall test coverage ≥ 85%
- [ ] PlaybackHistoryService coverage ≥ 85%
- [ ] PlaybackProgressService coverage ≥ 85%
- [ ] PlaybackHistory model coverage ≥ 80% (models harder to cover 100%)
- [ ] PlaybackProgress model coverage ≥ 80%
- [ ] Critical paths covered (record_playback, update_progress)
- [ ] Error handling covered (all exceptions tested)
- [ ] Edge cases covered (upsert behavior, cascade deletes)

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Critical code paths not tested (record_playback, update_progress)**

**Coverage Analysis**:
- Overall Coverage: XX%
- PlaybackHistoryService: XX%
- PlaybackProgressService: XX%
- PlaybackHistory Model: XX%
- PlaybackProgress Model: XX%
- Uncovered Lines: [List files with uncovered lines]

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names:
  - [ ] `test_record_playback_creates_history_entry`
  - [ ] `test_record_playback_updates_existing_entry`
  - [ ] `test_update_progress_upsert_behavior`
  - [ ] `test_playback_history_cascade_delete_on_user_deletion`
- [ ] Tests cover happy path AND error cases
- [ ] Mocks used appropriately for external dependencies (if any)
- [ ] No hardcoded values (use fixtures or constants)
- [ ] Async tests use `@pytest.mark.asyncio`
- [ ] Database tests use test database session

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
bandit -r app/models/playback_*.py app/services/playback_*.py -f json -o bandit_report.json

# Show high/critical issues only
bandit -r app/models/playback_*.py app/services/playback_*.py -ll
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

### 4.2 SQL Injection Prevention

**Manual Review**: Check database queries

**Commands to Run**:
```bash
# Search for string interpolation in SQL
rg "f\".*SELECT|INSERT|UPDATE|DELETE" backend/app/services/playback_*.py backend/app/models/playback_*.py

# Search for direct SQL execution
rg "execute\(f\"" backend/app/services/playback_*.py
```

**Checklist**:
- [ ] All queries use SQLAlchemy ORM (parameterized statements)
- [ ] No string interpolation in SQL (`f"SELECT * FROM {table}"`)
- [ ] ORM used correctly (select(), where(), join())
- [ ] No raw SQL execution without parameters

**Critical Issues** (FAIL if any found):
- ❌ **SQL injection vulnerability found**
- ❌ **String interpolation used in SQL queries**

---

### 4.3 XSS Prevention

**NOT APPLICABLE** - Part 1 has no HTML output or user-facing frontend.

---

### 4.4 Authentication & Authorization

**NOT APPLICABLE** - Part 1 has no API endpoints (handled in Part 2).

---

### 4.5 Secrets Management

**Commands to Run**:
```bash
# Search for hardcoded secrets
rg "(api_key|password|secret|token).*=.*['\"]" backend/app/services/playback_*.py --iglob "!*.md"
```

**Checklist**:
- [ ] No hardcoded API keys
- [ ] No hardcoded passwords
- [ ] No hardcoded secret keys

**Critical Issues** (FAIL if any found):
- ❌ **Hardcoded secret found in service layer**

---

### 4.6 Input Validation

**Manual Review**: Check service methods validate inputs

**Checklist**:
- [ ] `record_playback()` validates:
  - [ ] user_id > 0
  - [ ] episode_id > 0
  - [ ] podcast_id > 0
  - [ ] completion_percentage in 0-100 range
  - [ ] listen_time_seconds >= 0
- [ ] `update_progress()` validates:
  - [ ] user_id > 0
  - [ ] episode_id > 0
  - [ ] current_position_seconds >= 0
  - [ ] current_position <= episode_duration (if provided)

**High Issues** (should fix):
- 🟠 **Missing input validation in service methods**
- 🟠 **Validation allows negative values**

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
ruff check app/models/playback_*.py app/services/playback_*.py

# Run MyPy type checker
mypy app/models/playback_*.py app/services/playback_*.py
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all function parameters and return types

**Medium Issues** (can defer):
- 🟡 **Linting errors found**
- 🟡 **Type hints missing**

---

### 5.2 Code Structure

**Manual Review**: Examine code organization

**Checklist**:
- [ ] Models in `app/models/` directory
- [ ] Services in `app/services/` directory
- [ ] Functions are small and focused (< 50 lines ideally)
- [ ] No code duplication between PlaybackHistoryService and PlaybackProgressService
- [ ] Proper separation of concerns (models vs services)
- [ ] Clear naming conventions followed (snake_case)

**Medium Issues** (can defer):
- 🟡 **Code duplication found**
- 🟡 **Functions too long (> 100 lines)**
- 🟡 **Poor separation of concerns**

---

### 5.3 Documentation

**Manual Review**: Check code comments and docstrings

**Checklist**:
- [ ] All public service methods have docstrings
- [ ] Docstrings follow Google style (Args, Returns, Raises)
- [ ] Model classes have docstrings
- [ ] Complex logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments in production code

**Medium Issues** (can defer):
- 🟡 **Missing docstrings**
- 🟡 **Commented-out code found**
- 🟡 **TODO comments in production code**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Database Query Analysis

**Manual Review**: Examine database queries in services

**Commands to Run**:
```bash
# Find database queries
rg "select\(|query\(" backend/app/services/playback_*.py -A 3
```

**Checklist**:
- [ ] No N+1 queries (services use batch operations where possible)
- [ ] Indexes defined for all foreign keys:
  - [ ] user_id indexed in both tables
  - [ ] episode_id indexed in both tables
  - [ ] podcast_id indexed in playback_history
- [ ] Composite index for common query pattern: `(user_id, last_played_at DESC)`
- [ ] Partial index for incomplete episodes: `WHERE is_completed = FALSE`
- [ ] `get_user_history()` uses pagination (limit/offset)

**High Issues** (should fix):
- 🟠 **N+1 query detected**
- 🟠 **Missing critical index (user_id, last_played_at)**

**Medium Issues** (can defer):
- 🟡 **Query could be optimized**
- 🟡 **Missing pagination on get_user_history()**

---

### 6.2 Service Method Performance

**Manual Review**: Check service method efficiency

**Checklist**:
- [ ] `record_playback()` uses upsert pattern (single query to check + update)
- [ ] `update_progress()` uses upsert pattern (single query to check + update)
- [ ] No unnecessary database round-trips
- [ ] Async/await used correctly for I/O operations

**Medium Issues** (can defer):
- 🟡 **Service method makes multiple database round-trips**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [ ] PASS  [ ] FAIL

**Stage 2: API Alignment**: [x] N/A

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

**File**: `docs/reports/F031-Part1-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Review summary (all stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Recommendations for next steps
- Verification commands used
- Test coverage results (exact percentage)
- Security scan results
- Migration test results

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
2. **F031-Part1 is ready for merge** (pending human approval if needed)
3. **Proceed to F031-Part2** (Backend API endpoints)

---

**Review Prompt End**
