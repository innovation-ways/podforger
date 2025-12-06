# F084 Agent Launch Prompts

## Feature Overview

**Feature ID**: F084
**Feature Name**: A La Carte Minute Packages
**Workflow**: A (Full Pipeline)

**Summary**: Replace hardcoded minute pricing with database-driven packages and integrate Stripe Checkout for a la carte purchases. Remove redundant payment method storage (use Stripe Portal instead).

---

## Documents Created

| Document | Location | Purpose |
|----------|----------|---------|
| Design Document | `docs/design/DD-F084-Minute-Packages.md` | Full technical specification |
| Backend Prompt | `docs/prompts/F084-backend-implementation-prompt.md` | Backend implementation guide |
| Frontend Prompt | `docs/prompts/F084-frontend-implementation-prompt.md` | Frontend implementation guide |
| Review Prompt | `docs/prompts/F084-review-prompt.md` | Code review checklist |
| Agent Launch | `docs/prompts/F084-agent-launch.md` | This file |

---

## Agent Sequence

### Phase 1: Backend Implementation

```
You are implementing the backend for F084: A La Carte Minute Packages.

Read the following documents before starting:
1. docs/design/DD-F084-Minute-Packages.md (Design specification)
2. docs/prompts/F084-backend-implementation-prompt.md (Implementation guide)

Follow TDD strictly (RED-GREEN-REFACTOR):
1. Write failing tests first
2. Implement minimum code to pass
3. Refactor as needed

Implementation order:
1. Create Alembic migration for minute_packages table
2. Create MinutePackage model (with unit tests)
3. Create MinutePackageService (with unit tests)
4. Add Pydantic schemas
5. Implement API endpoints (with integration tests)
6. Update webhook handler
7. Remove deprecated endpoints
8. Update documentation

When complete, generate report at:
docs/reports/F084-backend-implementation-report.md

Expected coverage: >= 85%
```

---

### Phase 2: Frontend Implementation

```
You are implementing the frontend for F084: A La Carte Minute Packages.

Read the following documents before starting:
1. docs/design/DD-F084-Minute-Packages.md (Design specification)
2. docs/prompts/F084-frontend-implementation-prompt.md (Implementation guide)

Prerequisites:
- Backend implementation complete (Phase 1)
- Backend running locally (npm run dev:backend)

Follow TDD strictly (RED-GREEN-REFACTOR):
1. Write failing tests first
2. Implement minimum code to pass
3. Refactor as needed

Implementation order:
1. Add TypeScript types to billing.ts
2. Add API client methods to billing.ts
3. Create PackageCard component (with unit tests)
4. Create PackageSelector component (with unit tests)
5. Update billing page
6. Add E2E tests

When complete, generate report at:
docs/reports/F084-frontend-implementation-report.md

Expected test pass rate: 100%
```

---

### Phase 3: Code Review

```
You are reviewing the F084 implementation: A La Carte Minute Packages.

Read the following documents before reviewing:
1. docs/design/DD-F084-Minute-Packages.md (Design specification)
2. docs/prompts/F084-review-prompt.md (Review checklist)
3. docs/reports/F084-backend-implementation-report.md (Backend report)
4. docs/reports/F084-frontend-implementation-report.md (Frontend report)

Review all files listed in the review prompt.

Verify:
1. Database migration correct and complete
2. API endpoints match specification
3. Frontend components match design
4. Test coverage >= 85%
5. Security requirements met
6. Documentation updated

Generate review report at:
docs/reports/F084-code-review-report.md

Use severity levels: CRITICAL, HIGH, MEDIUM, LOW
Decision: PASS if zero CRITICAL and zero unresolved HIGH issues
```

---

### Phase 4: Fix Issues (If Review FAILS)

```
You are fixing issues from the F084 code review.

Read the following documents:
1. docs/reports/F084-code-review-report.md (Review findings)
2. docs/design/DD-F084-Minute-Packages.md (Original specification)

Fix all CRITICAL and HIGH issues identified in the review.
Maintain test coverage >= 85%.

After fixing, request a new code review (return to Phase 3).
```

---

## Quick Launch Commands

### Backend Agent

Copy and paste this to launch:

```
I need you to implement the backend for F084: A La Carte Minute Packages.

Please read these documents first:
- docs/design/DD-F084-Minute-Packages.md
- docs/prompts/F084-backend-implementation-prompt.md

Follow TDD strictly. Create the implementation report when done.
```

### Frontend Agent

Copy and paste this to launch:

```
I need you to implement the frontend for F084: A La Carte Minute Packages.

Please read these documents first:
- docs/design/DD-F084-Minute-Packages.md
- docs/prompts/F084-frontend-implementation-prompt.md

Follow TDD strictly. Create the implementation report when done.
```

### Review Agent

Copy and paste this to launch:

```
I need you to review the F084 implementation: A La Carte Minute Packages.

Please read these documents first:
- docs/design/DD-F084-Minute-Packages.md
- docs/prompts/F084-review-prompt.md

Generate the code review report with PASS/FAIL decision.
```

### Fix Agent

Copy and paste this to launch:

```
I need you to fix issues from the F084 code review.

Please read:
- docs/reports/F084-code-review-report.md

Fix all CRITICAL and HIGH issues, then request re-review.
```

---

## Verification Commands

### Backend Verification

```bash
cd backend

# Apply migration
alembic upgrade head

# Run unit tests
pytest tests/unit/models/test_minute_package.py -v
pytest tests/unit/services/test_minute_package_service.py -v

# Run integration tests
pytest tests/integration/api/test_billing_packages_api.py -v

# Coverage
pytest tests/ -k "f084 or minute_package" --cov=app --cov-report=term-missing

# Lint
ruff check app/

# Type check
mypy app/
```

### Frontend Verification

```bash
cd frontend

# Unit tests
npm run test -- --testPathPattern="billing"

# E2E tests
npm run test:e2e -- billing-packages.spec.ts

# Type check
npm run type-check

# Lint
npm run lint
```

### Manual Verification

1. Start backend: `cd backend && uvicorn app.main:app --reload`
2. Start frontend: `cd frontend && npm run dev`
3. Navigate to: `http://localhost:3000/dashboard/settings/billing`
4. Verify:
   - [ ] Three packages displayed
   - [ ] Popular badge on middle package
   - [ ] "Buy Now" buttons work
   - [ ] Stripe Checkout opens on click
   - [ ] "Manage Billing" button opens Stripe Portal

---

## Expected Deliverables

After all phases complete:

1. **Database**:
   - `minute_packages` table with 3 default packages
   - `payment_methods` table marked DEPRECATED

2. **Backend Files**:
   - `backend/alembic/versions/2025_12_06_1400_f084_minute_packages.py`
   - `backend/app/models/minute_package.py`
   - `backend/app/services/minute_package_service.py`
   - Modified: `backend/app/schemas/billing.py`
   - Modified: `backend/app/api/v1/billing.py`

3. **Frontend Files**:
   - `frontend/components/billing/PackageCard.tsx`
   - `frontend/components/billing/PackageSelector.tsx`
   - `frontend/components/billing/index.ts`
   - Modified: `frontend/app/(dashboard)/dashboard/settings/billing/page.tsx`
   - Modified: `frontend/lib/api/billing.ts`
   - Modified: `frontend/src/types/billing.ts`

4. **Tests**:
   - Backend unit tests: 85%+ coverage
   - Backend integration tests: All pass
   - Frontend unit tests: All pass
   - E2E tests: All pass

5. **Documentation**:
   - Updated: `docs/db_datamodel.md`
   - Updated: `docs/api-design.md`

6. **Reports**:
   - `docs/reports/F084-backend-implementation-report.md`
   - `docs/reports/F084-frontend-implementation-report.md`
   - `docs/reports/F084-code-review-report.md`

---

## Timeline Estimate

| Phase | Estimated Time |
|-------|---------------|
| Phase 1: Backend | 2-3 hours |
| Phase 2: Frontend | 2-3 hours |
| Phase 3: Review | 30-60 minutes |
| Phase 4: Fixes (if needed) | 30-60 minutes |
| **Total** | **5-8 hours** |

---

## Notes

- This is Workflow A (Full Pipeline) due to database schema change
- Stripe test mode keys required for local development
- Backend must be running for frontend E2E tests
- Human approval required before merge
