# Code Review Prompt: F036-Part1 - RSS Feed Database Schema & Metadata Service

**Feature ID**: F036-Part1
**Design Document**: `docs/design/F036-Part1-Database-RSS-Metadata.md`
**Implementation Report**: `docs/reports/F036-Part1-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: RSS Feed Generation per Podcast - Part 1: Database Schema & Metadata Service
**Design Document**: `docs/design/F036-Part1-Database-RSS-Metadata.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [ ] Design document: `docs/design/F036-Part1-Database-RSS-Metadata.md`
- [ ] Implementation report: `docs/reports/F036-Part1-implementation-report.md`
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/db_datamodel.md` (current database schema)

**Understand**:
- What was supposed to be implemented?
- What was actually implemented (per implementation report)?
- What are the critical verification points?
- What are the acceptance criteria?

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

- [X] **YES** - Database changes expected → Proceed with verification below
- [ ] **NO** - No database changes expected → Skip to Stage 2

**Expected Changes**:
- New table: `podcast_rss_config` with iTunes metadata fields
- Indexes on podcast_id, itunes_explicit, itunes_category
- Foreign key to podcasts table (ON DELETE CASCADE)
- CHECK constraints for itunes_explicit and itunes_type

---

### 1.2 Alembic Migration Verification

**Commands to Run**:
```bash
# List recent migrations
ls -la backend/alembic/versions/ | tail -5

# Check current migration status
cd backend && alembic current

# Verify migration details
cat backend/alembic/versions/2025_11_09_*_f036_part1*.py
```

**Checklist**:
- [ ] Migration file exists in `backend/alembic/versions/`
- [ ] Migration file named: `2025_11_09_HHMM_f036_part1_add_podcast_rss_config.py`
- [ ] Migration has descriptive name (not generic)
- [ ] `upgrade()` function is complete and correct
- [ ] `downgrade()` function is complete (not just `pass`)
- [ ] Migration matches design document schema changes

**Verify Migration Contents**:
- [ ] Creates `podcast_rss_config` table with all 17 fields
- [ ] Creates unique constraint on podcast_id
- [ ] Creates foreign key to podcasts table with ON DELETE CASCADE
- [ ] Creates 3 indexes (podcast_id, itunes_explicit, itunes_category)
- [ ] Creates 2 CHECK constraints (itunes_explicit, itunes_type)
- [ ] Sets server defaults for itunes_explicit, itunes_type, language_code
- [ ] Sets server defaults for created_at, updated_at timestamps

**Critical Issues** (FAIL if any found):
- ❌ **Migration file does not exist** (design doc says DB changes required)
- ❌ **Migration `downgrade()` is empty or just `pass`**
- ❌ **Migration `upgrade()` doesn't match design doc**
- ❌ **Missing indexes, foreign keys, or constraints**

---

### 1.3 Migration Testing Verification

**Commands to Run**:
```bash
# Test upgrade
cd backend
alembic upgrade head

# Check current version
alembic current

# Test downgrade (rollback)
alembic downgrade -1

# Check reverted version
alembic current

# Upgrade again
alembic upgrade head
```

**Checklist**:
- [ ] `alembic upgrade head` executes without errors
- [ ] `alembic downgrade -1` executes without errors (rollback works)
- [ ] Database schema matches design doc after migration
- [ ] No orphaned tables or columns after rollback
- [ ] podcast_rss_config table exists after upgrade
- [ ] podcast_rss_config table removed after downgrade

**Verify Table Structure**:
```bash
# Connect to database and verify table structure
psql -d podforger_dev -c "\d podcast_rss_config"

# Should show:
# - All 17 fields with correct types
# - Primary key on id
# - Unique constraint on podcast_id
# - Foreign key to podcasts(id)
# - 3 indexes
# - 2 CHECK constraints
```

**Critical Issues** (FAIL if any found):
- ❌ **Migration upgrade fails with error**
- ❌ **Migration downgrade fails (rollback broken)**
- ❌ **Table structure doesn't match design doc**

---

### 1.4 docs/db_datamodel.md Update Verification

**Commands to Run**:
```bash
# Check if db_datamodel.md was modified
git diff docs/db_datamodel.md

# Search for new table documentation
grep -n "podcast_rss_config" docs/db_datamodel.md

