# Agent Launch Prompts: F026-Part2 - Public Library Browsing Page (Frontend UI)

**Feature ID**: F026-Part2
**Design Document**: `docs/design/F026-Part2-Frontend-UI.md`
**Created**: 2025-11-10

---

## Overview

Part 2 implements the frontend UI for public library browsing.

**CRITICAL**: Part 1 (Backend APIs) MUST be complete with code review PASSED before starting Part 2.

---

## Agent 1: Developer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing F026-Part2: Frontend UI for Public Library Browsing.

READ:
1. docs/design/F026-Part2-Frontend-UI.md
2. docs/prompts/F026-Part2-implementation-prompt.md
3. CLAUDE.md
4. docs/AI_DEVELOPMENT_GUIDELINE.md

VERIFY PART 1 COMPLETE:
Before starting, verify Part 1 backend APIs are working:
- curl "http://localhost:8000/api/v1/public/episodes?limit=5"
- curl "http://localhost:8000/api/v1/public/content-areas"

If APIs don't work, STOP and complete Part 1 first.

YOUR MISSION:
Create the public library page at /library with:
- Episode grid (responsive)
- Filter panel (topics, duration, content area)
- Sort dropdown (recent, popular, trending, top-rated)
- Pagination controls
- Mobile-responsive design

TECH STACK:
- Next.js 16 (App Router)
- React 19
- TanStack Query v5
- shadcn/ui + Tailwind CSS
- Playwright for E2E tests

TDD/TDV WORKFLOW:
1. Write E2E tests FIRST (10+ test cases)
2. Implement components to pass tests
3. Test on 3 viewports (mobile, tablet, desktop)
4. Verify performance (< 2s page load)

CRITICAL:
✅ Part 1 APIs working
✅ E2E tests written first
✅ Mobile responsive
✅ No console errors
✅ Performance < 2s

DELIVERABLES:
- app/library/page.tsx
- components/library/*.tsx
- e2e/public-library.spec.ts (10+ tests)
- Implementation report

Start by verifying Part 1 APIs, then write E2E tests.
```

---

## Agent 2: Code Reviewer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F026-Part2: Frontend UI.

READ:
1. docs/design/F026-Part2-Frontend-UI.md
2. docs/reports/F026-Part2-implementation-report.md
3. docs/prompts/F026-Part2-review-prompt.md
4. docs/AI_DEVELOPMENT_GUIDELINE.md

REVIEW STAGES:
1. Verify Part 1 complete (FAIL if not)
2. Check frontend/backend URL alignment
3. Run E2E tests (must pass 10+)
4. Test mobile responsiveness (3 viewports)
5. Check performance (< 2s load)
6. Code quality (TypeScript, React 19)

PASS CRITERIA:
✅ Part 1 complete
✅ URLs match exactly
✅ E2E tests passing (10+)
✅ Mobile responsive
✅ Performance met

Generate: docs/reports/F026-Part2-code-review-report.md
```

---

## Agent 3: Fixer Agent (if review fails)

```
Fix CRITICAL and HIGH issues from F026-Part2 code review.

Common issues:
- Part 1 not complete (STOP - complete Part 1 first)
- URL mismatches (fix API calls to match Part 1)
- E2E tests failing (debug and fix)
- Not mobile responsive (add Tailwind breakpoints)
- Performance issues (lazy load images, optimize)

After fixes, re-run E2E tests and request re-review.
```

---

## Success Criteria for Part 2

✅ Library page functional at `/library`
✅ All filters and sorting work
✅ Mobile responsive (3 viewpoints)
✅ E2E tests passing (10+)
✅ Performance < 2s page load
✅ Code review PASSED

---

**F026 COMPLETE when Part 1 + Part 2 both PASSED**

---

**Document End**
