# Agent Launch Prompts: F080 - User Feedback & Communication System

**Feature ID**: F080
**Design Document**: `docs/design/DD-F080-Feedback-System.md`
**Created**: 2025-12-06
**Workflow**: Workflow B - Fast Track (6 phases)

---

## AI Development Strategy Context

This document provides ready-to-use prompts for launching AI agents following **Workflow B**.

**Reference Documents**:
- Design Document: `docs/design/DD-F080-Feedback-System.md`
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow B Specification: `docs/workflows/WORKFLOW_B_FAST_TRACK.md`

**Specialized Agent Prompts Used**:
- `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`
- `docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`
- `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`

---

## Workflow Summary

```
Phase 1: Design (COMPLETE - DD-F080 created)
Phase 2: Backend Implementation
Phase 3: Frontend Implementation
Phase 4: Code Review
Phase 5: Human Approval & Merge
```

---

## Agent 1: Backend Implementation Agent

### Purpose
Implement the backend API endpoints, model, service, and rate limiter for the feedback system.

### Prerequisites
- Design document reviewed: `docs/design/DD-F080-Feedback-System.md`
- Feature branch created: `feature/F080-feedback-system`

### Launch Prompt (Copy-Paste)

```
You are an AI Backend Implementation Agent implementing F080: User Feedback & Communication System for PodForger.

READ THESE DOCUMENTS COMPLETELY BEFORE CODING:
1. Design Document: docs/design/DD-F080-Feedback-System.md
2. Implementation Prompt: docs/prompts/F080-backend-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Database Schema: docs/db_datamodel.md
6. Pattern Reference: backend/app/models/user_notification.py

YOUR MISSION:
Implement the feedback submission system with:
- FeedbackSubmission model
- Pydantic schemas with camelCase serialization
- FeedbackService with CRUD operations
- FeedbackRateLimiter (5/hour per IP or user_id)
- Public API: POST /api/v1/feedback, GET /api/v1/feedback/my
- Admin API: GET/PATCH /api/v1/admin/feedback

CRITICAL REQUIREMENTS (AUTO-FAIL if missing):
✅ TDD: Write tests FIRST, implementation AFTER (RED-GREEN-REFACTOR)
✅ Test coverage >= 85%
✅ Response matches OpenAPI schema in Design Document Section 4.2
✅ CamelCase serialization (feedbackId, feedbackType, createdDate)
✅ Rate limiting: 5 submissions/hour per IP (anon) or user_id (auth)
✅ No linting errors (ruff check)
✅ No type errors (mypy)
✅ No security issues (bandit)
✅ db_datamodel.md updated in same commit as migration

FILES TO CREATE:
1. backend/alembic/versions/2025_12_06_1000_f080_feedback_submissions.py
2. backend/app/models/feedback_submission.py
3. backend/app/schemas/feedback.py
4. backend/app/services/feedback_service.py
5. backend/app/services/feedback_rate_limiter.py
6. backend/app/api/v1/feedback.py
7. backend/app/api/admin_feedback.py
8. backend/tests/unit/models/test_feedback_submission.py
9. backend/tests/unit/services/test_feedback_service.py
10. backend/tests/unit/services/test_feedback_rate_limiter.py
11. backend/tests/unit/schemas/test_feedback_schema.py
12. backend/tests/integration/api/test_feedback_api.py
13. backend/tests/integration/api/test_admin_feedback_api.py

FILES TO MODIFY:
1. backend/app/models/__init__.py - Export FeedbackSubmission
2. backend/app/models/user.py - Add feedback_submissions relationship
3. backend/app/api/v1/__init__.py - Register feedback router
4. backend/app/api/admin.py - Register admin feedback router
5. docs/db_datamodel.md - Add feedback_submissions table documentation

WORKFLOW:
1. Create feature branch: git checkout -b feature/F080-feedback-backend
2. Create Alembic migration
3. RED Phase: Write failing tests
4. GREEN Phase: Implement to pass tests
5. REFACTOR Phase: Clean up code
6. Update db_datamodel.md
7. Verify: pytest --cov, ruff check, mypy, bandit
8. Generate implementation report: docs/reports/F080-backend-implementation-report.md

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Use raw SQL queries
❌ Forget to update db_datamodel.md
❌ Create N+1 queries
❌ Use enum for feedback_type (must be free string)

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Working API endpoints at `/api/v1/feedback` and `/api/v1/admin/feedback`
- All tests passing with >= 85% coverage
- db_datamodel.md updated
- Implementation report generated

---

## Agent 2: Frontend Implementation Agent

### Purpose
Implement the frontend components, hooks, and admin panel integration for the feedback system.

### Prerequisites
- Backend implementation complete
- API endpoints working: `POST /api/v1/feedback`, `GET /api/v1/admin/feedback`

### Launch Prompt (Copy-Paste)

```
You are an AI Frontend Implementation Agent implementing F080: User Feedback & Communication System for PodForger.

