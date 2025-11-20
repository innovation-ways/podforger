# F025 Frontend Code Fix Prompt

**Feature**: Public/Private Episode Publishing Control
**Module**: Frontend (Next.js + React)
**Phase**: Code Fix (Post-Review)
**Related Docs**: `DD-F025-Frontend.md`, `F025-Frontend-Code-Review-Prompt.md`

---

## Instructions for AI Agent

Fix issues identified during the frontend code review for F025. Address all issues while maintaining component quality, accessibility, and test coverage.

---

## Common Issues and Fixes

### Issue 1: Missing Tier Check in PublishButton

**Problem**: Free users can publish without seeing upgrade prompt.

**Symptoms**:
- Free user clicks Publish → API called directly
- No upgrade prompt shown
- TIER_RESTRICTION error from backend

**Fix**:
```typescript
// In PublishButton component, handlePublishClick():

const handlePublishClick = () => {
  // CRITICAL: Check tier BEFORE calling API
  if (!isPro) {
    setShowUpgradePrompt(true);
    return; // Don't call publishMutation
  }

  // Only call mutation if Pro user
  publishMutation.mutate();
};
```

**Verification**:
```bash
# Test as Free user
npm run test tests/unit/components/episodes/PublishButton.test.tsx
# Should show upgrade prompt, not call API
```

---

### Issue 2: TypeScript Type Errors

**Problem**: `is_public` or `published_at` not in Episode interface.

**Symptoms**:
- TypeScript compilation errors
- `npm run type-check` fails
- IDE shows type errors

**Fix**:
```typescript
// In frontend/src/types/api/episodes.generated.ts:

export interface Episode {
  // ... existing fields ...

  // ADD these fields:
  is_public: boolean;           // Required, not optional
  published_at: string | null;  // Optional (can be null)

  // ... nested data ...
}
```

**Common Mistakes**:
```typescript
// WRONG: is_public is optional
is_public?: boolean;

// CORRECT: is_public is required
is_public: boolean;

// WRONG: published_at is required
published_at: string;

// CORRECT: published_at is optional
published_at: string | null;
```

**Verification**:
```bash
npm run type-check
# Should pass with no errors
```

---

### Issue 3: API Client Not Calling Correct Endpoints

**Problem**: API calls go to wrong endpoints or use wrong HTTP method.

**Symptoms**:
- Network errors (404, 405)
- Browser console shows wrong URL
- Backend not receiving requests

**Fix**:
```typescript
// In frontend/lib/api/episodes.ts:

export async function publishEpisode(
  episodeId: number
): Promise<EpisodePublishResponse> {
  // Correct: POST to /api/v1/episodes/{id}/publish
  const response = await apiClient.post<EpisodePublishResponse>(
    `/api/v1/episodes/${episodeId}/publish`  // Correct path
  );
  return response.data;
}

export async function unpublishEpisode(
  episodeId: number
): Promise<EpisodePublishResponse> {
  // Correct: POST to /api/v1/episodes/{id}/unpublish
  const response = await apiClient.post<EpisodePublishResponse>(
    `/api/v1/episodes/${episodeId}/unpublish`  // Correct path
  );
  return response.data;
}
```

**Common Mistakes**:
```typescript
// WRONG: GET instead of POST
await apiClient.get(`/api/v1/episodes/${episodeId}/publish`)

// WRONG: Missing /api/v1 prefix
await apiClient.post(`/episodes/${episodeId}/publish`)

// WRONG: Wrong path structure
await apiClient.post(`/api/v1/publish/episodes/${episodeId}`)

// CORRECT:
await apiClient.post(`/api/v1/episodes/${episodeId}/publish`)
```

**Verification**:
```bash
# Start backend and frontend
# Open browser DevTools → Network tab
# Click Publish button
# Verify: POST to http://localhost:8000/api/v1/episodes/1/publish
```

---

### Issue 4: Missing ARIA Labels

**Problem**: Screen readers can't identify interactive elements.

**Symptoms**:
- Lighthouse accessibility score <90
- Screen reader announces generic "button"
- Missing role attributes

**Fix for PublishButton**:
```typescript
<Button
  onClick={...}
  disabled={isDisabled}
  variant={...}
  aria-label={isPublic ? 'Unpublish episode' : 'Publish episode'}  // ADD THIS
  aria-busy={isLoading}  // Optional: indicate loading state
>
  {/* button content */}
</Button>
```

