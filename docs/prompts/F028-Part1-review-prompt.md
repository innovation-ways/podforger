# Code Review Prompt: F028-Part1 - User Podcast Subscription System

**Feature ID**: F028-Part1
**Design Document**: `docs/design/F028-Part1-Subscription-System.md`
**Implementation Report**: `docs/reports/F028-Part1-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: User Podcast Subscription System (Database & API)
**Design Document**: `docs/design/F028-Part1-Subscription-System.md`
**Parent Feature**: F028 - User Feed of Subscribed Podcasts (Part 1 of 3)

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

**Part 1 Scope**:
- Database: New table `user_podcast_subscriptions` with 6 indexes
- Backend API: 4 new endpoints (subscribe, unsubscribe, list, check status)
- Service Layer: `SubscriptionService` with 5 methods
- Tests: 60+ tests (30 unit + 25 integration + 5 performance)
- Documentation: Updated db_datamodel.md and api-design.md

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [ ] Design document: `docs/design/F028-Part1-Subscription-System.md` (~950 lines)
- [ ] Implementation report: `docs/reports/F028-Part1-implementation-report.md`
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/db_datamodel.md` (database schema reference)
- [ ] `docs/api-design.md` (API conventions)

**Understand**:
- What was supposed to be implemented? (4 API endpoints, 1 DB table, 1 service)
- What was actually implemented? (check implementation report)
- What are the critical verification points? (Section 3 of this prompt)
- What are the acceptance criteria? (Section 15 of design doc)

**Key Acceptance Criteria from Design Doc**:
1. Database table `user_podcast_subscriptions` with all 7 columns
2. 6 indexes created for query optimization
3. Foreign keys with CASCADE DELETE
4. Unique constraint on (user_id, podcast_id)
5. 4 API endpoints functional and tested
6. Business rules enforced (no own podcast, no private podcast)
7. 85%+ test coverage (60+ tests)
8. All queries < 50ms (p95), list subscriptions < 100ms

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

### 1.1 Database Changes Expected

**Question**: Does the design document (Section 2) indicate database schema changes?

- [x] **YES** - New table `user_podcast_subscriptions` required → Proceed with verification

---

### 1.2 Alembic Migration Verification

**Commands to Run**:
```bash
# List recent migrations
ls -la backend/alembic/versions/ | grep "f028_part1"

# Check current migration status
cd backend && alembic current

# Verify migration file content
cat backend/alembic/versions/2025_11_09_*_f028_part1_user_podcast_subscriptions.py
```

**Checklist**:
- [ ] Migration file exists: `2025_11_09_HHMM_f028_part1_user_podcast_subscriptions.py`
- [ ] Migration file has descriptive name (not generic)
- [ ] `upgrade()` function creates table with ALL 7 columns:
  - subscription_id (INTEGER PK)
  - user_id (INTEGER FK → users.user_id)
  - podcast_id (INTEGER FK → podcasts.podcast_id)
  - notification_enabled (BOOLEAN NOT NULL DEFAULT true)
  - subscribed_at (TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now())
  - created_at (TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now())
  - updated_at (TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now())
- [ ] `upgrade()` creates ALL 6 indexes:
  - idx_subscriptions_user_id on (user_id)
  - idx_subscriptions_podcast_id on (podcast_id)
  - idx_subscriptions_subscribed_at on (subscribed_at)
  - idx_subscriptions_user_podcast on (user_id, subscribed_at DESC)
  - (2 more indexes per design doc Section 2.1)
- [ ] `upgrade()` creates unique constraint: (user_id, podcast_id)
- [ ] `upgrade()` creates 2 foreign key constraints with CASCADE DELETE
- [ ] `downgrade()` function drops table (not empty or `pass`)
- [ ] Migration matches design document Section 2.1 exactly

**Critical Issues** (FAIL if any found):
- ❌ **Migration file does not exist**
- ❌ **Migration `downgrade()` is empty or just `pass`**
- ❌ **Migration missing columns (design doc specifies 7)**
- ❌ **Migration missing indexes (design doc specifies 6)**
- ❌ **Migration missing unique constraint on (user_id, podcast_id)**
- ❌ **Migration missing CASCADE DELETE on foreign keys**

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

