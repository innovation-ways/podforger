# Design Document: F025-Part3 - Episode Publishing Control (Frontend Integration & E2E Testing)

**Feature ID**: F025-Part3
**Feature Name**: Public/Private Episode Publishing Control - Frontend Integration & E2E Testing
**Priority**: HIGH
**Effort Estimate**: Medium (5-7 hours)
**Dependencies**:
- F025-Part1 (Database Schema) - MUST BE COMPLETE
- F025-Part2 (Backend API) - MUST BE COMPLETE
**Phase**: Phase 2 - Frontend Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement frontend UI components and user interactions for episode visibility control with comprehensive E2E testing.

### 1.2 Problem Statement

**Current State** (after Part 1 & 2):
- Backend API supports visibility toggle
- Backend enforces Pro tier gating
- No frontend UI to control visibility
- No visual indicators for public/private episodes
- Community library doesn't show visibility status
- No E2E tests for user workflows

**Desired State**:
- Pro users can toggle visibility via UI toggle switch
- Free users see upgrade prompt when trying to make public
- Visibility status clearly indicated (lock icon for private, globe for public)
- Community library only shows public episodes
- E2E tests validate complete user workflow

### 1.3 Goals

**Primary Goals**:
- Implement EpisodeVisibilityToggle component
- Add visibility indicators to episode lists
- Filter community library to public episodes only
- Implement upgrade prompt for free users
- Write E2E tests (40+ tests)
- Achieve accessible, mobile-friendly UI

**Secondary Goals**:
- Smooth animations for toggle transitions
- Optimistic UI updates
- Clear error messages
- Loading states during API calls

### 1.4 Non-Goals

- **Subscription management UI** (separate feature)
- **Payment integration** (separate feature)
- **Email notifications** (separate feature)
- **Social media sharing** (separate feature)

### 1.5 Success Criteria

✅ EpisodeVisibilityToggle component implemented
✅ Pro users can toggle visibility via UI
✅ Free users see upgrade prompt (clear, actionable)
✅ Visibility status shown on all episode lists
✅ Community library only shows public episodes
✅ E2E tests written and passing (40+ tests)
✅ UI accessible (WCAG 2.1 AA)
✅ Mobile-friendly (tested on iPhone SE, Pixel 5)
✅ No visual regressions (screenshot testing)

---

## 2. Frontend Components

### 2.1 New Component: EpisodeVisibilityToggle

**File**: `frontend/components/episodes/EpisodeVisibilityToggle.tsx`

**Purpose**: Toggle switch for episode visibility (public/private)

**Props**:
```typescript
interface EpisodeVisibilityToggleProps {
  episodeId: number
  isPublic: boolean
  userTier: 'free' | 'pro' | 'enterprise'
  onToggle?: (newValue: boolean) => void
  disabled?: boolean
}
```

**UI Design**:

```
┌─────────────────────────────────────┐
│ Visibility                          │
│                                     │
│  🌐 Public    [•──]    Private 🔒  │
│                                     │
│  This episode is visible in the    │
│  community library.                │
└─────────────────────────────────────┘

When toggled:

┌─────────────────────────────────────┐
│ Visibility                          │
│                                     │
│  🌐 Public    [──•]    Private 🔒  │
│                                     │
│  This episode is only visible to   │
│  you.                              │
└─────────────────────────────────────┘
```

**For Free Users** (attempting to make public):

```
┌─────────────────────────────────────┐
│ Upgrade to Pro Required             │
│                                     │
│ Publishing episodes publicly is a   │
│ Pro feature. Upgrade to share your │
│ episodes with the community.        │
│                                     │
│  [Upgrade to Pro]  [Cancel]         │
└─────────────────────────────────────┘
```

