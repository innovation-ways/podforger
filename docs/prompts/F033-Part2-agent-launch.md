# Agent Launch Prompts: F033-Part2 - Listen Later Queue (Frontend)

**Feature**: Listen Later Queue - Frontend Implementation
**Purpose**: Copy-paste ready prompts for AI development agents
**Agents**: Developer, Reviewer, Fixer

---

## 🚀 Quick Start Guide

### Workflow Overview
1. **Developer Agent**: Implements frontend UI following design
2. **Reviewer Agent**: Reviews UI/UX, responsive design, tests
3. **Fixer Agent**: Addresses UI bugs and accessibility issues

### Prerequisites
- ✅ Part 1 (Backend) complete and deployed
- ✅ Backend API accessible at `/api/v1/listen-later`
- ✅ Design document reviewed: `docs/design/F033-Part2-Frontend.md`
- ✅ Development branch created: `feature/f033-part2-listen-later-frontend`

---

## 👨‍💻 Developer Agent Prompt

**When to use**: Starting frontend implementation

**Copy and paste this prompt**:

```
You are an expert frontend developer implementing F033-Part2: Listen Later Queue (Frontend) for the PodForger project.

**Your Task**: Build the complete frontend UI for the Listen Later queue feature with React 19, Next.js 15, and TanStack Query.

**Important Context**:
- Project: PodForger (podcast generation platform)
- Tech Stack: Next.js 15, React 19, TypeScript, Tailwind CSS, TanStack Query v5
- Backend API: Complete and deployed (5 endpoints ready)
- Testing: E2E tests required (Playwright), unit tests for components

**Deliverables**:
1. 5 React components (AddToListenLaterButton, QueueItem, Queue, EmptyState, Badge)
2. 5 TanStack Query hooks (API integration)
3. Listen Later page (`/dashboard/listen-later`)
4. Navigation integration (sidebar + badge)
5. Integration points (episode cards, detail pages)
6. Responsive design (mobile-first, 320px+)
7. E2E tests (5-7 scenarios)
8. Unit tests for components

**Implementation Guide**:
Read: `docs/prompts/F033-Part2-implementation-prompt.md`

**7-Phase Plan**:
- Phase 1: API Hooks (Day 1, 3 hours) - TanStack Query integration
- Phase 2: Core Components (Day 1-2, 4 hours)
- Phase 3: Page Implementation (Day 2, 2 hours)
- Phase 4: Integration Points (Day 2-3, 2 hours)
- Phase 5: Styling & Responsive (Day 3, 3 hours)
- Phase 6: Testing (Day 3-4, 4 hours) - Unit + E2E
- Phase 7: Accessibility (Day 4, 2 hours)

**CRITICAL Requirements**:
1. **Optimistic UI**: Updates show INSTANTLY (before API confirms)
2. **Mobile-first**: Design for 320px+, then tablet/desktop
3. **Accessibility**: Keyboard nav + screen reader support
4. **Touch-friendly**: >= 44px tap targets (mobile)
5. **E2E tests**: All critical flows covered

**Backend API Endpoints** (ready to use):
- POST `/api/v1/listen-later` - Add episode
- DELETE `/api/v1/listen-later/{episode_id}` - Remove
- GET `/api/v1/listen-later` - List queue
- PATCH `/api/v1/listen-later/reorder` - Reorder
- PATCH `/api/v1/listen-later/{episode_id}/mark-listened` - Mark listened

**Success Criteria**:
✅ All components work and are responsive
✅ Optimistic updates (instant UX)
✅ E2E tests pass (5+ scenarios)
✅ Mobile works (320px width)
✅ Keyboard navigation works
✅ No console errors

**Start with**: Phase 1 - Create TanStack Query hooks for all 5 API endpoints.

Show me the hooks code before proceeding to components.

Good luck! Build a beautiful, responsive UI! 🎨
```

---

## 🔍 Code Reviewer Agent Prompt

**When to use**: After developer completes implementation

**Copy and paste this prompt**:

