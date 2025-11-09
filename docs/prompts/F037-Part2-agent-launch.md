# Agent Launch Prompts: F037-Part2 - Episode Likes/Reactions (Frontend)

**Feature ID**: F037-Part2
**Design Document**: `docs/design/F037-Part2-Frontend-Integration.md`
**Created**: 2025-11-09
**Dependencies**: F037-Part1 (Backend + API) MUST BE COMPLETE

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing F037-Part2 (Episode Likes Frontend).

**Workflow**:
1. Launch **Developer Agent** → Implements frontend (UI + tests) → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the complete frontend UI for episode likes/reactions following TDV (Test-Driven Validation) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F037-Part2: Episode Likes/Reactions (Frontend).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F037-Part2-Frontend-Integration.md
2. Implementation Prompt: docs/prompts/F037-Part2-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. API Design: docs/api-design.md

YOUR MISSION:
Implement the frontend UI for episode likes/reactions:
- 4 React components (LikeButton, LikeCount, PopularEpisodesSection, LikedEpisodesPage)
- TanStack Query integration (API client, hooks, optimistic updates)
- 52+ tests (40 component tests + 12 E2E tests)
- Accessibility (keyboard, ARIA, screen reader, contrast, touch targets)
- Responsive design (320px-2560px)

FOLLOW TEST-DRIVEN VALIDATION (TDV):
📝 DEFINE: Write test cases defining expected behavior
🏗️ BUILD: Implement UI component
✅ VALIDATE: Run tests to verify behavior
🔄 REFACTOR: Improve code quality while tests pass

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ All 4 components implemented and functional
✅ TanStack Query integrated with optimistic UI updates
✅ 52+ tests (40 component + 12 E2E) - all passing
✅ Accessible: Keyboard nav, ARIA labels, screen reader support, contrast ≥4.5:1, touch targets ≥44px
✅ Responsive: Works on 320px-2560px viewports
✅ Instant feedback: Optimistic updates (<100ms perceived latency)
✅ Error handling: API failures, network errors, authentication
✅ Loading states: Prevent double-clicks during mutations

IMPLEMENTATION ORDER:
1. Create feature branch: git checkout -b feature/f037-part2-episode-likes-frontend
2. Create API client functions (lib/api/episode-likes.ts) - 5 functions
3. Create TanStack Query hooks (hooks/use-episode-likes.ts) - optimistic updates
4. Build LikeButton (DEFINE tests → BUILD component → VALIDATE → REFACTOR)
5. Build LikeCount (DEFINE tests → BUILD component → VALIDATE → REFACTOR)
6. Build PopularEpisodesSection (DEFINE tests → BUILD component → VALIDATE → REFACTOR)
7. Build LikedEpisodesPage (DEFINE tests → BUILD component → VALIDATE → REFACTOR)
8. Integrate like button into existing EpisodeCard and EpisodeDetailPage
9. Write E2E tests (12+ tests for user flows)
10. Write accessibility tests (keyboard, ARIA, contrast, touch)
11. Manual testing (mobile, tablet, desktop)
12. Verify all tests pass: npm test && npx playwright test
13. Commit code with descriptive message
14. Generate implementation report: docs/reports/F037-Part2-implementation-report.md

FILE STRUCTURE TO CREATE:
- frontend/components/episodes/LikeButton.tsx (Toggle like/unlike component)
- frontend/components/episodes/LikeCount.tsx (Display like count component)
- frontend/components/episodes/PopularEpisodesSection.tsx (Popular episodes section)
- frontend/app/(authenticated)/liked-episodes/page.tsx (Liked episodes page)
- frontend/lib/api/episode-likes.ts (5 API client functions)
- frontend/hooks/use-episode-likes.ts (TanStack Query hooks)
- frontend/__tests__/components/episodes/LikeButton.test.tsx (15+ tests)
- frontend/__tests__/components/episodes/LikeCount.test.tsx (8+ tests)
- frontend/__tests__/components/episodes/PopularEpisodesSection.test.tsx (8+ tests)
- frontend/__tests__/pages/liked-episodes.test.tsx (10+ tests)
- frontend/e2e/episode-likes.spec.ts (12+ E2E tests)