**Implementation**:
```tsx
'use client'

import { useState } from 'react'
import { Switch } from '@/components/ui/switch'
import { Globe, Lock, Sparkles } from 'lucide-react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'
import { toast } from 'sonner'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'

export function EpisodeVisibilityToggle({
  episodeId,
  isPublic,
  userTier,
  onToggle,
  disabled = false
}: EpisodeVisibilityToggleProps) {
  const [showUpgradeDialog, setShowUpgradeDialog] = useState(false)
  const queryClient = useQueryClient()

  const mutation = useMutation({
    mutationFn: async (newIsPublic: boolean) => {
      const response = await apiClient.patch(
        `/api/v1/episodes/${episodeId}/visibility`,
        { is_public: newIsPublic }
      )
      return response.data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries(['episodes', episodeId])
      toast.success(
        data.is_public
          ? 'Episode is now public'
          : 'Episode is now private'
      )
      onToggle?.(data.is_public)
    },
    onError: (error: any) => {
      if (error.response?.status === 403) {
        // Show upgrade dialog
        setShowUpgradeDialog(true)
      } else {
        toast.error(error.response?.data?.detail || 'Failed to update visibility')
      }
    }
  })

  const handleToggle = (checked: boolean) => {
    // If free user trying to make public, show upgrade dialog
    if (checked && userTier === 'free') {
      setShowUpgradeDialog(true)
      return
    }

    mutation.mutate(checked)
  }

  return (
    <>
      <div className="flex items-center justify-between p-4 border rounded-lg">
        <div className="flex items-center gap-3">
          {isPublic ? (
            <Globe className="h-5 w-5 text-green-600" />
          ) : (
            <Lock className="h-5 w-5 text-gray-600" />
          )}
          <div>
            <p className="font-medium">
              {isPublic ? 'Public' : 'Private'}
            </p>
            <p className="text-sm text-gray-600">
              {isPublic
                ? 'Visible in community library'
                : 'Only visible to you'
              }
            </p>
          </div>
        </div>

        <Switch
          checked={isPublic}
          onCheckedChange={handleToggle}
          disabled={disabled || mutation.isPending}
          aria-label="Toggle episode visibility"
        />
      </div>

      <UpgradeDialog
        open={showUpgradeDialog}
        onClose={() => setShowUpgradeDialog(false)}
      />
    </>
  )
}

function UpgradeDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent>
        <DialogHeader>
          <div className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-yellow-500" />
            <DialogTitle>Upgrade to Pro Required</DialogTitle>
          </div>
          <DialogDescription>
            Publishing episodes publicly is a Pro feature. Upgrade to share your
            episodes with the community and unlock more features.
          </DialogDescription>
        </DialogHeader>

        <div className="py-4">
          <ul className="space-y-2 text-sm">
            <li className="flex items-center gap-2">
              <Globe className="h-4 w-4 text-green-600" />
              <span>Publish episodes to community library</span>
            </li>
            <li className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-yellow-500" />
              <span>Advanced analytics and insights</span>
            </li>
            <li className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-yellow-500" />
              <span>Priority support</span>
            </li>
          </ul>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button onClick={() => window.location.href = '/billing/upgrade'}>
            Upgrade to Pro
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
```

---

### 2.2 Updated Component: EpisodeCard

**File**: `frontend/components/episodes/EpisodeCard.tsx`

**Change**: Add visibility badge

```tsx
export function EpisodeCard({ episode }: { episode: Episode }) {
  return (
    <div className="border rounded-lg p-4">
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <h3 className="font-semibold">{episode.title}</h3>
          <p className="text-sm text-gray-600">{episode.description}</p>
        </div>

        {/* Visibility Badge */}
        {episode.is_public ? (
          <Badge variant="success" className="flex items-center gap-1">
            <Globe className="h-3 w-3" />
            Public
          </Badge>
        ) : (
          <Badge variant="secondary" className="flex items-center gap-1">
            <Lock className="h-3 w-3" />
            Private
          </Badge>
        )}
      </div>

      {/* ... rest of card ... */}
    </div>
  )
}
```

---

### 2.3 Updated Page: Episode Detail

**File**: `frontend/app/dashboard/episodes/[id]/page.tsx`

**Change**: Add visibility toggle to episode detail page

```tsx
export default function EpisodeDetailPage({ params }: { params: { id: string } }) {
  const { data: episode } = useQuery(['episodes', params.id], ...)
  const { data: user } = useQuery(['user'], ...)

  return (
    <div>
      <h1>{episode.title}</h1>

      {/* Visibility Toggle (only for owner) */}
      {episode.podcast.user_id === user.user_id && (
        <EpisodeVisibilityToggle
          episodeId={episode.episode_id}
          isPublic={episode.is_public}
          userTier={user.subscription_tier}
        />
      )}

      {/* ... rest of page ... */}
    </div>
  )
}
```

---

### 2.4 Updated Page: Community Library

**File**: `frontend/app/community/page.tsx`

**Change**: Only show public episodes

```tsx
export default function CommunityPage() {
  const { data: episodes } = useQuery(
    ['community-episodes'],
    () => apiClient.get('/api/v1/community/episodes')
  )

  return (
    <div>
      <h1>Community Library</h1>
      <p className="text-gray-600">
        Discover public episodes from the PodForger community
      </p>

      <div className="grid gap-4 mt-6">
        {episodes.map(episode => (
          <EpisodeCard key={episode.episode_id} episode={episode} />
        ))}
      </div>
    </div>
  )
}
```

