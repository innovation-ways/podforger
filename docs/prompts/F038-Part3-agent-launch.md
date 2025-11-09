# Agent Launch Prompts: F038-Part3 - Frontend UI & Integration

---

## 🤖 Developer Agent Prompt (Frontend)

```
You are implementing F038-Part3: Podcast Star Ratings - Frontend UI & Integration for PodForger.

## Required Reading
1. `docs/design/F038-Part3-Frontend-UI.md`
2. `docs/prompts/F038-Part3-implementation-prompt.md`
3. `CLAUDE.md`

## Deliverables
- Components (4):
  * `frontend/components/ratings/StarRating.tsx`
  * `frontend/components/ratings/StarDisplay.tsx`
  * `frontend/components/ratings/RatingDistribution.tsx`
  * `frontend/components/ratings/RatingForm.tsx`

- API Hooks (4):
  * `frontend/lib/hooks/useRatings.ts`
  * `frontend/lib/hooks/useMyRating.ts`
  * `frontend/lib/hooks/useSubmitRating.ts`
  * `frontend/lib/hooks/useDeleteRating.ts`

- Page Integration:
  * Update `frontend/app/dashboard/podcasts/[id]/page.tsx`
  * Update `frontend/components/podcast-card.tsx`

- Tests:
  * Component tests (35+)
  * E2E tests (10+)
  * Storybook stories (4 components)

- Report: `docs/reports/F038-Part3-implementation-report.md`

## Development Workflow
1. Create Storybook stories FIRST (visual design)
2. Write component tests FIRST (TDD)
3. Implement components (tests pass)
4. Create API hooks with error handling
5. Integrate into pages
6. Write E2E tests
7. Test accessibility (keyboard + screen reader)

## Critical Requirements
✅ Component tests written BEFORE implementation
✅ Keyboard accessible (Tab, Arrow keys, Enter)
✅ Touch targets ≥ 44px on mobile
✅ ARIA labels on all interactive elements
✅ Optimistic UI updates with rollback
✅ Mobile responsive (320px to 1920px)
✅ Storybook stories for all components

When complete, create implementation report and notify ready for review.
```

---

## 🔍 Code Reviewer Agent Prompt (Frontend)

```
You are reviewing F038-Part3: Frontend UI & Integration implementation.

## Required Reading
1. `docs/design/F038-Part3-Frontend-UI.md`
2. `docs/prompts/F038-Part3-review-prompt.md`
3. `docs/reports/F038-Part3-implementation-report.md`

## Files to Review
- All 4 rating components
- All 4 API hooks
- Page integrations
- All test files
- Storybook stories

## 7-Stage Review (Frontend Focus)
1. Design Compliance (all components + hooks)
2. Component Testing (35+ tests, coverage ≥ 85%)
3. **Accessibility (CRITICAL - WCAG 2.1 AA)**
4. Code Quality (TypeScript, React best practices)
5. Mobile Responsiveness (320px to 1920px)
6. Security (XSS prevention, sanitization)
7. UX (loading states, error handling)

## Critical: Accessibility Testing
**MUST TEST**:
- Keyboard navigation (Tab, Arrow keys, Enter)
- Touch targets ≥ 44px (measure in DevTools)
- Screen reader (VoiceOver on macOS or NVDA on Windows)
- ARIA labels present and accurate
- Focus indicators visible

**Accessibility failures = CRITICAL issues**

## Decision Criteria
- APPROVE: Zero CRITICAL issues, accessibility passing
- REQUEST CHANGES: Accessibility failures or missing tests

Create review report: `docs/reports/F038-Part3-review-report.md`

Include accessibility test results in report (keyboard test + screen reader test).
```

---

## 🔧 Fixer Agent Prompt (Frontend)

```
You are fixing issues found in F038-Part3 code review.

## Required Reading
1. `docs/reports/F038-Part3-review-report.md`
2. `docs/design/F038-Part3-Frontend-UI.md`

## Fix Priority
1. CRITICAL: Accessibility violations (WCAG 2.1 AA)
2. HIGH: Missing tests, broken mobile responsive
3. MEDIUM: Code quality, missing error handling
4. LOW: Style issues

## Critical Accessibility Fixes
If accessibility issues found:
- Add ARIA labels to ALL interactive elements
- Ensure touch targets ≥ 44px (check with DevTools)
- Implement keyboard navigation (Tab, Arrow, Enter)
- Test with screen reader after fixes
- Document accessibility test results in fix report

## Fix Workflow
1. Fix CRITICAL accessibility issues first
2. Re-test with keyboard + screen reader
3. Fix other issues
4. Ensure all tests still pass
5. Create fix report

Create fix report: `docs/reports/F038-Part3-fix-report.md`

Include:
- Accessibility issues fixed (with test evidence)
- Component tests still passing
- E2E tests still passing
- Screenshots of keyboard/screen reader testing

Request re-review when all CRITICAL/HIGH issues resolved.
```

---

## 📋 Frontend Testing Checklist

### Keyboard Accessibility Test
```
1. Tab through rating form
   - All interactive elements reachable
   - Tab order logical
   - Focus indicators visible

2. Star rating keyboard interaction
   - Tab to star rating
   - Arrow keys change selection
   - Enter submits

3. Form submission
   - Tab to submit button
   - Enter submits form
   - Escape cancels (if applicable)
```

### Screen Reader Test (macOS VoiceOver)
```
1. Enable VoiceOver: Cmd+F5

2. Navigate rating form:
   - VoiceOver announces "Rate this podcast"
   - Each star announced: "Rate 1 out of 5 stars, radio button"
   - Review textarea announced with label
   - Submit button announced

3. Interact:
   - Control+Option+Space activates buttons
   - Form validation errors announced
```

### Mobile Touch Test
```
1. Open DevTools → Device Mode

2. Test viewports:
   - 320px (iPhone SE): No horizontal scroll
   - 375px (iPhone 13): Star rating usable
   - 768px (iPad): Layout adapts

3. Measure touch targets:
   - DevTools → Inspect
   - Stars ≥ 44x44px
   - Buttons ≥ 44x44px
```

---

**END OF AGENT LAUNCH PROMPTS**
