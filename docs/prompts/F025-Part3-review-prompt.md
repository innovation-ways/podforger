# Code Review Prompt: F025-Part3 - Frontend Integration & E2E Testing

**For**: AI Code Reviewer Agent
**Feature**: F025-Part3 - Frontend Integration & E2E Testing
**Design Document**: `docs/design/F025-Part3-Frontend-Integration-E2E.md`

---

## Review Checklist (6 Stages)

### Stage 1: Component Implementation ⚠️ CRITICAL

```markdown
[ ] 1. EpisodeVisibilityToggle Component
    - File exists: frontend/components/episodes/EpisodeVisibilityToggle.tsx
    - Uses TanStack Query for API calls
    - Shows loading state during mutation
    - Shows success toast on toggle
    - Shows error toast on failure
    - Shows upgrade dialog for free users
    - Disabled state during mutation
    - ARIA label present

[ ] 2. UpgradeDialog Component
    - Shows upgrade benefits
    - Links to /billing/upgrade
    - Cancel button closes dialog
    - Accessible (keyboard navigation)

[ ] 3. EpisodeCard Updates
    - Shows visibility badge (Public/Private)
    - Globe icon for public
    - Lock icon for private
    - Badge colors correct

[ ] 4. Page Updates
    - Episode detail page shows toggle (owner only)
    - Community library filters to public only
```

**Auto-Fail Criteria** ❌:
- Component missing
- Free users can bypass upgrade dialog
- API integration broken
- No loading/error states

---

### Stage 2: E2E Test Coverage ⚠️ CRITICAL

```markdown
[ ] 1. Test Files Exist
    - frontend/tests/e2e/episode-visibility.spec.ts
    - 40+ tests total

[ ] 2. Pro User Tests (10+)
    - Toggle to public works
    - Toggle to private works
    - Icons update correctly
    - Toast messages shown
    - Optimistic UI updates

[ ] 3. Free User Tests (10+)
    - Upgrade dialog shown when making public
    - Can make episodes private
    - Upgrade button redirects
    - Cancel button closes dialog

[ ] 4. Community Library Tests (10+)
    - Only public episodes shown
    - Private episodes excluded
    - Pagination works

[ ] 5. Accessibility Tests (5+)
    - Keyboard navigation
    - ARIA labels
    - Screen reader friendly

[ ] 6. All Tests Pass
    - 100% pass rate
    - No flaky tests
    - No skipped tests
```

**Auto-Fail Criteria** ❌:
- < 40 tests
- Tests failing
- Missing critical scenarios
- No accessibility tests

---

### Stage 3: TDD/TDV Compliance ⚠️ CRITICAL

```markdown
[ ] 1. Tests Written Before Implementation
    - E2E tests define expected behavior
    - Can verify via comprehensive coverage

[ ] 2. Test Quality
    - Tests use Page Object Model (if applicable)
    - Tests are isolated
    - Tests use proper waits (not sleeps)
    - Tests clean up after themselves
```

---

### Stage 4: UI/UX Quality

```markdown
[ ] 1. User Experience
    - Toggle transitions smooth
    - Loading states clear
    - Error messages actionable
    - Success feedback immediate

[ ] 2. Mobile Responsiveness
    - Works on iPhone SE (320px)
    - Works on iPhone 13 (390px)
    - Works on iPad (768px)
    - Touch targets ≥ 44px

[ ] 3. Visual Design
    - Consistent with design system
    - Colors accessible (WCAG AA)
    - Icons appropriate
    - Spacing consistent
```

---

### Stage 5: Accessibility

```markdown
[ ] 1. WCAG 2.1 AA Compliance
    - Color contrast ≥ 4.5:1 (text)
    - Touch targets ≥ 44x44px
    - Keyboard navigation works
    - Focus visible

[ ] 2. ARIA Attributes
    - aria-label on toggle
    - aria-checked on switch
    - role="switch" on toggle
    - Dialog accessible

[ ] 3. Screen Reader
    - State changes announced
    - Error messages announced
    - Success messages announced
```

**Auto-Fail** ❌:
- WCAG violations
- Keyboard navigation broken
- Missing ARIA labels

---

### Stage 6: Integration

```markdown
[ ] 1. API Integration
    - Calls correct endpoint
    - Handles 403 correctly (upgrade dialog)
    - Handles 404 correctly
    - Handles network errors

[ ] 2. State Management
    - React Query cache invalidated
    - Optimistic updates work
    - Rollback on error
```

---

## Review Decision Criteria

**PASS**:
- ✅ All components implemented
- ✅ 40+ E2E tests passing
- ✅ Accessible (WCAG 2.1 AA)
- ✅ Mobile-friendly
- ✅ Zero CRITICAL issues

**FAIL**:
- ❌ Any CRITICAL issues
- ❌ < 40 tests
- ❌ Tests failing
- ❌ WCAG violations

---

## Common Issues

### Issue 1: Free User Bypass
**Severity**: 🔴 CRITICAL
```tsx
// Wrong: Missing tier check
const handleToggle = (checked: boolean) => {
  mutation.mutate(checked)
}

// Right: Check tier before API call
const handleToggle = (checked: boolean) => {
  if (checked && userTier === 'free') {
    setShowUpgradeDialog(true)
    return
  }
  mutation.mutate(checked)
}
```

### Issue 2: No Loading State
**Severity**: 🟠 HIGH
```tsx
// Add disabled during mutation
<Switch disabled={mutation.isPending} />
```

### Issue 3: Flaky E2E Tests
**Severity**: 🟠 HIGH
```typescript
// Wrong: Using sleep
await page.waitForTimeout(1000)

// Right: Wait for element
await expect(page.locator('text=Success')).toBeVisible()
```

---

**Generate review report: docs/reports/F025-Part3-code-review-report.md**
