# Code Review Prompt: F037-Part2 - Episode Likes/Reactions (Frontend)

**Feature ID**: F037-Part2
**Design Document**: `docs/design/F037-Part2-Frontend-Integration.md`
**Implementation Report**: `docs/reports/F037-Part2-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09
**Dependencies**: F037-Part1 (Backend + API) MUST BE COMPLETE

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the frontend implementation of episode likes/reactions for PodForger.

**Feature**: Episode Likes/Reactions - Frontend Integration
**Design Document**: `docs/design/F037-Part2-Frontend-Integration.md`

Your mission is to thoroughly review the frontend implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/F037-Part2-Frontend-Integration.md`
- [x] Implementation report: `docs/reports/F037-Part2-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)

**Understand**:
- **Expected**: 4 components, 1 page, 52+ tests, TanStack Query integration, accessible, responsive
- **Acceptance Criteria**: See design doc Section 1.5 "Success Criteria"
- **Critical Verification Points**:
  - All components render correctly
  - All tests pass (component + E2E)
  - TanStack Query optimistic updates work
  - Accessible (keyboard, ARIA, screen reader)
  - Responsive (320px-2560px)
  - Error states handled

---

### 2. Review Process

You will review the code in **5 stages**:

```
Stage 1: Component Implementation ⚠️ CRITICAL
Stage 2: Test Coverage & Quality ⚠️ CRITICAL
Stage 3: TanStack Query Integration ⚠️ HIGH
Stage 4: Accessibility Review ⚠️ HIGH
Stage 5: UI/UX & Responsiveness 📊 MEDIUM
```

For each stage:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels (CRITICAL 🔴, HIGH 🟠, MEDIUM 🟡, LOW ⚪)
4. Make PASS/FAIL determination

---

## Stage 1: Component Implementation ⚠️ CRITICAL

### 1.1 Component Existence Verification

**Commands to Run**:
```bash
# Check component files exist
ls -la frontend/components/episodes/LikeButton.tsx
ls -la frontend/components/episodes/LikeCount.tsx
ls -la frontend/components/episodes/PopularEpisodesSection.tsx
ls -la frontend/app/\(authenticated\)/liked-episodes/page.tsx
```

**Checklist**:
- [ ] `LikeButton.tsx` exists
- [ ] `LikeCount.tsx` exists
- [ ] `PopularEpisodesSection.tsx` exists
- [ ] `LikedEpisodesPage` (page.tsx) exists

**Critical Issues** (FAIL if any found):
- ❌ **Component file missing**

---

### 1.2 LikeButton Component Review

**Manual Review**: Read `LikeButton.tsx` code.

**Checklist**:
- [ ] Props interface defined with correct types
- [ ] State management: `isLiked` state tracks like status
- [ ] Click handler: Toggles like/unlike
- [ ] TanStack Query integration: Uses `useEpisodeLike` hook
- [ ] Optimistic UI: Updates immediately on click
- [ ] Loading state: Button disabled during mutation
- [ ] Error handling: Reverts on error, shows toast
- [ ] Accessibility: aria-label, aria-pressed, keyboard support
- [ ] Visual states: Unliked (gray outline), Liked (pink filled)

**Critical Issues** (FAIL if any found):
- ❌ **No optimistic UI** (UI doesn't update until API response)
- ❌ **No error handling** (doesn't revert on error)
- ❌ **Missing accessibility** (no ARIA labels)

---

### 1.3 LikeCount Component Review

**Manual Review**: Read `LikeCount.tsx` code.

**Checklist**:
- [ ] Props interface defined with correct types
- [ ] Number formatting: 0, 1, 42, 1.2K, 5.3M
- [ ] Icon display: Shows heart icon (optional)
- [ ] Size prop: Supports sm, md, lg

**High Issues** (should fix):
- 🟠 **Number formatting incorrect** (doesn't abbreviate thousands/millions)

---

### 1.4 PopularEpisodesSection Component Review

**Manual Review**: Read `PopularEpisodesSection.tsx` code.

**Checklist**:
- [ ] Props interface defined with correct types
- [ ] TanStack Query: Uses `useQuery` for popular episodes
- [ ] Time filter: Supports 24h, 7d, 30d, all
- [ ] Displays ranking numbers (1, 2, 3, ...)
- [ ] Shows like counts prominently
- [ ] Loading state: Skeleton loaders
- [ ] Error state: Shows error message + retry button

**High Issues** (should fix):
- 🟠 **Time filter not implemented**
- 🟠 **No ranking numbers displayed**

---

### 1.5 LikedEpisodesPage Review

**Manual Review**: Read `liked-episodes/page.tsx` code.

**Checklist**:
- [ ] Authentication required: Redirects to /login if not authenticated
- [ ] TanStack Query: Uses `useInfiniteQuery` for pagination
- [ ] Sort options: Most Recent, Episode Date
- [ ] Pagination: Load More button
- [ ] Empty state: "You haven't liked any episodes yet"
- [ ] Loading state: Skeleton loaders
- [ ] Error state: Error message + retry button

**Critical Issues** (FAIL if any found):
- ❌ **No authentication check** (page accessible without login)

---

### Stage 1 Summary

**Component Implementation Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: _[List any critical issues or "None"]_

**High Issues Found**: _[List any high issues or "None"]_

---

## Stage 2: Test Coverage & Quality ⚠️ CRITICAL

### 2.1 Test File Existence

**Commands to Run**:
```bash
# Find all test files
find frontend/__tests__ -name "*episode*.test.tsx" -o -name "*liked*.test.tsx"
find frontend/e2e -name "*episode-likes*.spec.ts"
```

**Expected Test Files**:
1. `__tests__/components/episodes/LikeButton.test.tsx` (15+ tests)
2. `__tests__/components/episodes/LikeCount.test.tsx` (8+ tests)
3. `__tests__/components/episodes/PopularEpisodesSection.test.tsx` (8+ tests)
4. `__tests__/pages/liked-episodes.test.tsx` (10+ tests)
5. `e2e/episode-likes.spec.ts` (12+ tests)

**Checklist**:
- [ ] All 5 test files exist
- [ ] Component tests total: 40+ tests
- [ ] E2E tests total: 12+ tests

**Critical Issues** (FAIL if any found):
- ❌ **Test files missing** (fewer than 5 files)
- ❌ **Test count < 52** (40 component + 12 E2E)

---

### 2.2 Component Test Execution

**Commands to Run**:
```bash
# Run all component tests
npm test -- --testPathPattern="components/episodes"
npm test -- --testPathPattern="pages/liked-episodes"

