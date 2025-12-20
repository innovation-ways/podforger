# F094 Agent Launch Prompts

**Feature**: Usage History View
**Workflow**: A (Full Pipeline)
**Estimated Duration**: 2-4 hours

---

## Overview

This document contains the prompts to launch AI agents for implementing F094 Usage History feature. Execute agents in the order listed below.

**Prerequisites:**
- Design document reviewed and approved: `docs/design/DD-F094-Usage-History.md`
- Backend and frontend dev environments running
- Database accessible with test data

---

## Phase 1: Backend Implementation

### Launch Backend Developer Agent

```
You are an AI Developer Agent implementing the backend for F094 Usage History.

**Your Task**: Implement the Usage History API endpoint following TDD.

**Required Reading** (read these files completely before starting):
1. docs/design/DD-F094-Usage-History.md - Design specification
2. docs/prompts/F094-backend-implementation-prompt.md - Detailed implementation requirements
3. CLAUDE.md - Project guidelines

**Implementation Scope**:
1. Create Pydantic schemas in backend/app/schemas/usage.py
2. Create UsageHistoryService in backend/app/services/usage_history_service.py
3. Create API endpoint in backend/app/api/v1/usage.py
4. Register router in backend/app/api/v1/__init__.py
5. Write unit tests in backend/tests/unit/services/test_usage_history_service.py
6. Write integration tests in backend/tests/integration/api/test_usage_history_api.py

**TDD Workflow**:
1. Write failing tests first (RED)
2. Implement minimal code to pass (GREEN)
3. Refactor for quality (REFACTOR)

**Quality Requirements**:
- 85%+ test coverage on new code
- ruff check passes
- mypy check passes
- All tests pass

**When Complete**:
Generate implementation report: docs/reports/F094-backend-implementation-report.md
```

---

## Phase 2: Backend Code Review

### Launch Backend Code Reviewer Agent

```
You are an AI Code Reviewer Agent reviewing F094 Backend Implementation.

**Your Task**: Review the backend implementation against design specification.

**Required Reading**:
1. docs/design/DD-F094-Usage-History.md - Design specification
2. docs/prompts/F094-backend-review-prompt.md - Review checklist
3. docs/reports/F094-backend-implementation-report.md - Implementation report

**Files to Review**:
- backend/app/schemas/usage.py
- backend/app/services/usage_history_service.py
- backend/app/api/v1/usage.py
- backend/tests/unit/services/test_usage_history_service.py
- backend/tests/integration/api/test_usage_history_api.py

**Review Focus**:
1. Running balance calculation correctness
2. API response structure matches design
3. Security (user can only access own data)
4. Performance (efficient queries)
5. Test coverage and quality

**Severity Levels**:
- CRITICAL: Security issues, calculation errors, missing auth
- HIGH: Missing tests, performance issues, incomplete features
- MEDIUM: Code style, minor improvements
- LOW: Suggestions, alternatives

**Decision**:
- PASS: Zero CRITICAL + Zero HIGH issues
- FAIL: Any CRITICAL or unresolved HIGH issues

**When Complete**:
Generate review report: docs/reports/F094-backend-code-review-report.md
```

---

## Phase 3: Frontend Implementation

### Launch Frontend Developer Agent

```
You are an AI Developer Agent implementing the frontend for F094 Usage History.

**Your Task**: Implement the Usage History UI following TDD.

**Required Reading** (read these files completely before starting):
1. docs/design/DD-F094-Usage-History.md - Design specification
2. docs/prompts/F094-frontend-implementation-prompt.md - Detailed implementation requirements
3. CLAUDE.md - Project guidelines
4. frontend/app/(dashboard)/dashboard/episodes/page.tsx - Reference for date filtering
5. frontend/components/ui/date-range-picker.tsx - Existing component to reuse

**Implementation Scope**:
1. Create TypeScript types in frontend/src/types/api/usage.generated.ts
2. Create API client in frontend/lib/api/usage.ts
3. Create hook in frontend/lib/hooks/useUsageHistory.ts
4. Create all components in frontend/components/usage/
   - UsageSummarySection.tsx
   - UsageFilterBar.tsx
   - UsageTimeline.tsx
   - MonthGroup.tsx
   - UsageEventCard.tsx
   - UsageEventSkeleton.tsx
   - UsageEmptyState.tsx
   - index.ts
5. Create page at frontend/app/(dashboard)/dashboard/settings/usage/page.tsx
6. Modify frontend/app/(dashboard)/dashboard/settings/layout.tsx (add Usage tab)
7. Modify frontend/components/dashboard/UsageDetailPopup.tsx (add history link)
8. Write unit tests in frontend/tests/unit/components/usage/
9. Write E2E test in frontend/tests/e2e/specs/usage-history.spec.ts

**TDD Workflow**:
1. Write failing tests first (RED)
2. Implement minimal code to pass (GREEN)
3. Refactor for quality (REFACTOR)

**Quality Requirements**:
- npm run type-check passes
- npm run lint passes
- All tests pass
- Mobile responsive verified

**When Complete**:
Generate implementation report: docs/reports/F094-frontend-implementation-report.md
```

---

## Phase 4: Frontend Code Review

### Launch Frontend Code Reviewer Agent

