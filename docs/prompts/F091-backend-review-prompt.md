# Code Review Prompt: F091 - Landing Page Enhancement (Backend)

**Feature ID**: F091
**Design Document**: `docs/design/DD-F091-Landing-Page-Enhancement.md`
**Implementation Report**: `docs/reports/F091-backend-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-12-18
**Workflow**: Workflow A - Phase 4 (Code Review)

---

## AI Development Strategy Context

This prompt follows the AI Development Strategy. For detailed agent behavior, reference:
- **Code Reviewer Agent**: `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`

**Key Review Areas**:
- Contract compliance verification
- OWASP Top 10 security checklist
- Performance review (N+1 queries, indexes)
- Test coverage enforcement (85%+)

---

## Mission

You are an **AI Code Reviewer Agent** reviewing the backend implementation of F091.

**Read These Documents Completely**:
1. Design Document: `docs/design/DD-F091-Landing-Page-Enhancement.md`
2. Implementation Report: `docs/reports/F091-backend-implementation-report.md`
3. AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`

---

## Review Stages

### Stage 1: Database Changes Verification (CRITICAL)

**Verify Migrations**:

```bash
# List recent migrations
ls -la backend/alembic/versions/ | grep f091

# Check migration for landing_page_eligible
cat backend/alembic/versions/*f091*landing*.py

# Check migration for tier constraint removal
cat backend/alembic/versions/*f091*tier*.py

# Test migrations
alembic upgrade head
alembic downgrade -2
alembic upgrade head
```

**Checklist**:
- [ ] Migration 1 exists: `add_landing_page_eligible`
- [ ] Migration 1 has proper `upgrade()` with column + index
- [ ] Migration 1 has proper `downgrade()` with drop index + column
- [ ] Migration 2 exists: `remove_tier_constraint`
- [ ] Migration 2 has proper `upgrade()` dropping constraint
- [ ] Migration 2 has proper `downgrade()` restoring constraint
- [ ] Both migrations tested successfully
- [ ] `docs/db_datamodel.md` updated with new column and index

**Critical Issues (FAIL if found)**:
- Migration file missing
- `downgrade()` is empty or just `pass`
- Migration doesn't match design document

---

### Stage 2: Model Updates Verification (CRITICAL)

**Verify Podcast Model**:

```bash
# Check podcast model
grep -A5 "landing_page_eligible" backend/app/models/podcast.py
```

**Checklist**:
- [ ] `landing_page_eligible` column added to Podcast model
- [ ] Type is `Boolean` with `default=False`
- [ ] Column is `nullable=False`

**Verify Billing Model**:

```bash
# Check if constraint removed
grep -n "valid_tier" backend/app/models/billing.py
```

**Checklist**:
- [ ] `CheckConstraint` for `valid_tier` removed
- [ ] No orphan references to old constraint

---

### Stage 3: API Implementation Verification (CRITICAL)

**Verify Endpoint**:

```bash
# Find the new endpoint
grep -A20 "landing-page" backend/app/api/v1/public_podcasts.py
```

**Checklist**:
- [ ] Endpoint exists at `/api/v1/public/podcasts/landing-page`
- [ ] Method is GET
- [ ] No authentication required
- [ ] Response model is `LandingPageResponse`
- [ ] Returns correct schema with podcasts and total

**Verify Schemas**:

```bash
# Check schemas
grep -A30 "LandingPagePodcast" backend/app/schemas/podcast.py
grep -A10 "LandingPageResponse" backend/app/schemas/podcast.py
```

**Checklist**:
- [ ] `LandingPagePodcast` schema exists
- [ ] `LandingPageEpisode` schema exists
- [ ] `LandingPageResponse` schema exists
- [ ] All required fields present

---

### Stage 4: Service Implementation Verification (HIGH)

**Verify Service Method**:

```bash
# Check service
grep -A30 "get_landing_page_podcasts" backend/app/services/public_podcast_service.py
```

**Checklist**:
- [ ] Service method exists
- [ ] Filters by `landing_page_eligible = TRUE`
- [ ] Filters by `is_public = TRUE`
- [ ] Filters by `status = 'active'`
- [ ] Gets latest completed episode per podcast
- [ ] Uses efficient query (JOIN not N+1)
- [ ] Limits results to 10

**Performance Check**:
- [ ] No N+1 queries
- [ ] Uses the partial index
- [ ] Query EXPLAIN reviewed

---

### Stage 5: TDD Compliance Verification (CRITICAL)

**Run Tests**:

```bash
# Run unit tests
pytest backend/tests/unit/api/test_public_podcasts_landing.py -v

# Run integration tests
pytest backend/tests/integration/api/test_public_podcasts_landing_api.py -v

# Check coverage
pytest --cov=backend --cov-report=term-missing
```

**Checklist**:
- [ ] Unit test file exists
- [ ] Integration test file exists
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] Tests cover:
  - [ ] Empty list case
  - [ ] Eligible podcasts returned
  - [ ] Ineligible podcasts excluded
  - [ ] Private podcasts excluded
  - [ ] Archived podcasts excluded
  - [ ] Latest episode only
  - [ ] Limit enforced

---

### Stage 6: Security Review (HIGH)

**Run Security Scan**:

```bash
bandit -r backend/app/api/v1/public_podcasts.py -ll
bandit -r backend/app/services/public_podcast_service.py -ll
```

**Checklist**:
- [ ] No CRITICAL issues
- [ ] No HIGH issues
- [ ] Uses parameterized queries (SQLAlchemy ORM)
- [ ] No SQL injection vulnerabilities
- [ ] No sensitive data exposed (user_id, etc.)

---

### Stage 7: Code Quality Review (MEDIUM)

**Run Linting**:

```bash
ruff check backend/app/api/v1/public_podcasts.py
ruff check backend/app/services/public_podcast_service.py
mypy backend/app/api/v1/public_podcasts.py
mypy backend/app/services/public_podcast_service.py
```

**Checklist**:
- [ ] No linting errors
- [ ] No type errors
- [ ] Docstrings present
- [ ] Code follows project conventions

---

## PASS/FAIL Criteria

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

---

## Output: Code Review Report

Generate report at: `docs/reports/F091-backend-code-review-report.md`

**Report Must Include**:
- Review summary (all stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Test coverage percentage
- Verification commands used
- Recommendations

---

**Review Prompt End**