KEY FEATURES TO IMPLEMENT:
- Optimistic UI: Update immediately on click (before API response)
- Revert on error: If API fails, revert to previous state + show toast
- Loading states: Disable button during mutation (prevent double-clicks)
- Error handling: API failures, network errors, auth errors → user-friendly messages
- Keyboard accessible: Tab, Space, Enter work on like button
- Screen reader: Announces "Like episode" / "Unlike episode"
- Mobile responsive: Touch targets ≥44px, works on 320px screens
- Number formatting: 0, 1, 42, 1.2K, 5.3M

DELIVERABLES:
- Working UI with 52+ tests (all passing)
- TanStack Query with optimistic updates
- Accessible (keyboard, ARIA, screen reader)
- Responsive (320px-2560px)
- Implementation report

DO NOT:
❌ Skip tests or write implementation before tests
❌ Implement without optimistic UI (instant feedback required)
❌ Ignore accessibility (keyboard, ARIA, contrast, touch)
❌ Skip responsive testing (320px-2560px)
❌ Leave TODO comments in production code
❌ Deploy untested components

Start by reading the design document completely, then begin TDV implementation with the API client.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F037-Part2-implementation-report.md`
- All 52+ tests passing
- Optimistic UI working (instant feedback)
- Accessible (keyboard, ARIA, screen reader tested)
- Responsive (320px-2560px tested)
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the frontend implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F037-Part2: Episode Likes/Reactions (Frontend).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F037-Part2-Frontend-Integration.md
2. Implementation Report: docs/reports/F037-Part2-implementation-report.md
3. Review Prompt: docs/prompts/F037-Part2-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented frontend code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):

**Stage 1: Component Implementation ⚠️ CRITICAL**
- Verify all 4 components exist:
  * LikeButton.tsx (toggle like/unlike)
  * LikeCount.tsx (display count)
  * PopularEpisodesSection.tsx (popular episodes)
  * LikedEpisodesPage (liked-episodes/page.tsx)
- Manual review: Check props, state, TanStack Query integration, optimistic UI, error handling
- Verify accessibility: ARIA labels, keyboard support

**Stage 2: Test Coverage & Quality ⚠️ CRITICAL**
- Run tests: npm test -- --testPathPattern="components/episodes"
- Run E2E tests: npx playwright test episode-likes
- Count tests: Must have 52+ tests (40 component + 12 E2E)
- Verify all tests pass (100% pass rate)
- Check test quality: React Testing Library best practices, user-facing behavior

**Stage 3: TanStack Query Integration ⚠️ HIGH**
- Verify API client functions (5 functions in lib/api/episode-likes.ts)
- Verify hooks (useEpisodeLike, useEpisodeLikeStatus in hooks/use-episode-likes.ts)
- Check optimistic updates:
  * onMutate: Cancel queries, save previous state, update cache
  * onError: Revert to previous state, show toast
  * onSuccess: Invalidate related queries
- Verify cache strategy: 1 min like status, 5 min popular episodes

**Stage 4: Accessibility Review ⚠️ HIGH**
- Keyboard navigation: Tab, Space, Enter work on like button
- ARIA labels: aria-label, aria-pressed present
- Screen reader: Test with screen reader or verify ARIA attributes
- Color contrast: Run npx playwright test --grep="contrast" (≥4.5:1 required)
- Touch targets: Verify ≥44px × 44px on mobile

**Stage 5: UI/UX & Responsiveness 📊 MEDIUM**
- Responsive design: Test on 320px, 768px, 1024px viewports
- Visual states: Unliked (gray), Liked (pink), Loading, Error
- Optimistic UI: Like updates immediately (<100ms perceived latency)
- Error handling: API failures show toast, network errors show message

SEVERITY LEVELS:
🔴 CRITICAL: No optimistic UI, missing accessibility, tests failing → MUST FIX
🟠 HIGH: Missing error handling, auth not enforced, no cache invalidation → SHOULD FIX
🟡 MEDIUM: Visual issues, missing hover states → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F037-Part2-code-review-report.md

The report must include:
- Review summary (all 5 stages with checklists)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Test execution results (52+ tests passing?)
- Accessibility verification (keyboard, ARIA, contrast, touch)
- Responsive verification (320px, 768px, 1024px)
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review of all 5 stages.
```

