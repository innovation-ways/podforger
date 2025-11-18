# F048-Database-Code-Review-Prompt

**Task**: Code review for F048 database implementation
**Component**: Database (Alembic Migration, SQLAlchemy Models)
**Agent Type**: Code Review Agent
**Workflow**: Workflow A (Full Pipeline) - Phase 4: Code Review

---

## Context

You are reviewing the database implementation for F048: Subscription Tier Implementation. The implementation agent has completed the database schema changes, and your job is to validate quality, correctness, and adherence to specifications.

**Design Documents**:
- Read `docs/design/DD-F048-Database.md` for specifications
- Read `docs/db_datamodel.md` for schema conventions

**Implementation Files to Review**:
- Migration: `backend/alembic/versions/*_f048_add_tier_configurations_table.py`
- Models: `backend/app/models/tier_configuration.py`, `backend/app/models/podcast.py`
- Schemas: `backend/app/schemas/tier.py`
- Tests: `backend/tests/test_f048_tier_configuration_migration.py`
- Documentation: `docs/db_datamodel.md`

---

## Review Checklist

### 1. Migration Quality (CRITICAL)

#### 1.1 Table Creation

**Verify** `tier_configurations` table:
- [ ] All 18 columns present (id, tier_name, display_name, description, etc.)
- [ ] Correct data types (VARCHAR(50) for tier_name, INTEGER for quotas, BOOLEAN for feature gates)
- [ ] Primary key on `id` with auto-increment
- [ ] Unique constraint on `tier_name`
- [ ] NOT NULL constraints on required fields
- [ ] Default values set (can_publish_publicly = FALSE, is_active = TRUE, etc.)
- [ ] Timestamps (created_at, updated_at) with CURRENT_TIMESTAMP default

**Verify** `podcasts` table modification:
- [ ] `read_only` column added (BOOLEAN)
- [ ] Default value set to FALSE
- [ ] NOT NULL constraint present

**Issues to Flag**:
- ❌ Missing columns
- ❌ Incorrect data types
- ❌ Missing constraints
- ❌ Missing default values
- ❌ No primary key or incorrect definition

#### 1.2 Indexes

**Verify** indexes created:
- [ ] Unique index on `tier_configurations.tier_name`
- [ ] Index on `tier_configurations.is_active`
- [ ] Index on `tier_configurations.sort_order`

**Issues to Flag**:
- ❌ Missing indexes (performance risk)
- ❌ Incorrect index columns
- ❌ No unique constraint on tier_name

#### 1.3 Seed Data

**Verify** 3 tiers inserted:
- [ ] Free tier: 30 min/month, max 3 podcasts, 15 min/episode, 60 days retention
- [ ] Pro tier: 240 min/month, NULL (unlimited) podcasts, 60 min/episode, 365 days retention
- [ ] Creator tier: 1000 min/month, placeholder (is_active = FALSE)

**Verify** feature gates:
- [ ] Free tier: All feature gates = FALSE
- [ ] Pro tier: All feature gates = TRUE
- [ ] Creator tier: All feature gates = TRUE (but is_active = FALSE)

**Issues to Flag**:
- ❌ Incorrect quota values
- ❌ Incorrect feature gate values
- ❌ Missing tier (only 2 instead of 3)
- ❌ Hardcoded timestamps instead of CURRENT_TIMESTAMP

#### 1.4 Downgrade Function

**Verify** migration downgrade:
- [ ] Drops `tier_configurations` table
- [ ] Drops `podcasts.read_only` column
- [ ] Drops indexes before tables
- [ ] Order of operations is correct (reverse of upgrade)

**Issues to Flag**:
- ❌ Downgrade doesn't reverse upgrade operations
- ❌ Incorrect order (drops table before indexes)
- ❌ Missing cleanup steps

---

### 2. SQLAlchemy Models (IMPORTANT)

#### 2.1 TierConfiguration Model

**Verify**:
- [ ] Class name: `TierConfiguration`
- [ ] Table name: `tier_configurations`
- [ ] All columns defined with correct types
- [ ] Relationships defined (if any)
- [ ] `__repr__` method implemented
- [ ] Docstring present explaining purpose

**Issues to Flag**:
- ❌ Missing columns
- ❌ Incorrect SQLAlchemy types (e.g., String instead of Integer)
- ❌ Missing indexes
- ❌ No `__repr__` method
- ❌ No docstring