# Check for failures
npm test 2>&1 | grep "FAIL"
```

**Checklist**:
- [ ] All component tests pass (100% pass rate)
- [ ] No test failures
- [ ] No skipped tests

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 2.3 E2E Test Execution

**Commands to Run**:
```bash
# Run E2E tests
npx playwright test episode-likes

# Check for failures
npx playwright test episode-likes 2>&1 | grep "failed"
```

**Checklist**:
- [ ] All E2E tests pass (100% pass rate)
- [ ] User flows tested:
  - Like episode from card
  - Unlike episode
  - View liked episodes page
  - Browse popular episodes
  - Keyboard navigation

**Critical Issues** (FAIL if any found):
- ❌ **Any E2E tests failing**
- ❌ **Critical user flows not tested**

---

### 2.4 Test Quality Review

**Manual Review**: Read test code.

**Example Good Test**:
```typescript
it('should update UI optimistically when liking episode', async () => {
  const { user } = renderWithProviders(
    <LikeButton episodeId={1} initialLiked={false} />
  );

  const button = screen.getByRole('button', { name: /like episode/i });

  // Click button
  await user.click(button);

  // UI should update immediately (optimistic)
  expect(button).toHaveAttribute('aria-pressed', 'true');
  expect(button).toHaveClass('liked');
});
```

**Checklist**:
- [ ] Tests use React Testing Library best practices
- [ ] Tests check user-facing behavior (not implementation details)
- [ ] Tests use accessible queries (getByRole, getByLabelText)
- [ ] Tests simulate user interactions (click, keyboard)
- [ ] Tests verify optimistic updates
- [ ] Tests verify error handling (revert on API failure)

**Medium Issues** (can defer):
- 🟡 **Tests query by className instead of accessible role**
- 🟡 **Tests don't verify optimistic updates**

---

### Stage 2 Summary

**Test Coverage & Quality Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: _[List any critical issues or "None"]_

**Test Count**: _X component tests + Y E2E tests = Z total_ (must be ≥52)

---

## Stage 3: TanStack Query Integration ⚠️ HIGH

### 3.1 API Client Functions

**Manual Review**: Read `lib/api/episode-likes.ts`.

**Checklist**:
- [ ] All 5 API functions implemented:
  - `likeEpisode(episodeId)`
  - `unlikeEpisode(episodeId)`
  - `getLikeStatus(episodeId)`
  - `fetchLikedEpisodes(params)`
  - `fetchPopularEpisodes(params)`
- [ ] Functions use axios or fetch correctly
- [ ] Functions include proper TypeScript types
- [ ] Functions handle errors (try/catch)

**High Issues** (should fix):
- 🟠 **API function missing**
- 🟠 **No error handling in API calls**

---

### 3.2 TanStack Query Hooks

**Manual Review**: Read `hooks/use-episode-likes.ts`.

**Checklist**:
- [ ] `useEpisodeLike` hook implemented:
  - `likeMutation` with onMutate, onError, onSuccess
  - `unlikeMutation` with onMutate, onError, onSuccess
  - Returns like, unlike, isLiking, isUnliking
- [ ] `useEpisodeLikeStatus` hook implemented:
  - Uses `useQuery` with correct query key
  - Caching strategy: 1 minute stale time
- [ ] Optimistic updates implemented:
  - `onMutate`: Cancel queries, save previous state, update cache
  - `onError`: Revert to previous state, show toast
  - `onSuccess`: Invalidate related queries

**High Issues** (should fix):
- 🟠 **No optimistic updates** (onMutate missing)
- 🟠 **No error handling** (onError missing or incomplete)
- 🟠 **No cache invalidation** (onSuccess doesn't invalidate queries)

**Example Good Optimistic Update**:
```typescript
onMutate: async () => {
  await queryClient.cancelQueries({ queryKey: ['episode-like-status', episodeId] });
  const previousStatus = queryClient.getQueryData(['episode-like-status', episodeId]);
  queryClient.setQueryData(['episode-like-status', episodeId], (old: any) => ({
    ...old,
    user_has_liked: true,
    like_count: (old?.like_count || 0) + 1,
  }));
  return { previousStatus };
},
```

---

### 3.3 Cache Strategy

**Manual Review**: Check cache configuration.

**Checklist**:
- [ ] Like status: 1 minute stale time
- [ ] Popular episodes: 5 minutes stale time
- [ ] Invalidate on mutations: popular-episodes, liked-episodes queries

**Medium Issues** (can defer):
- 🟡 **Cache stale time too short or too long**

---

### Stage 3 Summary

**TanStack Query Integration Review Result**: [ ] PASS  [ ] FAIL

**High Issues Found**: _[List any high issues or "None"]_

---

## Stage 4: Accessibility Review ⚠️ HIGH

### 4.1 Keyboard Navigation

**Manual Testing** (or automated tests):
```bash
# Run Playwright accessibility tests
npx playwright test --grep="keyboard"
```

**Checklist**:
- [ ] Like button accessible via Tab key
- [ ] Like button activates via Space key
- [ ] Like button activates via Enter key
- [ ] Liked episodes page navigable via keyboard
- [ ] Focus visible on all interactive elements

**High Issues** (should fix):
- 🟠 **Like button not keyboard accessible**
- 🟠 **No focus indicators**

---

### 4.2 ARIA Labels & Roles

**Manual Review**: Check component code.

**Checklist**:
- [ ] Like button has `role="button"`
- [ ] Like button has `aria-label="Like episode"` or `"Unlike episode"`
- [ ] Like button has `aria-pressed={isLiked}`
- [ ] Loading states have `aria-busy="true"`
- [ ] Error messages have `role="alert"`

**High Issues** (should fix):
- 🟠 **Missing ARIA labels**
- 🟠 **Missing aria-pressed state**

---

### 4.3 Screen Reader Support

**Manual Testing**: Test with screen reader (NVDA, JAWS, VoiceOver).

**Checklist**:
- [ ] Like button announces correctly ("Like episode" / "Unlike episode")
- [ ] Like count announces correctly ("42 likes")
- [ ] Loading states announce ("Loading...")
- [ ] Error states announce ("Failed to like episode")

**High Issues** (should fix):
- 🟠 **Screen reader doesn't announce like button correctly**

---

### 4.4 Color Contrast

**Automated Testing**:
```bash
# Run Playwright accessibility scanner
npx playwright test --grep="contrast"
```

**Checklist**:
- [ ] Unliked heart icon: ≥4.5:1 contrast (WCAG AA)
- [ ] Liked heart icon: ≥4.5:1 contrast
- [ ] Like count text: ≥4.5:1 contrast
- [ ] No color contrast issues reported by a11y scanner

**High Issues** (should fix):
- 🟠 **Color contrast < 4.5:1** (fails WCAG AA)

---

### 4.5 Touch Targets (Mobile)

**Manual Testing**: Test on mobile device or Chrome DevTools.

**Checklist**:
- [ ] Like button touch target ≥44px × 44px (WCAG AAA)
- [ ] All interactive elements ≥44px

**High Issues** (should fix):
- 🟠 **Touch target < 44px** (fails WCAG AAA)

---

### Stage 4 Summary

**Accessibility Review Result**: [ ] PASS  [ ] FAIL

**High Issues Found**: _[List any high issues or "None"]_

**Accessibility Checklist**:
- [ ] Keyboard navigation works
- [ ] ARIA labels present
- [ ] Screen reader support verified
- [ ] Color contrast ≥4.5:1
- [ ] Touch targets ≥44px

---

## Stage 5: UI/UX & Responsiveness 📊 MEDIUM

### 5.1 Responsive Design

**Manual Testing**: Test on multiple viewports.

**Checklist**:
- [ ] Mobile (320px): Like button renders correctly
- [ ] Tablet (768px): Like button renders correctly
- [ ] Desktop (1024px): Like button renders correctly
- [ ] Liked episodes page responsive on all viewports
- [ ] Popular episodes section responsive on all viewports

**Medium Issues** (can defer):
- 🟡 **Layout breaks at certain viewport sizes**
- 🟡 **Horizontal scrolling on mobile**

---

### 5.2 Visual States

**Manual Testing**: Check all visual states.

**Checklist**:
- [ ] Unliked: Gray heart outline
- [ ] Liked: Pink heart filled
- [ ] Hover: Color changes appropriately
- [ ] Loading: Disabled state or spinner
- [ ] Error: Shake animation or error indicator

**Medium Issues** (can defer):
- 🟡 **Missing hover states**
- 🟡 **No loading indicator**

---

### 5.3 Optimistic UI Feel

**Manual Testing**: Test like/unlike action.

**Checklist**:
- [ ] Like action updates UI immediately (<100ms perceived latency)
- [ ] Unlike action updates UI immediately
- [ ] No delay waiting for API response
- [ ] UI reverts if API call fails

**High Issues** (should fix):
- 🟠 **No optimistic UI** (waits for API before updating)

---

### 5.4 Error Handling

**Manual Testing**: Disconnect network, test like action.

**Checklist**:
- [ ] API failure shows toast notification
- [ ] Network error shows friendly message
- [ ] Authentication error redirects to login
- [ ] Error messages are user-friendly (not technical)

**High Issues** (should fix):
- 🟠 **No error handling** (fails silently)
- 🟠 **Technical error messages shown to user**

---

### Stage 5 Summary

**UI/UX & Responsiveness Review Result**: [ ] PASS  [ ] FAIL

**Medium Issues Found**: _[List any medium issues or "None"]_

**Responsive Verification**:
- [ ] Mobile (320px): ✅ Tested
- [ ] Tablet (768px): ✅ Tested
- [ ] Desktop (1024px): ✅ Tested

---

## Final Review Decision

### Overall Review Result

**DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Pass Criteria** (from AI_DEVELOPMENT_GUIDELINE.md):
- **PASS**: Zero CRITICAL + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

---

### Issue Summary

**CRITICAL Issues** (🔴 Must Fix):
1. _[List all critical issues or "None"]_

**HIGH Issues** (🟠 Should Fix):
1. _[List all high issues or "None"]_

**MEDIUM Issues** (🟡 Can Defer):
1. _[List all medium issues or "None"]_

**LOW Issues** (⚪ Nice to Have):
1. _[List all low issues or "None"]_

---

### Verification Checklist Results

**Component Implementation** ⚠️:
- [ ] All 4 components exist and functional
- [ ] Props interfaces correct
- [ ] State management correct
- [ ] TanStack Query integrated

**Test Coverage** ⚠️:
- [ ] 52+ tests exist (40 component + 12 E2E)
- [ ] All tests pass
- [ ] User flows tested

**TanStack Query** 🟠:
- [ ] API client functions complete
- [ ] Hooks implemented
- [ ] Optimistic updates work
- [ ] Cache invalidation correct

**Accessibility** 🟠:
- [ ] Keyboard navigation works
- [ ] ARIA labels present
- [ ] Screen reader support
- [ ] Color contrast ≥4.5:1
- [ ] Touch targets ≥44px

**UI/UX** 📊:
- [ ] Responsive (320px-2560px)
- [ ] Visual states correct
- [ ] Optimistic UI instant
- [ ] Error handling graceful

---

### Recommendations

**If FAIL**:
1. Fix all CRITICAL issues immediately
2. Fix all HIGH issues before merge
3. Document MEDIUM issues for follow-up
4. Re-run code review after fixes

**If PASS**:
1. Address MEDIUM issues in follow-up PR (optional)
2. Proceed to deployment
3. Monitor user feedback
4. Consider performance optimizations if needed

---

### Next Steps

**If Review FAILED**:
- Launch Fixer Agent with this review report
- Fixer Agent must address all CRITICAL and HIGH issues
- Re-run code review after fixes

**If Review PASSED**:
- Feature ready for merge
- Update project_roadmap.md (mark F037 as ✅ Complete)
- Deploy to production
- Monitor user engagement metrics

---

## Code Review Report Output

Generate the final code review report in:
**File**: `docs/reports/F037-Part2-code-review-report.md`

**Report Must Include**:
- Overall PASS/FAIL decision
- Issue summary by severity
- Verification checklist results
- Detailed findings for each stage
- Recommendations for fixes (if FAIL)
- Accessibility observations
- UI/UX observations
- Test execution results

---

**Review Prompt End**
