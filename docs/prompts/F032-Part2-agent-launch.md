# F032-Part2 Agent Launch Prompts

**Feature**: F032-Part2 - Episode Bookmarking/Favorites - Frontend UI
**Purpose**: Copy-paste ready prompts to launch AI agents for frontend implementation and review
**Usage**: Copy the appropriate prompt and paste it into Claude Code to launch the agent

---

## Table of Contents

1. [Frontend Developer Agent Prompt](#frontend-developer-agent-prompt) - Implement F032-Part2
2. [Code Reviewer Agent Prompt](#code-reviewer-agent-prompt) - Review implementation
3. [Fixer Agent Prompt](#fixer-agent-prompt) - Fix review issues (if review fails)

---

## Frontend Developer Agent Prompt

**When to use**: Starting implementation of F032-Part2 (Frontend UI)

**Prerequisites**: F032-Part1 (Backend API) must be complete and deployed

**Copy this prompt exactly**:

```
You are an AI Frontend Developer Agent implementing feature F032-Part2: Episode Bookmarking/Favorites - Frontend UI.

**Design Document**: docs/design/F032-Part2-Frontend-UI.md
**Implementation Prompt**: docs/prompts/F032-Part2-implementation-prompt.md

Please read BOTH documents completely, then implement the feature following Test-Driven Development (RED-GREEN-REFACTOR).

You MUST follow this implementation order:
1. Phase 1: API Integration Layer (bookmarksApi client)
2. Phase 2: State Management Hooks (useBookmark, useBookmarks)
3. Phase 3: BookmarkButton Component (with optimistic UI)
4. Phase 4: Favorites Page (list, pagination, empty state)
5. Phase 5: Integration with Existing Components (episode cards, detail pages, navigation)
6. Phase 6: End-to-End Tests (Playwright)
7. Phase 7: Accessibility & Polish (keyboard, screen reader, mobile)

**CRITICAL REQUIREMENTS**:
- Write tests BEFORE implementation (TDD mandatory)
- Optimistic UI for instant feedback (<50ms perceived response)
- Keyboard navigation and screen reader support
- Test coverage ≥ 85% components, ≥ 90% hooks
- All 11 E2E tests passing
- Mobile responsive (320px+)
- No console errors or warnings

**Technology Stack**:
- React 19 + Next.js 15 (App Router)
- TanStack Query v5 (state management)
- TypeScript (strict mode)
- Tailwind CSS 4 (styling)
- shadcn/ui components (Button, Toast)
- Vitest + Testing Library (component tests)
- Playwright (E2E tests)

**Expected Deliverables**:
- API client: lib/api/bookmarks.ts (4 methods, 8 tests)
- Hooks: hooks/useBookmarks.ts (3 hooks, 13 tests)
- Component: components/bookmarks/BookmarkButton.tsx (10 tests)
- Page: app/favorites/page.tsx (8 tests)
- E2E tests: tests/e2e/bookmarks.spec.ts (11 tests)
- Integration with episode cards and detail pages
- Favorites link in navigation

**User Experience Requirements**:
- Bookmark action feels instant (optimistic UI)
- Visual feedback (toast notifications)
- Heart icon animation delightful but not distracting
- Error states clearly communicate what went wrong
- Loading states don't block user interaction
- Works seamlessly on mobile and desktop

When complete, generate an implementation report in:
docs/reports/F032-Part2-implementation-report.md

Include:
- Summary of what was implemented
- Components created
- Test coverage results
- Screenshots (BookmarkButton states, Favorites page, mobile views)
- Accessibility verification results
- Any challenges encountered
- Next steps (ready for code review)

Begin implementation now following strict TDD discipline.
```

---

## Code Reviewer Agent Prompt

**When to use**: After Frontend Developer Agent completes implementation

**Copy this prompt exactly**:

```
You are an AI Code Reviewer Agent reviewing feature F032-Part2: Episode Bookmarking/Favorites - Frontend UI.

**Design Document**: docs/design/F032-Part2-Frontend-UI.md
**Review Prompt**: docs/prompts/F032-Part2-review-prompt.md

Please review the implemented code against the design document, checking ALL of the following:

**Critical Verification Checklists**:
1. ✅ Component Implementation (CRITICAL)
   - BookmarkButton component fully functional
   - Favorites page fully functional
   - All features working (optimistic UI, animations, error handling)

2. ✅ State Management (CRITICAL)
   - TanStack Query hooks implemented correctly
   - Optimistic updates working
   - Error rollback working
   - Query invalidation after mutations

3. ✅ API Integration (CRITICAL)
   - API client matches backend endpoints (Part 1)
   - TypeScript interfaces correct (camelCase)
   - Error handling implemented

4. ✅ Test Coverage (CRITICAL)
   - Component tests ≥ 85% coverage
   - Hook tests ≥ 90% coverage
   - All tests passing (100% pass rate)
   - 18 component tests + 13 hook tests + 8 API tests

5. ✅ E2E Tests (HIGH)
   - All 11 E2E tests passing
   - Tests not flaky (reliable)
   - Covers all critical user flows

6. ✅ Accessibility (HIGH)
   - Keyboard navigation working (Tab, Enter, Space)
   - Screen reader tested (VoiceOver or NVDA)
   - ARIA labels correct
   - Color contrast ≥ 4.5:1
   - Touch targets ≥ 44x44px

7. ✅ User Experience (HIGH)
   - Optimistic UI instant (<50ms)
   - Visual feedback clear (toasts)
   - Error handling UX good
   - Mobile responsive (320px+)
   - No console errors

8. ✅ Integration (MEDIUM)
   - BookmarkButton added to episode cards
   - BookmarkButton added to episode detail pages
   - Favorites link in navigation
   - No regressions in existing components

**Manual Testing Required**:
1. Start dev server: npm run dev
2. Test bookmark flow in browser:
   - Bookmark an episode (heart fills instantly?)
   - Navigate to /favorites (episode appears?)
   - Unbookmark (episode removed?)
   - Reload page (state persists?)
3. Test keyboard navigation (Tab, Enter, Space)
4. Test with screen reader (VoiceOver/NVDA)
5. Test on mobile (320px width in DevTools)

**Pass/Fail Criteria**:
- PASS: Zero CRITICAL issues AND zero HIGH issues
- FAIL: Any CRITICAL issues OR unresolved HIGH issues

Generate a code review report with PASS/FAIL decision in:
docs/reports/F032-Part2-code-review-report.md

Use this structure:
1. Executive Summary (PASS or FAIL decision)
2. Checklist Results (all 8 checklists)
3. Issues Found (categorized by severity)
4. Test Coverage Report
5. Accessibility Report
6. User Experience Report
7. Recommendations
8. Conclusion (final decision with rationale)

Begin systematic review now, including manual browser testing.
```

---

## Fixer Agent Prompt

**When to use**: Only if Code Reviewer Agent returns FAIL status

**Copy this prompt exactly**:

```
You are an AI Fixer Agent resolving code review issues for feature F032-Part2: Episode Bookmarking/Favorites - Frontend UI.

**Design Document**: docs/design/F032-Part2-Frontend-UI.md
**Failed Code Review Report**: docs/reports/F032-Part2-code-review-report.md

The code review FAILED. Please:

1. Read the failed code review report completely
2. Identify all CRITICAL and HIGH severity issues
3. Fix each issue following the "Fix Required" instructions
4. Maintain or improve test coverage (must stay ≥ 85% components, ≥ 90% hooks)
5. Re-run all tests to ensure they pass
6. Test fixes manually in browser
7. Document all fixes made

**Fixing Workflow**:
- Address CRITICAL issues first (blocking issues)
- Then address HIGH issues
- MEDIUM issues can be deferred if time-constrained
- LOW issues are optional

**For each fix**:
1. Understand the issue from review report
2. Write a test that would catch the issue (if missing)
3. Fix the code to resolve the issue
4. Verify the test passes
5. Test manually in browser (if UX issue)
6. Document the fix

**Common Fix Categories**:

**Optimistic UI Issues**:
- If bookmark doesn't update instantly, add optimistic update to mutation
- If optimistic update not reverted on error, add onError handler

**Accessibility Issues**:
- Add missing ARIA labels: aria-label, aria-pressed
- Add keyboard support: handle Enter/Space keypresses
- Fix color contrast: use darker colors
- Increase touch target size: min 44x44px

**Test Coverage Issues**:
- Add missing tests for error paths
- Add tests for edge cases (empty state, pagination)
- Mock API calls correctly in tests

**Mobile Issues**:
- Add responsive breakpoints: sm, md, lg
- Increase touch targets: padding or min-height/width
- Test at 320px, 768px, 1024px widths

**After fixing all CRITICAL and HIGH issues**:
1. Run full test suite: npm run test
2. Run coverage: npm run test:coverage
3. Run E2E tests: npm run test:e2e
4. Run linting: npm run lint
5. Start dev server and test manually
6. Verify all checks pass

Create a fix report in:
docs/reports/F032-Part2-fix-report.md

Include:
- List of issues fixed (reference issue numbers from review)
- Changes made for each fix
- Test coverage after fixes
- Manual testing results
- Screenshots of fixes (if visual changes)
- Verification that all checks pass

After completing fixes, request a NEW code review (return to Code Reviewer Agent).

Begin fixing issues now.
```

---

## Agent Launch Workflow

### Step-by-Step Process

#### Step 1: Verify Prerequisites

**Before launching Frontend Developer Agent**, verify:
- ✅ F032-Part1 (Backend API) is complete
- ✅ Backend API deployed and accessible
- ✅ Backend API endpoints tested (use Postman/curl)
- ✅ Backend API documentation at /docs shows bookmark endpoints

**Verification Commands**:
```bash
# Check backend is running
curl http://localhost:8000/docs

# Test bookmark API endpoints
# (Replace <token> with actual JWT token)
curl -X GET http://localhost:8000/api/v1/bookmarks/status/1 \
  -H "Authorization: Bearer <token>"
```

---

#### Step 2: Launch Frontend Developer Agent

1. Copy the "Frontend Developer Agent Prompt" above
2. Paste into Claude Code interface
3. Developer Agent will implement F032-Part2 following TDD
4. Wait for implementation report in `docs/reports/F032-Part2-implementation-report.md`

**Expected Duration**: 6-8 hours (agent time)

**Progress Monitoring**:
```bash
# Watch files being created
watch -n 5 'git status'

# Check test progress
npm run test -- --watch

# Check coverage
npm run test:coverage
```

---

#### Step 3: Launch Code Reviewer Agent

1. Copy the "Code Reviewer Agent Prompt" above
2. Paste into Claude Code interface
3. Code Reviewer Agent will systematically verify implementation
4. Agent will perform manual browser testing
5. Wait for code review report in `docs/reports/F032-Part2-code-review-report.md`

**Expected Duration**: 2-3 hours (agent time)

**What the Agent Will Do**:
- Run all automated tests
- Check test coverage
- Run E2E tests
- Start dev server for manual testing
- Test keyboard navigation
- Test with screen reader (if available)
- Test on mobile (DevTools Device Mode)
- Generate comprehensive report

---

#### Step 4A: If Review PASSES

✅ **Implementation is complete and ready for merge!**

Next steps:
1. Merge F032-Part2 to main branch
2. Deploy to staging for QA testing
3. Feature complete (F032-Part1 + Part2)
4. Announce feature to users

**Feature is now LIVE** 🎉

---

#### Step 4B: If Review FAILS

❌ **Implementation has issues that must be fixed**

Next steps:
1. Copy the "Fixer Agent Prompt" above
2. Paste into Claude Code interface
3. Fixer Agent will resolve all CRITICAL and HIGH issues
4. Wait for fix report in `docs/reports/F032-Part2-fix-report.md`
5. Return to Step 3 (launch Code Reviewer Agent again)

**Expected Duration**: 2-4 hours (agent time)

---

## Verification Commands

Use these commands to verify agent work:

### After Frontend Developer Agent

```bash
cd frontend

# Check files created
ls components/bookmarks/BookmarkButton.tsx
ls app/favorites/page.tsx
ls hooks/useBookmarks.ts
ls lib/api/bookmarks.ts

# Run tests
npm run test

# Check coverage
npm run test:coverage
open coverage/index.html

# Run E2E tests
npm run test:e2e

# Start dev server for manual testing
npm run dev
open http://localhost:3000/favorites
```

### After Code Reviewer Agent

```bash
# Read review report
cat docs/reports/F032-Part2-code-review-report.md

# Check PASS/FAIL decision
grep "Decision:" docs/reports/F032-Part2-code-review-report.md

# View issues found
grep "Issue #" docs/reports/F032-Part2-code-review-report.md
```

### After Fixer Agent

```bash
# Read fix report
cat docs/reports/F032-Part2-fix-report.md

# Verify fixes applied
npm run test
npm run test:coverage
npm run test:e2e
npm run lint

# Test manually
npm run dev
open http://localhost:3000
```

---

## Expected Outputs

### Frontend Developer Agent Output

**Files Created**:
- `frontend/lib/api/bookmarks.ts` - API client
- `frontend/lib/api/bookmarks.test.ts` - API client tests (8 tests)
- `frontend/hooks/useBookmarks.ts` - TanStack Query hooks
- `frontend/hooks/useBookmarks.test.ts` - Hook tests (13 tests)
- `frontend/components/bookmarks/BookmarkButton.tsx` - Main component
- `frontend/components/bookmarks/BookmarkButton.test.tsx` - Component tests (10 tests)
- `frontend/app/favorites/page.tsx` - Favorites page
- `frontend/app/favorites/page.test.tsx` - Page tests (8 tests)
- `frontend/tests/e2e/bookmarks.spec.ts` - E2E tests (11 tests)

**Files Modified**:
- `frontend/components/episodes/EpisodeCard.tsx` - Add BookmarkButton
- `frontend/app/episodes/[id]/page.tsx` - Add BookmarkButton
- `frontend/components/layout/Navigation.tsx` - Add Favorites link

**Report Generated**:
- `docs/reports/F032-Part2-implementation-report.md`

**Test Results**:
- Total tests: 50 (39 unit/component + 11 E2E)
- All tests passing
- Component coverage ≥ 85%
- Hook coverage ≥ 90%

---

### Code Reviewer Agent Output

**Report Generated**:
- `docs/reports/F032-Part2-code-review-report.md`

**Contains**:
- Executive Summary with PASS/FAIL decision
- Results for all 8 verification checklists
- List of issues found (if any) with severity levels
- Test coverage statistics
- Accessibility report (keyboard, screen reader, contrast)
- User experience report (optimistic UI, animations, mobile)
- Recommendations
- Final conclusion

---

### Fixer Agent Output (if needed)

**Files Modified**:
- Various files to fix CRITICAL and HIGH issues

**Report Generated**:
- `docs/reports/F032-Part2-fix-report.md`

**Contains**:
- List of issues fixed
- Changes made for each issue
- Updated test coverage
- Manual testing results
- Verification results

---

## Manual Testing Checklist

After agents complete, manually verify:

### Bookmark Flow
- [ ] Navigate to episodes page
- [ ] Click heart icon on episode card
- [ ] Heart fills immediately (<100ms)
- [ ] Toast notification appears: "Added to Favorites"
- [ ] Navigate to /favorites
- [ ] Bookmarked episode appears in list
- [ ] Click heart to unbookmark
- [ ] Episode removed from list immediately
- [ ] Toast notification: "Removed from Favorites"
- [ ] Reload page
- [ ] Bookmark state persists correctly

### Keyboard Navigation
- [ ] Tab to bookmark button (focus visible?)
- [ ] Press Enter (toggles bookmark?)
- [ ] Press Space (toggles bookmark?)
- [ ] Tab through favorites page (all interactive elements reachable?)
- [ ] Escape closes toast notifications

### Screen Reader
- [ ] Enable VoiceOver (macOS: Cmd+F5) or NVDA (Windows)
- [ ] Navigate to bookmark button
- [ ] Screen reader announces: "Bookmark episode" or "Remove from favorites"
- [ ] Activate button
- [ ] Screen reader announces state change
- [ ] Navigate to favorites page
- [ ] Screen reader announces page title and bookmark count

### Mobile
- [ ] Open DevTools Device Mode (Ctrl+Shift+M)
- [ ] Select iPhone 12 or Pixel 5
- [ ] Test bookmark button (tap works?)
- [ ] Test at 320px width (layout works?)
- [ ] Touch targets ≥44x44px (verify with ruler)
- [ ] Favorites page scrollable
- [ ] No horizontal scroll

### Error Handling
- [ ] Block /api/v1/bookmarks in DevTools Network tab
- [ ] Try to bookmark an episode
- [ ] Error toast appears: "Failed to update bookmark"
- [ ] Optimistic update reverted (heart back to unfilled)
- [ ] Unblock network
- [ ] Retry bookmark (works now?)

---

## Troubleshooting

### Frontend Developer Agent Issues

**Issue**: Agent skips TDD and writes components first
**Solution**: Stop agent, remind to follow RED-GREEN-REFACTOR, restart from tests

**Issue**: Test coverage below 85%
**Solution**: Agent must write more tests before continuing

**Issue**: Optimistic UI not working
**Solution**: Check TanStack Query mutation onMutate/onError hooks

**Issue**: E2E tests failing
**Solution**: Check test selectors (use data-testid), check API mocking

### Code Reviewer Agent Issues

**Issue**: Review too lenient (ignores issues)
**Solution**: Re-launch with emphasis on severity criteria

**Issue**: Review too strict (fails on LOW issues)
**Solution**: Remind agent that LOW issues don't block merge

**Issue**: Can't run manual tests
**Solution**: Provide agent with instructions to start dev server

### Fixer Agent Issues

**Issue**: Fixes break existing tests
**Solution**: Agent must maintain test coverage while fixing

**Issue**: Only fixes MEDIUM/LOW issues
**Solution**: Remind agent to prioritize CRITICAL and HIGH issues first

**Issue**: Can't reproduce UX issues
**Solution**: Provide specific reproduction steps from review report

---

## Success Criteria

### Part 2 Implementation is Complete When:

✅ All agent prompts successfully executed
✅ Code review PASSES (zero CRITICAL, zero HIGH issues)
✅ All 50 tests pass (39 unit/component + 11 E2E)
✅ Test coverage ≥ 85% components, ≥ 90% hooks
✅ Optimistic UI working (instant feedback)
✅ Keyboard navigation working
✅ Screen reader accessible
✅ Mobile responsive (320px+)
✅ No console errors or warnings
✅ Implementation report generated
✅ Code review report shows PASS

### F032 Feature is Complete When:

✅ Part 1 (Backend API) complete and deployed
✅ Part 2 (Frontend UI) complete and merged
✅ End-to-end testing complete (backend + frontend)
✅ QA testing passed
✅ Feature deployed to production
✅ Documentation updated
✅ Users can bookmark and view favorites

---

**Agent Launch Guide Complete - Use these prompts to execute F032-Part2!**

---

**Document End - F032-Part2 Agent Launch Prompts**