# Verify table exists in database
docker exec -it podforger-db psql -U postgres -d podforger -c "\d user_podcast_subscriptions"
```

**Checklist**:
- [ ] `alembic upgrade head` executes without errors
- [ ] `alembic downgrade -1` executes without errors (rollback works)
- [ ] Table structure matches design doc after migration
- [ ] All indexes exist (check with `\d user_podcast_subscriptions`)
- [ ] Foreign keys exist with CASCADE DELETE
- [ ] No orphaned tables or columns after rollback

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
rg "user_podcast_subscriptions" docs/db_datamodel.md

# Verify table count updated
head -n 20 docs/db_datamodel.md | grep "Tables:"
```

**Checklist**:
- [ ] `docs/db_datamodel.md` has been modified (shows in git diff)
- [ ] Table count updated in header: "58 tables" → "59 tables"
- [ ] New section for `user_podcast_subscriptions` table added
- [ ] Table documentation includes:
  - All 7 fields with types, nullability, defaults
  - All 6 indexes documented
  - Both foreign keys documented (users, podcasts)
  - Unique constraint on (user_id, podcast_id) documented
  - "Referenced By" section (if applicable)
- [ ] Documentation matches actual migration SQL

**Critical Issues** (FAIL if any found):
- ❌ **Migration exists but `docs/db_datamodel.md` NOT updated**
- ❌ **Table count NOT updated in header**
- ❌ **Table documentation missing required fields**
- ❌ **Documentation doesn't match migration SQL**

---

### 1.5 SQLAlchemy Model Verification

**Commands to Run**:
```bash
# Check if model file exists
ls backend/app/models/user_podcast_subscription.py

# Review model code
cat backend/app/models/user_podcast_subscription.py

# Check if User model updated
rg "subscriptions.*relationship" backend/app/models/user.py

# Check if Podcast model updated
rg "subscribers.*relationship" backend/app/models/podcast.py
```

**Checklist**:
- [ ] Model file exists: `backend/app/models/user_podcast_subscription.py`
- [ ] Model class `UserPodcastSubscription` defined
- [ ] All 7 fields defined in model (match migration)
- [ ] Relationships defined: `user`, `podcast`
- [ ] Indexes defined in `__table_args__`
- [ ] Unique constraint defined in `__table_args__`
- [ ] `User` model updated with `subscriptions` relationship
- [ ] `Podcast` model updated with `subscribers` relationship
- [ ] Relationships use `cascade="all, delete-orphan"`

**High Issues** (should fix):
- 🟠 **Model fields don't match migration**
- 🟠 **Relationships missing cascade delete**
- 🟠 **User or Podcast models not updated**

---

### 1.6 Test Database Update Verification

**Commands to Run**:
```bash
# Run tests to see if they work with new schema
cd backend
pytest -v

# Check for migration-related test failures
pytest -k "subscription" -v
```

**Checklist**:
- [ ] Tests run successfully against new schema
- [ ] No test failures due to schema incompatibility
- [ ] Test fixtures compatible with new schema
- [ ] Test database properly migrated

**High Issues** (should fix):
- 🟠 **Tests fail due to schema incompatibility**

---

### Stage 1 Summary

**Database Changes Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 API Changes Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [x] **YES** - 4 new endpoints expected → Proceed with verification

**Expected Endpoints** (from design doc Section 3.1):
1. POST `/api/v1/podcasts/{podcast_id}/subscribe`
2. DELETE `/api/v1/podcasts/{podcast_id}/unsubscribe`
3. GET `/api/v1/users/me/subscriptions`
4. GET `/api/v1/podcasts/{podcast_id}/subscription-status`

---

### 2.2 Backend Endpoint Verification

