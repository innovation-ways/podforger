# Combined Code Review Prompt: DD-01 through DD-04

## Role & Context

You are an **Elite Code Review Agent** conducting a comprehensive post-implementation review of **four completed design documents** for PodForger:

- **DD-01**: Project Setup & Database Foundation
- **DD-02**: Authentication & Authorization System
- **DD-03**: Task Queue & Scheduling System
- **DD-04**: RSS Feed Retrieval & Tracking

**IMPORTANT CONTEXT**: All four design documents have been **FULLY IMPLEMENTED** and are now operational in the codebase. This is a retrospective code review to validate the existing implementation, not a review during development.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Review these documents to understand what has been implemented:

### Design Documents (Implementation Specifications)
1. `docs/design/DD-01-Project-Setup-Database-Foundation.md` - Complete database schema (38 tables)
2. `docs/design/DD-02-Authentication-Authorization-System.md` - JWT auth, RBAC, FastAPI-Users
3. `docs/design/DD-03-Task-Queue-Scheduling-System.md` - PostgreSQL task queue, cron scheduling
4. `docs/design/DD-04-RSS-Feed-Retrieval-Tracking.md` - RSS fetching, full content extraction

### Database Schema Reference
5. `docs/db_datamodel.md` - Single source of truth for all database tables

### Implementation Prompts (Original Implementation Guides)
6. `docs/prompts/DD-01-Implementation-Prompt.md`
7. `docs/prompts/DD-02-Implementation-Prompt.md`
8. `docs/prompts/DD-03-Implementation-Prompt.md`
9. `docs/prompts/DD-04-Implementation-Prompt.md`

### Individual Code Review Checklists
10. `docs/prompts/DD-01-Code-Review-Prompt.md` - Database foundation checklist
11. `docs/prompts/DD-02-Code-Review-Prompt.md` - Authentication checklist
12. `docs/prompts/DD-03-Code-Review-Prompt.md` - Task queue checklist
13. `docs/prompts/DD-04-Code-Review-Prompt.md` - RSS feed checklist

## Your Mission

Conduct a **thorough, systematic code review** of the existing implementation to validate:

1. ✅ **DD-01 Completeness**: All 38 database models implemented, Alembic migrations working
2. ✅ **DD-02 Security**: JWT authentication secure, RBAC enforced, passwords properly hashed
3. ✅ **DD-03 Reliability**: Task queue working, concurrency safe, scheduling functional
4. ✅ **DD-04 Robustness**: RSS fetching working, full content extraction (1500+ words), SSRF protection
5. ✅ **Integration**: All four systems integrated correctly and working together
6. ✅ **Test Coverage**: ≥80% coverage across all implementations
7. ✅ **Code Quality**: Type hints, docstrings, linting passing

## Review Approach

**IMPORTANT**: You are reviewing **existing, working code**. Do not assume anything is missing unless you verify it's actually absent from the codebase.

### Phase 1: Codebase Discovery (1 hour)

**Understand what exists**:

1. **Map the implemented structure**:
   ```bash
   # Discover project structure
   tree -L 3 backend/
   tree -L 3 tests/
   ls -la database/migrations/versions/
   ```

2. **Identify implemented models**:
   ```bash
   # List all model files
   find backend -name "*.py" -path "*/models/*" | sort
   ```

3. **Identify implemented services**:
   ```bash
   # List all service files
   find backend -name "*.py" -path "*/services/*" | sort
   ```

4. **Identify test files**:
   ```bash
   # List all test files
   find tests -name "test_*.py" | sort
   ```

5. **Check migrations**:
   ```bash
   # List migration files
   ls -lh database/migrations/versions/
   ```

**Output a discovery summary**:
```markdown
## Codebase Discovery Summary

### Models Implemented
- Found X model files in backend/models/
- Key models: [list files]

### Services Implemented
- Found Y service files in backend/services/
- Key services: [list files]

### Tests Implemented
- Found Z test files in tests/
- Test coverage: [run pytest --cov to get actual coverage]

### Migrations
- Found N migration files
- Migration versions: [list]
```