**Fix for PublicPrivateIndicator**:
```typescript
<Badge
  variant={badgeVariant}
  className={...}
  role="status"  // ADD THIS: indicates status information
  aria-label={`Episode is ${isPublic ? 'public' : 'private'}`}  // ADD THIS
>
  {/* badge content */}
</Badge>
```

**Fix for UpgradePrompt**:
```typescript
<Dialog open={open} onOpenChange={onOpenChange}>
  <DialogContent
    className="sm:max-w-md"
    aria-labelledby="upgrade-dialog-title"        // ADD THIS
    aria-describedby="upgrade-dialog-description"  // ADD THIS
  >
    <DialogHeader>
      <DialogTitle id="upgrade-dialog-title">  {/* ADD id */}
        Upgrade to Pro
      </DialogTitle>
      <DialogDescription id="upgrade-dialog-description">  {/* ADD id */}
        {feature} requires a Pro subscription...
      </DialogDescription>
    </DialogHeader>
    {/* ... */}
  </DialogContent>
</Dialog>
```

**Verification**:
```bash
# Run Lighthouse audit in Chrome DevTools
# Accessibility score should be ≥90
```

---

### Issue 5: Cache Not Invalidating After Mutation

**Problem**: UI doesn't update after publish/unpublish.

**Symptoms**:
- Episode status doesn't change after publish
- Page refresh shows correct state
- React Query cache is stale

**Fix**:
```typescript
// In PublishButton mutations:

const publishMutation = useMutation({
  mutationFn: () => publishEpisode(episodeId),
  onSuccess: () => {
    // CRITICAL: Invalidate episode query cache
    queryClient.invalidateQueries({
      queryKey: ['episode', episodeId]  // Exact cache key
    });

    // Also invalidate episode list cache (optional)
    queryClient.invalidateQueries({
      queryKey: ['episodes']
    });

    toast({ title: 'Episode Published', ... });
    onPublishSuccess?.();
  },
});
```

**Common Mistakes**:
```typescript
// WRONG: Wrong cache key
queryClient.invalidateQueries({ queryKey: ['episodes', episodeId] })

// WRONG: No cache invalidation at all
onSuccess: () => {
  toast({ title: 'Success' });
  // Missing: queryClient.invalidateQueries(...)
}

// CORRECT:
queryClient.invalidateQueries({ queryKey: ['episode', episodeId] })
```

**Verification**:
```bash
# In browser:
# 1. Publish episode
# 2. Verify UI updates immediately (no page refresh needed)
# 3. Check React Query DevTools - cache should be fresh
```

---

### Issue 6: E2E Tests Failing

**Problem**: Playwright tests timeout or fail assertions.

**Symptoms**:
- Tests timeout waiting for elements
- Assertions fail even though manual testing works
- Flaky tests (sometimes pass, sometimes fail)

**Common Fixes**:

**Fix 1: Use waitFor for async operations**
```typescript
// WRONG: Element might not be ready
await page.click('button');
expect(page.getByText('Success')).toBeVisible();

// CORRECT: Wait for element to appear
await page.click('button');
await expect(page.getByText('Success')).toBeVisible({ timeout: 5000 });
```

**Fix 2: More specific selectors**
```typescript
// WRONG: Ambiguous selector
await page.click('button');

// CORRECT: Use role and name
await page.getByRole('button', { name: /publish episode/i }).click();
```

**Fix 3: Wait for network requests**
```typescript
// Wait for API call to complete
await Promise.all([
  page.waitForResponse(response =>
    response.url().includes('/api/v1/episodes/') && response.status() === 200
  ),
  page.getByRole('button', { name: /publish episode/i }).click(),
]);
```

**Verification**:
```bash
npm run test:e2e tests/e2e/specs/episode-publishing.spec.ts
# All tests should pass consistently
```

---

### Issue 7: Component Not Showing for Free Users

**Problem**: PublishButton or UpgradePrompt not rendering for Free users.

**Symptoms**:
- Free user doesn't see Publish button
- Upgrade prompt doesn't appear
- `useUserTier()` hook returning wrong value

**Fix**:
```typescript
// In episode detail page:

const { user } = useAuth();
const { tier, isPro, isFree } = useUserTier();

// Show button for ALL authenticated users (let button handle tier check)
{user && (
  <PublishButton
    episodeId={episode.episodeId}
    isPublic={episode.isPublic}
    episodeStatus={episode.status}
  />
)}

// DON'T do this (hides button for Free users):
// {isPro && <PublishButton ... />}
```

**Verification**:
```bash
# Login as Free user
# Verify Publish button is visible
# Click button → Upgrade prompt should appear
```

