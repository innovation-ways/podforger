# Code Review Prompt: F080 - User Feedback & Communication System

**Feature ID**: F080
**Design Document**: `docs/design/DD-F080-Feedback-System.md`
**Target Agent**: Code Reviewer Agent
**Created**: 2025-12-06
**Workflow**: Workflow B - Phase 4 (Code Review)

---

## AI Development Strategy Context

This review follows the **AI Development Strategy** specialized agent prompts:
- **Primary Agent**: `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`
- **Contract-First**: Verify responses match OpenAPI schema
- **TDD Compliance**: Verify tests were written first with 85%+ coverage
- **Quality Gates**: All linting, type checking, security scans must pass

**Reference Documents**:
- Design Document: `docs/design/DD-F080-Feedback-System.md`
- OpenAPI Contract: Design Document Section 4.2
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow B: `docs/workflows/WORKFLOW_B_FAST_TRACK.md`

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the F080: User Feedback & Communication System implementation.

**Goal**: Verify the implementation matches the design document, follows quality standards, and is production-ready.

---

## Required Reading (Read These FIRST)

1. **Design Document**: `docs/design/DD-F080-Feedback-System.md`
2. **Backend Implementation Report**: `docs/reports/F080-backend-implementation-report.md`
3. **Frontend Implementation Report**: `docs/reports/F080-frontend-implementation-report.md`
4. **PodForger Guidelines**: `CLAUDE.md`

---

## Review Stages

### Stage 1: OpenAPI Contract Compliance (CRITICAL)

**Backend Response Validation**:

Check that all API responses match the OpenAPI schema in Design Document Section 4.2:

```bash
# Test POST /api/v1/feedback response
curl -X POST http://localhost:8000/api/v1/feedback \
  -H "Content-Type: application/json" \
  -d '{"feedbackType": "feedback", "email": "test@example.com", "message": "Test"}' | jq
```

**Expected Response Structure**:
```json
{
  "feedbackId": 1,
  "message": "Thank you for your feedback!"
}
```

**Checklist**:
- [ ] `feedbackId` (not `feedback_id`) - camelCase
- [ ] `feedbackType` (not `feedback_type`) - camelCase
- [ ] `createdDate` (not `created_date`) - camelCase
- [ ] `adminNotes` (not `admin_notes`) - camelCase for admin endpoints
- [ ] Nullable fields correctly return `null` not omitted
- [ ] Status values match: `new`, `in_review`, `responded`, `resolved`, `archived`, `spam`

**Severity**: CRITICAL - Must match exactly

---

### Stage 2: TDD Compliance (CRITICAL)

**Backend Tests**:
```bash
cd backend
pytest tests/unit/models/test_feedback_submission.py -v
pytest tests/unit/services/test_feedback_service.py -v
pytest tests/unit/services/test_feedback_rate_limiter.py -v
pytest tests/unit/schemas/test_feedback_schema.py -v
pytest tests/integration/api/test_feedback_api.py -v
pytest tests/integration/api/test_admin_feedback_api.py -v

# Coverage check
pytest --cov=app/models/feedback_submission --cov=app/services/feedback_service --cov=app/services/feedback_rate_limiter --cov=app/schemas/feedback --cov=app/api/v1/feedback --cov=app/api/admin_feedback --cov-report=term-missing
```

**Frontend Tests**:
```bash
cd frontend
npm run test -- --coverage
npm run test:e2e
```

**Checklist**:
- [ ] Backend test coverage >= 85%
- [ ] Frontend test coverage >= 85%
- [ ] All tests passing
- [ ] Tests exist for: model, schemas, rate limiter, service, API endpoints
- [ ] Frontend tests exist for: hook, components, E2E flows

**Severity**: CRITICAL - Must achieve 85%+ coverage

---

### Stage 3: Backend Implementation Review (HIGH)

**Model Review** (`backend/app/models/feedback_submission.py`):
- [ ] Follows pattern from `user_notification.py`
- [ ] `feedback_id` is SERIAL (not UUID)
- [ ] `feedback_type` is VARCHAR(50) (not enum)
- [ ] Type constants defined as class attributes
- [ ] `VALID_STATUSES` list defined
- [ ] `to_dict()` method implemented
- [ ] Relationship to User defined with back_populates