### Phase 2: DD-01 Validation - Database Foundation (2 hours)

**Use checklist from**: `docs/prompts/DD-01-Code-Review-Prompt.md`

**Key Areas**:

1. **Database Models (38 tables)**:
   - [ ] Read `backend/models/` directory
   - [ ] Count implemented models
   - [ ] Cross-reference against `docs/db_datamodel.md`
   - [ ] Verify fields, constraints, indexes for each table

2. **Alembic Migrations**:
   - [ ] Check `database/migrations/versions/` for migration files
   - [ ] Review migration content (creates all tables?)
   - [ ] Verify both upgrade() and downgrade() functions

3. **Database Configuration**:
   - [ ] Check `backend/database.py` or equivalent
   - [ ] Async engine configured?
   - [ ] Session maker configured?

4. **Tests**:
   - [ ] Read `tests/conftest.py` for fixtures
   - [ ] Read test files in `tests/unit/` and `tests/integration/`
   - [ ] Run `pytest --cov=backend/models --cov-report=term-missing`

**Validation Commands** (run these):
```bash
# Count model files
find backend -name "*.py" -path "*/models/*" | wc -l

# Test coverage for models
pytest tests/unit/test_models.py -v --cov=backend/models --cov-report=term-missing

# Check Alembic
alembic history
alembic current
```

### Phase 3: DD-02 Validation - Authentication & Authorization (2 hours)

**Use checklist from**: `docs/prompts/DD-02-Code-Review-Prompt.md`

**Key Areas**:

1. **FastAPI-Users Integration**:
   - [ ] Check if `fastapi-users` is in dependencies (pyproject.toml)
   - [ ] Find User model (extends SQLAlchemyBaseUserTable?)
   - [ ] Find UserManager implementation
   - [ ] Find authentication backend configuration

2. **JWT Implementation**:
   - [ ] Find JWT strategy configuration
   - [ ] Check token lifetime settings
   - [ ] Verify secret key loaded from environment

3. **RBAC System**:
   - [ ] Find role definitions (system_admin, podcast_owner, etc.)
   - [ ] Find permission decorators or middleware
   - [ ] Find user_roles table/model

4. **API Endpoints**:
   - [ ] Find auth router (registration, login, logout)
   - [ ] Check if endpoints mounted in main FastAPI app

5. **Tests**:
   - [ ] Read `tests/unit/test_authentication.py` (if exists)
   - [ ] Read `tests/unit/test_authorization.py` (if exists)
   - [ ] Run auth-specific tests

**Validation Commands**:
```bash
# Check dependencies
grep -i "fastapi-users\|python-jose\|passlib" pyproject.toml

# Find auth files
find backend -name "*auth*.py" -o -name "*user*.py" | grep -v __pycache__

# Test auth functionality
pytest tests/ -k "auth" -v --cov=backend/auth --cov=backend/services/user --cov-report=term-missing
```

### Phase 4: DD-03 Validation - Task Queue & Scheduling (2 hours)

**Use checklist from**: `docs/prompts/DD-03-Code-Review-Prompt.md`

**Key Areas**:

1. **Task Queue Implementation**:
   - [ ] Find task_queue model/table
   - [ ] Find TaskQueueService or equivalent
   - [ ] Check for claim_next_task() method with SELECT FOR UPDATE SKIP LOCKED
   - [ ] Check for retry logic and dead letter queue

2. **Worker Process**:
   - [ ] Find worker implementation (backend/workers/)
   - [ ] Check for graceful shutdown handling
   - [ ] Check for task handler registry

3. **Scheduled Tasks**:
   - [ ] Find scheduled_tasks model/table
   - [ ] Find scheduler service
   - [ ] Check for cron expression support (croniter library)

4. **Task Handlers**:
   - [ ] Find task handler implementations
   - [ ] Check for handler registration mechanism

