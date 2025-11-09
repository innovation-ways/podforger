# Code Review Prompt: F045-Part4 - Frontend UI

**Feature ID**: F045-Part4
**Type**: Code Review

---

## Review Objective

Review frontend Spotify integration UI for UX, accessibility, and E2E test coverage.

---

## Review Checklist

### Stage 1: User Experience

**Connection Flow**:
- [ ] "Connect to Spotify" button clear and visible
- [ ] Free tier users see upgrade prompt (not disabled button)
- [ ] Connected state shows email, date, status badge
- [ ] Disconnect requires confirmation modal
- [ ] OAuth redirects handled correctly
- [ ] Success/error toasts user-friendly

**Distribution Dashboard**:
- [ ] Episode list shows status badges clearly
- [ ] Published = green checkmark
- [ ] Failed = red X with error message
- [ ] Pending = yellow clock icon
- [ ] Retry button visible for failed episodes
- [ ] Filters work correctly (all, published, failed, pending)

---

### Stage 2: Accessibility (WCAG 2.1 AA)

**Keyboard Navigation**:
- [ ] All interactive elements keyboard accessible
- [ ] Tab order logical
- [ ] Focus indicators visible

**Screen Reader**:
- [ ] Status badges have aria-labels
- [ ] Buttons have descriptive labels
- [ ] Loading states announced

**Color Contrast**:
- [ ] Text contrast ≥ 4.5:1
- [ ] Status badges readable

---

### Stage 3: E2E Test Coverage (35+ Tests)

```bash
npx playwright test frontend/tests/e2e/spotify-integration.spec.ts
```

**Required Test Coverage**:
- [ ] Connection flow (connect, disconnect, errors)
- [ ] Free tier upgrade modal
- [ ] Distribution dashboard (all statuses)
- [ ] Filters (all, published, failed, pending)
- [ ] Manual actions (sync, retry)
- [ ] Error handling (API errors, network errors)

**Test Quality**:
- [ ] Tests isolated (no interdependencies)
- [ ] Clear test names
- [ ] Mock API responses
- [ ] Visual regression checks

---

### Stage 4: Performance

**Targets**:
- Page load: < 2 seconds
- API query: < 500ms
- No layout shift (CLS < 0.1)

**Optimization Checks**:
- [ ] React Query caching configured
- [ ] Polling interval reasonable (10 seconds)
- [ ] Lazy loading for dashboard
- [ ] No unnecessary re-renders

---

### Stage 5: Code Quality

**React Best Practices**:
- [ ] Hooks used correctly
- [ ] No inline function definitions in JSX
- [ ] Proper key props in lists
- [ ] Error boundaries for API calls

**TypeScript**:
- [ ] No `any` types
- [ ] Proper type inference
- [ ] API response types defined

**Linting**:
```bash
npm run lint
```

---

## Review Report Template

```markdown
# Code Review Report: F045-Part4 - Frontend UI

## Review Summary
- **Overall Status**: ✅ APPROVED / ⚠️ NEEDS CHANGES / ❌ REJECTED

## UX Review
- [✅/❌] Connection flow intuitive
- [✅/❌] Error messages clear
- [✅/❌] Free tier upgrade prompt
- **Status**: ✅ PASS / ❌ FAIL

## Accessibility Audit
- [✅/❌] Keyboard navigation
- [✅/❌] Screen reader support
- [✅/❌] Color contrast
- **Status**: ✅ PASS / ❌ FAIL

## E2E Test Coverage
- **Tests**: [X]/35
- **Status**: ✅ PASS / ❌ FAIL (≥ 35 required)

## Issues Found
[List issues]

## Final Verdict
[Explanation]
```

---

**Focus on UX and accessibility - this is user-facing!**