---

### Issue 8: Published Date Not Formatting Correctly

**Problem**: Published date shows as ISO string instead of formatted date.

**Symptoms**:
- Date shows as "2025-11-20T14:30:00Z"
- Should show as "Nov 20, 2025"

**Fix**:
```typescript
// In PublicPrivateIndicator component:

import { format } from 'date-fns';

// Format the date
const publishedDate = publishedAt
  ? format(new Date(publishedAt), 'MMM d, yyyy')
  : null;

// Display formatted date
{isPublic && publishedDate && (
  <span className="text-muted-foreground">
    Published on {publishedDate}
  </span>
)}
```

**Verification**:
```bash
# View public episode
# Verify date shows as "Nov 20, 2025" not ISO string
```

---

### Issue 9: Loading State Not Showing

**Problem**: No loading indicator when publish/unpublish in progress.

**Symptoms**:
- Button doesn't show spinner
- User clicks multiple times
- No feedback during API call

**Fix**:
```typescript
const isLoading = publishMutation.isPending || unpublishMutation.isPending;

<Button
  onClick={...}
  disabled={isDisabled || isLoading}  // Disable during loading
>
  {isLoading ? (
    <Loader2 className="mr-2 h-4 w-4 animate-spin" />  // Show spinner
  ) : isPublic ? (
    <Lock className="mr-2 h-4 w-4" />
  ) : (
    <Globe className="mr-2 h-4 w-4" />
  )}
  {isPublic ? 'Unpublish Episode' : 'Publish Episode'}
</Button>
```

**Verification**:
```bash
# Click Publish button
# Verify: Spinner appears, button disabled during request
```

---

### Issue 10: Contrast Ratio Too Low

**Problem**: Text or icons don't meet WCAG AA contrast requirement (4.5:1).

**Symptoms**:
- Lighthouse accessibility audit fails
- Text hard to read on background
- Color contrast warnings in DevTools

**Fix**:
```typescript
// Use proper Tailwind classes with good contrast

// Public badge (green with sufficient contrast)
<Badge variant="success" className="...">
  {/* Uses green-600 on white or green-100 background */}
</Badge>

// Private badge (gray with sufficient contrast)
<Badge variant="secondary" className="...">
  {/* Uses gray-700 on white or gray-100 background */}
</Badge>

// If custom colors needed:
<Badge className="bg-green-100 text-green-800">
  {/* Ensures 4.5:1 contrast ratio */}
</Badge>
```

**Verification**:
```bash
# Run Lighthouse audit
# Check Contrast in Accessibility section
# All elements should pass (no contrast issues)
```

---

## Fix Verification Checklist

After fixing all issues:

```bash
cd frontend

# 1. TypeScript compilation
npm run type-check
echo "✓ TypeScript passes"

# 2. Linting
npm run lint
echo "✓ Linting passes"

# 3. Component tests
npm run test tests/unit/components/episodes/
echo "✓ Component tests pass"

# 4. E2E tests
npm run test:e2e tests/e2e/specs/episode-publishing.spec.ts
echo "✓ E2E tests pass"

# 5. Build
npm run build
echo "✓ Build succeeds"

# 6. Accessibility audit (manual)
# Open http://localhost:3000/podcasts/1/episodes/1
# Run Lighthouse audit in Chrome DevTools
# Verify Accessibility score ≥90
```

---

## Git Workflow After Fixes

```bash
git add frontend/components/episodes/
git add frontend/app/\(dashboard\)/podcasts/
git add frontend/src/types/api/
git add frontend/lib/
git add frontend/tests/

git commit -m "fix(frontend): Address F025 code review issues

Fixed issues:
- Added tier check before API call in PublishButton
- Fixed TypeScript types (is_public, published_at)
- Corrected API endpoint paths
- Added ARIA labels to all interactive elements
- Fixed React Query cache invalidation
- Fixed E2E test selectors and waits
- Added loading states with spinners
- Fixed date formatting (ISO → human-readable)
- Improved color contrast for WCAG AA compliance

All tests pass:
✓ Component tests passing
✓ E2E tests passing
✓ TypeScript compilation succeeds
✓ Linting passes
✓ Build succeeds
✓ Accessibility score ≥90

Related: F025 Public/Private Episode Publishing Control"

git push origin feature/f025-frontend-publishing-ui

# Request re-review
```

---

**Prompt Version**: 1.0
**Last Updated**: 2025-11-20
**Estimated Time**: 1-3 hours