# Check table count in header
head -20 docs/db_datamodel.md | grep "tables"
```

**Checklist**:
- [ ] `docs/db_datamodel.md` has been modified (in git diff)
- [ ] Table count in header updated (incremented by 1)
- [ ] New table section added for `podcast_rss_config`
- [ ] All 17 fields documented with types, nullability, defaults
- [ ] All 3 indexes documented
- [ ] Foreign key documented (podcast_id → podcasts.id)
- [ ] 2 CHECK constraints documented
- [ ] "Referenced By" section shows "None (leaf table)"

**Verify Documentation Completeness**:
- [ ] Field descriptions match design doc Section 2.1
- [ ] Index purposes documented
- [ ] Constraint rules clearly stated
- [ ] Documentation matches actual migration SQL

**Critical Issues** (FAIL if any found):
- ❌ **Migration exists but `docs/db_datamodel.md` NOT updated**
- ❌ **Table count in header not incremented**
- ❌ **Table documentation missing required fields**
- ❌ **Documentation doesn't match migration SQL**

---

### 1.5 Test Database Update Verification

**Commands to Run**:
```bash
# Run tests to see if they work with new schema
cd backend
pytest -v

# Check test coverage
pytest --cov=backend --cov-report=term-missing
```

**Checklist**:
- [ ] Tests run successfully against new schema
- [ ] `backend/tests/conftest.py` compatible with new schema
- [ ] Test fixtures work with new fields
- [ ] Test data factories work with podcast_rss_config

**High Issues** (should fix):
- 🟠 **Tests fail due to schema incompatibility**
- 🟠 **Test fixtures not updated for new schema**

---

### 1.6 Seed Data Verification

**Question**: Does design doc (Section 4) indicate seed data is needed?

- [ ] **YES** - Seed data expected → Verify below
- [X] **NO** - No seed data needed → Skip to Stage 2

**Note**: Design doc Section 4 states "No seed data required" - RSS configuration is created per-podcast by users.

---

### Stage 1 Summary

**Database Changes Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

**Verification Commands Used**:
```bash
alembic upgrade head
alembic downgrade -1
git diff docs/db_datamodel.md
pytest -v
```

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Check If API Changes Were Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [ ] **YES** - API changes expected → Proceed with verification below
- [X] **NO** - No API changes expected → Skip to Stage 3

**Note**: Design doc Section 3 states "NO - No API changes in Part 1 (database/models only)". API endpoints will be created in Part 2.

---

### Stage 2 Summary

**API Alignment Review Result**: [X] N/A  [ ] PASS  [ ] FAIL

**Reason**: Part 1 is database/models only. API endpoints are in Part 2.

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for this feature
find backend/tests -name "*podcast_rss*.py" -o -name "*rss_metadata*.py"

# Count test cases
pytest --collect-only backend/tests/ | grep "test_" | grep -i rss
```

**Expected Test Files**:
- `backend/tests/unit/models/test_podcast_rss_config.py` (15+ tests)
- `backend/tests/unit/schemas/test_podcast_rss_schemas.py` (10+ tests)
- `backend/tests/unit/services/test_rss_metadata_service.py` (20+ tests)
- `backend/tests/integration/test_podcast_rss_config_integration.py` (5+ tests)

**Checklist**:
- [ ] All 4 test files exist
- [ ] Model tests exist (15+ tests)
- [ ] Schema tests exist (10+ tests)
- [ ] Service tests exist (20+ tests)
- [ ] Integration tests exist (5+ tests)
- [ ] Tests cover happy path (valid input)
- [ ] Tests cover error cases (invalid input, exceptions)
- [ ] Tests cover edge cases (boundary values, null, empty)
- [ ] Tests cover database constraints (FK, unique, check)

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for implemented code**
- ❌ **Tests only cover happy path, no error cases**
- ❌ **Missing test files (< 4 files created)**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all RSS-related tests
cd backend
pytest -v tests/unit/models/test_podcast_rss_config.py
pytest -v tests/unit/schemas/test_podcast_rss_schemas.py
pytest -v tests/unit/services/test_rss_metadata_service.py
pytest -v tests/integration/test_podcast_rss_config_integration.py

# Check for skipped tests
pytest -v | grep "SKIPPED"

