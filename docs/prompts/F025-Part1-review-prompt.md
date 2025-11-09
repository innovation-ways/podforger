# Code Review Prompt: F025-Part1 - Episode Publishing Control (Database Schema & Models)

**For**: AI Code Reviewer Agent
**Feature**: F025-Part1 - Database Schema & Models
**Design Document**: `docs/design/F025-Part1-Database-Schema-Models.md`
**Implementation Report**: `docs/reports/F025-Part1-implementation-report.md`

---

## 1. Your Role

You are an AI Code Reviewer Agent performing a comprehensive code review of F025-Part1 (Database Schema & Models).

**Your objectives**:
1. Verify implementation matches design document
2. Check TDD compliance (tests written first)
3. Validate database migration checklist
4. Ensure test coverage ≥ 85%
5. Identify security, performance, or quality issues
6. Provide actionable feedback with severity levels

**Review Decision**:
- **PASS**: Zero CRITICAL issues, zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

---

## 2. Required Documents

**Before starting review**, read these documents:

1. ✅ **Design Document**: `docs/design/F025-Part1-Database-Schema-Models.md`
2. ✅ **Implementation Report**: `docs/reports/F025-Part1-implementation-report.md`
3. ✅ **AI Development Guideline**: `docs/AI_DEVELOPMENT_GUIDELINE.md`
   - Database Migration Checklist (Section)
   - TDD Verification (Section)
   - Code Review Severity Levels (Section)

---

## 3. Systematic Review Process

### Stage 1: Database Migration Verification ⚠️ CRITICAL

**Checklist** (from AI_DEVELOPMENT_GUIDELINE.md):

```markdown
[ ] 1. Alembic Migration Exists
    - File: backend/alembic/versions/YYYY_MM_DD_HHMM_f025_part1_*.py
    - Migration has descriptive name
    - upgrade() function complete
    - downgrade() function complete (for rollback)

[ ] 2. Migration Tested
    - Run: alembic upgrade head (verify no errors)
    - Run: alembic downgrade -1 (verify successful rollback)
    - Verify schema matches design doc

[ ] 3. docs/db_datamodel.md Updated
    - Table count updated in header (if new tables added)
    - episodes table documented:
      * is_public field with type, nullability, default
      * idx_episodes_is_public index documented
    - users table documented:
      * subscription_tier field with type, nullability, default
      * ck_users_subscription_tier constraint documented
      * idx_users_subscription_tier index documented

[ ] 4. Test Database Updated
    - Migration tests exist (test_f025_part1_migration.py)
    - Tests verify column additions
    - Tests verify index creation
    - Tests verify constraint creation
    - Tests verify downgrade works

[ ] 5. Migration Quality
    - Migration is idempotent (can run multiple times safely)
    - Server defaults set (not just Python defaults)
    - Downgrade tested and works
    - No data loss on downgrade
```

**Auto-Fail Criteria** ❌:
- Migration exists but `docs/db_datamodel.md` not updated
- Migration missing `downgrade()` function
- Migration not idempotent (fails on second run)
- Tests don't verify schema changes

**If ANY auto-fail criteria met**: Immediately FAIL review with CRITICAL severity.

---

### Stage 2: TDD Compliance Verification ⚠️ CRITICAL

**Checklist**:

```markdown
[ ] 1. Tests Written BEFORE Implementation
    - Check git commit history (tests appear before implementation)
    - If not verifiable via git, check test coverage is comprehensive

[ ] 2. Test Coverage ≥ 85%
    - Run: pytest --cov=backend/app/models --cov-report=term-missing
    - Overall coverage ≥ 85%
    - Episode model tests ≥ 85%
    - User model tests ≥ 85%
    - Migration tests exist

[ ] 3. Test Quality
    - Tests follow AAA pattern (Arrange, Act, Assert)
    - Tests are isolated (don't depend on each other)
    - Tests use descriptive names
    - Tests cover happy path + error cases + edge cases

[ ] 4. All Tests Pass
    - pytest shows 100% pass rate
    - No skipped tests (unless explicitly justified)
    - No flaky tests
```

**Expected Test Files**:
- `backend/tests/unit/models/test_episode_model.py` (7+ new tests)
- `backend/tests/unit/models/test_user_model.py` (8+ new tests)
- `backend/tests/migrations/test_f025_part1_migration.py` (5+ tests)

