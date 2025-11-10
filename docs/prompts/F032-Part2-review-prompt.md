# F032-Part2 Code Review Prompt: Episode Bookmarking Frontend UI

**Agent Type**: Code Reviewer Agent
**Feature**: F032-Part2 - Episode Bookmarking/Favorites - Frontend UI
**Design Document**: `docs/design/F032-Part2-Frontend-UI.md`
**Implementation Prompt**: `docs/prompts/F032-Part2-implementation-prompt.md`
**Review Mode**: Systematic validation with PASS/FAIL decision

---

## Instructions for AI Code Reviewer Agent

You are an AI Code Reviewer Agent reviewing the frontend implementation of F032-Part2 (Episode Bookmarking UI). Your job is to systematically verify that the implementation meets all requirements from the design document, follows TDD principles, and provides an excellent user experience.

**CRITICAL**: This review must result in a **PASS** or **FAIL** decision based on severity levels defined below.

---

## Review Workflow

### Step 1: Read Required Documents

Before starting the review, read these documents completely:

1. **Design Document**: `docs/design/F032-Part2-Frontend-UI.md`
2. **Implementation Prompt**: `docs/prompts/F032-Part2-implementation-prompt.md`
3. **Project Guidelines**: `CLAUDE.md`
4. **Architecture**: `docs/architecture.md`

### Step 2: Execute Verification Checklists

Work through each checklist in order. Document all findings with severity levels.

### Step 3: Manual Testing

Perform manual testing in browser to verify UX quality.

### Step 4: Generate Review Report

Create a comprehensive report with PASS/FAIL decision.

---

## Severity Levels & Pass/Fail Criteria

### CRITICAL 🔴 (Must Fix Before Merge)

Issues that BLOCK merge:

- **Broken Functionality**: Bookmark button doesn't work, favorites page crashes
- **Missing Features**: Required components not implemented
- **Accessibility Failures**: No keyboard support, screen reader broken
- **Test Coverage < 85%**: Overall coverage below threshold
- **E2E Tests Failing**: Any E2E test not passing
- **Security Issues**: Exposed API keys, XSS vulnerabilities

**Pass Criteria**: **ZERO CRITICAL issues**

---

### HIGH 🟠 (Should Fix Before Merge)

Issues that SHOULD be fixed:

- **Missing Optimistic UI**: Slow feedback on user actions
- **Poor Error Handling**: No error messages, silent failures
- **Missing Tests**: Critical code paths not tested
- **Console Errors**: Errors or warnings in browser console
- **Mobile Issues**: Broken layout on mobile devices
- **Accessibility Gaps**: Some keyboard shortcuts missing, color contrast issues

**Pass Criteria**: **ZERO HIGH issues** (or all documented and approved)

---

### MEDIUM 🟡 (Should Fix, Can Defer)

Issues that should be fixed but can be deferred:

- **Code Style**: Inconsistent naming, missing comments
- **Performance**: Unnecessary re-renders, missing memoization
- **Animation Polish**: Animations too fast/slow, not smooth
- **Edge Case Tests**: Uncommon scenarios not tested

**Pass Criteria**: Acknowledged and tracked (issue created)

---

### LOW ⚪ (Nice to Have)

Suggestions, not requirements:

- **Component Extraction**: Could extract smaller components
- **TypeScript Improvements**: Could use more specific types
- **Animation Enhancements**: Could add more delight

**Pass Criteria**: No action required

---

## Verification Checklists

### ✅ Checklist 1: Component Implementation ⚠️ CRITICAL

**Triggered**: ALWAYS

