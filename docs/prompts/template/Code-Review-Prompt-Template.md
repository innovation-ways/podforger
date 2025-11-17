# Code Review Prompt: [Feature ID] - [Feature Name]

**Feature ID**: F0XX
**Design Document**: `docs/design/F0XX-Feature-Name.md`
**Implementation Report**: `docs/reports/F0XX-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: YYYY-MM-DD
**Workflow**: Workflow A - Phase 4 (Code Review) OR Workflow B - Phase 4 (Code Review - Focused)

---

## AI Development Strategy Context

This template is **SUPERSEDED** by the new specialized agent prompt:
- **Code Reviewer Agent**: `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`

The new prompt includes:
- ✅ **Contract compliance verification** (OpenAPI, TypeScript types, Pydantic models)
- ✅ **Automated type generation validation** (types must match contracts)
- ✅ **OWASP Top 10 security checklist** with SQL injection, XSS, auth checks
- ✅ **Performance review** (N+1 queries, missing indexes)
- ✅ **Architecture & design quality** (SOLID principles, clean code)
- ✅ **Test coverage enforcement** (80%+ requirement)
- ✅ **Auto-fix capability** for minor style issues

**For New Reviews**: Use `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md` instead of this template.

**Reference**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A - Phase 4: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md#phase-4-code-review`
- Workflow B - Phase 4: `docs/workflows/WORKFLOW_B_FAST_TRACK.md#phase-4-code-review-focused`

---

## Legacy Mission (For Reference Only)

⚠️ **NOTE**: The prompt below is kept for reference but should be replaced with the new Code Reviewer Agent prompt.

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: [Feature Name]
**Design Document**: `docs/design/F0XX-Feature-Name.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [ ] Design document: `docs/design/F0XX-Feature-Name.md`
- [ ] Implementation report: `docs/reports/F0XX-implementation-report.md`
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/db_datamodel.md` (if DB changes expected)
- [ ] `docs/api-design.md` (if API changes expected)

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

- [ ] **YES** - Database changes expected → Proceed with verification below
- [ ] **NO** - No database changes expected → Skip to Stage 2

---

### 1.2 Alembic Migration Verification

**Commands to Run**:
```bash
# List recent migrations
ls -la backend/alembic/versions/ | tail -5

# Check current migration status
cd backend && alembic current

# Verify migration details
cat backend/alembic/versions/YYYY_MM_DD_HHMM_f0XX_*.py
```

**Checklist**:
- [ ] Migration file exists in `backend/alembic/versions/`
- [ ] Migration file named: `YYYY_MM_DD_HHMM_f0XX_description.py`
- [ ] Migration has descriptive name (not generic)
- [ ] `upgrade()` function is complete and correct
- [ ] `downgrade()` function is complete (not just `pass`)
- [ ] Migration matches design document schema changes

**Critical Issues** (FAIL if any found):
- ❌ **Migration file does not exist** (design doc says DB changes required)
- ❌ **Migration `downgrade()` is empty or just `pass`**
- ❌ **Migration `upgrade()` doesn't match design doc**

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

**Critical Issues** (FAIL if any found):
- ❌ **Migration upgrade fails with error**
- ❌ **Migration downgrade fails (rollback broken)**

---

### 1.4 docs/db_datamodel.md Update Verification

**Commands to Run**:
```bash
# Check if db_datamodel.md was modified
git diff docs/db_datamodel.md

# Search for new table documentation
rg "### [0-9]+\.[0-9]+ table_name" docs/db_datamodel.md
```

**Checklist**:
- [ ] `docs/db_datamodel.md` has been modified (in git diff)
- [ ] Table count in header updated (if new tables added)
- [ ] New/modified tables documented with:
  - All fields with types, nullability, defaults
  - Indexes documented
  - Foreign keys documented
  - Constraints documented
  - "Referenced By" section updated (if applicable)
- [ ] Documentation matches actual migration SQL