#### 2.2 Podcast Model Update

**Verify**:
- [ ] `read_only` field added to Podcast model
- [ ] Type: `Boolean`
- [ ] Default: `False`
- [ ] Docstring explaining read-only behavior

**Issues to Flag**:
- ❌ Missing `read_only` field
- ❌ Incorrect type or default value
- ❌ No documentation comment

---

### 3. Pydantic Schemas (IMPORTANT)

#### 3.1 Schema Completeness

**Verify** schemas exist:
- [ ] `TierConfigurationBase`
- [ ] `TierConfigurationCreate`
- [ ] `TierConfigurationUpdate`
- [ ] `TierConfiguration` (response schema)

**Verify** field validation:
- [ ] `tier_name` min/max length validation
- [ ] `monthly_minutes_quota` >= 0
- [ ] `max_episode_duration_minutes` >= 1
- [ ] `retention_days` >= 1

**Verify** validators:
- [ ] `tier_name` converted to lowercase
- [ ] Optional fields properly marked in Update schema

**Issues to Flag**:
- ❌ Missing schemas
- ❌ Missing field validation
- ❌ No lowercase conversion for tier_name
- ❌ Required fields not properly marked

---

### 4. Tests (CRITICAL)

#### 4.1 Test Coverage

**Verify** test file exists:
- [ ] `backend/tests/test_f048_tier_configuration_migration.py`

**Verify** tests cover:
- [ ] Migration creates `tier_configurations` table
- [ ] Migration adds `read_only` to `podcasts`
- [ ] Migration inserts 3 tiers
- [ ] Migration creates indexes
- [ ] Seed data has correct values (Free: 30 min, Pro: 240 min, etc.)
- [ ] Downgrade removes table and column

**Verify** test quality:
- [ ] Tests use async/await correctly
- [ ] Tests clean up after themselves (no leftover data)
- [ ] Tests verify constraints (UNIQUE, NOT NULL, etc.)
- [ ] Assertions are specific (not just "table exists")

**Issues to Flag**:
- ❌ Test coverage < 90%
- ❌ Missing critical test cases (e.g., seed data validation)
- ❌ Tests don't clean up properly
- ❌ Weak assertions (e.g., only checking table exists, not column details)

#### 4.2 Test Execution

**Run tests** and verify:
- [ ] All tests pass
- [ ] No warnings or deprecations
- [ ] Migration runs successfully: `alembic upgrade head`
- [ ] Migration rollback works: `alembic downgrade -1`

**Issues to Flag**:
- ❌ Any test failures
- ❌ Migration fails to run
- ❌ Downgrade fails
- ❌ Warnings about deprecated SQLAlchemy syntax

---

### 5. Documentation (IMPORTANT)

#### 5.1 db_datamodel.md Updates

**Verify** documentation updated:
- [ ] Header updated: Total Tables count (18 → 19)
- [ ] New table entry for `tier_configurations` with all 18 columns
- [ ] Column descriptions accurate and complete
- [ ] Indexes documented
- [ ] Seed data documented
- [ ] `podcasts` table updated with `read_only` field

**Issues to Flag**:
- ❌ Table count not updated
- ❌ Missing `tier_configurations` entry
- ❌ Incomplete column list
- ❌ `podcasts.read_only` not documented
- ❌ Indexes not documented

#### 5.2 Migration Docstring

**Verify** migration file has:
- [ ] Docstring explaining what migration does
- [ ] Revision ID and down_revision correctly set
- [ ] Comments explaining complex operations

**Issues to Flag**:
- ❌ No docstring
- ❌ Vague description ("add table" instead of specific details)
- ❌ Missing comments for complex SQL

---

### 6. Code Quality (RECOMMENDED)

#### 6.1 SQL Quality

**Verify**:
- [ ] SQL is properly formatted (readable)
- [ ] No SQL injection risks (parameterized queries)
- [ ] Efficient column types (VARCHAR lengths appropriate)
- [ ] No redundant operations

**Issues to Flag**:
- ⚠️ Poorly formatted SQL (hard to read)
- ⚠️ Overly large VARCHAR limits (e.g., VARCHAR(1000) for tier_name)
- ⚠️ Inefficient data types (TEXT for short strings)

#### 6.2 Python Quality