**Schema Review** (`backend/app/schemas/feedback.py`):
- [ ] Uses `serialization_alias` for camelCase output
- [ ] `ConfigDict(from_attributes=True, populate_by_name=True)`
- [ ] Email validation using `EmailStr`
- [ ] Message length constraints (min 1, max 10000)
- [ ] All schemas present: Create, Update, Read, DetailResponse, ListResponse

**Service Review** (`backend/app/services/feedback_service.py`):
- [ ] Async methods with proper type hints
- [ ] No N+1 queries
- [ ] Proper error handling
- [ ] Stats method returns counts by type and status

**Rate Limiter Review** (`backend/app/services/feedback_rate_limiter.py`):
- [ ] 5 submissions per hour limit
- [ ] Uses user_id for authenticated users
- [ ] Uses IP address for anonymous users
- [ ] Query uses proper index (ip_address, created_date)

**API Routes Review**:
- [ ] Public routes don't require auth for POST
- [ ] Public routes use `get_optional_current_user` dependency
- [ ] Admin routes use `get_current_admin_user` dependency
- [ ] Rate limiting returns 429 status code
- [ ] Validation errors return 400 status code

**Database Documentation**:
- [ ] `docs/db_datamodel.md` updated
- [ ] Table count updated (54 → 55)
- [ ] All fields, indexes, constraints documented

**Severity**: HIGH - Must follow patterns

---

### Stage 4: Frontend Implementation Review (HIGH)

**TypeScript Types** (`frontend/src/types/api/feedback.generated.ts`):
- [ ] All interfaces defined per Design Document Section 4.3
- [ ] `FeedbackStatus` type union matches backend statuses
- [ ] Nullable fields marked with `| null`

**Hook Review** (`frontend/lib/hooks/useFeedback.ts`):
- [ ] Uses TanStack Query `useMutation`
- [ ] Handles 429 rate limit error specifically
- [ ] Shows toast on success and error
- [ ] Invalidates relevant queries on success

**Component Review**:
- [ ] `FeedbackButton` accepts all required props (type, productInterest, buttonText, variant)
- [ ] `FeedbackForm` auto-fills email for authenticated users
- [ ] `FeedbackForm` disables email field for authenticated users
- [ ] Form fields vary correctly by feedback type
- [ ] Loading states during submission
- [ ] Error states displayed properly

**Admin Panel Review**:
- [ ] `FeedbackList` has filters (type, status, date range, email)
- [ ] `FeedbackShow` displays all detail fields
- [ ] `FeedbackEdit` allows status and admin_notes update
- [ ] Resource registered in `App.tsx`

**Dashboard Integration**:
- [ ] `FeedbackButton` added to dashboard navbar
- [ ] Button uses appropriate variant (ghost/icon)
- [ ] Accessible (has sr-only label)

**Severity**: HIGH - Must be complete

---

### Stage 5: Security Review (HIGH)

**Backend Security**:
```bash
cd backend
bandit -r app/api/v1/feedback.py app/api/admin_feedback.py app/services/feedback_service.py app/services/feedback_rate_limiter.py
```

**Checklist**:
- [ ] bandit scan clean (no HIGH or CRITICAL issues)
- [ ] Rate limiting prevents abuse
- [ ] Admin endpoints verify admin role
- [ ] No SQL injection (using SQLAlchemy ORM)
- [ ] Email list only accessible to admins
- [ ] IP addresses stored but not exposed to non-admins
- [ ] Input validation on all user inputs

**Frontend Security**:
- [ ] No XSS vulnerabilities (proper escaping)
- [ ] No sensitive data in client-side storage
- [ ] API errors don't leak sensitive info

**Severity**: HIGH - Security issues block merge

---

### Stage 6: Performance Review (MEDIUM)

**Database**:
- [ ] Indexes created for query performance
  - `idx_feedback_user_id` (partial, where user_id IS NOT NULL)
  - `idx_feedback_status`
  - `idx_feedback_type`
  - `idx_feedback_email`
  - `idx_feedback_created` (DESC)
  - `idx_feedback_rate_limit` (ip_address, created_date)