**Critical Issues** (FAIL if any found):
- ❌ **Migration exists but `docs/db_datamodel.md` NOT updated**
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
- [ ] `backend/tests/conftest.py` updated (if needed)
- [ ] Test fixtures compatible with new schema
- [ ] Test data factories work with new fields

**High Issues** (should fix):
- 🟠 **Tests fail due to schema incompatibility**
- 🟠 **Test fixtures not updated for new schema**

---

### 1.6 Seed Data Verification

**Question**: Does design doc (Section 4) indicate seed data is needed?

- [ ] **YES** - Seed data expected → Verify below
- [ ] **NO** - No seed data needed → Skip to Stage 2

**Commands to Run**:
```bash
# Check if seed file exists
ls database/seed/F0XX_*.sql

# Review seed file
cat database/seed/F0XX_seed.sql

# Test seed file (manually)
psql -d podforger_test < database/seed/F0XX_seed.sql

# Run again to test idempotency
psql -d podforger_test < database/seed/F0XX_seed.sql
```

**Checklist**:
- [ ] Seed SQL file exists: `database/seed/F0XX_seed.sql`
- [ ] Seed file has descriptive header comment
- [ ] Seed SQL uses idempotent pattern (ON CONFLICT DO UPDATE)
- [ ] Seed file tested and works
- [ ] Running seed file twice doesn't cause errors
- [ ] Seed file committed to git

**Critical Issues** (FAIL if any found):
- ❌ **Seed data required but file does not exist**
- ❌ **Seed file not idempotent (fails on second run)**

---

### Stage 1 Summary

**Database Changes Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Check If API Changes Were Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [ ] **YES** - API changes expected → Proceed with verification below
- [ ] **NO** - No API changes expected → Skip to Stage 3

---

### 2.2 Extract Backend Endpoints

**Commands to Run**:
```bash
# Find all backend API endpoints
cd backend
rg "@router\.(get|post|put|patch|delete)" --no-heading

# Get detailed endpoint info
rg "@router\.(get|post|put|patch|delete)\(" app/api/ -A 1
```

**Document All Endpoints**:
Create a table of all backend endpoints:

| Method | Backend URL | File Location |
|--------|-------------|---------------|
| POST | /api/v1/podcasts | app/api/v1/podcasts.py:45 |
| GET | /api/v1/podcasts/{id} | app/api/v1/podcasts.py:78 |

---

### 2.3 Extract Frontend API Calls

**Commands to Run**:
```bash
# Find all frontend API calls
cd frontend
rg "(fetch|axios)\(" --no-heading

# Get detailed API call info
rg "(fetch|axios)\(" -A 2 -B 2
```

**Document All Frontend API Calls**:
Create a table of all frontend API calls:

| Method | Frontend URL | File Location |
|--------|--------------|---------------|
| POST | /api/v1/podcasts | app/podcasts/create/page.tsx:34 |
| GET | /api/v1/podcasts/${id} | lib/api/podcasts.ts:12 |

---

### 2.4 Compare Backend vs Frontend URLs

**Create Comparison Table**:

| Backend URL | Frontend URL | Match? | Severity |
|-------------|--------------|--------|----------|
| /api/v1/podcasts | /api/v1/podcasts | ✅ YES | - |
| /api/v1/podcasts/{id} | /api/v1/podcasts/${id} | ✅ YES | - |
| /api/v1/admin/test | /admin/test | ❌ NO | 🔴 CRITICAL |

**Checklist**:
- [ ] All backend endpoints have matching frontend calls
- [ ] All frontend calls have matching backend endpoints
- [ ] URLs match exactly (no `/api/v1` vs `` mismatches)
- [ ] Path parameters consistent (`{id}` vs `${id}` is OK, different param names NOT OK)
- [ ] HTTP methods match (GET/POST/etc)

**Critical Issues** (FAIL if any found):
- ❌ **Frontend calls `/admin/test` but backend has `/api/v1/admin/test`**
- ❌ **Backend endpoint exists but no frontend call**
- ❌ **Frontend call exists but no backend endpoint**
- ❌ **HTTP method mismatch (frontend POST, backend GET)**