READ THESE DOCUMENTS COMPLETELY BEFORE CODING:
1. Design Document: docs/design/DD-F080-Feedback-System.md
2. Implementation Prompt: docs/prompts/F080-frontend-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Admin Pattern Reference: frontend/src/admin/resources/users/UserList.tsx

YOUR MISSION:
Implement the feedback UI components and admin panel:
- TypeScript types for feedback API
- useFeedback hook with TanStack Query
- FeedbackButton component (reusable, can be placed anywhere)
- FeedbackForm with fields varying by type
- FeedbackModal for dialog presentation
- React Admin integration (FeedbackList, FeedbackShow, FeedbackEdit)
- Add FeedbackButton to dashboard navbar

CRITICAL REQUIREMENTS (AUTO-FAIL if missing):
✅ TDD: Write tests FIRST (RED-GREEN-REFACTOR)
✅ Test coverage >= 85%
✅ FeedbackButton component is reusable with props
✅ Email auto-filled for authenticated users
✅ Form fields vary by feedback type
✅ Admin panel with filters (type, status, date range)
✅ E2E tests for submit flow
✅ No TypeScript errors
✅ No ESLint errors

FILES TO CREATE:
1. frontend/src/types/api/feedback.generated.ts
2. frontend/lib/api/feedback.ts
3. frontend/lib/hooks/useFeedback.ts
4. frontend/components/feedback/FeedbackButton.tsx
5. frontend/components/feedback/FeedbackForm.tsx
6. frontend/components/feedback/FeedbackModal.tsx
7. frontend/components/feedback/index.ts
8. frontend/src/admin/resources/feedback/FeedbackList.tsx
9. frontend/src/admin/resources/feedback/FeedbackShow.tsx
10. frontend/src/admin/resources/feedback/FeedbackEdit.tsx
11. frontend/src/admin/resources/feedback/index.ts
12. frontend/tests/unit/components/feedback/FeedbackButton.test.tsx
13. frontend/tests/unit/components/feedback/FeedbackForm.test.tsx
14. frontend/tests/unit/hooks/useFeedback.test.ts
15. frontend/tests/e2e/specs/feedback.spec.ts

FILES TO MODIFY:
1. frontend/src/admin/App.tsx - Add feedback resource
2. Dashboard layout component - Add FeedbackButton to navbar

WORKFLOW:
1. Create feature branch: git checkout -b feature/F080-feedback-frontend
2. Create TypeScript types
3. Create API client and hook (with tests)
4. Create components (with tests)
5. Create admin panel integration
6. Add FeedbackButton to dashboard
7. Create E2E tests
8. Verify: npm run test, npm run test:e2e, npm run type-check, npm run lint
9. Generate implementation report: docs/reports/F080-frontend-implementation-report.md

FEEDBACKBUTTON COMPONENT USAGE:
```tsx
// Dashboard navbar - icon only
<FeedbackButton variant="ghost" size="icon">
  <MessageSquare className="h-5 w-5" />
</FeedbackButton>

// Pricing page - waitlist for Creator tier
<FeedbackButton
  type="waitlist"
  productInterest="creator_tier"
  buttonText="Notify me when available"
  variant="outline"
/>

// Footer - contact
<FeedbackButton type="contact" buttonText="Get in Touch" />
```

