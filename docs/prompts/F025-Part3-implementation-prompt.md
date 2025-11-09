# Implementation Prompt: F025-Part3 - Frontend Integration & E2E Testing

**For**: AI Developer Agent
**Feature**: F025-Part3 - Frontend Integration & E2E Testing
**Design Document**: `docs/design/F025-Part3-Frontend-Integration-E2E.md`
**Dependencies**: F025-Part1 & F025-Part2 MUST BE COMPLETE
**Implementation Time Estimate**: 5-7 hours

---

## Prerequisites

Verify Parts 1 & 2 complete:

```bash
# Check backend API works
curl -X GET http://localhost:8000/api/v1/community/episodes

# Check migration applied
alembic current | grep f025_part1

# Check models updated
grep "is_public" backend/app/models/episode.py
```

---

## Task 1: EpisodeVisibilityToggle Component

**File**: `frontend/components/episodes/EpisodeVisibilityToggle.tsx`

```tsx
'use client'

import { useState } from 'react'
import { Switch } from '@/components/ui/switch'
import { Globe, Lock, Sparkles } from 'lucide-react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'
import { toast } from 'sonner'

interface Props {
  episodeId: number
  isPublic: boolean
  userTier: 'free' | 'pro' | 'enterprise'
  onToggle?: (newValue: boolean) => void
}

export function EpisodeVisibilityToggle({
  episodeId,
  isPublic,
  userTier,
  onToggle
}: Props) {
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
      toast.success(data.is_public ? 'Episode is now public' : 'Episode is now private')
      onToggle?.(data.is_public)
    },
    onError: (error: any) => {
      if (error.response?.status === 403) {
        setShowUpgradeDialog(true)
      } else {
        toast.error('Failed to update visibility')
      }
    }
  })

  const handleToggle = (checked: boolean) => {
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
          {isPublic ? <Globe className="h-5 w-5 text-green-600" /> : <Lock className="h-5 w-5" />}
          <div>
            <p className="font-medium">{isPublic ? 'Public' : 'Private'}</p>
            <p className="text-sm text-gray-600">
              {isPublic ? 'Visible in community' : 'Only visible to you'}
            </p>
          </div>
        </div>

        <Switch
          checked={isPublic}
          onCheckedChange={handleToggle}
          disabled={mutation.isPending}
          aria-label="Toggle episode visibility"
        />
      </div>

      <UpgradeDialog open={showUpgradeDialog} onClose={() => setShowUpgradeDialog(false)} />
    </>
  )
}
```

---

## Task 2: UpgradeDialog Component

**File**: `frontend/components/dialogs/UpgradeDialog.tsx`

```tsx
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Globe, Sparkles } from 'lucide-react'

interface Props {
  open: boolean
  onClose: () => void
}

export function UpgradeDialog({ open, onClose }: Props) {
  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-yellow-500" />
            Upgrade to Pro Required
          </DialogTitle>
        </DialogHeader>

        <div className="py-4">
          <p className="text-sm text-gray-600 mb-4">
            Publishing episodes publicly is a Pro feature.
          </p>
          <ul className="space-y-2 text-sm">
            <li className="flex items-center gap-2">
              <Globe className="h-4 w-4 text-green-600" />
              Publish to community library
            </li>
            <li className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-yellow-500" />
              Advanced analytics
            </li>
          </ul>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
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

## Task 3: Update EpisodeCard

**File**: `frontend/components/episodes/EpisodeCard.tsx`

Add visibility badge:

```tsx
import { Badge } from '@/components/ui/badge'
import { Globe, Lock } from 'lucide-react'

export function EpisodeCard({ episode }) {
  return (
    <div className="border rounded-lg p-4">
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <h3 className="font-semibold">{episode.title}</h3>
        </div>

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
    </div>
  )
}
```

---

## Task 4: E2E Tests

**File**: `frontend/tests/e2e/episode-visibility.spec.ts`

```typescript
import { test, expect } from '@playwright/test'

test.describe('Episode Visibility - Pro User', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login')
    await page.fill('[name="email"]', 'pro@example.com')
    await page.fill('[name="password"]', 'password123')
    await page.click('button[type="submit"]')
    await page.waitForURL('/dashboard')
  })

  test('should toggle episode to public', async ({ page }) => {
    await page.goto('/dashboard/episodes/123')
    await page.click('[aria-label="Toggle episode visibility"]')
    await expect(page.locator('text=Episode is now public')).toBeVisible()
    await expect(page.locator('text=Public')).toBeVisible()
  })

  test('should show globe icon for public', async ({ page }) => {
    await page.goto('/dashboard/episodes/123')
    await page.click('[aria-label="Toggle episode visibility"]')
    await expect(page.locator('svg.lucide-globe')).toBeVisible()
  })

  // ... 8 more tests (see design doc)
})

test.describe('Episode Visibility - Free User', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login')
    await page.fill('[name="email"]', 'free@example.com')
    await page.fill('[name="password"]', 'password123')
    await page.click('button[type="submit"]')
  })

  test('should show upgrade dialog when making public', async ({ page }) => {
    await page.goto('/dashboard/episodes/123')
    await page.click('[aria-label="Toggle episode visibility"]')
    await expect(page.locator('text=Upgrade to Pro Required')).toBeVisible()
  })

  test('should allow making private', async ({ page }) => {
    await page.goto('/dashboard/episodes/123')
    // Episode starts public
    await page.click('[aria-label="Toggle episode visibility"]')
    await expect(page.locator('text=Episode is now private')).toBeVisible()
  })

  // ... 8 more tests
})

test.describe('Community Library', () => {
  test('should only show public episodes', async ({ page }) => {
    await page.goto('/community')
    const badges = await page.locator('[data-testid="visibility-badge"]').all()
    for (const badge of badges) {
      await expect(badge).toContainText('Public')
    }
  })

  // ... 9 more tests
})
```

---

## Verification

### Run E2E Tests

```bash
cd frontend
npm run test:e2e
```

### Manual Testing

```bash
# 1. Start backend
cd backend
uvicorn app.main:app --reload

# 2. Start frontend
cd frontend
npm run dev

# 3. Test as Pro user:
#    - Login as pro@example.com
#    - Go to episode detail
#    - Toggle visibility (should work)

# 4. Test as Free user:
#    - Login as free@example.com
#    - Try to make episode public (should show upgrade dialog)
```

---

## Deliverables

1. ✅ EpisodeVisibilityToggle component
2. ✅ UpgradeDialog component
3. ✅ Updated EpisodeCard
4. ✅ Updated episode detail page
5. ✅ Updated community library
6. ✅ 40+ E2E tests passing
7. ✅ Implementation report

**Follow TDD for E2E tests: Write tests first, then implement UI!** 🚀