- [ ] No N+1 queries in list endpoints
- [ ] Pagination implemented (limit/offset)

**Frontend**:
- [ ] No unnecessary re-renders
- [ ] Form doesn't fetch on every keystroke
- [ ] Admin list uses pagination

**Severity**: MEDIUM - Optimize where needed

---

### Stage 7: Code Quality Review (MEDIUM)

**Backend**:
```bash
cd backend
ruff check app/models/feedback_submission.py app/schemas/feedback.py app/services/feedback_service.py app/services/feedback_rate_limiter.py app/api/v1/feedback.py app/api/admin_feedback.py
mypy app/models/feedback_submission.py app/schemas/feedback.py app/services/feedback_service.py app/services/feedback_rate_limiter.py app/api/v1/feedback.py app/api/admin_feedback.py
```

**Frontend**:
```bash
cd frontend
npm run lint
npm run type-check
```

**Checklist**:
- [ ] No linting errors (ruff)
- [ ] No type errors (mypy)
- [ ] No ESLint errors
- [ ] No TypeScript errors
- [ ] Docstrings on all public functions
- [ ] No TODO comments
- [ ] No commented-out code
- [ ] Consistent naming conventions

**Severity**: MEDIUM - Clean up before merge

---

## Decision Criteria

### PASS Criteria
- Zero CRITICAL issues
- Zero unresolved HIGH issues
- All tests passing with 85%+ coverage
- All quality checks passing (ruff, mypy, eslint, tsc)
- db_datamodel.md updated correctly

### FAIL Criteria (Must Fix Before Merge)
- Any CRITICAL issue
- Any unresolved HIGH issue
- Test coverage < 85%
- Linting or type errors
- Security vulnerabilities
- Missing db_datamodel.md update

---

## Review Output

Generate: `docs/reports/F080-code-review-report.md`

**Report Template**:
```markdown
# F080 Code Review Report

**Feature**: User Feedback & Communication System
**Reviewer**: Claude Code
**Date**: 2025-12-06
**Decision**: PASS / FAIL

---

## Summary

[Brief summary of review findings]

---

## Stage Results

### Stage 1: OpenAPI Contract Compliance
**Result**: PASS / FAIL
- [List findings]

### Stage 2: TDD Compliance
**Result**: PASS / FAIL
- Backend coverage: XX%
- Frontend coverage: XX%
- [List findings]

### Stage 3: Backend Implementation
**Result**: PASS / FAIL
- [List findings]

### Stage 4: Frontend Implementation
**Result**: PASS / FAIL
- [List findings]

### Stage 5: Security
**Result**: PASS / FAIL
- [List findings]

### Stage 6: Performance
**Result**: PASS / FAIL
- [List findings]

### Stage 7: Code Quality
**Result**: PASS / FAIL
- [List findings]

---

## Issues Found

| # | Severity | Stage | Description | Resolution |
|---|----------|-------|-------------|------------|
| 1 | CRITICAL | 1 | ... | Required |
| 2 | HIGH | 3 | ... | Required |
| 3 | MEDIUM | 6 | ... | Recommended |

---

## Verification Commands

```bash
# Backend
cd backend
pytest -v --cov
ruff check
mypy

# Frontend
cd frontend
npm run test -- --coverage
npm run test:e2e
npm run lint
npm run type-check
```

---

## Final Decision

**Decision**: PASS / FAIL

**Reason**: [Explain decision]

**Next Steps**:
- [If FAIL: List required fixes]
- [If PASS: Ready for human approval and merge]
```

---

## Post-Review Actions

### If PASS
1. Report generated at `docs/reports/F080-code-review-report.md`
2. Ready for human approval
3. Can proceed to merge

### If FAIL
1. Report generated with issues list
2. Launch Fixer Agent if needed
3. Re-review after fixes

---

## Success Criteria

The review is complete when:
- All 7 stages reviewed
- Report generated with clear PASS/FAIL decision
- All issues documented with severity
- Verification commands documented
- Next steps clearly stated
