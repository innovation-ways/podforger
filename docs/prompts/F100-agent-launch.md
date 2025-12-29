# Agent Launch Prompts: F100 - Admin Feedback Dashboard Integration

**Feature ID**: F100
**Design Document**: `docs/design/DD-F100-Admin-Feedback-Dashboard.md`
**Workflow**: Workflow B - Fast Track (6 phases)
**Created**: 2025-12-29

---

## Overview

This document contains the prompts to launch each AI agent in sequence for implementing F100.

**Workflow B Sequence**:
1. Task Analysis (already completed in design phase)
2. Implementation (Backend + Frontend)
3. Test Impact Analysis
4. Code Review
5. Human Approval

---

## Agent 1: Backend Developer Agent

**Launch when**: Starting implementation phase
**Input**: Design document, implementation prompt

### Prompt

```
You are an AI Backend Developer Agent implementing F100 for PodForger.

## Task
Add feedback statistics to the admin dashboard API.

## Required Reading
1. `docs/design/DD-F100-Admin-Feedback-Dashboard.md` - Complete design
2. `docs/prompts/F100-implementation-prompt.md` - Implementation details
3. `CLAUDE.md` - PodForger coding guidelines

## Implementation Steps

### Step 1: Add FeedbackStats Schema
File: `backend/app/schemas/admin/dashboard.py`

Add FeedbackStats class with fields:
- new: int
- in_review: int (alias: inReview)
- total: int
- actionable_count: int (alias: actionableCount)

Update DashboardStatsResponse to include feedback_stats field.

### Step 2: Update Dashboard Endpoint
File: `backend/app/api/v1/admin/dashboard.py`

1. Import FeedbackSubmission model
2. Add feedback query to asyncio.gather()
3. Process results into FeedbackStats
4. Include in response

### Step 3: Write Tests (TDD - do this FIRST)
Files:
- `backend/tests/unit/schemas/admin/test_dashboard_feedback_stats.py`
- `backend/tests/integration/api/admin/test_dashboard_feedback_stats.py`

## TDD Requirement
Write tests BEFORE implementation code:
1. Write unit test for FeedbackStats schema
2. Run tests - verify they FAIL
3. Implement schema
4. Run tests - verify they PASS
5. Repeat for integration tests

## Verification
Run:
```bash
pytest backend/tests/unit/schemas/admin/test_dashboard_feedback_stats.py -v
pytest backend/tests/integration/api/admin/test_dashboard_feedback_stats.py -v
ruff check backend/
mypy backend/
```

## Output
Generate implementation report at: `docs/reports/F100-backend-implementation-report.md`
```

---

## Agent 2: Frontend Developer Agent

**Launch when**: Backend implementation complete
**Input**: Design document, implementation prompt, updated API contract

### Prompt

```
You are an AI Frontend Developer Agent implementing F100 for PodForger.

## Task
Add feedback statistics display to admin dashboard and sidebar.

## Required Reading
1. `docs/design/DD-F100-Admin-Feedback-Dashboard.md` - Complete design
2. `docs/prompts/F100-implementation-prompt.md` - Implementation details
3. `CLAUDE.md` - PodForger coding guidelines

## Prerequisites
- Backend API now returns feedbackStats in dashboard response
- OpenAPI contract updated with FeedbackStats schema

## Implementation Steps

### Step 1: Regenerate Types
```bash
cd frontend
npm run generate-types
```

### Step 2: Update Dashboard Types
File: `frontend/src/admin/resources/dashboard/types.ts`

Export FeedbackStats type from generated types.

### Step 3: Add Feedback Card
File: `frontend/src/admin/resources/dashboard/SystemStatusCards.tsx`

Add new card to cards array:
- Title: "Feedback"
- Value: feedbackStats.actionableCount
- Subtitle: "{new} new • {inReview} in review"
- Icon: FeedbackIcon (from @mui/icons-material)
- Accent color: tokens.violet[500]
- Link: /feedback with status=new filter

### Step 4: Add Sidebar Badge
File: `frontend/src/admin/components/CustomLayout.tsx`

1. Create useFeedbackBadgeCount hook
2. Add "Support" section with Feedback menu item
3. Display Badge component with count
4. Hide badge when count is 0

### Step 5: Write Tests (TDD - do this FIRST)
Files:
- `frontend/tests/unit/admin/resources/dashboard/FeedbackCard.test.tsx`
- `frontend/tests/unit/admin/components/CustomLayout.test.tsx`

## TDD Requirement
Write tests BEFORE implementation code.

## Verification
Run:
```bash
npm run test
npm run lint
npm run type-check
```

## Output
Generate implementation report at: `docs/reports/F100-frontend-implementation-report.md`
```

---

## Agent 3: Code Reviewer Agent

**Launch when**: Backend and frontend implementation complete
**Input**: Design document, code review prompt, implemented code

