# F048-Database-Code-Fix-Prompt

**Task**: Fix issues identified in F048 database code review
**Component**: Database (Alembic Migration, SQLAlchemy Models)
**Agent Type**: Code Fix Agent
**Workflow**: Workflow A (Full Pipeline) - Phase 4: Code Review & Fix

---

## Context

You are fixing issues identified by the Code Review Agent for F048 database implementation. You have received a code review report listing critical, important, and recommended issues.

**Input**: Code Review Report from F048-Database-Code-Review-Prompt
**Goal**: Fix all critical and important issues, then re-run tests to verify fixes

---

## Your Task

Fix all issues listed in the code review report systematically, starting with critical issues.

### Fix Process

1. **Read Review Report**: Understand all issues and their severity
2. **Prioritize**: Fix critical issues first, then important, then recommended
3. **Fix One Issue at a Time**: Make focused, minimal changes
4. **Test After Each Fix**: Verify fix doesn't break other functionality
5. **Document Changes**: Add comments explaining fixes where needed

---

## Fix Guidelines

### Critical Issues (MUST FIX)

**Migration Errors**:
- Missing columns → Add to migration `op.create_table(...)`
- Incorrect data types → Update column definition
- Missing constraints → Add `sa.UniqueConstraint()`, `sa.CheckConstraint()`
- Missing indexes → Add `op.create_index(...)`
- Seed data errors → Update INSERT statement values

**Test Failures**:
- Migration doesn't run → Debug Alembic error, fix SQL syntax
- Seed data incorrect → Update INSERT values to match spec
- Downgrade doesn't work → Fix downgrade() function order

**Documentation**:
- db_datamodel.md not updated → Add table entry, update count

### Important Issues (SHOULD FIX)

**Model Issues**:
- Missing fields → Add to SQLAlchemy model
- Incorrect types → Update Column(...) type
- Missing docstrings → Add class and field docstrings
- Missing `__repr__` → Add repr method

**Schema Issues**:
- Missing Pydantic schemas → Create schemas in `schemas/tier.py`
- Missing validators → Add `@validator` decorators
- No field validation → Add Field(..., min_length=, max_length=)

**Test Coverage**:
- Coverage < 90% → Add missing test cases
- Weak assertions → Strengthen assertions (check values, not just existence)

### Recommended Issues (NICE TO HAVE)

**Code Style**:
- PEP 8 violations → Run `ruff format backend/`
- Missing type hints → Add type annotations
- Poorly formatted SQL → Indent and format for readability

---

## Fix Examples

### Example 1: Missing Column in Migration

**Issue**: Migration missing `retention_days` column

**Fix**:
```python
# In migration upgrade() function

op.create_table(
    'tier_configurations',
    # ... existing columns ...
    sa.Column('retention_days', sa.Integer(), nullable=False),  # ADD THIS LINE
    # ... rest of columns ...
)
```

### Example 2: Incorrect Seed Data

**Issue**: Free tier has 10 minutes instead of 30

**Fix**:
```python
# In migration upgrade() function

op.execute("""
    INSERT INTO tier_configurations (..., monthly_minutes_quota, ...) VALUES
    ('free', ..., 30, ...),  -- CHANGE FROM 10 TO 30
    ...
""")
```

### Example 3: Missing Index

**Issue**: No index on `is_active`

**Fix**:
```python
# In migration upgrade() function, after create_table

op.create_index('tier_configurations_is_active_idx', 'tier_configurations', ['is_active'])
```

### Example 4: Missing Pydantic Validator

**Issue**: `tier_name` not converted to lowercase

**Fix**:
```python
# In backend/app/schemas/tier.py

from pydantic import validator

class TierConfigurationBase(BaseModel):
    tier_name: str
    # ... other fields ...

    @validator("tier_name")
    def tier_name_lowercase(cls, v):
        """Ensure tier name is lowercase."""
        return v.lower()
```

### Example 5: Missing Test Case

**Issue**: No test for expired subscription

**Fix**:
```python
# In backend/tests/test_f048_tier_configuration_migration.py

@pytest.mark.asyncio
async def test_migration_seed_data_free_tier():
    """Test Free tier has correct quota values."""
    async with engine.begin() as conn:
        result = await conn.execute(
            text("SELECT monthly_minutes_quota, max_podcasts FROM tier_configurations WHERE tier_name = 'free'")
        )
        free_tier = result.first()

        assert free_tier.monthly_minutes_quota == 30
        assert free_tier.max_podcasts == 3
```

---

## Validation After Fixes

### 1. Run Migration Tests

```bash
cd backend
pytest backend/tests/test_f048_tier_configuration_migration.py -v --cov=backend/alembic --cov-report=term-missing
```

**Verify**:
- All tests pass ✅
- Coverage ≥ 90%

### 2. Test Migration Upgrade/Downgrade

```bash
# Downgrade to before F048
alembic downgrade -1

# Upgrade to F048
alembic upgrade head

# Verify tables exist
psql -U podforger -c "SELECT tier_name, monthly_minutes_quota FROM tier_configurations;"

# Verify podcasts.read_only
psql -U podforger -c "SELECT column_name FROM information_schema.columns WHERE table_name = 'podcasts' AND column_name = 'read_only';"

# Test downgrade
alembic downgrade -1

# Verify tables removed
psql -U podforger -c "SELECT tablename FROM pg_tables WHERE tablename = 'tier_configurations';"
```

**Verify**:
- Upgrade works ✅
- Seed data inserted ✅
- Downgrade works ✅
- Tables removed ✅

### 3. Verify Documentation

**Check** `docs/db_datamodel.md`:
- Table count updated (18 → 19)
- `tier_configurations` entry added
- `podcasts.read_only` entry added

### 4. Run Linters

```bash
ruff check backend/app/models/tier_configuration.py
ruff check backend/app/schemas/tier.py
mypy backend/app/models/tier_configuration.py
```

**Verify**: No errors

---

## Completion Checklist

Before marking this task complete:

- [ ] All critical issues fixed
- [ ] All important issues fixed
- [ ] All tests pass
- [ ] Migration upgrade works
- [ ] Migration downgrade works
- [ ] Seed data verified in database
- [ ] Test coverage ≥ 90%
- [ ] Documentation updated
- [ ] Linters pass

---

## Re-Review

After fixing all issues:

1. **Generate Fix Report**:
```markdown
# F048 Database Code Fix Report

**Fixed By**: [Agent Name]
**Fix Date**: 2025-11-18

## Issues Fixed

### Critical Issues
- [x] Issue 1: [Description]
  - **Fix**: [What was changed]
  - **Verification**: [How verified]

### Important Issues
- [x] Issue 2: [Description]
  - **Fix**: [What was changed]
  - **Verification**: [How verified]

## Test Results

- Migration upgrade: ✅
- Migration downgrade: ✅
- Unit tests: X/Y passing (XX% coverage)
- Linters: ✅

## Ready for Next Phase

All issues resolved. Ready to proceed to backend implementation.
```

2. **Request Re-Review** (optional): If major changes made, request code review agent to re-review

3. **Proceed to Next Phase**: If all issues fixed and tests pass, proceed to backend implementation

---

## Output Instructions

1. Read code review report carefully
2. Fix critical issues first
3. Test after each fix
4. Verify all fixes with automated tests
5. Generate fix report
6. Confirm ready for next phase

---

**Agent**: Make minimal, focused changes - don't refactor unrelated code
**Priority**: Critical fixes > Important fixes > Recommended improvements
**Goal**: Resolve all blockers and ensure database schema is production-ready