**Commands to Run**:
```bash
# Find subscription router
cat backend/app/api/v1/subscriptions.py

# Check if router is registered
rg "subscriptions.router" backend/app/main.py

# List all subscription endpoints
rg "@router\.(get|post|put|patch|delete)" backend/app/api/v1/subscriptions.py
```

**Checklist**:
- [ ] Router file exists: `backend/app/api/v1/subscriptions.py`
- [ ] Router registered in `backend/app/main.py`
- [ ] Endpoint 1: POST `/api/v1/podcasts/{podcast_id}/subscribe` exists
- [ ] Endpoint 2: DELETE `/api/v1/podcasts/{podcast_id}/unsubscribe` exists
- [ ] Endpoint 3: GET `/api/v1/users/me/subscriptions` exists
- [ ] Endpoint 4: GET `/api/v1/podcasts/{podcast_id}/subscription-status` exists
- [ ] All endpoints use correct HTTP methods (POST/DELETE/GET)
- [ ] All endpoints use correct path parameters (`{podcast_id}`)
- [ ] All endpoints require authentication (`Depends(get_current_user)`)

**Critical Issues** (FAIL if any found):
- ❌ **Endpoint missing (design doc specifies 4, found fewer)**
- ❌ **Endpoint URL doesn't match design doc**
- ❌ **HTTP method incorrect (e.g., GET instead of POST)**
- ❌ **Endpoint missing authentication**

---

### 2.3 Request/Response Schema Verification

**Commands to Run**:
```bash
# Check if schemas file exists
cat backend/app/schemas/subscriptions.py

# Count schemas defined
rg "^class .*(Request|Response)" backend/app/schemas/subscriptions.py
```

**Checklist** (design doc Section 3.3 specifies 5 schemas):
- [ ] Schemas file exists: `backend/app/schemas/subscriptions.py`
- [ ] `SubscriptionResponse` schema defined
- [ ] `SubscriptionStatusResponse` schema defined
- [ ] `PodcastWithSubscription` schema defined
- [ ] `UserSubscriptionResponse` schema defined
- [ ] `UserSubscriptionListResponse` schema defined
- [ ] Schemas match design doc Section 3.3 exactly

**High Issues** (should fix):
- 🟠 **Schema missing (design doc specifies 5)**
- 🟠 **Schema fields don't match design doc**

---

### 2.4 API Documentation Verification

**Commands to Run**:
```bash
# Check if api-design.md was updated
git diff docs/api-design.md

# Search for new endpoints in docs
rg "POST /api/v1/podcasts/{podcast_id}/subscribe" docs/api-design.md
rg "GET /api/v1/users/me/subscriptions" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified (shows in git diff)
- [ ] All 4 endpoints documented in `docs/api-design.md`
- [ ] Endpoint documentation includes:
  - HTTP method and URL
  - Description
  - Authentication requirements (JWT required)
  - Path parameters (podcast_id)
  - Request body schema (if applicable)
  - Response schema with examples
  - Error responses (400, 403, 404, etc.)
- [ ] Request/response examples match actual implementation

**Critical Issues** (FAIL if any found):
- ❌ **New endpoint exists but NOT documented in `docs/api-design.md`**
- ❌ **Documentation doesn't match actual implementation**

---

### Stage 2 Summary

**API Alignment Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Files Verification

**Commands to Run**:
```bash
# Find subscription test files
find backend/tests -name "*subscription*.py"

