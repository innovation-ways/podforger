# Code Review Prompt: F048-Part1 - Database Schema & Tier Configuration System

**Feature ID**: F048-Part1
**Design Document**: `docs/design/F048-Part1-Database-Tier-Config.md`
**Implementation Report**: `docs/reports/F048-Part1-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: Database Schema & Tier Configuration System (F048-Part1)
**Design Document**: `docs/design/F048-Part1-Database-Tier-Config.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

**Part 1 Focus**: This is a **database-heavy, backend-only feature**. Your review should prioritize:
1. Database migration correctness
2. Seed data integrity
3. Service layer implementation
4. Test coverage

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/F048-Part1-Database-Tier-Config.md`
- [x] Implementation report: `docs/reports/F048-Part1-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/db_datamodel.md` (verify tier_configurations documented)
- [ ] `docs/api-design.md` (NOT applicable for Part 1 - no APIs)

**Understand**:
- What was supposed to be implemented? **Answer**: tier_configurations table, TierConfigService, seed data for 4 tiers
- What was actually implemented? **Answer**: Check implementation report
- What are the critical verification points? **Answer**: Migration works, seed data correct, foreign key works, caching functional
- What are the acceptance criteria? **Answer**: See design doc Section 10

---

### 2. Review Process

You will review the code in **6 stages** (Part 1 focuses on Stages 1, 3, 4):

```
Stage 1: Database Changes Verification ⚠️ CRITICAL (Primary Focus)
Stage 2: API Endpoint Alignment ⚠️ SKIPPED (Part 1 has no APIs)
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security Review ⚠️ HIGH
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review 📊 MEDIUM
```

---

## Stage 1: Database Changes Verification ⚠️ CRITICAL

**This is the MOST IMPORTANT stage for F048-Part 1.**

### 1.1 Alembic Migration Verification

**Commands to Run**:
```bash
# List recent migrations
ls -la backend/alembic/versions/ | tail -5

# Check current migration status
cd backend && alembic current

