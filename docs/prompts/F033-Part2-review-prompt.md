# Code Review Prompt: F033-Part2 - Listen Later Queue (Frontend)

**Feature**: Listen Later Queue - Frontend Implementation
**Reviewer Role**: Frontend Code Reviewer
**Review Type**: Comprehensive Quality Gate
**Estimated Time**: 2-3 hours

---

## 🎯 Review Objective

Perform comprehensive review of F033-Part2 frontend to ensure:
- ✅ All UI components work correctly
- ✅ Backend API fully integrated
- ✅ Responsive design (mobile, tablet, desktop)
- ✅ Accessibility compliant (WCAG 2.1 AA)
- ✅ E2E tests cover critical flows
- ✅ Optimistic UI updates work
- ✅ No performance regressions

---

## 📋 6-Stage Review Process

### Stage 1: Pre-Review Checklist (5 minutes)

**Verify**:
- [ ] Pull request created with clear description
- [ ] CI/CD checks passing (lint, type check, tests)
- [ ] E2E test report available
- [ ] Screenshots/videos of feature (optional)
- [ ] No console errors in browser

**Actions**:
```bash
git checkout feature/f033-part2-listen-later-frontend

# Run tests
npm test
npx playwright test

# Run linting
npm run lint

# Run type checking
npm run type-check

# Start dev server
npm run dev
```

**Pass Criteria**: All checks passing, no build errors.

---

### Stage 2: Component Quality Review (30 minutes)

**Files to Review**:
- `frontend/app/components/listen-later/*.tsx` (5 components)
- `frontend/app/components/listen-later/__tests__/*.test.tsx`

**Review Checklist**:

#### 2.1 Component Architecture
- [ ] Components follow single responsibility principle
- [ ] Props interfaces clearly defined (TypeScript)
- [ ] Components properly exported
- [ ] No prop drilling (use hooks/context appropriately)
- [ ] Reusable components extracted (no duplication)

#### 2.2 AddToListenLaterButton Component
- [ ] 3 variants work: `icon`, `button`, `text`
- [ ] States: idle → loading → success/error
- [ ] Optimistic UI (instant visual feedback)
- [ ] Toast notifications show
- [ ] Disabled when already in queue
- [ ] Error handling graceful

**Test**: Click button, verify states transition correctly.

#### 2.3 ListenLaterQueueItem Component
- [ ] Displays episode info (title, podcast, duration)
- [ ] Reorder controls (Move Up/Down) work
- [ ] Play button works (integrates with audio player)
- [ ] Remove button works (with confirmation?)
- [ ] Mark listened toggle works
- [ ] Listened badge shows when marked
- [ ] Mobile layout stacked, desktop horizontal

**Test**: Interact with all buttons, verify actions.

#### 2.4 ListenLaterQueue Component
- [ ] Fetches queue via `useListenLaterQueue`
- [ ] Renders list of queue items
- [ ] Reordering updates backend (API call)
- [ ] Loading state shows skeleton/spinner
- [ ] Error state shows error message
- [ ] Empty state shows when queue empty
- [ ] Pagination works (if implemented)

**Test**: Load page, verify data fetching and rendering.

#### 2.5 ListenLaterEmptyState Component
- [ ] Shows when queue is empty
- [ ] Icon/illustration present
- [ ] Helpful message ("Your queue is empty")
- [ ] CTA button ("Browse Podcasts") works
- [ ] Accessible (screen reader friendly)

**Test**: Navigate to empty queue, verify state.

#### 2.6 ListenLaterBadge Component
- [ ] Shows unlistened count
- [ ] Hides when count is 0
- [ ] Updates in real-time when items added/removed
- [ ] Positioned correctly in navigation

**Test**: Add/remove episodes, verify badge updates.

**Code Smells to Watch For**:
- ❌ Hardcoded API URLs (use environment variables)
- ❌ Missing error boundaries
- ❌ useEffect dependency issues (missing deps, infinite loops)
- ❌ Key prop warnings in lists
- ❌ Unhandled promise rejections