# Count test cases
pytest --collect-only backend/tests/unit/services/test_subscription_service.py | grep "test_"
pytest --collect-only backend/tests/integration/api/test_subscription_api.py | grep "test_"
pytest --collect-only backend/tests/performance/test_subscription_queries.py | grep "test_"
```

**Checklist** (design doc Section 5 specifies 60+ tests):
- [ ] Unit test file exists: `backend/tests/unit/services/test_subscription_service.py`
- [ ] Integration test file exists: `backend/tests/integration/api/test_subscription_api.py`
- [ ] Performance test file exists: `backend/tests/performance/test_subscription_queries.py`
- [ ] Unit tests: ≥ 30 tests (design doc Section 5.2)
- [ ] Integration tests: ≥ 25 tests (design doc Section 5.3)
- [ ] Performance tests: ≥ 5 tests (design doc Section 5.4)
- [ ] Total tests: ≥ 60 tests

**Test Breakdown** (from design doc Section 5.2):
- [ ] SubscriptionService.subscribe(): ≥ 7 tests
- [ ] SubscriptionService.unsubscribe(): ≥ 4 tests
- [ ] SubscriptionService.get_user_subscriptions(): ≥ 8 tests
- [ ] SubscriptionService.check_subscription_status(): ≥ 4 tests
- [ ] SubscriptionService.get_subscriber_count(): ≥ 3 tests
- [ ] Database constraints: ≥ 4 tests
- [ ] API endpoints: ≥ 25 tests

**Critical Issues** (FAIL if any found):
- ❌ **Test file missing (design doc specifies 3 test files)**
- ❌ **Total tests < 60 (design doc minimum)**
- ❌ **Tests only cover happy path, no error cases**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all subscription tests
cd backend
pytest tests/unit/services/test_subscription_service.py -v
pytest tests/integration/api/test_subscription_api.py -v
pytest tests/performance/test_subscription_queries.py -v

# Check for skipped tests
pytest tests/ -k "subscription" --tb=no | grep "SKIPPED"

# Check for test failures
pytest tests/ -k "subscription" --tb=no | grep "FAILED"
```

**Checklist**:
- [ ] All unit tests pass (100% pass rate)
- [ ] All integration tests pass (100% pass rate)
- [ ] All performance tests pass (100% pass rate)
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
# Run coverage analysis for subscription code
cd backend
pytest --cov=app.services.subscription_service \
       --cov=app.api.v1.subscriptions \
       --cov=app.models.user_podcast_subscription \
       --cov=app.schemas.subscriptions \
       --cov-report=term-missing \
       --cov-report=html

# Check overall coverage percentage
pytest --cov=app.services.subscription_service \
       --cov=app.api.v1.subscriptions \
       --cov-report=term | tail -n 1
```

**Checklist** (design doc Section 5.1 specifies 85% minimum):
- [ ] Overall test coverage ≥ 85%
- [ ] SubscriptionService coverage ≥ 85%
- [ ] API endpoints coverage ≥ 85%
- [ ] Model coverage ≥ 85%
- [ ] Schemas coverage ≥ 85%
- [ ] Critical paths covered (all business rules tested)
- [ ] Error handling covered (all exceptions tested)
- [ ] Edge cases covered (own podcast, private podcast, duplicates)

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85% (design doc requirement)**
- ❌ **Critical code paths not tested (business rules)**

**Coverage Analysis**:
- Overall Coverage: __%
- SubscriptionService: __%
- API Endpoints: __%
- Uncovered Lines: [List files with < 85% coverage]

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Sample Tests to Review**:
```bash
# Review subscribe tests
cat backend/tests/unit/services/test_subscription_service.py | grep -A 20 "test_subscribe"

# Review error case tests
rg "test_subscribe_to_own_podcast" backend/tests/
rg "test_subscribe_to_private_podcast" backend/tests/
```

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names
- [ ] Tests cover happy path AND error cases
- [ ] Tests verify business rules:
  - Cannot subscribe to own podcast
  - Cannot subscribe to private podcast
  - Duplicate subscriptions handled (idempotent)
- [ ] Mocks used appropriately for external dependencies
- [ ] Fixtures used for test data (no hardcoded values)

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern**
- 🟡 **Test names not descriptive**
- 🟡 **Tests not isolated**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: __%

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner on subscription code
cd backend
bandit -r app/services/subscription_service.py app/api/v1/subscriptions.py -f json -o bandit_subscription.json

# Show high/critical issues only
bandit -r app/services/subscription_service.py app/api/v1/subscriptions.py -ll
```

**Checklist**:
- [ ] Bandit scan executed successfully
- [ ] No CRITICAL severity issues
- [ ] No HIGH severity issues
- [ ] Medium/Low issues documented and justified (if any)

