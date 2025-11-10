# Code Review Prompt: F026-Part2 - Public Library Browsing Page (Frontend UI)

**Feature ID**: F026-Part2
**Design Document**: `docs/design/F026-Part2-Frontend-UI.md`
**Implementation Report**: `docs/reports/F026-Part2-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-10

---

## Mission

Review the frontend UI implementation for F026-Part2: Public Library Browsing Page.

**Prerequisites**: Part 1 (Backend APIs) must be complete and PASSED code review.

---

## Review Stages

### Stage 1: Part 1 Dependency Verification ⚠️ CRITICAL
- [ ] Verify Part 1 code review report exists with PASS status
- [ ] Test backend APIs are working:
  ```bash
  curl "http://localhost:8000/api/v1/public/episodes?limit=5"
  ```
- [ ] **FAIL if Part 1 not complete**

### Stage 2: Frontend/Backend Integration ⚠️ CRITICAL
- [ ] Extract all frontend API calls: `rg "fetch|axios" frontend/app/library`
- [ ] Verify URLs match Part 1 backend URLs exactly:
  - Frontend calls `/api/v1/public/episodes`
  - Backend serves `/api/v1/public/episodes`
  - **FAIL if mismatch**

### Stage 3: E2E Test Coverage ⚠️ CRITICAL
- [ ] Run E2E tests: `npm run test:e2e -- public-library.spec.ts`
- [ ] Verify 10+ test cases exist
- [ ] All tests passing (100%)
- [ ] **FAIL if tests failing or < 10 tests**

### Stage 4: Mobile Responsiveness ⚠️ HIGH
- [ ] Test 3 viewports: Mobile (375px), Tablet (768px), Desktop (1440px)
- [ ] Grid columns adjust correctly
- [ ] Filters usable on mobile
- [ ] No horizontal scroll

### Stage 5: Performance ⚠️ HIGH
- [ ] Page load < 2 seconds for 50 episodes
- [ ] Images lazy loaded
- [ ] No unnecessary re-renders (React DevTools)

### Stage 6: Code Quality 📊 MEDIUM
- [ ] TypeScript types defined
- [ ] Components follow React 19 patterns
- [ ] TanStack Query used correctly
- [ ] No console errors/warnings

---

## PASS/FAIL Criteria

✅ **PASS**: 
- Part 1 complete
- Frontend/backend URLs match
- E2E tests passing (10+)
- Mobile responsive
- Performance targets met
- No CRITICAL or HIGH issues

❌ **FAIL**:
- Part 1 not complete
- URL mismatches
- Tests failing
- Not mobile responsive

---

## Deliverable

Generate: `docs/reports/F026-Part2-code-review-report.md`

---

**Review Prompt End**