---

### Stage 3: API Integration Review (30 minutes)

**Files to Review**:
- `frontend/app/hooks/use-listen-later.ts` (5 hooks)
- `frontend/app/lib/api-client.ts`

**Review Checklist**:

#### 3.1 API Client
- [ ] Base URL from environment variable
- [ ] Auth headers included (Bearer token)
- [ ] Error handling for network failures
- [ ] Response parsing (JSON, empty body)
- [ ] HTTP status code handling (401, 404, 409, 422, 500)

#### 3.2 Hook: useListenLaterQueue
- [ ] Query key correct: `['listen-later', { ...options }]`
- [ ] Fetches data from `/api/v1/listen-later`
- [ ] Query parameters work (showListened, limit, offset)
- [ ] Stale time configured (1-5 minutes)
- [ ] Refetch on window focus enabled
- [ ] Error handling present

#### 3.3 Hook: useAddToListenLater
- [ ] Mutation function calls POST `/api/v1/listen-later`
- [ ] Payload correct: `{ episode_id }`
- [ ] **Optimistic update** implemented
  - Updates cache immediately
  - Rollback on error
- [ ] Success toast shows
- [ ] Error toast shows (with helpful message)
- [ ] Cache invalidation after success

**Test Optimistic Update**:
```typescript
// Add episode
click('Add to Listen Later');
// Should see episode in queue IMMEDIATELY (optimistic)
// Then API confirms (or rolls back if error)
```

#### 3.4 Hook: useRemoveFromListenLater
- [ ] DELETE `/api/v1/listen-later/{episode_id}`
- [ ] Optimistic update (removes from cache)
- [ ] Rollback on error
- [ ] Success/error toasts
- [ ] Cache invalidation

#### 3.5 Hook: useReorderListenLater
- [ ] PATCH `/api/v1/listen-later/reorder`
- [ ] Payload: `{ episode_order: [id1, id2, id3] }`
- [ ] Optimistic update (reorders cache)
- [ ] Rollback on error (400 if order mismatch)

#### 3.6 Hook: useMarkListened
- [ ] PATCH `/api/v1/listen-later/{episode_id}/mark-listened`
- [ ] Payload: `{ is_listened: true/false }`
- [ ] Updates cache
- [ ] Success toast ("Marked as listened")

**Security Review**:
- [ ] **CRITICAL**: No user_id in payloads (JWT handles auth)
- [ ] Token stored securely (localStorage or httpOnly cookie)
- [ ] API URLs not hardcoded (use env vars)
- [ ] No sensitive data logged to console

**Performance Review**:
- [ ] Query caching configured (staleTime, gcTime)
- [ ] No unnecessary refetches
- [ ] Optimistic updates reduce perceived latency
- [ ] Query keys properly structured (invalidation works)

---

### Stage 4: Page & Routing Review (15 minutes)

**Files to Review**:
- `frontend/app/dashboard/listen-later/page.tsx`
- `frontend/app/components/dashboard/Sidebar.tsx` (navigation)

**Review Checklist**:

#### 4.1 Listen Later Page
- [ ] Page component created
- [ ] Metadata set (title, description)
- [ ] Layout correct (heading, queue component)
- [ ] Accessible via `/dashboard/listen-later`
- [ ] Protected route (requires authentication)

#### 4.2 Navigation Integration
- [ ] "Listen Later" link in sidebar
- [ ] Icon displayed (BookmarkIcon)
- [ ] Badge shows unlistened count
- [ ] Active state highlights when on page
- [ ] Mobile navigation works (hamburger menu)

#### 4.3 Integration Points
- [ ] Episode cards have "Add to Listen Later" button
- [ ] Episode detail page has "Add to Listen Later" button
- [ ] Buttons work from all locations

**Test**: Navigate to queue from different pages, verify routing.