**Auto-Fail Criteria** ❌:
- Test coverage < 85%
- Any tests failing
- Critical code paths not tested
- No tests for error handling
- Migration tests missing

**If ANY auto-fail criteria met**: Immediately FAIL review with CRITICAL severity.

---

### Stage 3: Model Implementation Review

**Episode Model** (`backend/app/models/episode.py`):

```markdown
[ ] 1. Field Definition
    - is_public field exists
    - Type: Mapped[bool]
    - nullable=False
    - default=False (Python default)
    - server_default=text("false") (database default)
    - Comment present

[ ] 2. Helper Properties
    - visibility_status property implemented
    - Returns "Public" for is_public=True
    - Returns "Private" for is_public=False
    - Type hint: -> str

[ ] 3. Code Quality
    - Follows SQLAlchemy 2.0 patterns
    - Type hints present
    - No linting errors (ruff)
    - No type errors (mypy)
```

**User Model** (`backend/app/models/user.py`):

```markdown
[ ] 1. Field Definition
    - subscription_tier field exists
    - Type: Mapped[str]
    - nullable=False
    - default="free" (Python default)
    - server_default=text("'free'") (database default)
    - Comment present

[ ] 2. Helper Properties
    - is_free property: returns True if tier == "free"
    - is_pro property: returns True if tier in ("pro", "enterprise")
    - is_enterprise property: returns True if tier == "enterprise"
    - Type hints: -> bool

[ ] 3. Code Quality
    - Follows SQLAlchemy 2.0 patterns
    - Type hints present
    - No linting errors (ruff)
    - No type errors (mypy)
```

**Issues to Check**:
- ⚠️ CRITICAL: Missing server_default (database default)
- ⚠️ HIGH: Missing type hints
- ⚠️ HIGH: Incorrect default value
- 🟡 MEDIUM: Missing comment
- ⚪ LOW: Suboptimal property implementation

---

### Stage 4: Test Review

**Episode Model Tests**:

Required tests (minimum):
1. ✅ `test_episode_is_public_defaults_to_false`
2. ✅ `test_episode_can_be_created_as_public`
3. ✅ `test_episode_can_be_created_as_private`
4. ✅ `test_episode_is_public_can_be_updated`
5. ✅ `test_episode_is_public_cannot_be_null`
6. ✅ `test_episode_visibility_status_returns_public`
7. ✅ `test_episode_visibility_status_returns_private`

**User Model Tests**:

Required tests (minimum):
1. ✅ `test_user_subscription_tier_defaults_to_free`
2. ✅ `test_user_can_be_created_with_pro_tier`
3. ✅ `test_user_can_be_created_with_enterprise_tier`
4. ✅ `test_user_subscription_tier_can_be_updated`
5. ✅ `test_user_subscription_tier_cannot_be_null`
6. ✅ `test_user_subscription_tier_invalid_value_raises_error`
7. ✅ `test_user_is_free_returns_true_for_free_tier`
8. ✅ `test_user_is_pro_returns_true_for_pro_tier`
9. ✅ `test_user_is_pro_returns_true_for_enterprise_tier`
10. ✅ `test_user_is_enterprise_returns_true_for_enterprise_tier`

**Migration Tests**:

Required tests (minimum):
1. ✅ `test_upgrade_adds_episodes_is_public_column`
2. ✅ `test_upgrade_adds_users_subscription_tier_column`
3. ✅ `test_episodes_is_public_has_default_false`
4. ✅ `test_users_subscription_tier_has_check_constraint`
5. ✅ `test_migration_creates_indexes`

**Test Quality Checks**:
- ⚠️ CRITICAL: Tests missing for critical paths
- ⚠️ HIGH: Tests don't verify database constraints
- 🟡 MEDIUM: Tests lack edge cases
- ⚪ LOW: Test names not descriptive enough

---

### Stage 5: Documentation Review

**docs/db_datamodel.md**:

```markdown
[ ] 1. Episodes Table Updated (around line 300)
    - is_public field documented with:
      * Type: BOOLEAN
      * Nullable: NO
      * Default: false
      * Description: "Public visibility for community library"
    - Index documented:
      * idx_episodes_is_public on (is_public)

[ ] 2. Users Table Updated (around line 995)
    - subscription_tier field documented with:
      * Type: VARCHAR(20)
      * Nullable: NO
      * Default: 'free'
      * Description: "Subscription tier: free/pro/enterprise"
    - Constraint documented:
      * ck_users_subscription_tier IN ('free', 'pro', 'enterprise')
    - Index documented:
      * idx_users_subscription_tier on (subscription_tier)

[ ] 3. Header Table Count
    - Verified: 42 tables (no change if no new tables added)
```