**Verify**:
- [ ] Code follows PEP 8 style guide
- [ ] No unused imports
- [ ] Type hints present on all functions
- [ ] Docstrings present on all classes and methods

**Issues to Flag**:
- ⚠️ Style violations (run `ruff check backend/`)
- ⚠️ Missing type hints
- ⚠️ Missing docstrings

---

### 7. Security (CRITICAL)

**Verify**:
- [ ] No sensitive data in seed values (passwords, API keys)
- [ ] No SQL injection vulnerabilities
- [ ] Constraints prevent invalid data (e.g., negative quotas)

**Issues to Flag**:
- ❌ Hardcoded credentials
- ❌ SQL injection risk
- ❌ No validation on quota values (could be negative)

---

### 8. Performance (RECOMMENDED)

**Verify**:
- [ ] Indexes on frequently queried columns (`tier_name`, `is_active`)
- [ ] Efficient data types (INTEGER for quotas, not BIGINT)
- [ ] No N+1 query risks in model relationships

**Issues to Flag**:
- ⚠️ Missing indexes on critical columns
- ⚠️ Inefficient data types (BIGINT when INTEGER sufficient)

---

## Review Report Template

After completing the review, generate a report in this format:

```markdown
# F048 Database Implementation Code Review Report

**Reviewed By**: [Agent Name]
**Review Date**: 2025-11-18
**Status**: APPROVED / CHANGES REQUIRED / BLOCKED

---

## Executive Summary

[Brief 2-3 sentence summary of implementation quality]

---

## Critical Issues (MUST FIX)

### Migration Issues
- [ ] Issue 1: [Description]
  - **Severity**: Critical
  - **Location**: `backend/alembic/versions/...`
  - **Fix**: [Specific fix required]

### Test Issues
- [ ] Issue 2: [Description]
  - **Severity**: Critical
  - **Location**: `backend/tests/...`
  - **Fix**: [Specific fix required]

---

## Important Issues (SHOULD FIX)

### Documentation
- [ ] Issue 3: [Description]
  - **Severity**: Important
  - **Location**: `docs/db_datamodel.md`
  - **Fix**: [Specific fix required]

---

## Recommended Improvements (NICE TO HAVE)

### Code Quality
- [ ] Issue 4: [Description]
  - **Severity**: Low
  - **Location**: [File path]
  - **Suggestion**: [Improvement suggestion]

---

## What Went Well ✅

- [List positive aspects]
- [Good practices followed]
- [Particularly well-done sections]

---

## Test Results

- Migration upgrade: ✅ / ❌
- Migration downgrade: ✅ / ❌
- Unit tests: X/Y passing (XX% coverage)
- Integration tests: X/Y passing

---

## Approval Status

- ✅ **APPROVED**: No critical issues, ready for next phase
- ⚠️ **CHANGES REQUIRED**: Fix critical/important issues before proceeding
- ❌ **BLOCKED**: Major issues prevent progression

---

## Next Steps

1. [Action item 1]
2. [Action item 2]
3. Proceed to Code Fix Agent if changes required
4. Proceed to Backend Implementation if approved
```

---

## Review Guidelines

### Severity Levels

- **CRITICAL** (❌): Must fix before proceeding (security, data corruption, schema errors)
- **IMPORTANT** (⚠️): Should fix (missing docs, test gaps, performance issues)
- **RECOMMENDED** (💡): Nice to have (code style, minor optimizations)

### Approval Criteria

**APPROVED** if:
- Zero critical issues
- <3 important issues
- All tests pass
- Documentation complete

**CHANGES REQUIRED** if:
- 1-2 critical issues
- 3-5 important issues
- Some tests failing
- Missing documentation

**BLOCKED** if:
- 3+ critical issues
- Migration doesn't run
- >50% tests failing
- No documentation

---

## Output Instructions

1. Review all files systematically using the checklist above
2. Test migration: `cd backend && alembic upgrade head && alembic downgrade -1`
3. Run tests: `cd backend && pytest backend/tests/test_f048_tier_configuration_migration.py -v`
4. Generate review report using template
5. If CHANGES REQUIRED, provide specific fixes for each issue
6. If APPROVED, confirm ready for backend implementation phase

---

**Agent**: Be thorough but pragmatic - focus on issues that impact quality, security, or correctness
**Priority**: Critical issues > Important issues > Recommended improvements
**Goal**: Ensure database schema is production-ready and follows PodForger standards