---

### Stage 5: Responsive Design Review (20 minutes)

**Objective**: Verify UI works on mobile, tablet, desktop.

**Test Devices**:
- [ ] Mobile (320px width - iPhone SE)
- [ ] Mobile (375px width - iPhone 13)
- [ ] Tablet (768px width - iPad)
- [ ] Desktop (1024px+ width)

**Review Checklist**:

#### 5.1 Mobile Layout (< 640px)
- [ ] Queue items stack vertically
- [ ] Touch targets >= 44x44px (WCAG 2.1 AA)
- [ ] No horizontal scrolling
- [ ] Text readable (font size >= 16px)
- [ ] Buttons accessible with thumb (bottom safe area)
- [ ] Modals/toasts don't overflow screen

#### 5.2 Tablet Layout (640px - 1024px)
- [ ] Queue items wider (more horizontal space)
- [ ] 2-column layout where appropriate
- [ ] Touch-friendly (not just hover states)

#### 5.3 Desktop Layout (>= 1024px)
- [ ] Full width utilized
- [ ] Actions inline with content
- [ ] Hover states present
- [ ] Keyboard navigation works

#### 5.4 Responsive Images
- [ ] Episode cover images lazy loaded
- [ ] Responsive sizing (`<Image>` with width/height)
- [ ] Alt text present (accessibility)

**Manual Testing**:
```bash
# Open browser DevTools
# Toggle device toolbar
# Test on:
- iPhone SE (320px)
- iPad (768px)
- Desktop (1280px)

# Verify:
- No layout breaks
- All buttons clickable
- Text readable
- Images load correctly
```

**Pass Criteria**: Works on all breakpoints, no layout shifts.

---

### Stage 6: Accessibility Review (20 minutes)

**Objective**: Ensure WCAG 2.1 AA compliance.

**Review Checklist**:

#### 6.1 Keyboard Navigation
- [ ] Tab order logical (top to bottom, left to right)
- [ ] All interactive elements focusable
- [ ] Focus indicators visible (outline/ring)
- [ ] Enter/Space activate buttons
- [ ] Escape closes modals/dialogs
- [ ] Arrow keys navigate queue items (optional enhancement)

**Test**: Navigate entire page using only keyboard (no mouse).

#### 6.2 Screen Reader Support
- [ ] All buttons have `aria-label` or visible text
- [ ] Images have `alt` text
- [ ] Headings use semantic HTML (`<h1>`, `<h2>`)
- [ ] Lists use `<ul>`/`<ol>` (not just `<div>`)
- [ ] Form inputs have labels
- [ ] ARIA live regions for toasts/notifications

**ARIA Label Examples**:
```typescript
<button aria-label="Remove Episode Title from Listen Later queue">
  <TrashIcon />
</button>

<div role="status" aria-live="polite">
  Added to Listen Later
</div>
```

**Test**: Use screen reader (VoiceOver, NVDA, JAWS) to navigate page.

#### 6.3 Color Contrast
- [ ] Text contrast >= 4.5:1 (AA standard)
- [ ] Interactive elements contrast >= 3:1
- [ ] Focus indicators contrast >= 3:1
- [ ] No color-only indicators (use icons + color)

**Tool**: Use Lighthouse or axe DevTools to check.

#### 6.4 Focus Management
- [ ] After delete, focus moves to next item (not lost)
- [ ] After modal close, focus returns to trigger
- [ ] Skip links present (optional for dashboard)

**Pass Criteria**: Lighthouse Accessibility score >= 90.

---

### Stage 7: Testing Review (30 minutes)

**Objective**: Verify test coverage and quality.

**Files to Review**:
- `frontend/app/components/listen-later/__tests__/*.test.tsx` (unit tests)
- `frontend/tests/e2e/listen-later.spec.ts` (E2E tests)

**Review Checklist**:

#### 7.1 Unit Tests
- [ ] All components have tests (5 components × 8-10 tests = 40+ tests)
- [ ] Tests use React Testing Library (not Enzyme)
- [ ] Tests follow Arrange-Act-Assert pattern
- [ ] Mock API calls (MSW or vi.mock)
- [ ] Test user interactions (userEvent.click, type, etc.)
- [ ] Test loading/error states
- [ ] Test edge cases (empty queue, single item, many items)

**Example Good Test**:
```typescript
it('shows success toast after adding episode', async () => {
  const user = userEvent.setup();
  render(<AddToListenLaterButton episodeId={101} />);

  await user.click(screen.getByRole('button'));

  await waitFor(() => {
    expect(screen.getByText('Added to Listen Later')).toBeInTheDocument();
  });
});
```

#### 7.2 E2E Tests
- [ ] 5-7 scenarios implemented
- [ ] Critical flows covered:
  1. Add episode to queue
  2. Remove episode from queue
  3. Reorder queue
  4. Mark as listened
  5. Empty state display
- [ ] Tests use real API (or mock server)
- [ ] Tests clean up (delete test data)
- [ ] Tests are not flaky (run multiple times)

**Run E2E Tests**:
```bash
npx playwright test --headed
# Watch tests run in browser
# Verify all scenarios pass
```

#### 7.3 Test Reporting
- [ ] Test coverage report available
- [ ] All tests pass (`npm test`)
- [ ] E2E screenshots on failure (Playwright)
- [ ] No skipped tests (or documented reason)

**Pass Criteria**: All unit and E2E tests pass, coverage acceptable.

---

## 🎯 Final Review Decision

### Approval Criteria

**APPROVE** if ALL true:
- ✅ All 5 components work correctly
- ✅ All 5 API hooks integrated (optimistic updates)
- ✅ Mobile responsive (works on 320px+)
- ✅ Accessibility: keyboard nav + screen reader
- ✅ E2E tests pass (5+ scenarios)
- ✅ No console errors or warnings
- ✅ Lighthouse score >= 80 (Performance, Accessibility, Best Practices)

### Request Changes If

**REQUEST CHANGES** if ANY true:
- ❌ Components don't work on mobile
- ❌ Optimistic updates missing (UX feels slow)
- ❌ E2E tests failing or missing
- ❌ Accessibility issues (keyboard nav broken, no ARIA labels)
- ❌ Touch targets < 44px (mobile usability)
- ❌ Console errors/warnings present

### Reject If

**REJECT** if critical issues:
- 🛑 Feature doesn't work at all
- 🛑 API not integrated (still using mock data)
- 🛑 Breaks existing functionality (regressions)
- 🛑 Security issue (exposed tokens, XSS vulnerability)

---

## 📝 Review Report Template

**Reviewer**: [Name]
**Date**: [YYYY-MM-DD]
**Review Duration**: [Hours]
**Decision**: [APPROVE / REQUEST CHANGES / REJECT]

### Summary
[1-2 paragraph summary]

### Manual Testing Results
- Mobile (320px): [PASS/FAIL]
- Tablet (768px): [PASS/FAIL]
- Desktop (1024px+): [PASS/FAIL]
- Keyboard navigation: [PASS/FAIL]
- Screen reader: [PASS/FAIL]

### Test Results
- Unit tests: [X/Y passed]
- E2E tests: [X/Y passed]
- Lighthouse score: Performance [X]/100, Accessibility [X]/100

### Issues Found

#### Critical (Must Fix)
1. [Issue description]
   - **File**: [path:line]
   - **Fix**: [Suggested fix]

#### Major (Should Fix)
1. [Issue description]

#### Minor (Nice to Have)
1. [Issue description]

### Recommendations
- [Recommendation 1]
- [Recommendation 2]

### Next Steps
- [ ] Developer addresses feedback
- [ ] Re-review
- [ ] Merge to main

---

**Be thorough, test on real devices, check accessibility! 📱♿**