---

## 3. E2E Test Requirements

### 3.1 Test Coverage Target

**Target**: 40+ E2E tests covering complete user workflows.

### 3.2 E2E Test Files (Playwright)

**File**: `frontend/tests/e2e/episode-visibility.spec.ts`

**Test Suites**:

#### Suite 1: Visibility Toggle (Pro User) - 10 tests

```typescript
import { test, expect } from '@playwright/test'

test.describe('Episode Visibility Toggle - Pro User', () => {
  test.beforeEach(async ({ page }) => {
    // Login as Pro user
    await page.goto('/login')
    await page.fill('[name="email"]', 'pro@example.com')
    await page.fill('[name="password"]', 'password123')
    await page.click('button[type="submit"]')
    await page.waitForURL('/dashboard')
  })

  test('should show visibility toggle on episode detail page', async ({ page }) => {
    await page.goto('/dashboard/episodes/123')
    await expect(page.locator('[aria-label="Toggle episode visibility"]')).toBeVisible()
  })

  test('should toggle episode from private to public', async ({ page }) => {
    await page.goto('/dashboard/episodes/123')

    // Initially private
    await expect(page.locator('text=Private')).toBeVisible()

    // Click toggle
    await page.click('[aria-label="Toggle episode visibility"]')

    // Wait for success toast
    await expect(page.locator('text=Episode is now public')).toBeVisible()

    // Verify badge changed
    await expect(page.locator('text=Public')).toBeVisible()
  })

  test('should toggle episode from public to private', async ({ page }) => {
    // ... similar to above
  })

  test('should show globe icon for public episodes', async ({ page }) => {
    await page.goto('/dashboard/episodes/123')
    await page.click('[aria-label="Toggle episode visibility"]')
    await expect(page.locator('svg.lucide-globe')).toBeVisible()
  })

  test('should show lock icon for private episodes', async ({ page }) => {
    // ...
  })

  test('should update visibility immediately (optimistic UI)', async ({ page }) => {
    // ...
  })

  test('should handle API errors gracefully', async ({ page }) => {
    // Mock API error
    await page.route('**/api/v1/episodes/*/visibility', route => {
      route.fulfill({ status: 500, body: 'Server error' })
    })

    await page.goto('/dashboard/episodes/123')
    await page.click('[aria-label="Toggle episode visibility"]')

    // Should show error toast
    await expect(page.locator('text=Failed to update visibility')).toBeVisible()
  })

  // ... 3 more tests
})
```

#### Suite 2: Visibility Toggle (Free User) - 10 tests

```typescript
test.describe('Episode Visibility Toggle - Free User', () => {
  test.beforeEach(async ({ page }) => {
    // Login as Free user
    await page.goto('/login')
    await page.fill('[name="email"]', 'free@example.com')
    await page.fill('[name="password"]', 'password123')
    await page.click('button[type="submit"]')
  })

  test('should show upgrade dialog when trying to make public', async ({ page }) => {
    await page.goto('/dashboard/episodes/123')
    await page.click('[aria-label="Toggle episode visibility"]')

    // Should show upgrade dialog
    await expect(page.locator('text=Upgrade to Pro Required')).toBeVisible()
  })

  test('should show upgrade benefits in dialog', async ({ page }) => {
    await page.goto('/dashboard/episodes/123')
    await page.click('[aria-label="Toggle episode visibility"]')

    await expect(page.locator('text=Publish episodes to community library')).toBeVisible()
  })

  test('should redirect to upgrade page when clicking upgrade button', async ({ page }) => {
    await page.goto('/dashboard/episodes/123')
    await page.click('[aria-label="Toggle episode visibility"]')
    await page.click('button:has-text("Upgrade to Pro")')

    await page.waitForURL('/billing/upgrade')
  })

  test('should close dialog when clicking cancel', async ({ page }) => {
    await page.goto('/dashboard/episodes/123')
    await page.click('[aria-label="Toggle episode visibility"]')
    await page.click('button:has-text("Cancel")')

    await expect(page.locator('text=Upgrade to Pro Required')).not.toBeVisible()
  })

  test('should allow free user to make episode private', async ({ page }) => {
    // Free users CAN make episodes private (downgrade)
    await page.goto('/dashboard/episodes/123')
    // Episode starts public
    await expect(page.locator('text=Public')).toBeVisible()

    await page.click('[aria-label="Toggle episode visibility"]')

    // Should succeed without upgrade dialog
    await expect(page.locator('text=Episode is now private')).toBeVisible()
    await expect(page.locator('text=Private')).toBeVisible()
  })

  // ... 5 more tests
})
```