FORM FIELDS BY TYPE:
- feedback: email (auto-fill), message
- newsletter: email (auto-fill), consent checkbox
- waitlist: email (auto-fill), message (optional), hidden productInterest
- contact: email (auto-fill), subject, message
- issue: email (auto-fill), subject, message

DO NOT:
❌ Skip tests
❌ Skip loading/error states
❌ Leave TODO comments
❌ Hardcode email for authenticated users
❌ Forget to handle rate limit errors (429)

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Working FeedbackButton component
- Admin panel integration
- All tests passing with >= 85% coverage
- E2E tests passing
- Implementation report generated

---

## Agent 3: Code Reviewer Agent

### Purpose
Review the complete implementation against design document and quality standards.

### Prerequisites
- Backend implementation complete
- Frontend implementation complete
- All tests passing

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F080: User Feedback & Communication System for PodForger.

READ THESE DOCUMENTS:
1. Design Document: docs/design/DD-F080-Feedback-System.md
2. Review Prompt: docs/prompts/F080-review-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. Backend Implementation Report: docs/reports/F080-backend-implementation-report.md
5. Frontend Implementation Report: docs/reports/F080-frontend-implementation-report.md

YOUR MISSION:
Review the implementation against the design document and quality standards.

REVIEW CHECKLIST:

Stage 1: OpenAPI Contract Compliance (CRITICAL)
- [ ] Response structure matches schema in DD Section 4.2
- [ ] Field naming uses camelCase (feedbackId, feedbackType, createdDate)
- [ ] Nullable fields marked correctly
- [ ] Status values match: new, in_review, responded, resolved, archived, spam

Stage 2: TDD Compliance (CRITICAL)
- [ ] Backend tests: pytest -v --cov (>= 85%)
- [ ] Frontend tests: npm run test --coverage (>= 85%)
- [ ] E2E tests passing

Stage 3: Backend Review (HIGH)
- [ ] Model follows pattern from user_notification.py
- [ ] Schemas use serialization_alias for camelCase
- [ ] Rate limiter works correctly (5/hour per IP or user_id)
- [ ] Admin endpoints check admin role
- [ ] db_datamodel.md updated correctly

Stage 4: Frontend Review (HIGH)
- [ ] FeedbackButton component is reusable
- [ ] Email auto-filled for authenticated users
- [ ] Form fields vary by feedback type
- [ ] 429 rate limit error handled
- [ ] Admin panel has filters and bulk actions

Stage 5: Security Review (HIGH)
- [ ] bandit scan clean
- [ ] Rate limiting prevents abuse
- [ ] Admin-only access to email list
- [ ] No XSS vulnerabilities

Stage 6: Performance Review (MEDIUM)
- [ ] Indexes created for query performance
- [ ] No N+1 queries
- [ ] Pagination implemented

DECISION:
- PASS: Zero CRITICAL + Zero HIGH issues
- FAIL: Any CRITICAL or unresolved HIGH issues

OUTPUT:
Generate: docs/reports/F080-code-review-report.md with:
1. Review results for each stage
2. Issues found with severity
3. Overall decision (PASS/FAIL)
4. Recommendations
```

### Expected Output
- Code review report at `docs/reports/F080-code-review-report.md`
- Clear PASS/FAIL decision
- List of any issues found

---

## Execution Sequence

1. **Backend Agent** → Create feature branch, implement backend, generate report
2. **Frontend Agent** → Verify backend working, implement frontend, generate report
3. **Review Agent** → Review both implementations, generate review report
4. **Human Approval** → Review reports, approve and merge

---

## Success Criteria

The feature is complete when:
- [ ] All backend tests passing (85%+ coverage)
- [ ] All frontend tests passing (85%+ coverage)
- [ ] E2E tests passing
- [ ] Code review PASS
- [ ] db_datamodel.md updated
- [ ] Feature branch merged to main
