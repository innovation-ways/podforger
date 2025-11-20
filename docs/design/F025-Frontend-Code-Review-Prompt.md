# F025 Frontend Code Review Prompt

**Feature**: Public/Private Episode Publishing Control
**Module**: Frontend (Next.js + React)
**Phase**: Code Review
**Related Docs**: `DD-F025-Frontend.md`, `F025-Frontend-Implementation-Prompt.md`

---

## Instructions for Code Reviewer

Review the frontend implementation for F025, focusing on component quality, TypeScript types, accessibility, and E2E test coverage.

### Review Scope

1. **Components**: PublishButton, PublicPrivateIndicator, UpgradePrompt
2. **Page Updates**: Episode detail page
3. **TypeScript Types**: episodes.generated.ts
4. **API Integration**: lib/api/episodes.ts
5. **Custom Hooks**: useUserTier
6. **Tests**: Component tests + E2E tests

---

## Review Checklist

### 1. Component Implementation (25 points)

#### PublishButton Component
- [ ] Shows "Publish Episode" when `isPublic = false`
- [ ] Shows "Unpublish Episode" when `isPublic = true`
- [ ] Calls `useUserTier()` to check tier
- [ ] Shows UpgradePrompt for Free users
- [ ] Uses TanStack Query mutations
- [ ] Invalidates cache after success
- [ ] Shows toast notifications
- [ ] Disabled when `episodeStatus !== 'completed'`
- [ ] Loading state with spinner icon
- [ ] Confirmation dialog before unpublish

#### PublicPrivateIndicator Component
- [ ] Shows green badge with Globe icon for public
- [ ] Shows gray badge with Lock icon for private
- [ ] Supports 3 variants: badge, inline, detailed
- [ ] Formats published date correctly
- [ ] Has proper ARIA labels

#### UpgradePrompt Component
- [ ] Modal dialog with title "Upgrade to Pro"
- [ ] Lists Pro features
- [ ] "View Pricing" button links to `/pricing`
- [ ] "Maybe Later" button closes modal
- [ ] Accepts `feature` prop for dynamic messaging

**Test**: Manually test each component in browser

---

### 2. TypeScript Type Safety (20 points)

#### Type Definitions
```typescript
// Verify these types exist and are correct:
interface Episode {
  is_public: boolean;           // NOT optional
  published_at: string | null;  // Optional
  // ... other fields
}

interface EpisodePublishResponse {
  episode_id: number;
  is_public: boolean;
  published_at: string | null;
  message: string;
}
```

- [ ] Episode interface includes `is_public` (bool, not optional)
- [ ] Episode interface includes `published_at` (string | null)
- [ ] EpisodePublishResponse interface created
- [ ] All API functions have return type annotations
- [ ] Component props have complete interfaces
- [ ] No `any` types used

**Test**: Run `npm run type-check` - should succeed with no errors

---

### 3. API Integration (15 points)

#### API Client Functions
```typescript
// Verify implementation:
export async function publishEpisode(
  episodeId: number
): Promise<EpisodePublishResponse> {
  const response = await apiClient.post<EpisodePublishResponse>(
    `/api/v1/episodes/${episodeId}/publish`
  );
  return response.data;
}
```

- [ ] `publishEpisode()` function implemented
- [ ] `unpublishEpisode()` function implemented
- [ ] Both use `apiClient.post()`
- [ ] Correct endpoint paths
- [ ] Proper TypeScript return types
- [ ] Error handling in place

#### TanStack Query Integration
- [ ] Mutations use correct `mutationFn`
- [ ] Cache invalidation on success: `invalidateQueries(['episode', episodeId])`
- [ ] Error handling in `onError`
- [ ] Success callbacks in `onSuccess`
- [ ] Loading states from `mutation.isPending`

**Test**: Test API calls in browser console - check Network tab

---

### 4. Accessibility (WCAG 2.1 AA) (20 points)

#### ARIA Labels
- [ ] PublishButton has `aria-label` attribute
- [ ] PublicPrivateIndicator has `role="status"`
- [ ] UpgradePrompt has `role="dialog"`
- [ ] Dialogs have `aria-labelledby` and `aria-describedby`
- [ ] Disabled button has `title` attribute explaining why