#### Suite 3: Community Library - 10 tests

```typescript
test.describe('Community Library', () => {
  test('should only show public episodes', async ({ page }) => {
    await page.goto('/community')

    // All episodes should have Public badge
    const badges = await page.locator('[data-testid="visibility-badge"]').all()
    for (const badge of badges) {
      await expect(badge).toContainText('Public')
    }
  })

  test('should not show private episodes from other users', async ({ page }) => {
    // Create private episode as User A
    // Login as User B
    // Go to community library
    // Private episode should not appear
  })

  test('should show episodes from multiple users', async ({ page }) => {
    // ...
  })

  test('should filter by category', async ({ page }) => {
    // ...
  })

  test('should paginate correctly', async ({ page }) => {
    // ...
  })

  // ... 5 more tests
})
```

#### Suite 4: Episode List Filtering - 5 tests

```typescript
test.describe('Episode List Filtering', () => {
  test('should filter to public episodes only', async ({ page }) => {
    await page.goto('/dashboard/episodes?visibility=public')
    // All episodes should have Public badge
  })

  test('should filter to private episodes only', async ({ page }) => {
    await page.goto('/dashboard/episodes?visibility=private')
    // All episodes should have Private badge
  })

  test('should show all episodes when no filter', async ({ page }) => {
    await page.goto('/dashboard/episodes')
    // Should show both public and private
  })

  // ... 2 more tests
})
```

#### Suite 5: Accessibility - 5 tests

```typescript
test.describe('Accessibility', () => {
  test('should be keyboard navigable', async ({ page }) => {
    await page.goto('/dashboard/episodes/123')

    // Tab to toggle
    await page.keyboard.press('Tab')
    await page.keyboard.press('Tab')  // Focus on toggle

    // Press Space to toggle
    await page.keyboard.press('Space')

    await expect(page.locator('text=Episode is now public')).toBeVisible()
  })

  test('should have proper ARIA labels', async ({ page }) => {
    await page.goto('/dashboard/episodes/123')

    const toggle = page.locator('[role="switch"]')
    await expect(toggle).toHaveAttribute('aria-label', 'Toggle episode visibility')
    await expect(toggle).toHaveAttribute('aria-checked')
  })

  test('should announce state changes to screen readers', async ({ page }) => {
    // ...
  })

  // ... 2 more tests
})
```

---

## 4. Acceptance Criteria

### 4.1 Functional Acceptance

- [ ] EpisodeVisibilityToggle component implemented
- [ ] Pro users can toggle visibility
- [ ] Free users see upgrade dialog
- [ ] Visibility badges on episode cards
- [ ] Community library only shows public episodes
- [ ] E2E tests written (40+ tests)
- [ ] All E2E tests passing

### 4.2 UI/UX Acceptance

- [ ] Toggle switch smooth animation
- [ ] Loading state during API call
- [ ] Success toast on toggle
- [ ] Error toast on failure
- [ ] Upgrade dialog clear and actionable
- [ ] Mobile-friendly (tested on iPhone SE, Pixel 5)

### 4.3 Accessibility Acceptance

- [ ] WCAG 2.1 AA compliant
- [ ] Keyboard navigation works
- [ ] ARIA labels present
- [ ] Screen reader friendly
- [ ] Color contrast sufficient

---

## 5. Implementation Plan

### Phase 1: Component Development (3 hours)

**Tasks**:
1. Create EpisodeVisibilityToggle component
2. Create UpgradeDialog component
3. Add visibility badges to EpisodeCard
4. Update episode detail page
5. Update community library page

**Deliverables**:
- All components implemented
- Integrated with backend API

### Phase 2: E2E Testing (3 hours)

**Tasks**:
1. Write Pro user tests (10 tests)
2. Write Free user tests (10 tests)
3. Write community library tests (10 tests)
4. Write filtering tests (5 tests)
5. Write accessibility tests (5 tests)
6. All tests passing

**Deliverables**:
- 40+ E2E tests
- All tests passing
- Screenshot tests for visual regression

### Phase 3: Polish & Documentation (1 hour)

**Tasks**:
1. Add animations
2. Improve error messages
3. Mobile testing
4. Create implementation report

**Deliverables**:
- Polished UI
- Implementation report

---

## 6. Definition of Done

**F025-Part3 is DONE when**:

✅ All components implemented
✅ E2E tests written (40+ tests)
✅ All tests passing
✅ UI accessible (WCAG 2.1 AA)
✅ Mobile-friendly
✅ Code review PASSED

---

**Document End**
