# Code Review Prompt: F100 - Admin Feedback Dashboard Integration

**Feature ID**: F100
**Design Document**: `docs/design/DD-F100-Admin-Feedback-Dashboard.md`
**Implementation Prompt**: `docs/prompts/F100-implementation-prompt.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-12-29
**Workflow**: Workflow B - Fast Track (Phase 4: Code Review)

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the F100 implementation for PodForger.

Your mission is to verify the implementation:
1. Follows the design document specifications
2. Adheres to TDD requirements
3. Meets PodForger coding standards
4. Has no security vulnerabilities
5. Performs within requirements

---

## Review Scope

### Files to Review

**Backend**:
- `backend/app/schemas/admin/dashboard.py` - FeedbackStats schema
- `backend/app/api/v1/admin/dashboard.py` - Dashboard stats endpoint
- `backend/tests/unit/schemas/admin/test_dashboard_feedback_stats.py`
- `backend/tests/integration/api/admin/test_dashboard_feedback_stats.py`

**Frontend**:
- `frontend/src/admin/resources/dashboard/types.ts` - Type definitions
- `frontend/src/admin/resources/dashboard/SystemStatusCards.tsx` - Feedback card
- `frontend/src/admin/components/CustomLayout.tsx` - Sidebar badge
- `frontend/tests/unit/admin/resources/dashboard/FeedbackCard.test.tsx`

**Contracts**:
- `api-contracts/v1/admin-api.yaml` - OpenAPI contract update

---

## Review Checklists

### 1. Design Compliance ✅

**Dashboard Stats API**:
- [ ] `/api/v1/admin/dashboard/stats` returns `feedbackStats` field
- [ ] `feedbackStats` contains: `new`, `inReview`, `total`, `actionableCount`
- [ ] Field names use camelCase in API response (via Pydantic aliases)
- [ ] Response is backward-compatible (existing fields unchanged)

**Dashboard Card**:
- [ ] Feedback card displays `actionableCount` as main value
- [ ] Subtitle shows "X new • Y in review" format
- [ ] Card click navigates to `/feedback?filter={"status":"new"}`
- [ ] Card styling matches existing cards (violet accent color)

**Sidebar Badge**:
- [ ] Badge shows count of "new" feedback only
- [ ] Badge hidden when count is 0
- [ ] Badge updates periodically (60s interval)
- [ ] Badge uses MUI Badge component with error color

---

### 2. TDD Compliance ✅

**Verification**:
- [ ] Backend unit tests exist for FeedbackStats schema
- [ ] Backend integration tests exist for dashboard endpoint
- [ ] Frontend unit tests exist for feedback card
- [ ] Test coverage ≥ 85% for new code

**Test Quality**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests cover happy path + error cases + edge cases
- [ ] Tests are isolated (no dependencies between tests)
- [ ] No skipped or commented-out tests

---

### 3. Code Quality ✅

**Backend (Python)**:
- [ ] Type hints on all functions
- [ ] Docstrings on public functions
- [ ] Async/await used correctly
- [ ] No blocking database calls
- [ ] `ruff check backend/` passes
- [ ] `mypy backend/` passes

**Frontend (TypeScript)**:
- [ ] Strict TypeScript (no `any` types)
- [ ] Proper error handling in API calls
- [ ] Components follow existing patterns
- [ ] `npm run lint` passes
- [ ] `npm run type-check` passes

---

### 4. Performance ✅

**Backend**:
- [ ] Feedback query added to `asyncio.gather()` for parallel execution
- [ ] No N+1 queries introduced
- [ ] Uses existing index on `feedback_submissions.status`
- [ ] Response time impact <20ms

**Frontend**:
- [ ] Sidebar badge uses efficient polling (60s, not too frequent)
- [ ] No unnecessary re-renders
- [ ] API calls include proper error handling

---

### 5. Security ✅

**Authentication**:
- [ ] Dashboard endpoint still requires admin auth (`require_admin`)
- [ ] Sidebar badge fetches with valid auth token
- [ ] No auth bypasses introduced

**Data Exposure**:
- [ ] Only aggregate counts returned (no PII leaked)
- [ ] No sensitive data in frontend console logs

---

### 6. API Contract ✅

**OpenAPI**:
- [ ] `api-contracts/v1/admin-api.yaml` updated
- [ ] FeedbackStats schema defined
- [ ] DashboardStatsResponse includes feedbackStats
- [ ] Frontend types regenerated from contract

---

## Severity Classification

### CRITICAL 🔴 (Must Fix Before Merge)
- Security vulnerabilities (auth bypass, data leaks)
- Breaking changes to existing API
- Missing required tests
- API/Frontend URL mismatches

### HIGH 🟠 (Should Fix Before Merge)
- Missing error handling
- Performance issues (>50ms impact)
- Missing docstrings on public APIs
- Test coverage < 85%

### MEDIUM 🟡 (Should Fix, Can Defer)
- Code style inconsistencies
- Missing edge case tests
- Suboptimal patterns

### LOW ⚪ (Nice to Have)
- Variable naming suggestions
- Code comment improvements

---

## Review Decision Criteria

**PASS**: Zero CRITICAL + Zero HIGH issues
**FAIL**: Any CRITICAL or unresolved HIGH issues

---

## Review Report Template

Generate report at: `docs/reports/F100-code-review-report.md`

```markdown
# F100 Code Review Report

**Feature**: Admin Feedback Dashboard Integration
**Reviewer**: AI Code Reviewer Agent
**Date**: YYYY-MM-DD
**Decision**: [PASS / FAIL]

## Summary
[2-3 sentences summarizing the review]

## Checklist Results

### Design Compliance
- [x] Dashboard stats API returns feedbackStats
- [x] Dashboard card displays correctly
- [ ] Sidebar badge working (Issue #1)

### TDD Compliance
- [x] Backend tests present
- [x] Frontend tests present
- [x] Coverage ≥ 85%

### Code Quality
- [x] Python lint passes
- [x] TypeScript types pass
- [ ] Missing docstring on X function (Issue #2)

## Issues Found

### CRITICAL Issues
None

### HIGH Issues
1. **[HIGH]** Missing error handling in sidebar badge API call
   - Location: `CustomLayout.tsx:45`
   - Fix: Add try/catch with fallback to 0

### MEDIUM Issues
1. **[MEDIUM]** Inconsistent naming: `feedbackBadgeCount` vs `feedbackCount`
   - Location: `CustomLayout.tsx`
   - Suggestion: Use consistent naming

### LOW Issues
None

## Test Results
- Backend unit tests: PASS (X/X)
- Backend integration tests: PASS (X/X)
- Frontend unit tests: PASS (X/X)
- Coverage: XX%

## Performance
- API response time impact: +Xms (within target)
- No N+1 queries detected

## Final Decision
**[PASS / FAIL]**

[If FAIL, list required fixes before re-review]
```

---

## Post-Review Actions

**If PASS**:
1. Approve implementation
2. Generate code review report
3. Proceed to human approval (Workflow B Phase 5)

**If FAIL**:
1. Generate code review report with issues
2. Return to implementation phase
3. Developer fixes issues
4. Re-review (max 2 iterations)