#### Keyboard Navigation
- [ ] All interactive elements are keyboard accessible
- [ ] Tab order is logical
- [ ] Enter/Space keys activate buttons
- [ ] Escape key closes modals
- [ ] Focus trap in modal dialogs

#### Color Contrast
- [ ] Public badge: green with sufficient contrast (4.5:1)
- [ ] Private badge: gray with sufficient contrast
- [ ] Button text readable on background
- [ ] Error messages have good contrast

#### Screen Reader Support
- [ ] Status changes announced to screen readers
- [ ] Loading states announced
- [ ] Error messages announced
- [ ] Modal content accessible

**Test**: Use browser dev tools Lighthouse audit - Accessibility score ≥90

---

### 5. E2E Test Coverage (10 points)

#### Pro User Workflow
- [ ] Test: Login as Pro → Publish → Verify UI updates
- [ ] Test: Login as Pro → Unpublish → Confirm dialog → Verify
- [ ] Test: Disabled button for incomplete episodes

#### Free User Workflow
- [ ] Test: Login as Free → Click Publish → Upgrade prompt shows
- [ ] Test: Free user can access public episodes
- [ ] Test: Free user cannot access private episodes (403)

#### UI Validation
- [ ] Test: Public indicator shows published date
- [ ] Test: Private indicator shows "Not published"
- [ ] Test: Keyboard navigation works

**Test**: Run `npm run test:e2e` - all tests should pass

---

### 6. Performance (10 points)

#### Bundle Size
```bash
npm run build
# Check output for bundle sizes
```

- [ ] PublishButton < 10KB gzipped
- [ ] PublicPrivateIndicator < 5KB gzipped
- [ ] UpgradePrompt < 8KB gzipped
- [ ] No unnecessary dependencies imported

#### React Query Optimization
- [ ] Cache keys are consistent
- [ ] staleTime configured appropriately
- [ ] Optimistic updates considered (optional)
- [ ] No unnecessary re-renders

#### Lazy Loading
- [ ] UpgradePrompt loaded lazily (optional)
- [ ] Heavy components use dynamic imports (optional)

**Test**: Check Chrome DevTools → Network tab for bundle sizes

---

## Code Review Scoring

```markdown
## F025 Frontend Code Review

**Reviewer**: [Name]
**Date**: [Date]
**Branch**: feature/f025-frontend-publishing-ui

### Score Breakdown

| Category | Score | Max | Notes |
|----------|-------|-----|-------|
| Component Implementation | __/25 | 25 | [Comments] |
| TypeScript Types | __/20 | 20 | [Comments] |
| API Integration | __/15 | 15 | [Comments] |
| Accessibility | __/20 | 20 | [Comments] |
| E2E Tests | __/10 | 10 | [Comments] |
| Performance | __/10 | 10 | [Comments] |
| **TOTAL** | **__/100** | **100** | |

### Overall Assessment

**Recommendation**:
- [ ] ✅ **APPROVE** (≥90, no critical issues)
- [ ] ⚠️ **APPROVE WITH CHANGES** (80-89, minor fixes)
- [ ] ❌ **REQUEST CHANGES** (<80 or critical issues)
- [ ] 🚫 **REJECT** (<60, major problems)

### Critical Issues

1. [Issue]

### Non-Critical Issues

1. [Issue]

### Suggestions

1. [Suggestion]
```

---

## Common Issues to Check

### Issue 1: Missing Tier Check
**Problem**: Free users can click Publish without upgrade prompt

**Check**:
```typescript
// Should have this in handlePublishClick:
if (!isPro) {
  setShowUpgradePrompt(true);
  return;
}
```

### Issue 2: TypeScript Errors
**Problem**: `is_public` or `published_at` not in Episode type

**Check**: Run `npm run type-check` - should pass

### Issue 3: Accessibility Violations
**Problem**: Missing ARIA labels or poor contrast

**Check**: Run Lighthouse audit - Accessibility ≥90

### Issue 4: E2E Tests Failing
**Problem**: Selectors wrong or timing issues

**Check**: Run `npm run test:e2e` - all tests pass

### Issue 5: Bundle Too Large
**Problem**: Component bundle > 20KB gzipped

**Check**: Run `npm run build` - check bundle sizes

---

**Prompt Version**: 1.0
**Last Updated**: 2025-11-20
**Estimated Time**: 2-3 hours
