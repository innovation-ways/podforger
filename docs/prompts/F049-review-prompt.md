# Code Review Prompt: F049 - Usage Tracking and Quota Enforcement

**Feature ID**: F049
**Design Document**: `docs/design/DD-F049-Usage-Tracking-Quota.md`
**Implementation Report**: `docs/reports/F049-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: Usage Tracking and Quota Enforcement
**Design Document**: `docs/design/DD-F049-Usage-Tracking-Quota.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/DD-F049-Usage-Tracking-Quota.md`
- [x] Implementation report: `docs/reports/F049-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/db_datamodel.md` (verify schema updates)
- [x] `docs/api-design.md` (verify API documentation)

**Understand**:
- What was supposed to be implemented? (Usage tracking + quota enforcement)
- What was actually implemented? (Check implementation report)
- What are the critical verification points? (DB migration, API alignment, quota enforcement)
- What are the acceptance criteria? (See design doc Section 10)

---

### 2. Review Process

You will review the code in **6 stages**, each with specific checklists and verification steps:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL
Stage 2: API Endpoint Alignment ⚠️ CRITICAL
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

- [x] **YES** - Database changes expected → Proceed with verification below

**Expected Changes** (from design doc):
- New table: `user_tiers` (12 fields, 5 indexes, 4 constraints)
- New table: `usage_tracking` (10 fields, 7 indexes, 3 constraints, 3 foreign keys)
- Modified table: `users` (add tier_id, billing_cycle_day, quota_reset_date)
- SQL functions: `get_billing_month()`, `get_next_billing_month()`
- Triggers: `update_updated_date()` on user_tiers

---

### 1.2 Alembic Migration Verification

**Commands to Run**:
```bash
# List recent migrations
cd backend
ls -la alembic/versions/ | grep f049