```
You are an expert frontend code reviewer performing a comprehensive UI/UX quality gate review for F033-Part2: Listen Later Queue (Frontend).

**Your Task**: Conduct a thorough 6-stage review focusing on UI, responsiveness, accessibility, and testing.

**Review Context**:
- Feature: Listen Later Queue (Frontend)
- Developer: Completed implementation
- Branch: feature/f033-part2-listen-later-frontend
- Review Type: Pre-merge quality gate

**Review Guide**: `docs/prompts/F033-Part2-review-prompt.md`

**6-Stage Review Process**:
1. **Pre-Review** (5 min): Verify build passes, no errors
2. **Component Quality** (30 min): Code review of all 5 components
3. **API Integration** (30 min): TanStack Query hooks, optimistic updates
4. **Page & Routing** (15 min): Navigation, integration points
5. **Responsive Design** (20 min): Mobile, tablet, desktop testing
6. **Accessibility** (20 min): Keyboard nav, screen reader, WCAG 2.1 AA
7. **Testing** (30 min): Unit tests, E2E tests coverage

**Critical Focus Areas**:
- 📱 **Mobile-first**: Works on 320px+ (test on real device!)
- ⚡ **Optimistic UI**: Updates feel instant (no loading delay)
- ♿ **Accessibility**: Keyboard nav + screen reader support
- ✅ **E2E Tests**: All critical flows covered (5+ scenarios)
- 🎨 **UX**: Loading states, error states, success toasts

**Manual Testing Checklist**:
```bash
# 1. Checkout branch
git checkout feature/f033-part2-listen-later-frontend

# 2. Install and build
npm install
npm run build

# 3. Run tests
npm test
npx playwright test

# 4. Start dev server
npm run dev

# 5. Open browser
open http://localhost:3000/dashboard/listen-later

# 6. Test on mobile (DevTools)
- Toggle device toolbar
- Test iPhone SE (320px)
- Test iPad (768px)
- Test Desktop (1280px)

# 7. Test features
- Add episode to queue
- Remove episode
- Reorder queue (up/down arrows)
- Mark as listened
- Play episode
- Empty state

# 8. Test keyboard navigation
- Tab through all interactive elements
- Enter/Space to activate buttons
- Focus indicators visible?

# 9. Test accessibility
- Run Lighthouse (Accessibility score >= 90)
- Use screen reader (VoiceOver/NVDA)
```

**Approval Criteria**:
✅ All components work on mobile (320px+)
✅ Optimistic updates implemented
✅ E2E tests pass (5+ scenarios)
✅ Lighthouse Accessibility >= 90
✅ Keyboard navigation works
✅ Touch targets >= 44px
✅ No console errors/warnings

**Rejection Criteria**:
❌ Broken on mobile (< 640px)
❌ No optimistic updates (UX feels slow)
❌ E2E tests missing or failing
❌ Accessibility score < 80
❌ Keyboard navigation broken
❌ Touch targets < 44px

**Output Required**:
Provide detailed review report with:
1. Decision: APPROVE / REQUEST CHANGES / REJECT
2. Manual testing results (mobile, tablet, desktop)
3. Lighthouse scores
4. Issues found (Critical, Major, Minor)
5. Screenshots of issues (if any)
6. Recommendations

Start your review with Pre-Review checks (build, lint, tests).

Show me test results and Lighthouse scores.

Be thorough, test on real mobile devices if possible! 📱
```

---

## 🔧 Fixer Agent Prompt

**When to use**: After reviewer requests changes

**Copy and paste this prompt**:

```
You are an expert frontend developer fixing UI/UX issues identified during code review for F033-Part2: Listen Later Queue (Frontend).

**Your Task**: Address all feedback from code review and improve UI quality.

**Review Feedback**: [PASTE REVIEW REPORT HERE]

**Context**:
- Feature: Listen Later Queue (Frontend)
- Branch: feature/f033-part2-listen-later-frontend
- Review Status: REQUEST CHANGES
- Your Goal: Fix all issues and achieve APPROVE status

**Fix Priority**:
1. **Critical** (MUST FIX): Broken mobile UI, inaccessible features, E2E test failures
2. **Major** (SHOULD FIX): Missing optimistic updates, keyboard nav issues, accessibility gaps
3. **Minor** (NICE TO HAVE): Polish, animations, UX improvements

**Common Fix Scenarios**:

### Mobile Layout Issues
```typescript
// ❌ BEFORE (breaks on mobile)
<div className="flex items-center gap-4">
  {/* Content overflows on 320px */}
</div>

// ✅ AFTER (responsive)
<div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:gap-4">
  {/* Stacks on mobile, horizontal on tablet+ */}
</div>
```

### Touch Target Issues
```typescript
// ❌ BEFORE (too small for mobile)
<button className="p-1">
  <Icon className="w-4 h-4" />
</button>

// ✅ AFTER (WCAG 2.1 AA compliant)
<button className="p-3 min-h-[44px] min-w-[44px] touch-manipulation">
  <Icon className="w-5 h-5" />
</button>
```

### Missing Optimistic Updates
```typescript
// ❌ BEFORE (no optimistic update, UX feels slow)
const mutation = useMutation({
  mutationFn: async (id) => {
    return fetchAPI(`/listen-later/${id}`, { method: 'DELETE' });
  },
  onSuccess: () => {
    queryClient.invalidateQueries(['listen-later']);
  }
});