---

### 2.5 API Documentation Verification

**Commands to Run**:
```bash
# Check if api-design.md was updated
git diff docs/api-design.md

# Search for new endpoints in docs
rg "POST /api/v1/" docs/api-design.md
```

**Checklist**:
- [ ] `docs/api-design.md` has been modified (in git diff)
- [ ] All new endpoints documented in `docs/api-design.md`
- [ ] Endpoint documentation includes:
  - HTTP method and URL
  - Authentication requirements
  - Authorization requirements (roles/permissions)
  - Request schema with examples
  - Response schema with examples
  - Error responses
- [ ] Request/response schemas match actual implementation

**Critical Issues** (FAIL if any found):
- ❌ **New endpoint exists but NOT documented in `docs/api-design.md`**
- ❌ **Documentation doesn't match actual implementation**

---

### 2.6 Request/Response Schema Validation

**Manual Review**:
For each endpoint, compare:
1. Design doc specified schema (Section 3)
2. Backend Pydantic schema (actual implementation)
3. Frontend TypeScript types (actual implementation)
4. API documentation (docs/api-design.md)

**Checklist**:
- [ ] Backend Pydantic schemas match design doc
- [ ] Frontend TypeScript types match backend schemas
- [ ] docs/api-design.md examples match actual schemas
- [ ] Required vs optional fields consistent everywhere

**High Issues** (should fix):
- 🟠 **Backend schema doesn't match design doc**
- 🟠 **Frontend types don't match backend schema**
- 🟠 **API docs examples don't match actual schemas**

---

### Stage 2 Summary

**API Alignment Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for this feature
find backend/tests -name "*feature_name*.py"

# Count test cases
pytest --collect-only backend/tests/ | grep "test_"
```

**Checklist**:
- [ ] Test files exist for implemented code
- [ ] Unit tests exist (`backend/tests/unit/`)
- [ ] Integration tests exist (if applicable)
- [ ] Tests cover main functionality
- [ ] Tests cover error cases
- [ ] Tests cover edge cases

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for implemented code**
- ❌ **Tests only cover happy path, no error cases**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all tests
cd backend
pytest -v

# Check for skipped tests
pytest -v | grep "SKIPPED"

# Check for test failures
pytest -v | grep "FAILED"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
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
# Run coverage analysis
cd backend
pytest --cov=backend --cov-report=term-missing --cov-report=html

# Check overall coverage percentage
pytest --cov=backend --cov-report=term | grep "TOTAL"
```

**Checklist**:
- [ ] Overall test coverage ≥ 85%
- [ ] New code coverage ≥ 85%
- [ ] Critical paths covered (no untested critical code)
- [ ] Error handling covered (all exceptions tested)
- [ ] Edge cases covered

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Critical code paths not tested**

**Coverage Analysis**:
- Overall Coverage: XX%
- New Code Coverage: XX%
- Uncovered Lines: [List files with uncovered lines]

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names (`test_create_podcast_with_valid_data`)
- [ ] Tests cover happy path AND error cases
- [ ] Mocks used appropriately for external dependencies
- [ ] No hardcoded values (use fixtures or constants)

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
bandit -r app/ -f json -o bandit_report.json

# Show high/critical issues only
bandit -r app/ -ll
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
rg "f\".*SELECT|INSERT|UPDATE|DELETE" backend/app/

# Search for direct SQL execution
rg "execute\(f\"" backend/app/
```

**Checklist**:
- [ ] All queries use parameterized statements
- [ ] No string interpolation in SQL (`f"SELECT * FROM {table}"`)
- [ ] ORM used correctly (SQLAlchemy)
- [ ] No raw SQL execution without parameters

**Critical Issues** (FAIL if any found):
- ❌ **SQL injection vulnerability found**
- ❌ **String interpolation used in SQL queries**

---

### 4.3 XSS Prevention

**Manual Review**: Check user input handling

**Commands to Run**:
```bash
# Search for HTML rendering of user input
rg "innerHTML|dangerouslySetInnerHTML" frontend/

