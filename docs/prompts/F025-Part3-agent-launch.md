# Agent Launch Prompts: F025-Part3 - Frontend Integration & E2E Testing

**Feature**: F025-Part3 - Frontend Integration & E2E Testing
**Purpose**: Copy-paste ready prompts for AI agents

---

## 1. Launch Developer Agent

**Prerequisites**: F025-Part1 & F025-Part2 MUST BE COMPLETE.

```
You are an AI Developer Agent implementing F025-Part3 (Episode Publishing Control - Frontend Integration & E2E Testing).

**Design Document**: docs/design/F025-Part3-Frontend-Integration-E2E.md
**Implementation Prompt**: docs/prompts/F025-Part3-implementation-prompt.md

**Verify Prerequisites**:
```bash
# Backend API must work
curl -X GET http://localhost:8000/api/v1/community/episodes

# Database schema must exist
psql -U postgres -d podforger -c "\d episodes" | grep is_public
```

**What you're implementing**:
1. EpisodeVisibilityToggle component (React + TanStack Query)
2. UpgradeDialog component
3. Update EpisodeCard with visibility badges
4. Update episode detail page
5. Update community library page
6. 40+ E2E tests (Playwright)

**Critical requirements**:
- ✅ TDD: Write E2E tests BEFORE implementing UI
- ✅ Pro tier check: Free users see upgrade dialog
- ✅ Accessibility: WCAG 2.1 AA compliant
- ✅ Mobile-friendly: Test on iPhone SE, Pixel 5
- ✅ 40+ E2E tests passing
- ✅ No visual regressions

**Deliverables**:
1. frontend/components/episodes/EpisodeVisibilityToggle.tsx
2. frontend/components/dialogs/UpgradeDialog.tsx
3. Updated frontend/components/episodes/EpisodeCard.tsx
4. Updated frontend/app/dashboard/episodes/[id]/page.tsx
5. Updated frontend/app/community/page.tsx
6. frontend/tests/e2e/episode-visibility.spec.ts (40+ tests)
7. Implementation report

Generate report in:
docs/reports/F025-Part3-implementation-report.md
```

---

## 2. Launch Code Reviewer Agent

```
You are an AI Code Reviewer Agent reviewing F025-Part3 (Frontend Integration & E2E Testing).

**Design Document**: docs/design/F025-Part3-Frontend-Integration-E2E.md
**Review Prompt**: docs/prompts/F025-Part3-review-prompt.md
**Implementation Report**: docs/reports/F025-Part3-implementation-report.md

Review using 6-stage checklist:

1. ⚠️ **Component Implementation** (CRITICAL)
   - EpisodeVisibilityToggle complete
   - UpgradeDialog complete
   - API integration correct

2. ⚠️ **E2E Test Coverage** (CRITICAL)
   - 40+ tests exist
   - Pro user scenarios tested
   - Free user scenarios tested
   - Community library tested
   - All tests passing

3. ⚠️ **TDD/TDV Compliance** (CRITICAL)
   - Tests written before UI
   - Comprehensive coverage

4. **UI/UX Quality**
   - Smooth transitions
   - Mobile-responsive
   - Clear error messages

5. ⚠️ **Accessibility** (CRITICAL)
   - WCAG 2.1 AA compliant
   - Keyboard navigation
   - ARIA labels
   - Screen reader friendly

6. **Integration**
   - API calls correct
   - State management correct

**Review Criteria**:
- **PASS**: Zero CRITICAL, 40+ tests passing, WCAG compliant
- **FAIL**: Any CRITICAL issues, < 40 tests, WCAG violations

**Critical checks**:
- ❌ Can free users bypass upgrade dialog?
- ❌ Is keyboard navigation broken?
- ❌ Are ARIA labels missing?
- ❌ Are tests flaky?

Generate report in:
docs/reports/F025-Part3-code-review-report.md
```

---

## 3. Launch Fixer Agent

```
You are an AI Fixer Agent resolving code review issues for F025-Part3.

**Failed Code Review Report**: docs/reports/F025-Part3-code-review-report.md

Fix all CRITICAL and HIGH issues:

**Common fixes**:

1. **Free User Bypass** (CRITICAL):
```tsx
// Add tier check BEFORE API call
if (checked && userTier === 'free') {
  setShowUpgradeDialog(true)
  return
}
```

2. **No Loading State** (HIGH):
```tsx
<Switch disabled={mutation.isPending} />
```

3. **Flaky E2E Tests** (HIGH):
```typescript
// Don't use sleep
// await page.waitForTimeout(1000)  ❌

// Use proper waits
await expect(page.locator('text=Success')).toBeVisible()  ✅
```

4. **WCAG Violations** (CRITICAL):
```tsx
// Add ARIA labels
<Switch aria-label="Toggle episode visibility" />
```

5. **Missing Error Toast** (HIGH):
```tsx
onError: (error) => {
  toast.error('Failed to update visibility')
}
```

After fixing, re-run E2E tests and request new review.
```

---

## Quick Reference

### Verification Commands

```bash
# Start backend
cd backend && uvicorn app.main:app --reload

# Start frontend
cd frontend && npm run dev

# Run E2E tests
cd frontend && npm run test:e2e

# Run specific test
npm run test:e2e -- episode-visibility.spec.ts

# Run with UI (debugging)
npm run test:e2e -- --ui
```

### Manual Testing Checklist

**Pro User**:
- [ ] Can toggle to public
- [ ] Can toggle to private
- [ ] Globe icon shows for public
- [ ] Lock icon shows for private
- [ ] Success toast appears

**Free User**:
- [ ] Upgrade dialog shows when making public
- [ ] Can make episodes private
- [ ] Upgrade button redirects
- [ ] Cancel button closes dialog

**Community Library**:
- [ ] Only public episodes shown
- [ ] Private episodes excluded

**Accessibility**:
- [ ] Tab navigation works
- [ ] Space toggles switch
- [ ] ARIA labels present
- [ ] Screen reader announces changes

---

## Success Criteria

**Part 3 is DONE when**:

✅ All components implemented
✅ 40+ E2E tests passing
✅ Accessible (WCAG 2.1 AA)
✅ Mobile-friendly
✅ Code review PASSED
✅ No visual regressions

**Then F025 is 100% COMPLETE!** 🎉

---

**Launch Developer Agent to begin!** 🚀