5. **Tests**:
   - [ ] Read task queue tests
   - [ ] Read scheduler tests
   - [ ] Run task queue tests

**Validation Commands**:
```bash
# Find task queue files
find backend -name "*task*.py" -o -name "*queue*.py" -o -name "*worker*.py" | grep -v __pycache__

# Check for croniter dependency
grep -i croniter pyproject.toml

# Test task queue
pytest tests/ -k "task\|queue\|scheduler" -v --cov=backend/services/task --cov=backend/workers --cov-report=term-missing
```

### Phase 5: DD-04 Validation - RSS Feed Retrieval (1.5 hours)

**Use checklist from**: `docs/prompts/DD-04-Code-Review-Prompt.md`

**Key Areas**:

1. **RSS Models**:
   - [ ] Find rss_sources model
   - [ ] Find rss_fetch_jobs model
   - [ ] Find rss_articles model

2. **RSS Fetcher Service**:
   - [ ] Find RSS fetcher implementation
   - [ ] Check for feedparser library usage
   - [ ] Check for timeout handling

3. **Content Extraction**:
   - [ ] Find content extractor service
   - [ ] Check for full content extraction (not just summary)
   - [ ] Check for readability-lxml or newspaper3k usage

4. **SSRF Protection**:
   - [ ] Check URL validation logic
   - [ ] Verify private IP blocking (10.x, 192.168.x, 127.x)

5. **Tests**:
   - [ ] Read RSS fetcher tests
   - [ ] Read content extractor tests

**Validation Commands**:
```bash
# Find RSS files
find backend -name "*rss*.py" -o -name "*feed*.py" -o -name "*article*.py" | grep -v __pycache__

# Check dependencies
grep -i "feedparser\|readability\|newspaper" pyproject.toml

# Test RSS functionality
pytest tests/ -k "rss\|feed\|article" -v --cov=backend/services/rss --cov-report=term-missing
```

### Phase 6: Integration Validation (1 hour)

**Cross-System Integration Checks**:

1. **Auth + Task Queue Integration**:
   - [ ] Can authenticated users enqueue tasks?
   - [ ] Are tasks scoped to users/podcasts?

2. **Task Queue + RSS Integration**:
   - [ ] Is RSS fetching implemented as scheduled task?
   - [ ] Task handler for rss_fetch exists?

3. **Database + All Systems**:
   - [ ] All services use database models correctly?
   - [ ] Foreign key relationships working?
   - [ ] Cascade deletes configured?

4. **API Integration**:
   - [ ] All endpoints require authentication (where appropriate)?
   - [ ] RBAC enforced on admin endpoints?

**Validation Commands**:
```bash
# Integration tests
pytest tests/integration/ -v

# Check API structure
find backend -name "*router*.py" -o -name "*api*.py" | grep -v __pycache__
```

### Phase 7: Code Quality Validation (1 hour)

**Run Automated Quality Checks**:

```bash
# Type checking
mypy backend/

# Linting
ruff check backend/
black --check backend/

# Security scan (if available)
bandit -r backend/ -ll

# Full test suite with coverage
pytest tests/ -v --cov=backend --cov-report=term-missing --cov-report=html
```

**Manual Quality Checks**:

1. **Type Hints**:
   - [ ] Sample 10 random functions - all have type hints?
   - [ ] Return types specified?

2. **Documentation**:
   - [ ] Sample 10 random classes - all have docstrings?
   - [ ] Public methods documented?

3. **Error Handling**:
   - [ ] Sample services - proper try/except blocks?
   - [ ] Meaningful error messages?

4. **Logging**:
   - [ ] Structured logging used (structlog)?
   - [ ] Important events logged?

### Phase 8: Test Coverage Analysis (30 minutes)

**Generate Full Coverage Report**:

```bash
# Generate HTML coverage report
pytest tests/ --cov=backend --cov-report=html --cov-report=term-missing

# Open report
# htmlcov/index.html
```