# Search for unsanitized output
rg "\.html\(" frontend/
```

**Checklist**:
- [ ] User input sanitized before rendering
- [ ] No `innerHTML` or `dangerouslySetInnerHTML` with user data
- [ ] React escapes output by default (using {})
- [ ] HTML tags removed from user input

**High Issues** (should fix):
- 🟠 **XSS vulnerability found**
- 🟠 **User input rendered without sanitization**

---

### 4.4 Authentication & Authorization

**Manual Review**: Check protected endpoints

**Commands to Run**:
```bash
# Search for authentication decorators
rg "@require_auth|Depends\(get_current_user\)" backend/app/api/

# Search for authorization checks
rg "require_tier|require_role" backend/app/api/
```

**Checklist**:
- [ ] Protected endpoints require authentication
- [ ] Endpoints check user permissions (authorization)
- [ ] No authentication bypass vulnerabilities
- [ ] JWT tokens validated correctly
- [ ] Sensitive operations require appropriate roles

**Critical Issues** (FAIL if any found):
- ❌ **Authentication bypass vulnerability**
- ❌ **Protected endpoint accessible without auth**

**High Issues** (should fix):
- 🟠 **Authorization check missing (any authenticated user can access admin endpoint)**

---

### 4.5 Secrets Management

**Commands to Run**:
```bash
# Search for hardcoded secrets
rg "(api_key|password|secret|token).*=.*['\"]" backend/ --iglob "!*.md"

# Check for committed secrets
git log --all --full-history -- "*.env"
```

**Checklist**:
- [ ] No hardcoded API keys
- [ ] No hardcoded passwords
- [ ] No hardcoded secret keys
- [ ] Secrets loaded from environment variables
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
ruff check app/

# Run MyPy type checker
mypy app/
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all functions

**Medium Issues** (can defer):
- 🟡 **Linting errors found**
- 🟡 **Type hints missing**

---

### 5.2 Code Structure

**Manual Review**: Examine code organization

**Checklist**:
- [ ] Code organized into logical modules
- [ ] Functions are small and focused (< 50 lines ideally)
- [ ] No code duplication
- [ ] Proper separation of concerns (API/Service/Model layers)
- [ ] Clear naming conventions followed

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

**Commands to Run**:
```bash
# Find database queries
rg "select\(|query\(" backend/app/ -A 3
```

**Checklist**:
- [ ] No N+1 queries (use joins or eager loading)
- [ ] Appropriate indexes defined in migration
- [ ] Pagination implemented for large result sets
- [ ] Complex queries use query.explain() for analysis

**High Issues** (should fix):
- 🟠 **N+1 query detected**
- 🟠 **Missing index on frequently queried column**

**Medium Issues** (can defer):
- 🟡 **Query could be optimized**
- 🟡 **Missing pagination on large dataset**

---

### 6.2 API Response Time

**Question**: Can you test API response times locally?

**If YES**:
```bash
# Use curl to measure response time
curl -w "@curl-format.txt" -o /dev/null -s "http://localhost:8000/api/v1/endpoint"

# curl-format.txt:
# time_total: %{time_total}\n
```

**Checklist**:
- [ ] API responses < 500ms (p95)
- [ ] Database queries < 100ms
- [ ] No obvious performance bottlenecks

**Medium Issues** (can defer):
- 🟡 **API response time > 1 second**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [ ] PASS  [ ] FAIL  [ ] N/A

**Stage 2: API Alignment**: [ ] PASS  [ ] FAIL  [ ] N/A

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

**File**: `docs/reports/F0XX-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Review summary (all stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Recommendations for next steps
- Verification commands used
- Test coverage results
- Security scan results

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
2. **Code is ready for merge** (pending human approval if needed)
3. **Feature can proceed to deployment**

---

**Review Prompt End**