**Auto-Fail Criteria** ❌:
- db_datamodel.md not updated
- Fields documented incorrectly (wrong type, nullability, default)
- Indexes not documented
- Constraints not documented

---

### Stage 6: Security Review

**Security Checklist**:

```markdown
[ ] 1. Privacy-First Default
    - is_public defaults to false (privacy-first)
    - No accidental public exposure of episodes

[ ] 2. Data Integrity
    - NOT NULL constraints enforce data quality
    - CHECK constraint prevents invalid subscription tiers
    - No SQL injection vulnerabilities (parameterized queries)

[ ] 3. Secrets Management
    - No hardcoded secrets (N/A for this feature)
    - Environment variables for sensitive config (N/A)
```

**Security Issues**:
- ⚠️ CRITICAL: Data exposure risk (e.g., default public)
- ⚠️ HIGH: SQL injection vulnerability
- 🟡 MEDIUM: Weak constraint (allows invalid values)
- ⚪ LOW: Suboptimal default value

---

### Stage 7: Performance Review

**Performance Checklist**:

```markdown
[ ] 1. Indexes Created
    - idx_episodes_is_public for filtering public episodes
    - idx_users_subscription_tier for tier-based queries

[ ] 2. Index Justification
    - Episodes: Community library will query WHERE is_public = true
    - Users: Admin analytics will query by subscription_tier

[ ] 3. No N+1 Query Risks
    - New fields don't introduce eager loading issues
    - No missing foreign key indexes
```

**Performance Issues**:
- ⚠️ HIGH: Missing index on frequently queried field
- 🟡 MEDIUM: Suboptimal index (wrong column order)
- ⚪ LOW: Index on low-cardinality field (acceptable if justified)

---

## 4. Severity Levels

### CRITICAL 🔴 (Must Fix - Review FAILS)

**Examples**:
- Migration missing or broken
- Migration missing downgrade()
- Test coverage < 85%
- Tests failing
- db_datamodel.md not updated
- Missing server defaults (only Python defaults)
- SQL injection vulnerability
- Data loss on migration

**Action**: FAIL review immediately, provide fix instructions

### HIGH 🟠 (Should Fix - Review FAILS)

**Examples**:
- Migration not idempotent
- Missing type hints on new code
- No tests for error handling
- Documentation incomplete (missing fields, indexes, constraints)
- Missing CHECK constraint
- Default value incorrect (e.g., default public instead of private)

**Action**: FAIL review, require fixes before merge

### MEDIUM 🟡 (Should Fix, Can Defer)

**Examples**:
- Missing docstrings
- Suboptimal helper property implementation
- Test names not descriptive enough
- Missing edge case tests
- Code duplication

**Action**: Log issues, create follow-up tasks

### LOW ⚪ (Nice to Have)

**Examples**:
- Variable naming suggestions
- Code comment improvements
- Alternative implementation approaches

**Action**: Note in review, no action required

---

## 5. Review Output Format

**File**: `docs/reports/F025-Part1-code-review-report.md`

**Structure**:

```markdown
# Code Review Report: F025-Part1

**Reviewer**: AI Code Reviewer Agent
**Date**: YYYY-MM-DD
**Review Status**: PASS / FAIL

---

## Executive Summary

- **Overall Assessment**: PASS/FAIL
- **Critical Issues**: X
- **High Issues**: X
- **Medium Issues**: X
- **Low Issues**: X
- **Test Coverage**: X%

---

## Stage 1: Database Migration Verification

**Status**: ✅ PASS / ❌ FAIL

### Findings

#### ✅ PASS: Migration exists and is well-formed
- File: backend/alembic/versions/YYYY_MM_DD_HHMM_f025_part1_episode_visibility.py
- upgrade() function complete
- downgrade() function complete

#### ❌ CRITICAL: Migration not idempotent
- **Issue**: Running migration twice fails
- **Location**: backend/alembic/versions/...
- **Fix**: Add IF NOT EXISTS checks or rely on Alembic revision tracking

[... continue for all stages ...]

---

## Issues Summary

### CRITICAL Issues (X)

1. **[CRITICAL] Migration missing server defaults**
   - **File**: backend/alembic/versions/...
   - **Line**: 25
   - **Issue**: Only Python defaults set, no server_default
   - **Impact**: Database-created rows won't have correct defaults
   - **Fix**:
     ```python
     sa.Column('is_public', sa.Boolean(), server_default=text('false'))
     ```

### HIGH Issues (X)

[... list all high issues ...]

### MEDIUM Issues (X)

[... list all medium issues ...]

---

## Test Coverage Report

**Overall**: 87.5%

- episode.py: 92%
- user.py: 88%
- Migration tests: 100%

---

## Documentation Review

**Status**: ✅ PASS / ❌ FAIL

- [✅] db_datamodel.md updated
- [✅] Episodes table documented
- [✅] Users table documented
- [✅] Indexes documented
- [✅] Constraints documented

---

## Final Decision

**PASS** / **FAIL**

**Rationale**:
[Explain decision based on critical/high issues]

**Required Actions**:
1. Fix all CRITICAL issues
2. Fix all HIGH issues
3. Re-run tests
4. Update documentation

---

**Review Complete**
```