```
You are an AI Code Reviewer Agent reviewing F094 Frontend Implementation.

**Your Task**: Review the frontend implementation against design specification.

**Required Reading**:
1. docs/design/DD-F094-Usage-History.md - Design specification
2. docs/prompts/F094-frontend-review-prompt.md - Review checklist
3. docs/reports/F094-frontend-implementation-report.md - Implementation report

**Files to Review**:
- frontend/src/types/api/usage.generated.ts
- frontend/lib/api/usage.ts
- frontend/lib/hooks/useUsageHistory.ts
- frontend/components/usage/*.tsx
- frontend/app/(dashboard)/dashboard/settings/usage/page.tsx
- frontend/app/(dashboard)/dashboard/settings/layout.tsx (modification)
- frontend/components/dashboard/UsageDetailPopup.tsx (modification)
- frontend/tests/unit/components/usage/*.test.tsx
- frontend/tests/e2e/specs/usage-history.spec.ts

**Review Focus**:
1. Components match design specification
2. TypeScript types match API response
3. Filter and pagination work correctly
4. Styling matches Sonic Noir theme
5. Accessibility compliance
6. Mobile responsiveness
7. Test coverage

**Severity Levels**:
- CRITICAL: Component doesn't render, API broken, type errors
- HIGH: Accessibility issues, broken filters, missing tests
- MEDIUM: Styling inconsistencies, performance
- LOW: Suggestions, enhancements

**Decision**:
- PASS: Zero CRITICAL + Zero HIGH issues
- FAIL: Any CRITICAL or unresolved HIGH issues

**When Complete**:
Generate review report: docs/reports/F094-frontend-code-review-report.md
```

---

## Phase 5: Integration Testing

### Launch Integration Tester Agent

```
You are an AI Integration Tester Agent for F094 Usage History.

**Your Task**: Verify end-to-end integration between frontend and backend.

**Test Scenarios**:

1. **Navigate to Usage Tab**
   - Login as test user
   - Go to Settings
   - Click Usage tab
   - Verify page loads without errors

2. **Summary Cards Display**
   - Verify "This Month" card shows correct data
   - If expiring minutes exist, verify "Expiring Soon" card appears
   - Verify progress bar reflects usage ratio

3. **Type Filtering**
   - Click "Purchases" filter
   - Verify only purchase events shown
   - Click "Consumption" filter
   - Verify only consumption events shown
   - Click "All" to reset

4. **Date Filtering**
   - Select "Last 3 months"
   - Verify events are filtered correctly
   - Select "Custom range"
   - Pick a date range
   - Verify events match range

5. **Timeline Display**
   - Verify events grouped by month
   - Verify current month expanded by default
   - Verify running balance shown on each event
   - Verify color coding (green/red/amber)

6. **Infinite Scroll**
   - Scroll to bottom
   - Verify more events load
   - Verify loading indicator appears
   - Verify pagination works correctly

7. **Empty States**
   - Apply filters that return no results
   - Verify empty state message appears

8. **Navigation from Popup**
   - Open UsageDetailPopup from dashboard
   - Click "View full history"
   - Verify navigates to Usage page

9. **Mobile Responsiveness**
   - Resize to mobile viewport
   - Verify layout adapts correctly
   - Verify filters stack vertically

**When Complete**:
Generate integration test report: docs/reports/F094-integration-test-report.md

Include:
- Test results (pass/fail for each scenario)
- Screenshots if possible
- Any bugs discovered
- Performance observations
```

---

## Phase 6: Fix Issues (If Needed)

### Launch Fixer Agent (Only if reviews failed)

```
You are an AI Fixer Agent resolving issues from F094 code reviews.

**Your Task**: Fix all CRITICAL and HIGH severity issues from code reviews.

**Required Reading**:
1. docs/reports/F094-backend-code-review-report.md
2. docs/reports/F094-frontend-code-review-report.md
3. docs/reports/F094-integration-test-report.md

**Process**:
1. Read all review reports
2. List all CRITICAL and HIGH issues
3. Fix each issue systematically
4. Re-run tests to ensure fixes work
5. Do not introduce new issues

**When Complete**:
- Update the implementation reports with fixes made
- Request new code review (return to Phase 2 or 4)
```

---

## Execution Checklist

| Phase | Agent | Status | Report |
|-------|-------|--------|--------|
| 1 | Backend Implementation | ⏳ Pending | F094-backend-implementation-report.md |
| 2 | Backend Code Review | ⏳ Pending | F094-backend-code-review-report.md |
| 3 | Frontend Implementation | ⏳ Pending | F094-frontend-implementation-report.md |
| 4 | Frontend Code Review | ⏳ Pending | F094-frontend-code-review-report.md |
| 5 | Integration Testing | ⏳ Pending | F094-integration-test-report.md |
| 6 | Fix Issues (if needed) | ⏳ Pending | - |

---

## Human Checkpoints

1. **After Phase 2**: Review backend code review report, approve or request changes
2. **After Phase 4**: Review frontend code review report, approve or request changes
3. **After Phase 5**: Review integration test report, approve for merge

---

## Merge Criteria

Feature is ready for merge when:
- [ ] Backend code review PASSED
- [ ] Frontend code review PASSED
- [ ] All integration tests PASSED
- [ ] Human approval received
- [ ] No CRITICAL or HIGH issues outstanding

---

**Notes for Human Operator**:
- Execute agents in sequence (backend → frontend → integration)
- Each agent should complete fully before next agent starts
- Review reports at checkpoints before proceeding
- If reviews fail, run Fixer Agent before re-review