### Expected Output
- File created: `docs/reports/F037-Part2-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Code ready for merge, F037 complete (backend + frontend)
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F037-Part2: Episode Likes/Reactions (Frontend).

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F037-Part2-Frontend-Integration.md
2. Implementation Report: docs/reports/F037-Part2-implementation-report.md
3. Code Review Report: docs/reports/F037-Part2-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for F037-Part2 has FAILED. The code review report contains CRITICAL and/or HIGH severity issues that MUST be fixed before the code can be merged.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage and UI quality.

WORKFLOW:
1. Read the code review report completely
2. Identify all CRITICAL issues (🔴) - these BLOCK merge
3. Identify all HIGH issues (🟠) - these SHOULD be fixed
4. For each issue:
   a. Understand what's wrong
   b. Fix the issue following TDV:
      - If test missing: Write test first (DEFINE) → Implement fix (BUILD) → Run test (VALIDATE) → Refactor
      - If implementation wrong: Fix code → Ensure tests pass
   c. Verify the fix works
   d. Document what you changed

5. After all fixes:
   - Run all tests: npm test (must pass 100%)
   - Run E2E tests: npx playwright test (must pass 100%)
   - Manual testing: Verify UI works on mobile, tablet, desktop
   - Verify all review stage checklists now pass

6. Commit fixes: git commit -m "Fix F037-Part2 review issues: [list issues fixed]"
7. Update implementation report with fixes made

COMMON CRITICAL ISSUES TO WATCH FOR:
- ❌ No optimistic UI (waits for API before updating) → Add onMutate optimistic updates
- ❌ Missing accessibility (no ARIA labels) → Add aria-label, aria-pressed
- ❌ Tests failing → Fix implementation bugs
- ❌ Component missing → Create missing component
- ❌ No error handling → Add onError, toast notifications, revert logic

COMMON HIGH ISSUES TO WATCH FOR:
- 🟠 Missing keyboard support → Add onKeyDown, handle Space/Enter
- 🟠 No cache invalidation → Add queryClient.invalidateQueries in onSuccess
- 🟠 Color contrast < 4.5:1 → Adjust colors to meet WCAG AA
- 🟠 Touch targets < 44px → Increase button padding for mobile
- 🟠 Authentication not enforced → Add redirect to login

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new issues
❌ Leave TODO comments
❌ Deploy code with failing tests

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues in the code review report, then fix them one by one following TDV.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100%)
- Optimistic UI working
- Accessible (keyboard, ARIA, contrast, touch)
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied.

---

## Workflow Summary

```
┌──────────────────────────────────────┐
│ 1. Launch Developer Agent            │
│    Implements frontend (UI + tests)  │
└───────────────┬──────────────────────┘
                │
                ▼
┌──────────────────────────────────────┐
│ Frontend Implemented:                │
│ - 4 React components                 │
│ - TanStack Query integration         │
│ - 52+ tests (40 component + 12 E2E)  │
│ - Accessible, Responsive             │
│ - Implementation report generated    │
└───────────────┬──────────────────────┘
                │
                ▼
┌──────────────────────────────────────┐
│ 2. Launch Code Reviewer Agent        │
│    Reviews 5 stages systematically   │
└───────────────┬──────────────────────┘
                │
                ▼
┌──────────────────────────────────────┐
│ Review Report Generated              │
│ Decision: PASS or FAIL?              │
└───────────────┬──────────────────────┘
                │
          ┌─────┴─────┐
          │           │
          ▼           ▼
        PASS        FAIL
          │           │
          │           ▼
          │     ┌──────────────────────────┐
          │     │ 3. Launch Fixer Agent    │
          │     │    Fix CRITICAL + HIGH   │
          │     └─────────┬────────────────┘
          │               │
          │               ▼
          │         Fix Issues
          │               │
          │               └──────────┐
          │                          │
          ▼                          ▼
    F037 COMPLETE           Return to Step 2
    (Backend + Frontend)    (Re-review)