**Critical Issues** (FAIL if any found):
- ❌ **Bandit reports CRITICAL severity issues**

**High Issues** (should fix):
- 🟠 **Bandit reports HIGH severity issues**

---

### 4.2 SQL Injection Prevention

**Commands to Run**:
```bash
# Search for string interpolation in SQL
rg "f\".*SELECT|INSERT|UPDATE|DELETE" backend/app/services/subscription_service.py

# Search for raw SQL execution
rg "text\(|execute\(f\"" backend/app/services/subscription_service.py
```

**Checklist**:
- [ ] All queries use SQLAlchemy ORM (parameterized queries)
- [ ] No string interpolation in SQL (`f"SELECT * FROM {table}"`)
- [ ] No raw SQL execution without parameters
- [ ] All database operations use `select()`, `insert()`, `update()`, `delete()` from SQLAlchemy

**Critical Issues** (FAIL if any found):
- ❌ **SQL injection vulnerability found**
- ❌ **String interpolation used in SQL queries**

---

### 4.3 Authentication & Authorization

**Commands to Run**:
```bash
# Check authentication on all endpoints
rg "Depends\(get_current_user\)" backend/app/api/v1/subscriptions.py

# Verify business rule enforcement
rg "podcast\.user_id == user_id|is_public" backend/app/services/subscription_service.py
```

**Checklist**:
- [ ] All 4 endpoints require authentication (`Depends(get_current_user)`)
- [ ] Business rules enforced in SubscriptionService:
  - Cannot subscribe to own podcast (user_id check)
  - Cannot subscribe to private podcast (is_public check)
- [ ] User can only view their own subscriptions (user_id filtering)
- [ ] No authorization bypass vulnerabilities