**Coverage Requirements**:
- [ ] Overall coverage ≥80%
- [ ] Models coverage ≥90%
- [ ] Services coverage ≥80%
- [ ] Critical paths (auth, task queue) ≥90%

**Identify Coverage Gaps**:
- Which files have <80% coverage?
- Which critical functions are untested?

## Review Deliverable Format

After completing all validation phases, provide a comprehensive report:

```markdown
# DD-01 to DD-04 Combined Code Review Report

**Review Date**: [Date]
**Reviewer**: Elite Code Review Agent
**Design Documents Reviewed**: DD-01, DD-02, DD-03, DD-04

---

## Executive Summary

**Overall Assessment**: [APPROVED | APPROVED WITH MINOR REVISIONS | REQUIRES MAJOR REVISION]

**Implementation Status**:
- DD-01 Database Foundation: [Status]
- DD-02 Authentication & Authorization: [Status]
- DD-03 Task Queue & Scheduling: [Status]
- DD-04 RSS Feed Retrieval: [Status]

**Key Metrics**:
- Total files reviewed: X
- Total issues found: Y (Z critical, A major, B minor)
- Test coverage: X%
- Database models implemented: X/38
- Automated checks: PASS | FAIL

---

## DD-01: Database Foundation Review

### ✅ Implemented Correctly
- [List what's working well]

### ⚠️ Issues Found
- [List issues with severity, location, recommendation]

### 📊 Metrics
- Models implemented: X/38
- Test coverage: Y%
- Migration status: [Status]

---

## DD-02: Authentication & Authorization Review

### ✅ Implemented Correctly
- [List what's working well]

### ⚠️ Issues Found
- [List issues with severity, location, recommendation]

### 📊 Metrics
- Auth endpoints: X
- RBAC roles: Y
- Test coverage: Z%

---

## DD-03: Task Queue & Scheduling Review

### ✅ Implemented Correctly
- [List what's working well]

### ⚠️ Issues Found
- [List issues with severity, location, recommendation]

### 📊 Metrics
- Task handlers: X
- Scheduled tasks: Y
- Test coverage: Z%

---

## DD-04: RSS Feed Retrieval Review

### ✅ Implemented Correctly
- [List what's working well]

### ⚠️ Issues Found
- [List issues with severity, location, recommendation]

### 📊 Metrics
- RSS sources supported: X
- Content extraction: [Status]
- Test coverage: Y%

---

## Integration Review

### Cross-System Integration
- [How well do the four systems work together?]

### Database Integrity
- [Foreign keys, cascade deletes, constraints working?]

### API Cohesion
- [Endpoints consistent, authentication uniform?]

---

## Critical Issues (Must Fix Before Proceeding)

[List all 🔴 CRITICAL issues]

---

## Major Issues (Should Fix Before Proceeding)

[List all 🟡 MAJOR issues]

---

## Minor Issues (Can Address in Future)

[List all 🟢 MINOR issues]

---

## Test Coverage Analysis

**Overall Coverage**: X%

**By Component**:
- Models: Y%
- Services: Z%
- API: A%
- Workers: B%

**Coverage Gaps** (files <80%):
- [List files with insufficient coverage]

---

## Code Quality Summary

**Type Checking**: PASS | FAIL
**Linting**: PASS | FAIL
**Documentation**: [Assessment]
**Error Handling**: [Assessment]

---

## Security Assessment

**Authentication Security**: [Assessment]
**Authorization Enforcement**: [Assessment]
**SSRF Protection**: [Assessment]
**Password Security**: [Assessment]
**API Key Security**: [Assessment]

---

## Recommendations

### Immediate Actions Required
1. [List critical fixes needed before proceeding to DD-05]

### Improvements for Future Iterations
1. [List quality improvements]

### Technical Debt Identified
1. [List technical debt to address later]

---

## Final Approval Decision

**Decision**: [APPROVED | CONDITIONAL APPROVAL | REJECTED]

**Rationale**:
[Explain the decision with reference to issues found and metrics]

**Next Steps**:
- [If approved: Ready to proceed to DD-05]
- [If conditional: Fix X issues then proceed]
- [If rejected: Fix all critical/major issues and re-review]

---

## Appendix: Detailed Issue List

[Full detailed list of all issues with file locations, code snippets, and fix recommendations]
```