# Check for test failures
pytest -v | grep "FAILED"
```

**Checklist**:
- [ ] All model tests pass (100% pass rate)
- [ ] All schema tests pass (100% pass rate)
- [ ] All service tests pass (100% pass rate)
- [ ] All integration tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified)
- [ ] No test failures
- [ ] Tests execute quickly (< 30 seconds total)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis for RSS components
cd backend
pytest --cov=backend/app/models/podcast_rss_config \
       --cov=backend/app/schemas/podcast_rss \
       --cov=backend/app/services/rss_metadata_service \
       --cov-report=term-missing --cov-report=html

# Check overall coverage percentage
pytest --cov=backend/app/models/podcast_rss_config \
       --cov=backend/app/schemas/podcast_rss \
       --cov=backend/app/services/rss_metadata_service \
       --cov-report=term | grep "TOTAL"
```

**Checklist**:
- [ ] Overall test coverage ≥ 85%
- [ ] Model coverage ≥ 90% (models should be well-tested)
- [ ] Schema coverage ≥ 85%
- [ ] Service coverage ≥ 85%
- [ ] Critical paths covered (CRUD operations)
- [ ] Error handling covered (all exceptions tested)
- [ ] Edge cases covered (null values, boundaries)
- [ ] Database constraints covered (FK violations, unique violations)

**Coverage Analysis**:
Record coverage percentages:
- **Model Coverage**: ____%
- **Schema Coverage**: ____%
- **Service Coverage**: ____%
- **Overall Coverage**: ____%
- **Uncovered Lines**: [List files with uncovered lines]

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Critical code paths not tested (CRUD operations missing tests)**

**High Issues** (should fix):
- 🟠 **Model coverage < 90%**
- 🟠 **Error handling not tested**

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Files to Review**:
- `backend/tests/unit/models/test_podcast_rss_config.py`
- `backend/tests/unit/schemas/test_podcast_rss_schemas.py`
- `backend/tests/unit/services/test_rss_metadata_service.py`

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names (e.g., `test_create_podcast_rss_config_with_minimal_data`)
- [ ] Tests cover happy path AND error cases
- [ ] Mocks used appropriately for external dependencies
- [ ] No hardcoded values (use fixtures or constants)
- [ ] Async tests use `@pytest.mark.asyncio` decorator
- [ ] Database sessions properly cleaned up

**Expected Test Cases** (from design doc Section 5.2):

**Model Tests** (15+):
- [ ] test_create_podcast_rss_config_with_minimal_data
- [ ] test_create_podcast_rss_config_with_all_fields
- [ ] test_itunes_explicit_accepts_valid_values
- [ ] test_itunes_explicit_rejects_invalid_values
- [ ] test_itunes_type_accepts_episodic_and_serial
- [ ] test_itunes_type_rejects_invalid_values
- [ ] test_podcast_rss_config_requires_valid_podcast_id
- [ ] test_cascade_delete_removes_rss_config_when_podcast_deleted
- [ ] test_one_rss_config_per_podcast
- [ ] test_created_at_set_on_creation
- [ ] test_updated_at_changes_on_update

**Schema Tests** (10+):
- [ ] test_rss_config_create_schema_with_valid_data
- [ ] test_rss_config_create_validates_explicit_values
- [ ] test_rss_config_create_validates_email_format
- [ ] test_rss_config_response_schema_serializes_correctly

**Service Tests** (20+):
- [ ] test_create_rss_config_with_valid_data
- [ ] test_create_rss_config_fails_if_already_exists
- [ ] test_get_rss_config_by_podcast_id
- [ ] test_get_rss_config_returns_none_if_not_found
- [ ] test_update_rss_config_with_valid_data
- [ ] test_update_rss_config_raises_error_if_not_found
- [ ] test_delete_rss_config
- [ ] test_delete_rss_config_returns_false_if_not_found
- [ ] test_list_rss_configs_with_filters

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern**
- 🟡 **Test names not descriptive**
- 🟡 **Tests not isolated (order-dependent)**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: ____%

**Total Tests**: ___ (target: 50+)

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd backend
bandit -r app/models/podcast_rss_config.py app/schemas/podcast_rss.py app/services/rss_metadata_service.py -f json -o bandit_report.json

# Show high/critical issues only
bandit -r app/models/podcast_rss_config.py app/schemas/podcast_rss.py app/services/rss_metadata_service.py -ll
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
grep -rn "f\".*SELECT\|INSERT\|UPDATE\|DELETE" backend/app/services/rss_metadata_service.py