**Critical Issues** (FAIL if any found):
- ❌ **Endpoint missing authentication**
- ❌ **Business rule not enforced (can subscribe to own podcast)**
- ❌ **Authorization bypass (can view other users' subscriptions)**

---

### 4.4 Structured Logging for Security Events

**Commands to Run**:
```bash
# Check for security logging
rg "logger\.(warning|error)" backend/app/services/subscription_service.py

# Verify specific security events logged
rg "subscribe_to_own_podcast_attempted|subscribe_to_private_podcast_attempted" backend/app/services/subscription_service.py
```

**Checklist** (design doc Section 9.2):
- [ ] Structured logging implemented (structlog)
- [ ] Security events logged with warnings:
  - `subscribe_to_own_podcast_attempted`
  - `subscribe_to_private_podcast_attempted`
- [ ] Log context includes user_id, podcast_id
- [ ] No sensitive data logged (passwords, tokens)

**Medium Issues** (can defer):
- 🟡 **Security events not logged**
- 🟡 **Insufficient log context**

---

### Stage 4 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Linting & Type Checking

**Commands to Run**:
```bash
# Run Ruff linter
cd backend
ruff check app/services/subscription_service.py \
           app/api/v1/subscriptions.py \
           app/models/user_podcast_subscription.py \
           app/schemas/subscriptions.py

# Run MyPy type checker
mypy app/services/subscription_service.py \
     app/api/v1/subscriptions.py \
     app/models/user_podcast_subscription.py \
     app/schemas/subscriptions.py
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

### 5.2 Docstrings & Documentation

**Commands to Run**:
```bash
# Check docstrings in SubscriptionService
rg "def (subscribe|unsubscribe|get_user_subscriptions|check_subscription_status|get_subscriber_count)" backend/app/services/subscription_service.py -A 1
```

**Checklist**:
- [ ] All public methods have docstrings (Google style)
- [ ] Docstrings include:
  - Description of what the method does
  - Args section with types
  - Returns section with type
  - Raises section with exceptions
  - Business rules documented (where applicable)
- [ ] Complex logic has explanatory comments
- [ ] No commented-out code
- [ ] No TODO comments in production code

**Medium Issues** (can defer):
- 🟡 **Missing docstrings**
- 🟡 **Commented-out code found**
- 🟡 **TODO comments in production code**

---

### 5.3 Code Structure

**Manual Review**: Examine code organization

**Commands to Run**:
```bash
# Check function lengths
awk '/^[ \t]*def /,/^[ \t]*def / {lines++} /^[ \t]*def / {if (lines > 50) print filename ":" FNR-lines+1 ": Function has " lines " lines"; lines=0}' backend/app/services/subscription_service.py
```

**Checklist**:
- [ ] Functions are small and focused (< 50 lines ideally)
- [ ] No code duplication
- [ ] Proper separation of concerns:
  - API layer: routing, request/response handling
  - Service layer: business logic
  - Model layer: database schema
- [ ] Clear naming conventions followed (snake_case)
- [ ] Helper methods extracted (e.g., `_get_podcast_or_404`)

**Medium Issues** (can defer):
- 🟡 **Functions too long (> 100 lines)**
- 🟡 **Code duplication found**
- 🟡 **Poor separation of concerns**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Database Query Analysis

**Manual Review**: Examine database queries in SubscriptionService

**Commands to Run**:
```bash
# Find database queries
rg "select\(|query\(" backend/app/services/subscription_service.py -A 3

# Check for N+1 queries
rg "joinedload|selectinload" backend/app/services/subscription_service.py
```

**Checklist** (design doc Section 8.1):
- [ ] No N+1 queries (use joins or eager loading)
  - `get_user_subscriptions()` uses `joinedload` for podcast relationship
- [ ] All 6 indexes defined in migration (design doc Section 2.1)
- [ ] Pagination implemented for `get_user_subscriptions()`
- [ ] Query optimization:
  - `select().where()` uses indexed columns (user_id, podcast_id)
  - `get_subscriber_count()` uses COUNT aggregate

**High Issues** (should fix):
- 🟠 **N+1 query detected in get_user_subscriptions()**
- 🟠 **Missing index on frequently queried column**

**Medium Issues** (can defer):
- 🟡 **Query could be optimized**

---

### 6.2 Performance Tests Verification

**Commands to Run**:
```bash
# Run performance tests
cd backend
pytest tests/performance/test_subscription_queries.py -v

# Check if performance targets met
rg "assert.*< (30|50|100)" tests/performance/test_subscription_queries.py
```

**Checklist** (design doc Section 5.4 specifies performance targets):
- [ ] Performance test file exists
- [ ] Subscribe query < 50ms (p95)
- [ ] Unsubscribe query < 50ms (p95)
- [ ] List subscriptions query < 100ms (p95)
- [ ] Check subscription status query < 30ms (p95)
- [ ] Get subscriber count query < 50ms (p95)

**Medium Issues** (can defer):
- 🟡 **Performance test missing**
- 🟡 **Query exceeds performance target**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [ ] PASS  [ ] FAIL

**Stage 2: API Alignment**: [ ] PASS  [ ] FAIL

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL  (Coverage: __%)

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description with file:line reference]
2. [Issue description with file:line reference]

**HIGH Issues** (should fix before merge):
1. [Issue description with file:line reference]
2. [Issue description with file:line reference]

**MEDIUM Issues** (can defer to follow-up):
1. [Issue description with file:line reference]
2. [Issue description with file:line reference]

**LOW Issues** (nice to have):
1. [Issue description with file:line reference]
2. [Issue description with file:line reference]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL based on findings]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F028-Part1-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Review summary (all 6 stages)
- Issues found (categorized by severity: CRITICAL, HIGH, MEDIUM, LOW)
- PASS/FAIL decision with justification
- Recommendations for next steps
- Verification commands used
- Test coverage results (percentage)
- Security scan results
- Performance test results
- Documentation verification results

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent
3. **Fixer Agent makes fixes** and commits
4. **Re-run Code Review** after fixes are applied
5. **Repeat until PASS**

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Code is ready for merge** to main branch
3. **Part 2 (Feed API) can begin** (depends on Part 1)
4. **Feature can proceed to deployment** (after all 3 parts complete)

---

**Review Prompt End**