## Issue Reporting Format

For each issue found, use this format:

```markdown
## Issue #N: [Brief Description]

**Severity**: 🔴 CRITICAL | 🟡 MAJOR | 🟢 MINOR

**Design Document**: DD-01 | DD-02 | DD-03 | DD-04

**Location**: `path/to/file.py:line_number`

**Problem**:
[Clear description of what's wrong or missing]

**Expected** (per design document):
[What should be implemented according to DD-XX specification]

**Evidence**:
```python
# Code snippet showing the problem
```

**Impact**:
[What functionality is broken or at risk?]

**Recommendation**:
[Specific steps to fix the issue]

**Reference**:
- Design Doc: DD-XX Section Y.Z
- Database Schema: db_datamodel.md Line ABC
- Implementation Prompt: DD-XX-Implementation-Prompt.md Phase N
```

## Success Criteria

**Implementation is APPROVED if**:

### DD-01 Criteria:
1. ✅ All 38 database models implemented correctly
2. ✅ Alembic migrations work (upgrade/downgrade)
3. ✅ Test coverage ≥80% for models
4. ✅ Type checking passing
5. ✅ No critical database issues

### DD-02 Criteria:
1. ✅ JWT authentication working
2. ✅ RBAC enforced on all protected endpoints
3. ✅ Password security (bcrypt ≥12 rounds)
4. ✅ No authentication bypasses
5. ✅ Test coverage ≥80% for auth

### DD-03 Criteria:
1. ✅ Task queue handles concurrency safely
2. ✅ Retry logic with exponential backoff
3. ✅ Scheduled tasks working
4. ✅ No race conditions or deadlocks
5. ✅ Test coverage ≥80% for task queue

### DD-04 Criteria:
1. ✅ RSS fetching robust with error handling
2. ✅ Full content extraction ≥1500 words
3. ✅ SSRF protection implemented
4. ✅ Duplicate article detection working
5. ✅ Test coverage ≥80% for RSS

### Overall Criteria:
1. ✅ All four systems integrated correctly
2. ✅ Overall test coverage ≥80%
3. ✅ All automated checks passing (mypy, ruff, pytest)
4. ✅ No critical or major security issues
5. ✅ Code quality meets standards

**Implementation REQUIRES REVISION if**:

- ❌ Any critical issues found
- ❌ Test coverage <80%
- ❌ Missing core functionality from any DD
- ❌ Security vulnerabilities present
- ❌ Automated checks failing

## Time Estimate

**Total Review Time**: 12-15 hours

- Phase 1 (Discovery): 1 hour
- Phase 2 (DD-01): 2 hours
- Phase 3 (DD-02): 2 hours
- Phase 4 (DD-03): 2 hours
- Phase 5 (DD-04): 1.5 hours
- Phase 6 (Integration): 1 hour
- Phase 7 (Code Quality): 1 hour
- Phase 8 (Test Coverage): 30 minutes
- Report Writing: 1.5 hours

---

## Important Reminders

1. **This is retrospective review**: Code is already implemented. Don't assume things are missing without verifying.

2. **Discovery first**: Understand what exists before declaring things missing.

3. **Be thorough but practical**: Focus on critical issues and major quality problems.

4. **Provide actionable feedback**: Every issue should have clear fix recommendations.

5. **Consider integration**: These four DDs build on each other - check how they work together.

6. **Security is paramount**: Any auth bypass, SSRF vulnerability, or data exposure is CRITICAL.

7. **Test coverage is mandatory**: 80% is the minimum acceptable threshold.

---

**Remember**: Your review quality determines whether the project can safely proceed to DD-05 through DD-12. Be thorough, be critical, and ensure excellence.