# Search for direct SQL execution
grep -rn "execute(f\"" backend/app/services/rss_metadata_service.py
```

**Checklist**:
- [ ] All queries use parameterized statements (SQLAlchemy ORM)
- [ ] No string interpolation in SQL (`f"SELECT * FROM {table}"`)
- [ ] ORM used correctly (select(), update(), delete())
- [ ] No raw SQL execution without parameters

**Expected Pattern** (GOOD):
```python
# Using SQLAlchemy ORM - SAFE
query = select(PodcastRSSConfig).where(
    PodcastRSSConfig.podcast_id == podcast_id
)
```

**Forbidden Pattern** (BAD):
```python
# String interpolation - UNSAFE
query = f"SELECT * FROM podcast_rss_config WHERE podcast_id = {podcast_id}"
```

**Critical Issues** (FAIL if any found):
- ❌ **SQL injection vulnerability found**
- ❌ **String interpolation used in SQL queries**

---

### 4.3 Input Validation

**Manual Review**: Check Pydantic schemas

**File to Review**: `backend/app/schemas/podcast_rss.py`

**Checklist**:
- [ ] itunes_explicit uses Literal type ('yes', 'no', 'clean')
- [ ] itunes_type uses Literal type ('episodic', 'serial')
- [ ] itunes_owner_email uses EmailStr type
- [ ] String fields have max_length constraints
- [ ] language_code validates ISO 639-1 format (2 letters)
- [ ] itunes_keywords validated for HTML special characters
- [ ] All validators implemented correctly

**Expected Validation**:
```python
class RSSConfigCreate(BaseModel):
    itunes_explicit: Literal['yes', 'no', 'clean'] = 'no'
    itunes_owner_email: Optional[EmailStr] = None
    itunes_keywords: Optional[str] = Field(None, max_length=255)
    language_code: Optional[str] = Field('en', regex=r'^[a-z]{2}$')

    @validator('itunes_keywords')
    def validate_keywords(cls, v):
        if v and any(c in v for c in '<>"'):
            raise ValueError('Keywords cannot contain HTML special characters')
        return v
```

**High Issues** (should fix):
- 🟠 **Missing input validation on critical fields**
- 🟠 **Email not validated with EmailStr**
- 🟠 **No max_length on string fields**

---

### 4.4 Authorization (N/A for Part 1)

**Note**: Part 1 has no API endpoints. Authorization will be checked in Part 2 (API endpoints).

---

### 4.5 Secrets Management

**Commands to Run**:
```bash
# Search for hardcoded secrets
grep -rn "(api_key|password|secret|token).*=.*['\"]" backend/app/models/podcast_rss_config.py backend/app/schemas/podcast_rss.py backend/app/services/rss_metadata_service.py --exclude="*.md"

# Check for committed secrets
git log --all --full-history -- "*.env"
```

**Checklist**:
- [ ] No hardcoded API keys
- [ ] No hardcoded passwords
- [ ] No hardcoded secret keys
- [ ] All sensitive values use environment variables (if any)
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
# Run Ruff linter
cd backend
ruff check app/models/podcast_rss_config.py
ruff check app/schemas/podcast_rss.py
ruff check app/services/rss_metadata_service.py

# Run MyPy type checker
mypy app/models/podcast_rss_config.py
mypy app/schemas/podcast_rss.py
mypy app/services/rss_metadata_service.py
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all functions
- [ ] Imports organized correctly
- [ ] No unused imports

**Medium Issues** (can defer):
- 🟡 **Linting errors found**
- 🟡 **Type hints missing**
- 🟡 **PEP 8 violations**

---

### 5.2 Code Structure

**Manual Review**: Examine code organization

**Files to Review**:
- `backend/app/models/podcast_rss_config.py`
- `backend/app/schemas/podcast_rss.py`
- `backend/app/services/rss_metadata_service.py`

**Checklist**:
- [ ] Code organized into logical modules
- [ ] Functions are small and focused (< 50 lines ideally)
- [ ] No code duplication
- [ ] Proper separation of concerns (Model/Schema/Service layers)
- [ ] Clear naming conventions followed (snake_case)
- [ ] SQLAlchemy model in models/
- [ ] Pydantic schemas in schemas/
- [ ] Service logic in services/

**Expected Structure**:
```
backend/app/
├── models/
│   └── podcast_rss_config.py  (SQLAlchemy model only)
├── schemas/
│   └── podcast_rss.py  (Pydantic schemas only)
└── services/
    └── rss_metadata_service.py  (CRUD logic only)