# Check migration file exists
test -f alembic/versions/*f049*.py && echo "Migration exists" || echo "FAIL: Migration NOT found"

# Read migration file
cat alembic/versions/*f049*.py | head -100
```

**Checklist**:
- [ ] Migration file exists in `backend/alembic/versions/`
- [ ] Migration file named with pattern: `2025_11_10_*_f049_*.py`
- [ ] Migration has descriptive name (contains "usage" or "quota")
- [ ] `upgrade()` function creates user_tiers table with ALL 12 fields
- [ ] `upgrade()` function creates usage_tracking table with ALL 10 fields
- [ ] `upgrade()` function adds tier_id to users table
- [ ] `upgrade()` function creates ALL required indexes:
  - idx_user_tiers_slug
  - idx_user_tiers_active
  - idx_users_tier_id
  - idx_usage_user_billing_month (CRITICAL for performance)
  - idx_usage_user_month_type
  - idx_usage_recorded_at
  - idx_usage_episode_id
  - idx_usage_billing_month
  - idx_usage_type
- [ ] `upgrade()` function creates SQL functions (get_billing_month, get_next_billing_month)
- [ ] `upgrade()` function creates triggers (update_updated_date)
- [ ] `upgrade()` function creates ALL constraints (CHECK, FOREIGN KEY)
- [ ] `downgrade()` function is complete (NOT just `pass`)
- [ ] `downgrade()` function drops everything in reverse order
- [ ] Migration matches design document SQL (Section 2.1)

**Critical Issues** (FAIL if any found):
- ❌ **Migration file does not exist**
- ❌ **Migration `downgrade()` is empty or just `pass`**
- ❌ **Missing critical index: idx_usage_user_billing_month** (required for < 100ms quota check)
- ❌ **Missing user_tiers table**
- ❌ **Missing usage_tracking table**
- ❌ **tier_id not added to users table**

---

### 1.3 Migration Testing Verification

**Commands to Run**:
```bash
cd backend

# Check current migration
alembic current

# Test upgrade (IMPORTANT: backup database first if production)
alembic upgrade head

# Verify migration succeeded
alembic current | grep f049 && echo "PASS: Migration applied" || echo "FAIL: Migration not applied"

# Verify tables exist
psql -d podforger -c "\dt user_tiers usage_tracking" | grep "user_tiers.*table" && echo "PASS: Tables exist"

# Test downgrade (rollback)
alembic downgrade -1

# Verify rollback worked
psql -d podforger -c "\dt user_tiers" 2>&1 | grep "Did not find" && echo "PASS: Rollback successful"

# Re-upgrade for continued testing
alembic upgrade head
```

**Checklist**:
- [ ] `alembic upgrade head` executes without errors
- [ ] `alembic current` shows f049 migration
- [ ] Tables exist after upgrade: `user_tiers`, `usage_tracking`
- [ ] Users table has new columns: tier_id, billing_cycle_day, quota_reset_date
- [ ] `alembic downgrade -1` executes without errors (rollback works)
- [ ] Tables removed after downgrade
- [ ] Users table columns removed after downgrade
- [ ] No orphaned tables or columns after rollback

**Critical Issues** (FAIL if any found):
- ❌ **Migration upgrade fails with error**
- ❌ **Migration downgrade fails (rollback broken)**
- ❌ **Tables not created after upgrade**
- ❌ **Rollback leaves orphaned columns/tables**

---

### 1.4 Schema Structure Verification

**Commands to Run**:
```bash
# Verify user_tiers table structure
psql -d podforger -c "\d user_tiers"

# Count columns (should be 12)
psql -d podforger -c "\d user_tiers" | grep -c "Column"

# Verify usage_tracking table structure
psql -d podforger -c "\d usage_tracking"

# Count columns (should be 10)
psql -d podforger -c "\d usage_tracking" | grep -c "Column"

# Verify indexes exist
psql -d podforger -c "\di" | grep -E "idx_usage|idx_tier"

# Verify foreign keys
psql -d podforger -c "\d usage_tracking" | grep "FOREIGN KEY"

# Verify constraints
psql -d podforger -c "\d user_tiers" | grep "CHECK"
psql -d podforger -c "\d usage_tracking" | grep "CHECK"

# Verify functions exist
psql -d podforger -c "\df get_billing_month"
psql -d podforger -c "\df get_next_billing_month"
```

**Checklist**:
- [ ] user_tiers table has exactly 12 fields
- [ ] user_tiers has all required fields: tier_id, tier_name, tier_slug, monthly_quota_minutes, price_usd_monthly, etc.
- [ ] usage_tracking table has exactly 10 fields
- [ ] usage_tracking has all required fields: usage_id, user_id, episode_id, podcast_id, usage_type, duration_minutes, etc.
- [ ] All 9 indexes exist (check names match design doc)
- [ ] All 3 foreign keys exist on usage_tracking (user_id, episode_id, podcast_id)
- [ ] All 4 CHECK constraints exist on user_tiers
- [ ] All 3 CHECK constraints exist on usage_tracking
- [ ] SQL function get_billing_month exists
- [ ] SQL function get_next_billing_month exists

**Critical Issues** (FAIL if any found):
- ❌ **Missing fields in user_tiers or usage_tracking**
- ❌ **Missing critical index: idx_usage_user_billing_month**
- ❌ **Missing foreign key constraints**
- ❌ **Missing CHECK constraints (data integrity risk)**

---

### 1.5 docs/db_datamodel.md Update Verification

**Commands to Run**:
```bash
# Check if db_datamodel.md was modified
git diff docs/db_datamodel.md | head -50

# Search for new table documentation
rg "user_tiers" docs/db_datamodel.md
rg "usage_tracking" docs/db_datamodel.md

# Verify table count updated in header
rg "Total.*tables" docs/db_datamodel.md
```

**Checklist**:
- [ ] `docs/db_datamodel.md` has been modified (in git diff)
- [ ] Table count in header updated (+2 tables)
- [ ] New table section for user_tiers with:
  - Table description
  - All 12 fields documented (name, type, nullable, default, description)
  - All 5 indexes documented
  - All 4 constraints documented
  - "Referenced By: users (tier_id)" documented
- [ ] New table section for usage_tracking with:
  - Table description
  - All 10 fields documented
  - All 7 indexes documented
  - All 3 foreign keys documented
  - All 3 constraints documented
- [ ] Modified users table section includes:
  - tier_id field added
  - billing_cycle_day field added
  - quota_reset_date field added
  - Foreign key to user_tiers documented
- [ ] Documentation matches actual migration SQL

**Critical Issues** (FAIL if any found):
- ❌ **Migration exists but `docs/db_datamodel.md` NOT updated**
- ❌ **Table count in header not updated**
- ❌ **user_tiers table not documented**
- ❌ **usage_tracking table not documented**
- ❌ **Documentation doesn't match migration SQL** (field names/types differ)

---

### 1.6 Test Database Update Verification

**Commands to Run**:
```bash
# Run tests to see if they work with new schema
cd backend
pytest -v

# Check if test fixtures updated
rg "sample_tier" tests/conftest.py
rg "sample_usage" tests/conftest.py

# Run specific model tests
pytest tests/unit/models/ -v -k tier
pytest tests/unit/models/ -v -k usage
```

**Checklist**:
- [ ] Tests run successfully against new schema
- [ ] `backend/tests/conftest.py` has new fixtures:
  - `sample_tier_free` fixture
  - `sample_tier_pro` fixture
  - `sample_usage` fixture
- [ ] Test fixtures compatible with new schema
- [ ] Model tests exist for UserTier
- [ ] Model tests exist for UsageTracking
- [ ] Foreign key relationships work in tests

**High Issues** (should fix):
- 🟠 **Tests fail due to schema incompatibility**
- 🟠 **Test fixtures not updated for new schema**

---

### 1.7 Seed Data Verification

**Question**: Does design doc (Section 4) indicate seed data is needed?

- [x] **YES** - Seed data expected (3 tiers: Free, Pro, Enterprise) → Verify below

**Commands to Run**:
```bash
# Check if seed file exists
test -f database/seed/F049_usage_tiers_seed.sql && echo "Seed file exists" || echo "FAIL: Seed file NOT found"

# Review seed file
cat database/seed/F049_usage_tiers_seed.sql | head -50

# Check for idempotency (ON CONFLICT clause)
grep -i "ON CONFLICT" database/seed/F049_usage_tiers_seed.sql && echo "PASS: Idempotent" || echo "FAIL: Not idempotent"

# Test seed file manually
psql -d podforger < database/seed/F049_usage_tiers_seed.sql

# Verify tiers created
psql -d podforger -c "SELECT tier_name, monthly_quota_minutes, price_usd_monthly FROM user_tiers ORDER BY price_usd_monthly;"

# Test idempotency (run again)
psql -d podforger < database/seed/F049_usage_tiers_seed.sql

# Verify still 3 tiers (not duplicated)
psql -d podforger -c "SELECT COUNT(*) FROM user_tiers;" | grep "3"
```

**Checklist**:
- [ ] Seed SQL file exists: `database/seed/F049_usage_tiers_seed.sql`
- [ ] Seed file has descriptive header comment
- [ ] Seed SQL inserts 3 tiers:
  - Free (tier_slug='free', monthly_quota_minutes=30, price_usd_monthly=0.00)
  - Pro (tier_slug='pro', monthly_quota_minutes=300, price_usd_monthly=19.99)
  - Enterprise (tier_slug='enterprise', monthly_quota_minutes=3000, price_usd_monthly=199.99)
- [ ] Seed SQL uses idempotent pattern (`ON CONFLICT (tier_slug) DO UPDATE`)
- [ ] Seed SQL updates existing users to Free tier if tier_id IS NULL
- [ ] Seed SQL sets billing_cycle_day = 1 for users without it
- [ ] Seed file tested and works (no errors)
- [ ] Running seed file twice doesn't cause errors (idempotent)
- [ ] Only 3 tiers exist after running twice (no duplicates)
- [ ] Seed file committed to git

**Critical Issues** (FAIL if any found):
- ❌ **Seed data required but file does not exist**
- ❌ **Seed file not idempotent (fails on second run)**
- ❌ **Seed file doesn't create all 3 tiers**
- ❌ **Existing users not assigned to Free tier**

---

### Stage 1 Summary

**Database Changes Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

**Tables Verified**:
- [ ] user_tiers (12 fields, 5 indexes, 4 constraints) ✅
- [ ] usage_tracking (10 fields, 7 indexes, 3 FKs, 3 constraints) ✅
- [ ] users modified (tier_id, billing_cycle_day, quota_reset_date) ✅

**Migration Status**:
- [ ] Upgrade works ✅
- [ ] Downgrade works ✅
- [ ] Seed data works ✅

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Check If API Changes Were Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [x] **YES** - API changes expected → 6 new endpoints

**Expected Endpoints** (from design doc Section 3.1):
1. GET /api/v1/usage/current
2. GET /api/v1/usage/history
3. POST /api/v1/usage/check-quota
4. POST /api/v1/usage/record
5. GET /api/v1/admin/usage/summary
6. GET /api/v1/tiers

---

### 2.2 Extract Backend Endpoints

**Commands to Run**:
```bash
# Find all backend API endpoints related to usage/tiers
cd backend
rg "@router\.(get|post|put|patch|delete)" app/api/v1/usage.py --no-heading
rg "@router\.(get|post)" app/api/v1/tiers.py --no-heading

# Count endpoints (should be 5 in usage.py, 1 in tiers.py = 6 total)
rg "@router\.(get|post)" app/api/v1/usage.py | wc -l
# Expected: 5

rg "@router\.get" app/api/v1/tiers.py | wc -l
# Expected: 1

# Get detailed endpoint info
rg "@router\.get\(\"" app/api/v1/usage.py -A 1
rg "@router\.post\(\"" app/api/v1/usage.py -A 1
```

**Document All Endpoints**:
Create a table of all backend endpoints:

| Method | Backend URL | File Location | Line |
|--------|-------------|---------------|------|
| GET | /api/v1/usage/current | app/api/v1/usage.py | (line) |
| GET | /api/v1/usage/history | app/api/v1/usage.py | (line) |
| POST | /api/v1/usage/check-quota | app/api/v1/usage.py | (line) |
| POST | /api/v1/usage/record | app/api/v1/usage.py | (line) |
| GET | /api/v1/admin/usage/summary | app/api/v1/usage.py | (line) |
| GET | /api/v1/tiers | app/api/v1/tiers.py | (line) |

**Checklist**:
- [ ] File `app/api/v1/usage.py` exists
- [ ] File `app/api/v1/tiers.py` exists
- [ ] Exactly 6 endpoints exist (5 in usage.py, 1 in tiers.py)
- [ ] GET /api/v1/usage/current exists
- [ ] GET /api/v1/usage/history exists
- [ ] POST /api/v1/usage/check-quota exists
- [ ] POST /api/v1/usage/record exists
- [ ] GET /api/v1/admin/usage/summary exists
- [ ] GET /api/v1/tiers exists
- [ ] All URLs match design doc exactly (no typos, no extra path segments)

**Critical Issues** (FAIL if any found):
- ❌ **Endpoint count mismatch** (expected 6, found X)
- ❌ **Missing endpoint** (list which ones)
- ❌ **URL doesn't match design doc** (e.g., `/usage/get-current` instead of `/usage/current`)

---

### 2.3 Compare Backend URLs vs Design Doc

**Manual Verification**:
Compare each endpoint URL against design doc Section 3.1:

| Endpoint | Design Doc URL | Backend URL | Match? | Issue |
|----------|----------------|-------------|--------|-------|
| 1 | GET /api/v1/usage/current | (actual) | ✅/❌ | - |
| 2 | GET /api/v1/usage/history | (actual) | ✅/❌ | - |
| 3 | POST /api/v1/usage/check-quota | (actual) | ✅/❌ | - |
| 4 | POST /api/v1/usage/record | (actual) | ✅/❌ | - |
| 5 | GET /api/v1/admin/usage/summary | (actual) | ✅/❌ | - |
| 6 | GET /api/v1/tiers | (actual) | ✅/❌ | - |

**Checklist**:
- [ ] All 6 URLs match design doc exactly
- [ ] HTTP methods match (GET vs POST)
- [ ] Path parameters consistent (`{id}` format)
- [ ] No extra or missing path segments

**Critical Issues** (FAIL if any found):
- ❌ **URL mismatch**: Design doc says `/usage/current`, backend has `/usage/get-current`
- ❌ **HTTP method mismatch**: Design doc says POST, backend has GET

---

### 2.4 Request/Response Schema Validation

**Commands to Run**:
```bash
# Check if schemas file exists
test -f backend/app/schemas/usage.py && echo "Usage schemas exist"
test -f backend/app/schemas/tier.py && echo "Tier schemas exist"

# List all schemas
rg "^class.*Response|^class.*Request" backend/app/schemas/usage.py
rg "^class.*Response" backend/app/schemas/tier.py

# Verify Pydantic Field usage
rg "Field\(" backend/app/schemas/usage.py | head -20
```

**Checklist - Pydantic Schemas Exist**:
- [ ] `backend/app/schemas/usage.py` exists
- [ ] `backend/app/schemas/tier.py` exists
- [ ] Schema: `CurrentUsageResponse` exists
- [ ] Schema: `UsageHistoryResponse` exists
- [ ] Schema: `QuotaCheckRequest` exists
- [ ] Schema: `QuotaCheckResponse` exists
- [ ] Schema: `UsageRecordRequest` exists
- [ ] Schema: `UsageRecordResponse` exists
- [ ] Schema: `TierResponse` exists

**Checklist - Schema Fields Match Design Doc**:
For each endpoint, verify request/response schemas match design doc Section 3.1:

**Example: GET /usage/current**
- [ ] Response includes: userId, tierName, quotaMinutes, usedMinutes, remainingMinutes, usagePercentage, quotaExceeded
- [ ] Field names use camelCase (userId not user_id)
- [ ] Field types match (quotaMinutes: int, usedMinutes: float, etc.)

**Example: POST /usage/check-quota**
- [ ] Request includes: estimatedMinutes
- [ ] Response includes: allowed, quotaMinutes, usedMinutes, remainingMinutes, estimatedMinutes
- [ ] Response includes conditional field: afterGenerationRemaining (if allowed) or message (if not allowed)

**Critical Issues** (FAIL if any found):
- ❌ **Schema file missing**
- ❌ **Required schema class missing**
- ❌ **Response schema missing required field** (e.g., CurrentUsageResponse missing quotaExceeded)
- ❌ **Field type mismatch** (design doc says int, schema uses str)

**High Issues** (should fix):
- 🟠 **Field names don't match design doc** (e.g., using snake_case instead of camelCase)
- 🟠 **Missing validation** (e.g., no @validator for usageType enum)

---

### 2.5 Authentication & Authorization Checks

**Commands to Run**:
```bash
# Check authentication on endpoints
rg "Depends\(get_current_user\)" backend/app/api/v1/usage.py
rg "Depends\(get_current_user\)" backend/app/api/v1/tiers.py

# Check admin authorization on admin endpoints
rg "role.*admin" backend/app/api/v1/usage.py -A 2 -B 2

# Search for authorization checks
rg "if.*role|if.*admin" backend/app/api/v1/usage.py
```

**Checklist - Authentication Required**:
- [ ] GET /usage/current requires authentication (Depends(get_current_user))
- [ ] GET /usage/history requires authentication
- [ ] POST /usage/check-quota requires authentication
- [ ] POST /usage/record requires authentication (admin or service)
- [ ] GET /admin/usage/summary requires authentication
- [ ] GET /tiers does NOT require authentication (public endpoint)

**Checklist - Authorization Enforced**:
- [ ] GET /usage/current: User can only see own data (check: `if current_user.user_id != ...`)
- [ ] GET /usage/history: User can only see own history
- [ ] POST /usage/record: Only admin can record usage (check: `if current_user.role != "admin"`)
- [ ] GET /admin/usage/summary: Only admin can access (check: `if current_user.role != "admin"`)

**Critical Issues** (FAIL if any found):
- ❌ **Missing authentication** on protected endpoint
- ❌ **Missing authorization check** (user can access other users' data)
- ❌ **Admin endpoint accessible to non-admin**

---

### 2.6 API Documentation Verification

**Commands to Run**:
```bash
# Check if api-design.md was updated
git diff docs/api-design.md | head -100

# Search for new endpoints in docs
rg "GET /api/v1/usage" docs/api-design.md
rg "POST /api/v1/usage" docs/api-design.md

# Count documented endpoints (should be 6)
rg "^### (GET|POST) /api/v1/(usage|tiers)" docs/api-design.md | wc -l
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified (in git diff)
- [ ] New section "Usage Tracking & Quota Endpoints" added
- [ ] All 6 endpoints documented in `docs/api-design.md`
- [ ] For each endpoint, documentation includes:
  - HTTP method and URL
  - Description
  - Authentication requirements
  - Authorization requirements
  - Request schema with example JSON
  - Response schema with example JSON (success case)
  - Error responses with status codes
- [ ] Request/response examples match actual Pydantic schemas
- [ ] Status codes documented (200, 400, 401, 403, 404, 402 for quota exceeded)

**Critical Issues** (FAIL if any found):
- ❌ **API endpoint exists but NOT documented in `docs/api-design.md`**
- ❌ **Documentation doesn't match actual implementation** (field names differ)
- ❌ **Missing status codes** (e.g., 402 for quota exceeded not documented)

**High Issues** (should fix):
- 🟠 **Incomplete documentation** (missing request/response examples)
- 🟠 **Wrong authentication requirements documented**

---

### Stage 2 Summary

**API Alignment Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

**Endpoints Verified**: 6 / 6 ✅

**Documentation Status**:
- [ ] All endpoints documented ✅
- [ ] Schemas match implementation ✅

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for this feature
cd backend
find tests -name "*usage*.py" -o -name "*quota*.py"

# Count test files
find tests -name "*usage*.py" -o -name "*quota*.py" | wc -l
# Expected: At least 3 files (unit services, unit API, integration)

# Count test cases
pytest --collect-only tests/ -k usage | grep "test_" | wc -l
# Expected: 30+ test cases

# List test functions
pytest --collect-only tests/unit/services/test_usage_service.py
```

**Checklist - Test Files Exist**:
- [ ] `tests/unit/services/test_usage_service.py` exists
- [ ] `tests/unit/api/test_usage_endpoints.py` exists
- [ ] `tests/integration/test_usage_integration.py` exists
- [ ] Test files for models (UserTier, UsageTracking) exist

**Checklist - Test Coverage Categories**:
- [ ] Happy path tests (valid input, expected output): ≥ 10 tests
- [ ] Error case tests (invalid input, exceptions): ≥ 8 tests
- [ ] Edge case tests (boundary values, null, empty): ≥ 5 tests
- [ ] Authentication tests (401, 403 errors): ≥ 4 tests
- [ ] Integration tests (full flow): ≥ 3 tests

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for implemented code**
- ❌ **Tests only cover happy path, no error cases**
- ❌ **Critical functionality not tested** (e.g., quota enforcement, billing month calculation)

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all tests
cd backend
pytest -v

# Run usage-specific tests
pytest -v -k usage

# Check for skipped tests
pytest -v | grep "SKIPPED"

# Check for test failures
pytest -v | grep "FAILED"

# Run with verbose output
pytest tests/unit/services/test_usage_service.py -v
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified in implementation report)
- [ ] No test failures
- [ ] Tests execute quickly (< 60 seconds total for usage tests)
- [ ] No warnings about deprecated functions

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**
- ❌ **Test execution errors** (import errors, setup failures)

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis for usage-related code
cd backend
pytest --cov=app/services/usage_service --cov=app/services/quota_service --cov=app/api/v1/usage --cov-report=term-missing --cov-report=html

# Check overall coverage percentage
pytest --cov=backend --cov-report=term | grep "TOTAL"

# Check specific file coverage
pytest --cov=app/services/usage_service --cov-report=term

# View uncovered lines
pytest --cov=app/services/usage_service --cov-report=term-missing
```

**Checklist**:
- [ ] Overall test coverage ≥ 85% (REQUIRED)
- [ ] usage_service.py coverage ≥ 85%
- [ ] quota_service.py coverage ≥ 85%
- [ ] usage.py (API) coverage ≥ 85%
- [ ] tiers.py (API) coverage ≥ 85%
- [ ] Critical paths covered:
  - [ ] get_current_usage() tested
  - [ ] check_quota() tested
  - [ ] record_usage() tested
  - [ ] get_billing_month() tested
  - [ ] Quota enforcement in episode generation tested
- [ ] Error handling covered (all exceptions tested)
- [ ] Edge cases covered (zero usage, exact quota match, quota exceeded)

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%** (overall)
- ❌ **usage_service.py coverage < 85%**
- ❌ **Critical code paths not tested** (e.g., quota enforcement)
- ❌ **No tests for error handling** (exceptions not tested)

**Coverage Analysis** (document):
- Overall Coverage: XX%
- usage_service.py: XX%
- quota_service.py: XX%
- usage.py (API): XX%
- Uncovered Lines: [List files with uncovered critical lines]

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Commands to Run**:
```bash
# Read test files
cat backend/tests/unit/services/test_usage_service.py | head -200
cat backend/tests/unit/api/test_usage_endpoints.py | head -200

# Check for test naming patterns
rg "^async def test_" backend/tests/unit/services/test_usage_service.py
```

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other, no shared state)
- [ ] Tests use descriptive names (test_get_current_usage_calculates_correctly)
- [ ] Tests cover happy path AND error cases
- [ ] Mocks used appropriately for external dependencies (database, LLM)
- [ ] No hardcoded values (use fixtures or constants)
- [ ] Test assertions are specific (not just `assert result`)
- [ ] Test data is realistic (not "test123" everywhere)

**Example Good Test**:
```python
async def test_get_current_usage_calculates_correctly():
    """Test that current usage calculation sums all usage for billing month"""
    # Arrange - clear setup
    user = create_test_user(tier_id=1)
    create_usage_record(user.user_id, duration_minutes=15.5)
    create_usage_record(user.user_id, duration_minutes=10.0)

    # Act - single operation
    result = await usage_service.get_current_usage(user.user_id)

    # Assert - specific checks
    assert result["usedMinutes"] == 25.5
    assert result["remainingMinutes"] == 4.5
```

**Example Bad Test**:
```python
async def test_usage():  # Bad: vague name
    # Bad: no clear AAA structure
    user = create_test_user()
    result = await usage_service.get_current_usage(123)  # Bad: hardcoded ID
    assert result  # Bad: non-specific assertion
```

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern**
- 🟡 **Test names not descriptive**
- 🟡 **Tests not isolated** (order-dependent)
- 🟡 **Hardcoded test data** (magic numbers without context)

---

### 3.5 Critical Test Case Verification

**Verify these specific test cases exist** (from design doc Section 5.1):

**Usage Service Tests**:
- [ ] ✅ test_get_current_usage_calculates_correctly
- [ ] ✅ test_get_current_usage_quota_exceeded
- [ ] ✅ test_check_quota_allows_generation_with_sufficient_quota
- [ ] ✅ test_check_quota_denies_generation_with_insufficient_quota
- [ ] ✅ test_record_usage_creates_tracking_record
- [ ] ✅ test_get_billing_month_calculates_correctly
- [ ] ✅ test_get_current_usage_raises_error_for_no_tier
- [ ] ✅ test_record_usage_raises_error_for_invalid_type

**API Endpoint Tests**:
- [ ] ✅ test_get_usage_current_returns_usage_for_authenticated_user
- [ ] ✅ test_get_usage_current_returns_401_for_unauthenticated
- [ ] ✅ test_check_quota_returns_allowed_with_sufficient_quota
- [ ] ✅ test_admin_usage_summary_returns_403_for_non_admin

**Integration Tests**:
- [ ] ✅ test_full_usage_flow_end_to_end
- [ ] ✅ test_episode_generation_checks_quota_before_starting

**Critical Issues** (FAIL if any found):
- ❌ **Missing critical test case** (e.g., quota enforcement not tested)
- ❌ **Test case exists but always passes** (fake test with no real assertions)

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: XX% (target: 85%)

**Test Count**:
- Unit Tests: XX
- Integration Tests: XX
- Total: XX

**Missing Critical Tests**: [List any critical test cases not found]

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd backend
bandit -r app/services/usage_service.py app/api/v1/usage.py -f json -o bandit_report.json

# Show high/critical issues only
bandit -r app/ -ll | grep -E "High|Critical" -A 5

# Check specific files
bandit app/services/usage_service.py -ll
bandit app/api/v1/usage.py -ll
```

**Checklist**:
- [ ] Bandit scan executed without errors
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
# Search for string interpolation in SQL (DANGEROUS)
rg "f\".*SELECT|INSERT|UPDATE|DELETE" backend/app/services/usage_service.py

# Search for execute with f-string (DANGEROUS)
rg "execute\(f\"" backend/app/services/usage_service.py

# Should find NONE - all queries should use SQLAlchemy ORM or parameterized
```

**Checklist**:
- [ ] All queries use SQLAlchemy ORM (select(), insert(), update())
- [ ] No string interpolation in SQL (`f"SELECT * FROM {table}"`)
- [ ] No raw SQL execution without parameters
- [ ] Parameterized queries for any direct SQL (if used)

**Critical Issues** (FAIL if any found):
- ❌ **SQL injection vulnerability found** (f-string in query)
- ❌ **String interpolation used in SQL queries**

**Example Good Code**:
```python
# GOOD: SQLAlchemy ORM
result = await self.db.execute(
    select(func.sum(UsageTracking.duration_minutes))
    .where(UsageTracking.user_id == user_id)  # Parameterized
)
```

**Example Bad Code**:
```python
# BAD: SQL injection risk
query = f"SELECT * FROM usage_tracking WHERE user_id = {user_id}"
result = await self.db.execute(query)
```

---

### 4.3 Input Validation

**Commands to Run**:
```bash
# Check for Pydantic validators
rg "@validator|Field\(" backend/app/schemas/usage.py

# Check for validation in service methods
rg "if.*<= 0|if.*is None|ValueError|ValidationError" backend/app/services/usage_service.py
```

**Checklist - Pydantic Validation**:
- [ ] estimatedMinutes validated (> 0) in QuotaCheckRequest
- [ ] durationMinutes validated (>= 0) in UsageRecordRequest
- [ ] usageType validated (enum: episode_generation, audio_processing, manual_adjustment)
- [ ] page validated (>= 1) in usage history
- [ ] limit validated (1-100) in usage history

**Checklist - Service-Level Validation**:
- [ ] user_id existence checked before queries
- [ ] duration_minutes >= 0 checked
- [ ] usage_type in valid set checked
- [ ] tier_id not null checked (raises ValueError if null)

**High Issues** (should fix):
- 🟠 **Missing input validation** (e.g., negative duration accepted)
- 🟠 **No enum validation for usage_type**

---

### 4.4 Authentication & Authorization Review

**Commands to Run**:
```bash
# Search for authentication decorators
rg "Depends\(get_current_user\)" backend/app/api/v1/usage.py

# Search for authorization checks
rg "current_user\.role|current_user\.user_id" backend/app/api/v1/usage.py -A 2 -B 2

# Search for HTTPException(403)
rg "HTTPException.*403|status_code=403" backend/app/api/v1/usage.py -B 2 -A 2
```

**Checklist - Authentication**:
- [ ] All protected endpoints use `Depends(get_current_user)`
- [ ] JWT token validated before accessing user data
- [ ] 401 Unauthorized returned for unauthenticated requests

**Checklist - Authorization**:
- [ ] GET /usage/current: User can only see own usage
  - Check for: `if current_user.user_id != ...`
- [ ] GET /usage/history: User can only see own history
- [ ] POST /usage/record: Only admin can record
  - Check for: `if current_user.role != "admin": raise HTTPException(403)`
- [ ] GET /admin/usage/summary: Only admin can access
  - Check for: `if current_user.role != "admin": raise HTTPException(403)`
- [ ] 403 Forbidden returned for unauthorized access attempts

**Critical Issues** (FAIL if any found):
- ❌ **Authentication bypass vulnerability** (protected endpoint accessible without token)
- ❌ **Authorization bypass** (user can access other users' data)
- ❌ **Admin endpoint accessible to non-admin**

**High Issues** (should fix):
- 🟠 **Authorization check missing** (any authenticated user can access admin endpoint)
- 🟠 **Weak authorization** (only checks user_id, not role)

---

### 4.5 Secrets Management

**Commands to Run**:
```bash
# Search for hardcoded secrets (API keys, passwords, tokens)
rg "(api_key|password|secret|token).*=.*['\"]" backend/app/ --iglob "!*.md" --iglob "!*test*.py"

# Check if .env committed (should NOT be)
git log --all --full-history -- "*.env" | head -10

# Check for secrets in code
rg "sk-.*|AIza.*|ghp_.*" backend/app/
```

**Checklist**:
- [ ] No hardcoded API keys
- [ ] No hardcoded passwords
- [ ] No hardcoded secret keys
- [ ] No JWT secrets in code
- [ ] Secrets loaded from environment variables
- [ ] `.env` file not committed to git
- [ ] `.env.example` exists with placeholder values

**Critical Issues** (FAIL if any found):
- ❌ **Hardcoded API key or secret found in code**
- ❌ **`.env` file committed to git** (contains real secrets)

---

### Stage 4 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

**Security Scan Results**:
- Bandit: PASS / FAIL
- SQL Injection: PASS / FAIL
- Authorization: PASS / FAIL
- Secrets Management: PASS / FAIL

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Linting

**Commands to Run**:
```bash
# Run Ruff linter
cd backend
ruff check app/services/usage_service.py app/api/v1/usage.py

# Run MyPy type checker
mypy app/services/usage_service.py app/api/v1/usage.py

# Check for type hints
rg "def .*\) -> " app/services/usage_service.py | wc -l
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all public functions
- [ ] Type hints include return types (`-> dict`, `-> None`)
- [ ] Async functions properly declared (`async def`)

**Medium Issues** (can defer):
- 🟡 **Linting errors found** (PEP 8 violations)
- 🟡 **Type hints missing** on some functions
- 🟡 **MyPy errors** (type mismatches)

---

### 5.2 Code Structure

**Manual Review**: Examine code organization

**Commands to Run**:
```bash
# Check function lengths (should be < 50 lines ideally)
rg "^async def|^def" backend/app/services/usage_service.py -A 50 | grep -c "^def"

# Check for code duplication
rg -A 10 "def.*usage" backend/app/services/ | sort | uniq -d
```

**Checklist**:
- [ ] Code organized into logical modules (services, API, schemas separate)
- [ ] Functions are small and focused (< 80 lines)
- [ ] No obvious code duplication
- [ ] Proper separation of concerns:
  - Services: Business logic
  - API: Request/response handling
  - Schemas: Data validation
  - Models: Database representation
- [ ] Clear naming conventions followed (snake_case for functions, PascalCase for classes)
- [ ] No deeply nested code (max 3-4 levels)

**Medium Issues** (can defer):
- 🟡 **Code duplication found**
- 🟡 **Functions too long** (> 100 lines)
- 🟡 **Poor separation of concerns** (business logic in API layer)

---

### 5.3 Documentation

**Manual Review**: Check code comments and docstrings

**Commands to Run**:
```bash
# Check for docstrings on public functions
rg "^async def|^def" backend/app/services/usage_service.py -A 1 | grep -c '"""'

# Check for inline comments
rg "^\s*#" backend/app/services/usage_service.py | wc -l

# Check for TODO comments (should be NONE in production)
rg "TODO|FIXME|XXX" backend/app/services/usage_service.py
```

**Checklist**:
- [ ] All public functions have docstrings
- [ ] Docstrings follow Google style (Args, Returns, Raises, Example)
- [ ] Complex logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments in production code (use GitHub issues instead)
- [ ] Comments explain "why", not "what" (code should be self-explanatory)

**Example Good Docstring**:
```python
async def get_current_usage(self, user_id: int) -> dict:
    """
    Get current month's usage for user.

    Args:
        user_id: User ID to get usage for

    Returns:
        Dict with quotaMinutes, usedMinutes, remainingMinutes, usagePercentage

    Raises:
        ValueError: If user has no tier assigned
    """
```

**Medium Issues** (can defer):
- 🟡 **Missing docstrings** on public functions
- 🟡 **Commented-out code found**
- 🟡 **TODO comments in production code**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

**Linting Status**: PASS / FAIL

**Documentation Status**: GOOD / ACCEPTABLE / POOR

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Database Query Analysis

**Manual Review**: Examine database queries for performance

**Commands to Run**:
```bash
# Find all database queries
rg "select\(|query\(|execute\(" backend/app/services/usage_service.py -A 3

# Check for N+1 query patterns
rg "for.*in|await.*for" backend/app/services/usage_service.py -A 5 | grep "execute"
```

**Checklist**:
- [ ] No N+1 queries (no queries inside loops)
- [ ] Appropriate indexes used (idx_usage_user_billing_month for quota check)
- [ ] Pagination implemented for usage history (LIMIT/OFFSET)
- [ ] Efficient aggregation (SUM) used instead of fetching all records
- [ ] Joins used where appropriate (avoid multiple queries)

**Critical Performance Queries**:

**Query 1: Monthly Usage Aggregation** (called on EVERY episode generation):
```sql
SELECT SUM(duration_minutes)
FROM usage_tracking
WHERE user_id = $1 AND billing_month = $2
```
- [ ] Uses index: idx_usage_user_billing_month
- [ ] Expected execution time: < 50ms (MUST VERIFY)

**Commands to Test**:
```bash
# Test query performance
psql -d podforger -c "EXPLAIN ANALYZE SELECT SUM(duration_minutes) FROM usage_tracking WHERE user_id = 123 AND billing_month = '2025-11-01';"

# Should show: Index Scan using idx_usage_user_billing_month
```

**High Issues** (should fix):
- 🟠 **N+1 query detected** (queries inside loop)
- 🟠 **Missing index** (query uses full table scan)
- 🟠 **Query > 100ms** (critical path too slow)

**Medium Issues** (can defer):
- 🟡 **Query could be optimized** (unnecessary JOINs)
- 🟡 **Missing pagination** on large dataset

---

### 6.2 API Response Time

**Manual Testing** (if possible):

**Commands to Run**:
```bash
# Start server
docker-compose up -d backend

# Get auth token
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password"}' \
  | jq -r '.access_token')

# Test GET /usage/current response time
time curl -X GET http://localhost:8000/api/v1/usage/current \
  -H "Authorization: Bearer $TOKEN"

# Test POST /usage/check-quota response time
time curl -X POST http://localhost:8000/api/v1/usage/check-quota \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"estimatedMinutes": 15.0}'
```

**Performance Targets** (from design doc Section 7):
| Endpoint | Target (p95) | Actual | Pass? |
|----------|--------------|--------|-------|
| GET /usage/current | < 100ms | (measure) | ✅/❌ |
| POST /usage/check-quota | < 50ms | (measure) | ✅/❌ |
| POST /usage/record | < 200ms | (measure) | ✅/❌ |
| GET /usage/history | < 200ms | (measure) | ✅/❌ |

**Checklist**:
- [ ] API responses < targets (see table above)
- [ ] No obvious performance bottlenecks
- [ ] Caching implemented (Redis, 60s TTL for current usage)
- [ ] Database queries optimized (< 50ms)

**Medium Issues** (can defer):
- 🟡 **API response time > target** but < 2x target
- 🟡 **No caching implemented** (could improve performance)

**High Issues** (should fix):
- 🟠 **API response time > 2x target** (e.g., quota check > 200ms)

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

**Query Performance**:
- Monthly usage aggregation: XX ms (target: < 50ms)

**API Performance**:
- GET /usage/current: XX ms (target: < 100ms)
- POST /usage/check-quota: XX ms (target: < 50ms)

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [ ] PASS  [ ] FAIL

**Stage 2: API Alignment**: [ ] PASS  [ ] FAIL

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description, location, fix recommendation]
2. [Issue description, location, fix recommendation]

**HIGH Issues** (should fix before merge):
1. [Issue description, location, fix recommendation]
2. [Issue description, location, fix recommendation]

**MEDIUM Issues** (can defer to follow-up):
1. [Issue description, location, fix recommendation]
2. [Issue description, location, fix recommendation]

**LOW Issues** (nice to have):
1. [Issue description, location, fix recommendation]
2. [Issue description, location, fix recommendation]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues + Test coverage >= 85% + All tests passing
- **FAIL**: Any CRITICAL or unresolved HIGH issues OR Test coverage < 85% OR Tests failing

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL based on critical/high issues found]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F049-code-review-report.md`

**Report Must Include**:
- Executive summary (PASS/FAIL decision, key findings)
- Review summary (all 6 stages with results)
- Issues found (categorized by severity: CRITICAL, HIGH, MEDIUM, LOW)
- Issue details (description, location, fix recommendation)
- Test coverage results (overall %, per-file breakdown)
- Security scan results (bandit output summary)
- Performance analysis (query times, API response times)
- Verification commands used
- Next steps (merge if PASS, fix issues if FAIL)
- Recommendations for future improvements

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Create detailed issue list** in code review report
2. **Prioritize fixes**: CRITICAL first, then HIGH
3. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
4. **Provide Code Review Report** to Fixer Agent
5. **Re-run Code Review** after fixes are applied (return to Stage 1)

**Fixer Agent Instructions**:
```
You are an AI Fixer Agent. The code review for F049 has FAILED.

Read the code review report at: docs/reports/F049-code-review-report.md

Fix all CRITICAL and HIGH issues listed in the report while maintaining:
- Test coverage >= 85%
- All tests passing
- No new issues introduced

After fixing, request a new code review by re-running this review prompt.
```

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Code is ready for merge** (pending human approval if needed)
3. **Update implementation report** with review results
4. **Feature can proceed to deployment**

**Next Steps After PASS**:
- [ ] Merge PR to main branch
- [ ] Deploy to staging environment
- [ ] Run smoke tests in staging
- [ ] Monitor performance metrics (quota check latency, DB query times)
- [ ] Deploy to production (with feature flag enabled)
- [ ] Monitor production usage (check for quota exceeded rate, API errors)

---

## Summary

**Your Task**: Review F049 implementation systematically through 6 stages

**Critical Success Factors**:
- Database: Migration works, tables created, seed data loaded ✅
- API: 6 endpoints aligned with design doc, documented ✅
- Tests: 85%+ coverage, all passing ✅
- Security: No CRITICAL/HIGH issues, authorization enforced ✅
- Quality: Clean linting, good code structure ✅
- Performance: Quota check < 100ms ✅

**Pass Criteria**: Zero CRITICAL + Zero HIGH issues + 85%+ coverage

**Output**: Comprehensive code review report with PASS/FAIL decision

Good luck! 🔍

---

**Review Prompt End**