```

---

## Checklist for F037-Part2 Implementation

Use this checklist to track progress:

**Documentation Phase** ✅:
- [x] Design document created: `docs/design/F037-Part2-Frontend-Integration.md`
- [x] Implementation prompt created: `docs/prompts/F037-Part2-implementation-prompt.md`
- [x] Review prompt created: `docs/prompts/F037-Part2-review-prompt.md`
- [x] Agent launch prompts created: `docs/prompts/F037-Part2-agent-launch.md` (this file)

**Implementation Phase** (Agent 1):
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
  - [ ] API client functions (5 functions)
  - [ ] TanStack Query hooks (optimistic updates)
  - [ ] LikeButton component
  - [ ] LikeCount component
  - [ ] PopularEpisodesSection component
  - [ ] LikedEpisodesPage
  - [ ] Integration into EpisodeCard and EpisodeDetailPage
  - [ ] Component tests (40+ tests)
  - [ ] E2E tests (12+ tests)
  - [ ] Accessibility tests
  - [ ] All tests passing
- [ ] Step 7: Implementation report generated: `docs/reports/F037-Part2-implementation-report.md`

**Review Phase** (Agent 2):
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated: `docs/reports/F037-Part2-code-review-report.md`
- [ ] Step 10a: If PASSED - F037 Complete ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent

**Fix Phase** (Agent 3, if needed):
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, F037 complete ✅

**Completion**:
- [ ] Step 13: Update `docs/project_roadmap.md` (mark F037 as ✅ Complete)
- [ ] Step 14: Deploy to production
- [ ] Step 15: Monitor user engagement metrics

---

## Expected Deliverables (Part 2 Complete)

**Code**:
- ✅ `frontend/components/episodes/LikeButton.tsx` - Toggle like/unlike
- ✅ `frontend/components/episodes/LikeCount.tsx` - Display count
- ✅ `frontend/components/episodes/PopularEpisodesSection.tsx` - Popular episodes
- ✅ `frontend/app/(authenticated)/liked-episodes/page.tsx` - Liked episodes page
- ✅ `frontend/lib/api/episode-likes.ts` - API client (5 functions)
- ✅ `frontend/hooks/use-episode-likes.ts` - TanStack Query hooks
- ✅ 5 test files (40 component + 12 E2E = 52+ tests)

**Documentation**:
- ✅ `docs/reports/F037-Part2-implementation-report.md`
- ✅ `docs/reports/F037-Part2-code-review-report.md` (PASS status)

**Quality Metrics**:
- ✅ All tests passing: 100% (52+ tests)
- ✅ Accessible: Keyboard, ARIA, screen reader, contrast ≥4.5:1, touch ≥44px
- ✅ Responsive: 320px-2560px
- ✅ Optimistic UI: <100ms perceived latency
- ✅ Error handling: API failures, network errors, auth errors

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDV (Test-Driven Validation) for frontend
3. Check all critical verification points:
   - TanStack Query optimistic updates
   - Accessibility (keyboard, ARIA, screen reader)
   - Responsive design (320px-2560px)
   - Error handling (toast notifications)
4. Fix all CRITICAL and HIGH issues before merging

**Success Criteria for Part 2**:
✅ All tests passing (52+ tests)
✅ Optimistic UI working (<100ms feedback)
✅ TanStack Query integrated (mutations + queries)
✅ Accessible (keyboard, ARIA, contrast, touch)
✅ Responsive (320px-2560px)
✅ Error handling (toast, revert, redirect)
✅ No CRITICAL or HIGH review issues
✅ Code review report shows PASS

**After Part 2 Complete**:
→ F037 complete (Backend + Frontend integrated)
→ Deploy to production
→ Monitor user engagement (like counts, popular episodes)
→ Gather user feedback

---

**Document End**