```

**Medium Issues** (can defer):
- 🟡 **Code duplication found**
- 🟡 **Functions too long (> 100 lines)**
- 🟡 **Poor separation of concerns**

---

### 5.3 Documentation

**Manual Review**: Check code comments and docstrings

**Checklist**:
- [ ] All public functions have docstrings
- [ ] Docstrings follow Google style
- [ ] Complex logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments in production code
- [ ] SQLAlchemy model has class docstring
- [ ] Service methods have Args/Returns/Raises docs

**Expected Docstring Format**:
```python
async def create_rss_config(
    self,
    podcast_id: int,
    data: RSSConfigCreate
) -> PodcastRSSConfig:
    """
    Create RSS configuration for a podcast.

    Args:
        podcast_id: ID of the podcast
        data: RSS configuration data

    Returns:
        Created RSS config object

    Raises:
        IntegrityError: If RSS config already exists for podcast
    """
```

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

**Manual Review**: Examine database queries

**File to Review**: `backend/app/services/rss_metadata_service.py`

**Commands to Run**:
```bash
# Find database queries
grep -n "select\|query\|update\|delete" backend/app/services/rss_metadata_service.py
```

**Checklist**:
- [ ] No N+1 queries (use joins or eager loading)
- [ ] Appropriate indexes defined in migration (podcast_id, explicit, category)
- [ ] Pagination implemented for list queries (limit/offset)
- [ ] Queries use indexed columns in WHERE clauses
- [ ] Foreign key lookups use indexed podcast_id

**Expected Pattern** (GOOD):
```python
# Uses indexed column (podcast_id has index)
query = select(PodcastRSSConfig).where(
    PodcastRSSConfig.podcast_id == podcast_id
)

# List with pagination
query = select(PodcastRSSConfig).limit(limit).offset(offset)
```

**High Issues** (should fix):
- 🟠 **N+1 query detected**
- 🟠 **Missing index on frequently queried column**

**Medium Issues** (can defer):
- 🟡 **Query could be optimized**
- 🟡 **Missing pagination on large dataset**

---

### 6.2 Index Verification

**Commands to Run**:
```bash
# Verify indexes exist in database
psql -d podforger_dev -c "\d podcast_rss_config" | grep "Indexes:"

# Should show:
# - idx_podcast_rss_config_podcast_id
# - idx_podcast_rss_config_explicit
# - idx_podcast_rss_config_category
```

**Checklist**:
- [ ] All 3 indexes created in migration
- [ ] podcast_id index exists (for fast lookups)
- [ ] itunes_explicit index exists (for filtering)
- [ ] itunes_category index exists (for filtering)
- [ ] Unique constraint on podcast_id (prevents duplicates)

**Medium Issues** (can defer):
- 🟡 **Missing index on frequently queried field**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [ ] PASS  [ ] FAIL  [ ] N/A

**Stage 2: API Alignment**: [X] N/A  [ ] PASS  [ ] FAIL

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

**File**: `docs/reports/F036-Part1-code-review-report.md`

**Report Must Include**:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Recommendations for next steps
- Verification commands used
- Test coverage results (percentage)
- Security scan results
- Database schema verification

**Template Structure**:
```markdown
# Code Review Report: F036-Part1

## Executive Summary
- Decision: PASS/FAIL
- Test Coverage: XX%
- Critical Issues: X
- High Issues: X

## Stage Results
### Stage 1: Database Changes - PASS/FAIL
[Details]

### Stage 3: TDD Compliance - PASS/FAIL
[Details]

### Stage 4: Security - PASS/FAIL
[Details]

## Issues Summary
[Table of all issues by severity]

## Recommendations
[Next steps]
```

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent
3. **Re-run Code Review** after fixes are applied

**Fixer Agent Launch Prompt**: See `docs/prompts/F036-Part1-agent-launch.md` (Agent 3)

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Code is ready for merge** (pending human approval if needed)
3. **Proceed to Part 2** (F036-Part2: RSS Generation API)

---

**Review Prompt End**