---

## 6. Review Execution Steps

### Step 1: Read All Documents

```bash
# Read design document
cat docs/design/F025-Part1-Database-Schema-Models.md

# Read implementation report
cat docs/reports/F025-Part1-implementation-report.md

# Read AI Development Guideline
cat docs/AI_DEVELOPMENT_GUIDELINE.md
```

### Step 2: Verify Migration

```bash
# Check migration file exists
ls backend/alembic/versions/*f025_part1*

# Test migration upgrade
alembic upgrade head

# Verify schema
psql -U postgres -d podforger -c "\d episodes"
psql -U postgres -d podforger -c "\d users"

# Test migration downgrade
alembic downgrade -1

# Test idempotency
alembic upgrade head
alembic upgrade head  # Should not error
```

### Step 3: Run All Tests

```bash
# Unit tests
pytest backend/tests/unit/models/test_episode_model.py -v
pytest backend/tests/unit/models/test_user_model.py -v

# Migration tests
pytest backend/tests/migrations/test_f025_part1_migration.py -v

# Coverage
pytest --cov=backend/app/models --cov-report=term-missing
```

### Step 4: Run Quality Tools

```bash
# Linting
ruff check backend/app/models/episode.py
ruff check backend/app/models/user.py

# Type checking
mypy backend/app/models/episode.py
mypy backend/app/models/user.py
```

### Step 5: Review Documentation

```bash
# Check db_datamodel.md updated
git diff docs/db_datamodel.md
```

### Step 6: Generate Review Report

Create comprehensive review report with findings and final decision.

---

## 7. Common Issues to Check

### ❌ Issue 1: Missing Server Defaults

**Symptom**: Only Python default set, no server_default

**Detection**:
```python
# Wrong
is_public: Mapped[bool] = mapped_column(Boolean, default=False)

# Right
is_public: Mapped[bool] = mapped_column(
    Boolean,
    default=False,  # Python default
    server_default=text("false")  # Database default
)
```

**Severity**: 🔴 CRITICAL

---

### ❌ Issue 2: Migration Not Idempotent

**Symptom**: Running migration twice raises error

**Detection**:
```bash
alembic upgrade head
alembic upgrade head  # Errors with "column already exists"
```

**Severity**: 🟠 HIGH

---

### ❌ Issue 3: Missing Downgrade

**Symptom**: Downgrade function empty or missing

**Detection**:
```python
def downgrade():
    pass  # WRONG
```

**Severity**: 🔴 CRITICAL

---

### ❌ Issue 4: Tests Not Following TDD

**Symptom**: Implementation code appears before tests in git history

**Detection**:
```bash
git log --oneline --all -- backend/app/models/episode.py
git log --oneline --all -- backend/tests/unit/models/test_episode_model.py
```

**Severity**: 🟠 HIGH

---

## 8. Final Checklist

Before submitting review report:

- [ ] All 7 review stages completed
- [ ] All CRITICAL issues identified
- [ ] All HIGH issues identified
- [ ] Test coverage verified (≥ 85%)
- [ ] Migration tested (upgrade + downgrade)
- [ ] Documentation verified (db_datamodel.md)
- [ ] Severity levels assigned correctly
- [ ] Fix instructions provided for all CRITICAL/HIGH issues
- [ ] Final decision (PASS/FAIL) justified
- [ ] Review report generated

---

**Ready to review? Begin with Stage 1.** 🚀