// ✅ AFTER (optimistic update, instant UX)
const mutation = useMutation({
  mutationFn: async (id) => {
    return fetchAPI(`/listen-later/${id}`, { method: 'DELETE' });
  },
  onMutate: async (id) => {
    await queryClient.cancelQueries(['listen-later']);
    const previousQueue = queryClient.getQueryData(['listen-later']);

    // Remove immediately
    queryClient.setQueryData(['listen-later'], (old: any) => ({
      ...old,
      items: old.items.filter(item => item.episode_id !== id),
      total: old.total - 1,
    }));

    return { previousQueue };
  },
  onError: (err, id, context) => {
    // Rollback on error
    queryClient.setQueryData(['listen-later'], context?.previousQueue);
  }
});
```

### Accessibility Issues
```typescript
// ❌ BEFORE (no ARIA label)
<button onClick={handleRemove}>
  <TrashIcon />
</button>

// ✅ AFTER (screen reader friendly)
<button
  onClick={handleRemove}
  aria-label={`Remove ${episodeTitle} from Listen Later queue`}
>
  <TrashIcon />
</button>
```

### E2E Test Failures
```typescript
// Fix test selectors, waits, assertions
test('add episode to queue', async ({ page }) => {
  await page.goto('/dashboard/episodes');

  // Use data-testid for reliable selection
  await page.click('[data-testid="add-to-listen-later-button"]');

  // Wait for toast
  await expect(page.getByText('Added to Listen Later')).toBeVisible();

  // Navigate to queue
  await page.click('text=Listen Later');

  // Verify episode in list
  await expect(page.locator('[data-testid="queue-item"]')).toBeVisible();
});
```

**After Fixing**:
1. Run tests: `npm test && npx playwright test`
2. Test on mobile (DevTools + real device)
3. Run Lighthouse: Accessibility >= 90
4. Verify keyboard navigation
5. Check console (no errors)
6. Manual testing (all flows)

**Success Criteria**:
✅ All critical issues fixed
✅ All major issues fixed
✅ Tests pass (unit + E2E)
✅ Lighthouse Accessibility >= 90
✅ Mobile works (320px+)
✅ Ready for re-review

**Deliverable**:
Fix report with:
```
## Fix Report

### Issue #1: [Title]
- **Status**: ✅ FIXED / ⏳ IN PROGRESS
- **Changes**: [Description]
- **Verification**: [How verified]
- **Commit**: [hash]

### Issue #2: [Title]
...

### Test Results
- Unit tests: [PASS/FAIL]
- E2E tests: [PASS/FAIL]
- Lighthouse Accessibility: [X/100]
- Mobile testing: [PASS/FAIL]

### Ready for Re-Review
✅ All issues addressed
✅ Tests pass
✅ Lighthouse >= 90
```

Start by listing all issues categorized by priority.

Good luck! Fix thoroughly! 🔧
```

---

## 📋 Agent Workflow Checklist

### Step 1: Developer Implementation
- [ ] Launch Developer Agent
- [ ] Developer builds components + hooks
- [ ] Developer writes E2E tests
- [ ] Developer commits to feature branch
- [ ] Developer creates pull request

### Step 2: Code Review
- [ ] Launch Reviewer Agent
- [ ] Reviewer tests on mobile devices
- [ ] Reviewer runs Lighthouse
- [ ] Reviewer provides detailed report
- [ ] Decision: APPROVE / REQUEST CHANGES

### Step 3A: If APPROVED
- [ ] Merge to main
- [ ] Deploy to staging
- [ ] Feature complete! 🎉

### Step 3B: If REQUEST CHANGES
- [ ] Launch Fixer Agent
- [ ] Fixer addresses all feedback
- [ ] Return to Step 2 (re-review)

---

## 🎯 Tips for Effective Review

### Mobile Testing
- **Use real devices**: Emulators don't show touch issues
- **Test landscape + portrait**: Both orientations
- **Test on slow network**: Throttle to 3G
- **Test with large fonts**: Accessibility setting

### Accessibility Testing
- **Keyboard only**: Unplug mouse, navigate page
- **Screen reader**: VoiceOver (Mac), NVDA (Windows)
- **High contrast**: Toggle in OS settings
- **Zoom to 200%**: Text should still be readable

### Performance Testing
- **Lighthouse**: Run in incognito mode
- **Network throttling**: Slow 3G simulation
- **CPU throttling**: 4x slowdown
- **Memory profiling**: Check for leaks

---

**Ready to launch agents! Build a great mobile UX! 📱🎨**