# View migration file
cat backend/alembic/versions/*f048_part1*.py | head -100
```

**Expected**:
- Migration file: `2025_11_10_*_f048_part1_tier_configurations.py`
- Current version should show this migration

**Checklist**:
- [ ] Migration file exists: `backend/alembic/versions/*f048_part1*.py`
- [ ] Migration has descriptive name containing "tier_configurations"
- [ ] `upgrade()` function creates:
  - tier_configurations table (21 columns)
  - users.tier column (VARCHAR(50), FK to tier_configurations)
  - users.tier_override_until column (TIMESTAMP, nullable)
  - Indexes: idx_tier_configurations_tier, idx_users_tier
  - Foreign key: fk_users_tier
  - Check constraint: ck_users_tier_valid
  - Seed data: 4 tiers (free, starter, pro, creator)
- [ ] `downgrade()` function rollsback all changes (NOT empty/pass)
- [ ] Migration matches design doc Section 2.1 exactly

**Critical Issues** (FAIL if any found):
- ❌ **Migration file does not exist**
- ❌ **Migration `downgrade()` is empty or just `pass`**
- ❌ **Migration doesn't match design doc SQL**
- ❌ **Missing seed data in migration**

---

### 1.2 Migration Testing Verification

**Commands to Run**:
```bash
# Test upgrade
cd backend
alembic upgrade head

# Verify tier_configurations table exists
psql -d podforger -c "\d tier_configurations"

# Verify users table has new columns
psql -d podforger -c "\d users" | grep -A 2 "tier"

# Verify seed data (CRITICAL)
psql -d podforger -c "SELECT tier, monthly_minutes_quota, price_monthly_cents FROM tier_configurations ORDER BY sort_order;"

# Expected output:
# free    | 30   | 0
# starter | 150  | 1500
# pro     | 500  | 3900
# creator | 2000 | 9900

# Test downgrade (rollback)
alembic downgrade -1

# Verify table dropped
psql -d podforger -c "\dt tier_configurations"
# Expected: "Did not find any relation"

# Upgrade again for continued testing
alembic upgrade head
```

**Checklist**:
- [ ] `alembic upgrade head` executes without errors
- [ ] tier_configurations table has 21 columns
- [ ] users table has tier and tier_override_until columns
- [ ] Seed data present: 4 rows in tier_configurations
- [ ] Seed data values match design doc Section 4.1
- [ ] `alembic downgrade -1` executes without errors
- [ ] All changes reverted after downgrade (no orphaned columns)

**Critical Issues** (FAIL if any found):
- ❌ **Migration upgrade fails with error**
- ❌ **Seed data missing (COUNT < 4)**
- ❌ **Seed data values incorrect**
- ❌ **Migration downgrade fails**
- ❌ **Rollback leaves orphaned objects**

---

### 1.3 Foreign Key Constraint Verification

**Commands to Run**:
```bash
# Test foreign key constraint (should fail)
psql -d podforger -c "INSERT INTO users (email, hashed_password, tier) VALUES ('test@fk.com', 'hash', 'invalid_tier');"

# Expected: ERROR: ... violates foreign key constraint "fk_users_tier"

# Test valid tier (should succeed)
psql -d podforger -c "INSERT INTO users (email, hashed_password, tier) VALUES ('test@fk.com', 'hash', 'free');"

# Cleanup
psql -d podforger -c "DELETE FROM users WHERE email = 'test@fk.com';"
```

**Checklist**:
- [ ] Foreign key constraint exists (users.tier → tier_configurations.tier)
- [ ] Cannot insert user with invalid tier (constraint blocks it)
- [ ] Can insert user with valid tier (free, starter, pro, creator)
- [ ] Foreign key has ON DELETE RESTRICT (prevents tier deletion)
- [ ] Foreign key has ON UPDATE CASCADE (tier renames propagate)

**Critical Issues** (FAIL if any found):
- ❌ **Foreign key constraint missing (invalid tier allowed)**
- ❌ **Foreign key allows NULL tier (should be NOT NULL)**

---

### 1.4 docs/db_datamodel.md Update Verification

**Commands to Run**:
```bash
# Check if db_datamodel.md was modified
git diff docs/db_datamodel.md | head -50

# Search for tier_configurations documentation
rg "tier_configurations" docs/db_datamodel.md

# Check table count updated
head -20 docs/db_datamodel.md | grep "tables"
```

**Checklist**:
- [ ] `docs/db_datamodel.md` has been modified (in git diff)
- [ ] Table count updated in header: 42 → 43 (or current count)
- [ ] New section added: "### Configuration Tables → tier_configurations"
- [ ] tier_configurations documentation includes:
  - All 21 fields with types, nullability, defaults
  - Indexes: idx_tier_configurations_tier, idx_tier_configurations_active
  - No foreign keys (it's a reference table)
  - Referenced by: users.tier
  - Seed data summary (4 tiers table)
- [ ] users table section updated with:
  - tier field (VARCHAR(50), FK)
  - tier_override_until field (TIMESTAMP, nullable)
  - New indexes documented
  - Foreign key documented
- [ ] Documentation matches actual migration SQL

**Critical Issues** (FAIL if any found):
- ❌ **Migration exists but `docs/db_datamodel.md` NOT updated**
- ❌ **Table count not updated in header**
- ❌ **tier_configurations section missing**
- ❌ **users table modifications not documented**
- ❌ **Documentation doesn't match migration SQL**

---

### 1.5 Seed Data Verification

**Commands to Run**:
```bash
# Verify seed data is embedded in migration
rg "INSERT INTO tier_configurations" backend/alembic/versions/*f048_part1*.py

# Verify seed data is idempotent (ON CONFLICT DO UPDATE)
rg "ON CONFLICT.*DO UPDATE" backend/alembic/versions/*f048_part1*.py

# Test idempotency - run migration twice
alembic downgrade -1
alembic upgrade head  # First time
alembic downgrade -1
alembic upgrade head  # Second time - should work without errors

# Verify seed data details
psql -d podforger -c "SELECT tier, display_name, monthly_minutes_quota, max_podcasts,
                              max_episode_duration_minutes, retention_days,
                              can_publish_publicly, has_analytics,
                              price_monthly_cents, price_yearly_cents
                       FROM tier_configurations ORDER BY sort_order;"
```

**Expected Seed Data** (from design doc Section 4.1):
| Tier | Display | Minutes | Max Podcasts | Episode Max | Retention | Public | Analytics | Price/mo | Price/yr |
|------|---------|---------|--------------|-------------|-----------|--------|-----------|----------|----------|
| free | Free | 30 | 1 | 15 | 30 | FALSE | FALSE | 0 | NULL |
| starter | Starter | 150 | 3 | 30 | 90 | FALSE | FALSE | 1500 | 14400 |
| pro | Pro | 500 | NULL | 60 | 365 | TRUE | TRUE | 3900 | 37440 |
| creator | Creator | 2000 | NULL | 120 | NULL | TRUE | TRUE | 9900 | 95040 |

**Checklist**:
- [ ] Seed data embedded in migration (not separate file for Part 1)
- [ ] Seed SQL uses ON CONFLICT DO UPDATE (idempotent)
- [ ] All 4 tiers present (free, starter, pro, creator)
- [ ] Seed data values match table above EXACTLY
- [ ] Unlimited values use NULL (max_podcasts, retention_days)
- [ ] Feature flags correct (can_publish_publicly, has_analytics, etc.)
- [ ] Pricing correct ($0, $15, $39, $99 → cents)
- [ ] Yearly pricing has ~20% discount
- [ ] Can run migration twice without errors (idempotency verified)

**Critical Issues** (FAIL if any found):
- ❌ **Seed data missing from migration**
- ❌ **Not idempotent (fails on second run)**
- ❌ **Fewer than 4 tiers seeded**
- ❌ **Seed data values incorrect (quotas, prices, flags)**

---

### Stage 1 Summary

**Database Changes Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List all critical issues from 1.1-1.5]

**High Issues Found**: [List any high issues]

**Stage 1 Decision**:
- If ANY critical issue found → **FAIL** (stop review, report back)
- If zero critical issues → **PASS** (continue to Stage 3)

---

## Stage 2: API Endpoint Alignment Verification

**SKIPPED for Part 1** - No API endpoints in Part 1 (backend service layer only)

Part 2 (Backend Feature Gating) will add API endpoints with tier enforcement.

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find test files for tier config
find backend/tests -name "*tier*config*.py"

# Count test cases
pytest --collect-only backend/tests/ | grep "test_.*tier"

# Expected files:
# - backend/tests/unit/test_tier_config_service.py
# - backend/tests/unit/test_tier_configuration_model.py (optional)
# - backend/tests/integration/test_tier_config_integration.py
```

**Checklist**:
- [ ] Test file exists: `backend/tests/unit/test_tier_config_service.py`
- [ ] Test file exists: `backend/tests/integration/test_tier_config_integration.py`
- [ ] Unit tests cover:
  - get_tier_config (all 4 tiers)
  - get_tier_config with invalid tier (error case)
  - get_all_tiers
  - get_tier_features
  - get_tier_limits
  - tier_has_feature
  - Cache behavior
- [ ] Integration tests cover:
  - Seed data verification
  - Foreign key constraint
  - User tier default (free)
  - Query users by tier
- [ ] Minimum 15 test cases total

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for TierConfigService**
- ❌ **Fewer than 10 test cases**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all tier-related tests
pytest backend/tests/ -k "tier" -v

# Run with detailed output
pytest backend/tests/unit/test_tier_config_service.py -v -s

# Expected: All tests PASS (100% pass rate)
```

**Checklist**:
- [ ] All tests execute without errors
- [ ] All tests PASS (100% pass rate, zero failures)
- [ ] No skipped tests (unless explicitly justified)
- [ ] No xfail tests marked as expected failures
- [ ] Tests complete in reasonable time (< 30 seconds total)

**Critical Issues** (FAIL if any found):
- ❌ **Any test fails**
- ❌ **Tests cannot run (import errors, etc.)**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run tests with coverage
pytest backend/tests/ -k "tier" \
       --cov=backend/app/services/tier_config_service \
       --cov=backend/app/models/tier_configuration \
       --cov-report=term-missing \
       --cov-report=html

# Check coverage percentage
# MUST BE ≥ 85%

# Open HTML coverage report
open htmlcov/index.html
```

**Checklist**:
- [ ] Test coverage ≥ 85% for `tier_config_service.py`
- [ ] Test coverage ≥ 85% for `tier_configuration.py` model
- [ ] All critical methods covered:
  - `get_tier_config()`
  - `get_all_tiers()`
  - `get_tier_features()`
  - `tier_has_feature()`
  - `get_tier_limits()`
- [ ] Edge cases tested (invalid tier, cache expiry)
- [ ] Error cases tested (ValueError for invalid tier)

**Critical Issues** (FAIL if any found):
- ❌ **Coverage < 85% for new code**
- ❌ **Critical methods not tested**

---

### 3.4 Test Quality Review

**Manual Review** (read test files):
```bash
# Open test files
cat backend/tests/unit/test_tier_config_service.py
cat backend/tests/integration/test_tier_config_integration.py
```

**Checklist**:
- [ ] Tests follow RED-GREEN-REFACTOR pattern
- [ ] Tests use descriptive names (not `test_1`, `test_2`)
- [ ] Tests have docstrings explaining what they test
- [ ] Tests use arrange-act-assert pattern
- [ ] Tests use fixtures from conftest.py
- [ ] Tests are independent (no test depends on another)
- [ ] Tests clean up after themselves (no side effects)
- [ ] No hardcoded values (use fixtures/factories)

**Medium Issues** (should fix):
- 🟡 **Tests lack descriptive names or docstrings**
- 🟡 **Tests have side effects or dependencies**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues from 3.1-3.4]

**Test Statistics**:
- Total test cases: X
- Pass rate: X%
- Coverage: X%

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 SQL Injection Prevention

**Commands to Run**:
```bash
# Search for string interpolation in queries (BAD)
rg 'f"SELECT.*FROM' backend/app/services/tier_config_service.py
rg "query = .*format\(" backend/app/services/tier_config_service.py

# Expected: No matches (good)

# Verify SQLAlchemy ORM usage (GOOD)
rg "select\(TierConfiguration\)" backend/app/services/tier_config_service.py

# Expected: Matches found (parameterized queries)
```

**Checklist**:
- [ ] All queries use SQLAlchemy ORM (not raw SQL)
- [ ] No string interpolation for SQL (no f-strings in queries)
- [ ] No `.format()` or `%` string formatting for SQL
- [ ] All user input validated before queries

**Critical Issues** (FAIL if any found):
- ❌ **String interpolation used for SQL queries (SQL injection risk)**
- ❌ **Raw SQL with user input**

---

### 4.2 Input Validation

**Commands to Run**:
```bash
# Check tier name validation
rg "tier: str" backend/app/services/tier_config_service.py
rg "ValueError.*Invalid tier" backend/app/services/tier_config_service.py
```

**Checklist**:
- [ ] Tier names validated (must be free/starter/pro/creator)
- [ ] Service raises ValueError for invalid tier
- [ ] No arbitrary strings accepted as tier names
- [ ] Type hints used (tier: str, not tier: Any)

**High Issues** (should fix):
- 🟠 **No validation for tier names (accepts any string)**

---

### 4.3 Security Scan

**Commands to Run**:
```bash
# Run bandit security scanner
bandit -r backend/app/services/tier_config_service.py \
          backend/app/models/tier_configuration.py

# Must show no HIGH or CRITICAL issues
```

**Checklist**:
- [ ] Bandit scan completes without errors
- [ ] No HIGH severity issues
- [ ] No CRITICAL severity issues
- [ ] Low severity issues reviewed and acceptable

**Critical Issues** (FAIL if any found):
- ❌ **Bandit reports HIGH or CRITICAL security issues**

---

### Stage 4 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical security issues]

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Code Standards Compliance

**Commands to Run**:
```bash
# Run ruff linter
ruff check backend/app/services/tier_config_service.py \
           backend/app/models/tier_configuration.py

# Run mypy type checker
mypy backend/app/services/tier_config_service.py \
     backend/app/models/tier_configuration.py
```

**Checklist**:
- [ ] No ruff linting errors
- [ ] No mypy type errors
- [ ] Type hints on all function parameters
- [ ] Type hints on all function return values
- [ ] Docstrings on all public methods (Google style)
- [ ] Code follows PEP 8 (via ruff)

**Medium Issues** (should fix):
- 🟡 **Linting errors present**
- 🟡 **Type errors present**
- 🟡 **Missing docstrings**

---

### 5.2 Model Implementation Review

**Manual Review**:
```python
# Check TierConfiguration model
cat backend/app/models/tier_configuration.py
```

**Checklist**:
- [ ] All 21 fields from design doc present
- [ ] Field types match migration SQL
- [ ] Indexes defined in model (or migration)
- [ ] `__repr__()` method defined
- [ ] `to_dict()` method implemented
- [ ] Helper properties: `price_monthly_usd`, `has_unlimited_podcasts`, etc.
- [ ] No hardcoded values (all from database)

**Medium Issues** (should fix):
- 🟡 **Missing fields from design doc**
- 🟡 **Field types don't match migration**
- 🟡 **No helper methods/properties**

---

### 5.3 Service Implementation Review

**Manual Review**:
```python
# Check TierConfigService implementation
cat backend/app/services/tier_config_service.py
```

**Checklist**:
- [ ] All required methods implemented:
  - `get_tier_config(tier: str)`
  - `get_all_tiers(active_only: bool = True)`
  - `get_tier_features(tier: str)`
  - `tier_has_feature(tier: str, feature: str)`
  - `get_tier_limits(tier: str)`
- [ ] Caching implemented (class-level cache)
- [ ] Cache TTL: 1 hour (3600 seconds)
- [ ] Cache invalidation method: `clear_cache()`
- [ ] Error handling (ValueError for invalid tier)
- [ ] Async/await used correctly
- [ ] Type hints on all methods

**Medium Issues** (should fix):
- 🟡 **Missing methods from design doc**
- 🟡 **No caching implemented**
- 🟡 **Sync methods instead of async**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] FAIL

**Medium Issues Found**: [List any code quality issues]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Caching Verification

**Commands to Run**:
```bash
# Check cache implementation
rg "_cache.*=.*\{\}" backend/app/services/tier_config_service.py
rg "CACHE_TTL" backend/app/services/tier_config_service.py
```

**Checklist**:
- [ ] Service uses in-memory cache (class-level dict)
- [ ] Cache stores TierConfiguration objects
- [ ] Cache has expiry (TTL = 1 hour)
- [ ] Cache hit path avoids database query
- [ ] Cache miss queries database and stores result
- [ ] `clear_cache()` method available

**Medium Issues** (should fix):
- 🟡 **No caching implemented**
- 🟡 **Cache has no expiry (memory leak risk)**

---

### 6.2 Query Performance

**Commands to Run**:
```bash
# Check for N+1 queries
rg "\.all\(\).*for.*in" backend/app/services/tier_config_service.py

# Verify indexes exist
psql -d podforger -c "\d tier_configurations" | grep "Indexes"
psql -d podforger -c "\d users" | grep "idx_users_tier"
```

**Checklist**:
- [ ] No N+1 query patterns
- [ ] Index on `tier_configurations.tier` exists
- [ ] Index on `users.tier` exists
- [ ] Queries use indexed columns
- [ ] No full table scans for common queries

**Low Issues**:
- 🔵 **Missing indexes (should add)**
- 🔵 **Unoptimized queries**

---

### Stage 6 Summary

**Performance Review Result**: [ ] PASS  [ ] FAIL

**Performance Issues Found**: [List any performance issues]

---

## Final Review Decision

### Summary of All Stages

| Stage | Result | Critical Issues | High Issues | Medium Issues |
|-------|--------|----------------|-------------|---------------|
| 1: Database | [ ] PASS [ ] FAIL | X | X | X |
| 2: API Alignment | SKIPPED | - | - | - |
| 3: TDD Compliance | [ ] PASS [ ] FAIL | X | X | X |
| 4: Security | [ ] PASS [ ] FAIL | X | X | X |
| 5: Code Quality | [ ] PASS [ ] FAIL | - | X | X |
| 6: Performance | [ ] PASS [ ] FAIL | - | - | X |

### Overall Decision

**PASS Criteria** (all must be true):
- ✅ Stage 1 (Database): PASS with zero critical issues
- ✅ Stage 3 (TDD): PASS with zero critical issues
- ✅ Stage 4 (Security): PASS with zero critical issues
- ✅ Test coverage ≥ 85%
- ✅ All tests passing (100% pass rate)
- ✅ Migration upgrade/downgrade working
- ✅ Seed data correct (4 tiers)
- ✅ Documentation updated (db_datamodel.md)

**FAIL Criteria** (any is true):
- ❌ ANY critical issue in Stage 1, 3, or 4
- ❌ Test coverage < 85%
- ❌ Any test failing
- ❌ Migration doesn't work
- ❌ Seed data incorrect or missing
- ❌ Documentation not updated

### Final Decision: [ ] PASS  [ ] FAIL

**Justification**:
[Explain why this passed or failed]

---

## Code Review Report

**Create**: `docs/reports/F048-Part1-code-review-report.md`

**Report Must Include**:

1. **Executive Summary**:
   - Overall decision: PASS or FAIL
   - Total issues: X critical, X high, X medium, X low
   - Test coverage: X%
   - Key achievements
   - Critical blockers (if FAIL)

2. **Stage 1: Database Review**:
   - Migration status: PASS/FAIL
   - Seed data status: PASS/FAIL
   - Foreign key status: PASS/FAIL
   - Documentation status: PASS/FAIL
   - All findings from Stage 1

3. **Stage 3: TDD Review**:
   - Test existence: PASS/FAIL
   - Test coverage: X%
   - Test quality: PASS/FAIL
   - All findings from Stage 3

4. **Stage 4: Security Review**:
   - SQL injection: PASS/FAIL
   - Input validation: PASS/FAIL
   - Security scan: PASS/FAIL
   - All findings from Stage 4

5. **Stage 5: Code Quality**:
   - Linting: PASS/FAIL
   - Type checking: PASS/FAIL
   - Model implementation: PASS/FAIL
   - Service implementation: PASS/FAIL

6. **Stage 6: Performance**:
   - Caching: PASS/FAIL
   - Query optimization: PASS/FAIL

7. **Issues List**:
   - CRITICAL: [List all with line numbers]
   - HIGH: [List all with line numbers]
   - MEDIUM: [List all with line numbers]
   - LOW: [List all]

8. **Recommendations**:
   - If PASS: Optional improvements
   - If FAIL: Required fixes before approval

9. **Approval Status**:
   - [ ] APPROVED - Ready for Part 2
   - [ ] REJECTED - Must fix critical issues

---

## If Review FAILS

**Next Steps**:
1. Document all critical issues in report
2. Provide specific line numbers and fix suggestions
3. Return report to implementation agent
4. Request fixes for all critical and high issues
5. Re-review after fixes applied

---

## If Review PASSES

**Next Steps**:
1. Approve implementation
2. Mark F048-Part1 as COMPLETE
3. Update project_roadmap.md (Part 1 ✅)
4. Unblock F048-Part2 (Backend Feature Gating)
5. Create report with congratulations and optional improvements

---

**Prompt End**