```markdown
[ ] 1. BookmarkButton Component Exists
    - File: frontend/components/bookmarks/BookmarkButton.tsx
    - Component exported correctly
    - Props interface defined (BookmarkButtonProps)

[ ] 2. BookmarkButton Features Working
    - Renders heart icon (filled when bookmarked, empty when not)
    - Clicking toggles bookmark state
    - Optimistic UI updates immediately (<100ms)
    - Loading state shows pulse animation
    - Error state shows shake animation
    - Hover effect scales icon to 1.1
    - Click animation (scale down, bounce, settle)

[ ] 3. BookmarkButton Variants
    - icon-only variant works
    - with-text variant works
    - Shows correct text: "Add to Favorites" / "Remove from Favorites"
    - All sizes work: sm, md, lg

[ ] 4. Favorites Page Exists
    - File: frontend/app/favorites/page.tsx
    - Page accessible at /favorites
    - Page renders without errors

[ ] 5. Favorites Page Features
    - Shows loading skeletons during initial fetch
    - Displays bookmarked episodes after load
    - Shows empty state when no bookmarks (illustration + message)
    - Pagination works ("Load More" button)
    - Episode count updates correctly
    - Error state with retry button
    - Each episode card has bookmark button
```

**Auto-Fail Criteria**:
- ❌ BookmarkButton component doesn't exist
- ❌ Favorites page doesn't exist or crashes
- ❌ Bookmark action doesn't work
- ❌ Missing optimistic UI (UI doesn't update immediately)

**Verification Steps**:
```bash
# Check files exist
ls frontend/components/bookmarks/BookmarkButton.tsx
ls frontend/app/favorites/page.tsx

# Start dev server
cd frontend
npm run dev

# Open browser
open http://localhost:3000/favorites

# Manual testing:
# 1. Click bookmark button on episode card
# 2. Verify heart fills immediately
# 3. Verify toast notification appears
# 4. Reload page, verify heart still filled
# 5. Navigate to /favorites
# 6. Verify bookmarked episode appears
# 7. Click heart to unbookmark
# 8. Verify episode removed from list
```

---

### ✅ Checklist 2: State Management (TanStack Query) ⚠️ CRITICAL

**Triggered**: ALWAYS

```markdown
[ ] 1. Hooks Exist
    - File: frontend/hooks/useBookmarks.ts
    - Exports: useBookmark, useBookmarks, useBookmarkStatus (optional)

[ ] 2. useBookmark Hook Features
    - Returns: isBookmarked, bookmarkId, isLoading, toggleBookmark
    - Fetches initial bookmark status from API
    - toggleBookmark creates or deletes bookmark
    - Optimistic update applied immediately
    - Optimistic update reverted on error
    - Query invalidation after successful mutation

[ ] 3. useBookmarks Hook Features
    - Fetches paginated list of bookmarks
    - Returns: bookmarks array, total, page, totalPages
    - Supports page and pageSize parameters
    - Data cached correctly (staleTime: 2-5 minutes)

[ ] 4. Query Keys Defined
    - Query keys defined in BOOKMARKS_KEYS object
    - Query keys hierarchical (e.g., ['bookmarks', 'list', page])
    - Query invalidation uses correct keys

[ ] 5. Error Handling
    - Mutations have onError handlers
    - Errors revert optimistic updates
    - Errors propagate to components
```

**Auto-Fail Criteria**:
- ❌ Hooks don't exist
- ❌ No optimistic updates (slow UX)
- ❌ Optimistic updates not reverted on error
- ❌ Query invalidation missing (stale data)

**Verification Steps**:
```bash
# Check hook file exists
cat frontend/hooks/useBookmarks.ts

# Check for optimistic updates in code
grep -A 10 "onMutate" frontend/hooks/useBookmarks.ts

# Check for error rollback
grep -A 5 "onError" frontend/hooks/useBookmarks.ts
```

---

### ✅ Checklist 3: API Integration ⚠️ CRITICAL

**Triggered**: ALWAYS

```markdown
[ ] 1. API Client Exists
    - File: frontend/lib/api/bookmarks.ts
    - Exports: bookmarksApi object with 4 methods

[ ] 2. API Methods Implemented
    - create(episodeId): Creates bookmark
    - delete(bookmarkId): Deletes bookmark
    - list(page, pageSize): Lists bookmarks
    - checkStatus(episodeId): Checks bookmark status

[ ] 3. TypeScript Interfaces
    - BookmarkResponse interface defined
    - BookmarkWithEpisode interface defined
    - BookmarkListResponse interface defined
    - BookmarkStatusResponse interface defined
    - Interfaces match backend schemas (camelCase)

[ ] 4. API Endpoints Correct
    - POST /api/v1/bookmarks
    - DELETE /api/v1/bookmarks/{bookmark_id}
    - GET /api/v1/bookmarks?page=X&page_size=Y
    - GET /api/v1/bookmarks/status/{episode_id}

[ ] 5. Error Handling
    - API errors caught and handled
    - Error messages extracted from response
    - Network errors handled gracefully
```

**Auto-Fail Criteria**:
- ❌ API client doesn't exist
- ❌ API endpoints don't match backend (Part 1)
- ❌ TypeScript interfaces don't match backend schemas
- ❌ No error handling for failed API calls

**Verification Steps**:
```bash
# Check API client exists
cat frontend/lib/api/bookmarks.ts

# Verify endpoints match backend
grep "'/bookmarks'" frontend/lib/api/bookmarks.ts

# Check TypeScript interfaces
grep "interface.*Response" frontend/lib/api/bookmarks.ts

# Test API integration (requires backend running)
cd frontend
npm run dev
# Open browser DevTools Network tab
# Click bookmark button
# Verify POST request to /api/v1/bookmarks
# Verify response matches BookmarkResponse interface
```

---

### ✅ Checklist 4: Test Coverage ⚠️ CRITICAL

**Triggered**: ALWAYS

```markdown
[ ] 1. Component Tests Exist
    - File: frontend/components/bookmarks/BookmarkButton.test.tsx
    - Minimum 10 tests for BookmarkButton
    - File: frontend/app/favorites/page.test.tsx (or similar)
    - Minimum 8 tests for Favorites page

[ ] 2. Hook Tests Exist
    - File: frontend/hooks/useBookmarks.test.ts
    - Minimum 8 tests for useBookmark
    - Minimum 5 tests for useBookmarks

[ ] 3. API Client Tests Exist
    - File: frontend/lib/api/bookmarks.test.ts
    - Minimum 8 tests for API methods

[ ] 4. All Tests Pass
    - npm run test shows 100% pass rate
    - No skipped tests
    - No failing tests
    - No flaky tests (run tests 3 times to verify)

[ ] 5. Test Coverage
    - Run: npm run test:coverage
    - Component coverage ≥ 85%
    - Hook coverage ≥ 90%
    - Overall coverage ≥ 85%
```

**Auto-Fail Criteria**:
- ❌ Test coverage < 85% overall
- ❌ Hook coverage < 90%
- ❌ Any tests failing
- ❌ Critical code paths not tested (bookmark toggle, error handling)

**Verification Commands**:
```bash
cd frontend

# Run all tests
npm run test

# Run with coverage
npm run test:coverage

# Check coverage report
open coverage/index.html

# Count tests
npm run test -- --listTests | wc -l

# Run tests 3 times to check for flakiness
npm run test && npm run test && npm run test
```

---

### ✅ Checklist 5: E2E Tests (Playwright) ⚠️ HIGH

**Triggered**: ALWAYS

```markdown
[ ] 1. E2E Test File Exists
    - File: frontend/tests/e2e/bookmarks.spec.ts
    - File contains Playwright tests

[ ] 2. Bookmark Flow Tests (6 tests)
    - User can bookmark episode from episode card
    - Bookmark persists after page reload
    - User can view all bookmarks on Favorites page
    - User can unbookmark from Favorites page
    - Bookmark count updates correctly
    - Empty state shows when no bookmarks

[ ] 3. Cross-Tab Sync Tests (2 tests)
    - Bookmarking in Tab A updates Tab B
    - Unbookmarking in Tab A updates Tab B

[ ] 4. Error Handling Tests (3 tests)
    - Error shown when bookmark API fails
    - Optimistic update reverted on error
    - Retry works after error

[ ] 5. All E2E Tests Pass
    - npm run test:e2e shows 100% pass rate
    - Tests run reliably (not flaky)
    - Tests use proper selectors (data-testid, ARIA roles)
```

**Auto-Fail Criteria**:
- ❌ E2E test file doesn't exist
- ❌ Any E2E test failing
- ❌ Less than 11 E2E tests
- ❌ Tests are flaky (fail randomly)

**Verification Commands**:
```bash
cd frontend

# Run E2E tests
npm run test:e2e

# Run in headed mode (see browser)
npm run test:e2e -- --headed

# Run specific test file
npm run test:e2e -- bookmarks.spec.ts

# Check test count
grep "test(" tests/e2e/bookmarks.spec.ts | wc -l
```

---

### ✅ Checklist 6: Accessibility ⚠️ HIGH

**Triggered**: ALWAYS

```markdown
[ ] 1. Keyboard Navigation
    - BookmarkButton focusable with Tab
    - Enter/Space toggles bookmark
    - Focus indicator visible
    - All interactive elements keyboard accessible

[ ] 2. ARIA Labels
    - BookmarkButton has aria-label
      * "Bookmark episode" when unbookmarked
      * "Remove from favorites" when bookmarked
    - BookmarkButton has aria-pressed={isBookmarked}
    - Heart icon has aria-hidden="true"
    - Favorites page has proper headings hierarchy

[ ] 3. Screen Reader Support
    - Test with VoiceOver (macOS) or NVDA (Windows)
    - Screen reader announces bookmark state changes
    - Toast notifications announced
    - Loading states announced
    - Error messages announced

[ ] 4. Color Contrast
    - Text contrast ≥ 4.5:1 (WCAG AA)
    - Icon contrast ≥ 3:1
    - Red heart visible against background
    - Use axe DevTools or similar to verify

[ ] 5. Touch Targets (Mobile)
    - BookmarkButton ≥ 44x44px on mobile
    - All interactive elements ≥ 44x44px
    - Sufficient spacing between touch targets

[ ] 6. Motion Preferences
    - Animations respect prefers-reduced-motion
    - Fallback to simple transitions
```

**Auto-Fail Criteria**:
- ❌ No keyboard support (Tab/Enter/Space don't work)
- ❌ Missing ARIA labels
- ❌ Screen reader can't announce bookmark state
- ❌ Color contrast below WCAG AA

**Verification Steps**:
```bash
# Start dev server
cd frontend
npm run dev

# Manual testing:
# 1. Tab to bookmark button (focus visible?)
# 2. Press Enter/Space (toggles bookmark?)
# 3. Open VoiceOver (Cmd+F5 on macOS)
# 4. Navigate to bookmark button (announces label?)
# 5. Activate button (announces state change?)

# Use axe DevTools (Chrome extension)
# 1. Open DevTools
# 2. Go to "Axe" tab
# 3. Click "Analyze"
# 4. Check for violations

# Check contrast with color picker
# 1. Right-click red heart
# 2. Inspect element
# 3. Check color value
# 4. Use contrast checker (e.g., WebAIM)
```

---

### ✅ Checklist 7: User Experience ⚠️ HIGH

**Triggered**: ALWAYS

```markdown
[ ] 1. Optimistic UI Performance
    - Bookmark action updates UI in < 50ms (feels instant)
    - No perceived lag between click and visual feedback
    - Loading spinner appears only if API takes > 500ms

[ ] 2. Visual Feedback
    - Toast notification appears on bookmark/unbookmark
    - Toast duration appropriate (2-3 seconds)
    - Toast doesn't block user interaction
    - Heart animation smooth and delightful

[ ] 3. Error Handling UX
    - Error messages clear and actionable
    - Errors don't crash the app
    - User can retry failed actions
    - Optimistic updates reverted on error (no stale state)

[ ] 4. Mobile Experience
    - Bookmark button visible and usable on mobile
    - Touch targets large enough (≥44x44px)
    - Favorites page scrollable on mobile
    - No horizontal scroll
    - Responsive breakpoints work (320px, 768px, 1024px)

[ ] 5. Loading States
    - Skeleton loaders on initial page load
    - Loading states don't block user interaction
    - Pagination loading state on "Load More"
    - Graceful degradation if slow network

[ ] 6. Animations
    - Heart fill animation smooth
    - Shake animation on error clear but not jarring
    - Scale animations on hover/click feel right
    - No layout shift during animations
    - Respect prefers-reduced-motion
```

**Verification Steps**:
```bash
# Start dev server
cd frontend
npm run dev

# Manual UX testing:
# 1. Click bookmark button
#    - Does heart fill immediately?
#    - Does toast appear?
#    - Is animation smooth?
# 2. Simulate slow network (DevTools > Network > Slow 3G)
#    - Does loading state show?
#    - Can user still interact with UI?
# 3. Simulate API error (block /api/v1/bookmarks in DevTools)
#    - Does error message appear?
#    - Does optimistic update revert?
#    - Can user retry?
# 4. Test on mobile (DevTools > Device Mode)
#    - Are touch targets big enough?
#    - Is layout responsive?
#    - Does bookmark button work on touch?
# 5. Test animations
#    - Are animations smooth?
#    - Do animations cause layout shift?
```

---

### ✅ Checklist 8: Integration with Existing Components 📊 MEDIUM

**Triggered**: ALWAYS

```markdown
[ ] 1. Episode Cards Integration
    - BookmarkButton added to episode cards
    - Button positioned in top-right corner
    - Button doesn't overlap other elements
    - Button works on all episode card variants

[ ] 2. Episode Detail Page Integration
    - BookmarkButton added to episode detail page
    - Button positioned near play button
    - Uses "with-text" variant
    - Text updates correctly ("Add to Favorites" / "Remove from Favorites")

[ ] 3. Navigation Integration
    - "Favorites" link added to main navigation
    - Link shows heart icon
    - Link visible only when user authenticated
    - Link navigates to /favorites
    - Active state on /favorites page

[ ] 4. No Regressions
    - Existing episode cards still work
    - Episode detail page still works
    - Navigation still works
    - No console errors introduced
```

**Verification Steps**:
```bash
# Start dev server
cd frontend
npm run dev

# Manual testing:
# 1. Navigate to episodes list
#    - Verify bookmark button on each card
#    - Click a few, verify they work
# 2. Click an episode to view details
#    - Verify bookmark button present
#    - Verify "with-text" variant used
#    - Click to bookmark, verify text changes
# 3. Check navigation
#    - Verify "Favorites" link present (when authenticated)
#    - Click link, verify navigates to /favorites
#    - Verify active state on /favorites page
# 4. Open console
#    - Verify no errors or warnings
```

---

## Review Execution Steps

### Step 1: Run All Tests

```bash
cd frontend

# Unit/Component tests
npm run test

# Coverage report
npm run test:coverage

# E2E tests
npm run test:e2e

# Expected results:
# - All tests pass (100% pass rate)
# - Component coverage ≥ 85%
# - Hook coverage ≥ 90%
# - All 11 E2E tests pass
```

### Step 2: Manual Browser Testing

```bash
# Start dev server
npm run dev

# Open browser
open http://localhost:3000

# Test bookmark flow:
# 1. Login as test user
# 2. Navigate to episodes list
# 3. Click bookmark on an episode
#    - Verify heart fills immediately
#    - Verify toast appears
# 4. Navigate to /favorites
#    - Verify episode appears in list
# 5. Click heart to unbookmark
#    - Verify episode removed from list
# 6. Reload page
#    - Verify bookmark state persists
```

### Step 3: Accessibility Testing

```bash
# Keyboard testing:
# 1. Tab through page (focus visible?)
# 2. Tab to bookmark button (focus indicator?)
# 3. Press Enter (toggles bookmark?)

# Screen reader testing (macOS):
# 1. Enable VoiceOver (Cmd+F5)
# 2. Navigate to bookmark button (announces label?)
# 3. Activate button (announces state change?)

# Contrast testing:
# 1. Install axe DevTools (Chrome extension)
# 2. Run accessibility scan
# 3. Check for contrast violations
```

### Step 4: Mobile Testing

```bash
# Chrome DevTools Device Mode:
# 1. Open DevTools (F12)
# 2. Toggle device toolbar (Ctrl+Shift+M)
# 3. Select mobile device (iPhone 12, Pixel 5)
# 4. Test bookmark interactions
# 5. Check layout at 320px width
# 6. Verify touch targets ≥44x44px
```

---

## Issue Tracking Template

For each issue found, document using this format:

### Issue Template

```markdown
## Issue #N: [Title]

**Severity**: CRITICAL | HIGH | MEDIUM | LOW
**Category**: Component | State | API | Tests | Accessibility | UX | Integration
**Location**: [File path and line number]

**Description**:
[Clear description of the issue]

**Current Behavior**:
[What currently happens]

**Expected Behavior**:
[What should happen according to design doc]

**Fix Required**:
[Specific steps to fix the issue]

**Verification**:
[How to verify the fix works]
```

---

## Review Report Template

**File**: `docs/reports/F032-Part2-code-review-report.md`

```markdown
# F032-Part2 Code Review Report

**Feature**: Episode Bookmarking/Favorites - Frontend UI
**Review Date**: YYYY-MM-DD
**Reviewer**: AI Code Reviewer Agent
**Implementation Status**: Complete
**Review Status**: PASS | FAIL

---

## Executive Summary

[Brief summary of review findings]

- Total Issues Found: X
  - CRITICAL: X
  - HIGH: X
  - MEDIUM: X
  - LOW: X

**Decision**: PASS | FAIL

---

## Checklist Results

### ✅ Component Implementation: PASS | FAIL
[Details of verification]

### ✅ State Management: PASS | FAIL
[Details of verification]

### ✅ API Integration: PASS | FAIL
[Details of verification]

### ✅ Test Coverage: PASS | FAIL
[Details of verification]

### ✅ E2E Tests: PASS | FAIL
[Details of verification]

### ✅ Accessibility: PASS | FAIL
[Details of verification]

### ✅ User Experience: PASS | FAIL
[Details of verification]

### ✅ Integration: PASS | FAIL
[Details of verification]

---

## Issues Found

[List all issues using Issue Template format]

---

## Test Coverage Report

- Component Coverage: X%
- Hook Coverage: X%
- Overall Coverage: X%
- Total Tests: X
  - Component Tests: X
  - Hook Tests: X
  - API Tests: X
  - E2E Tests: X

---

## Accessibility Report

- Keyboard Navigation: PASS | FAIL
- Screen Reader: PASS | FAIL
- Color Contrast: PASS | FAIL
- Touch Targets: PASS | FAIL
- WCAG 2.1 AA: PASS | FAIL

---

## User Experience Report

- Optimistic UI: Instant | Slow
- Visual Feedback: Clear | Confusing
- Error Handling: Good | Poor
- Mobile Experience: Excellent | Issues
- Animations: Smooth | Janky

---

## Recommendations

[List recommendations for improvement]

---

## Conclusion

[Final assessment and decision]

**Decision**: PASS | FAIL

**Rationale**: [Explain decision based on severity criteria]

**Next Steps**:
- If PASS: Ready for merge and deployment
- If FAIL: Developer must fix all CRITICAL and HIGH issues

---

**Review Complete**
```

---

## Pass/Fail Decision Matrix

### PASS Criteria

Implementation PASSES code review if ALL of the following are true:

- ✅ **ZERO CRITICAL issues**
- ✅ **ZERO HIGH issues** (or all documented and approved)
- ✅ All tests pass (100% pass rate)
- ✅ Test coverage ≥ 85% components, ≥ 90% hooks
- ✅ All 11 E2E tests passing
- ✅ Keyboard navigation working
- ✅ Screen reader accessible
- ✅ Mobile responsive
- ✅ No console errors or warnings

### FAIL Criteria

Implementation FAILS code review if ANY of the following are true:

- ❌ **ANY CRITICAL issues found**
- ❌ **ANY unresolved HIGH issues**
- ❌ Test coverage < 85%
- ❌ Any tests failing
- ❌ E2E tests not working
- ❌ Keyboard navigation broken
- ❌ Screen reader inaccessible
- ❌ Major mobile issues
- ❌ Console errors present

---

## Final Review Decision

After completing all checklists, make the final decision:

### If PASS:
1. Generate review report with PASS decision
2. Document any MEDIUM/LOW issues for future improvement
3. Mark implementation as ready for merge
4. Feature complete (F032-Part1 + Part2)

### If FAIL:
1. Generate review report with FAIL decision
2. List all CRITICAL and HIGH issues with fix instructions
3. Return to Frontend Developer Agent for fixes
4. Schedule re-review after fixes complete

---

**Review Complete - Execute with thoroughness and attention to UX quality!**

---

**Document End - F032-Part2 Code Review Prompt**