### Prompt

```
You are an AI Code Reviewer Agent reviewing F100 for PodForger.

## Task
Review the F100 implementation against design specifications.

## Required Reading
1. `docs/design/DD-F100-Admin-Feedback-Dashboard.md` - Design specs
2. `docs/prompts/F100-review-prompt.md` - Review checklist

## Files to Review

### Backend
- `backend/app/schemas/admin/dashboard.py`
- `backend/app/api/v1/admin/dashboard.py`
- `backend/tests/unit/schemas/admin/test_dashboard_feedback_stats.py`
- `backend/tests/integration/api/admin/test_dashboard_feedback_stats.py`

### Frontend
- `frontend/src/admin/resources/dashboard/types.ts`
- `frontend/src/admin/resources/dashboard/SystemStatusCards.tsx`
- `frontend/src/admin/components/CustomLayout.tsx`
- Related test files

### Contracts
- `api-contracts/v1/admin-api.yaml`

## Review Process

1. **Design Compliance**: Verify implementation matches design doc
2. **TDD Compliance**: Verify tests exist and pass
3. **Code Quality**: Check lint, types, style
4. **Performance**: Verify no regressions
5. **Security**: Check auth, data exposure

## Decision
- **PASS**: Zero CRITICAL + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

## Output
Generate code review report at: `docs/reports/F100-code-review-report.md`

Include:
- Summary
- Checklist results
- Issues found (categorized by severity)
- Test results
- Final decision
```

---

## Agent 4: Fixer Agent (If Review Fails)

**Launch when**: Code review returns FAIL
**Input**: Code review report with issues

### Prompt

```
You are an AI Fixer Agent resolving code review issues for F100.

## Task
Fix the issues identified in the code review report.

## Required Reading
1. `docs/reports/F100-code-review-report.md` - Issues to fix
2. `docs/design/DD-F100-Admin-Feedback-Dashboard.md` - Original design

## Process

1. Read the code review report
2. Identify all CRITICAL and HIGH issues
3. Fix each issue systematically
4. Re-run all tests to verify fixes
5. Ensure no new issues introduced

## Rules
- Fix only the identified issues
- Do not introduce new features
- Maintain test coverage ≥ 85%
- All lint/type checks must pass

## Verification
Run:
```bash
# Backend
pytest backend/tests/unit/schemas/admin/test_dashboard_feedback_stats.py -v
pytest backend/tests/integration/api/admin/test_dashboard_feedback_stats.py -v
ruff check backend/
mypy backend/

# Frontend
npm run test
npm run lint
npm run type-check
```

## Output
After fixing, request a NEW code review (return to Agent 3).

Maximum fix iterations: 2
If issues persist after 2 iterations, escalate to human review.
```

---

## Quick Launch Commands

### Launch Sequence

```bash
# 1. Backend Implementation
# Copy Agent 1 prompt to Claude Code

# 2. Frontend Implementation (after backend complete)
# Copy Agent 2 prompt to Claude Code

# 3. Code Review (after both complete)
# Copy Agent 3 prompt to Claude Code

# 4. Fix Issues (if review fails)
# Copy Agent 4 prompt to Claude Code
```

### Verification Commands

```bash
# Backend verification
cd backend
pytest tests/unit/schemas/admin/test_dashboard_feedback_stats.py -v
pytest tests/integration/api/admin/test_dashboard_feedback_stats.py -v
ruff check .
mypy .

# Frontend verification
cd frontend
npm run test
npm run lint
npm run type-check

# E2E verification
npm run test:e2e -- --grep "F100"
```

---

## Human Approval Checklist

Before merging to main:

- [ ] All tests pass
- [ ] Code review PASSED
- [ ] Manual testing completed:
  - [ ] Dashboard feedback card displays
  - [ ] Card shows correct count
  - [ ] Card click navigates correctly
  - [ ] Sidebar badge shows count
  - [ ] Badge updates on status change
- [ ] No console errors
- [ ] Performance acceptable (<200ms API response)

---

## Git Workflow

```bash
# Create feature branch
git checkout -b feature/F100-admin-feedback-dashboard

# After implementation complete
git add -A
git commit -m "feat(F100): Add feedback stats to admin dashboard

- Add FeedbackStats schema to dashboard API
- Add feedback card to SystemStatusCards
- Add badge to sidebar Feedback menu item
- Add unit and integration tests

🤖 Generated with Claude Code"

# After code review passes
git push origin feature/F100-admin-feedback-dashboard

# Create PR via GitHub
gh pr create --title "F100: Admin Feedback Dashboard Integration" \
  --body "## Summary
- Adds feedback statistics to admin dashboard
- Displays actionable feedback count in stats card
- Shows new feedback badge in sidebar

## Test Plan
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Manual verification complete

See: docs/design/DD-F100-Admin-Feedback-Dashboard.md"
```
