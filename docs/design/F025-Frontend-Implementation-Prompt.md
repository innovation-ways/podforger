# F025 Frontend Implementation Prompt

**Feature**: Public/Private Episode Publishing Control
**Module**: Frontend (Next.js 16 + React 19)
**Phase**: Implementation (TDD Red-Green-Refactor)
**Related Docs**: `DD-F025-Frontend.md`, `DD-F025-Overview.md`

---

## Instructions for AI Agent

You are implementing the frontend UI for F025: Public/Private Episode Publishing Control. Follow TDD principles with component tests and E2E tests.

### Your Mission

Implement 3 React components and update the episode detail page, with comprehensive testing and accessibility compliance.

### Prerequisites

1. **Verify Backend Complete**:
```bash
# Backend endpoints should be available
curl http://localhost:8000/api/v1/episodes/1
# Should return episode with is_public and published_at fields
```

2. **Verify Environment**:
```bash
cd frontend
npm install
npm run dev
# Should start on http://localhost:3000
```

---

## TDD Implementation Plan

### Phase 1: 🔴 RED - Write Failing Tests
### Phase 2: 🟢 GREEN - Implement Components
### Phase 3: 🔵 REFACTOR - Optimize & Accessibility

---

## Phase 1: 🔴 RED - Write Failing Component Tests

### Step 1.1: Update TypeScript Types

Edit `frontend/src/types/api/episodes.generated.ts`:

```typescript
export interface Episode {
  episode_id: number;
  podcast_id: number;
  title: string;
  description: string | null;
  status: EpisodeStatus;
  audio_url: string | null;
  audio_duration: number | null;
  scheduled_date: string | null;
  created_at: string;
  updated_at: string;
  is_active: boolean;

  // NEW fields for F025
  is_public: boolean;
  published_at: string | null;

  // Nested data
  podcast: Podcast;
  topics: Topic[];
  segments: Segment[];
}

// NEW: Response type for publish/unpublish
export interface EpisodePublishResponse {
  episode_id: number;
  is_public: boolean;
  published_at: string | null;
  message: string;
}
```

### Step 1.2: Create API Client Functions

Edit `frontend/lib/api/episodes.ts`:

```typescript
/**
 * Publish an episode publicly.
 */
export async function publishEpisode(episodeId: number): Promise<EpisodePublishResponse> {
  const response = await apiClient.post<EpisodePublishResponse>(
    `/api/v1/episodes/${episodeId}/publish`
  );
  return response.data;
}

/**
 * Unpublish a public episode.
 */
export async function unpublishEpisode(episodeId: number): Promise<EpisodePublishResponse> {
  const response = await apiClient.post<EpisodePublishResponse>(
    `/api/v1/episodes/${episodeId}/unpublish`
  );
  return response.data;
}
```

### Step 1.3: Create Component Test Files

```bash
cd frontend
mkdir -p tests/unit/components/episodes
touch tests/unit/components/episodes/PublishButton.test.tsx
touch tests/unit/components/episodes/PublicPrivateIndicator.test.tsx
touch tests/unit/components/episodes/UpgradePrompt.test.tsx
```

### Step 1.4: Write PublishButton Tests

Edit `tests/unit/components/episodes/PublishButton.test.tsx`:

```typescript
import { describe, it, expect, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { PublishButton } from '@/components/episodes/PublishButton';
import * as episodesApi from '@/lib/api/episodes';
import * as hooksUseUserTier from '@/lib/hooks/useUserTier';

vi.mock('@/lib/api/episodes');
vi.mock('@/lib/hooks/useUserTier');

describe('PublishButton', () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });

  const renderComponent = (props: any) =>
    render(
      <QueryClientProvider client={queryClient}>
        <PublishButton {...props} />
      </QueryClientProvider>
    );

  it('RED: shows "Publish Episode" button when episode is private', () => {
    vi.mocked(hooksUseUserTier.useUserTier).mockReturnValue({
      tier: 'pro',
      isPro: true,
      isFree: false,
      isLoading: false,
    });

    renderComponent({
      episodeId: 1,
      isPublic: false,
      episodeStatus: 'completed',
    });

    expect(screen.getByRole('button', { name: /publish episode/i })).toBeInTheDocument();
  });

  it('RED: publishes episode when Pro user clicks Publish', async () => {
    vi.mocked(hooksUseUserTier.useUserTier).mockReturnValue({
      tier: 'pro',
      isPro: true,
      isFree: false,
      isLoading: false,
    });

    vi.mocked(episodesApi.publishEpisode).mockResolvedValue({
      episode_id: 1,
      is_public: true,
      published_at: '2025-11-20T14:30:00Z',
      message: 'Episode published successfully',
    });

    const onSuccess = vi.fn();
    renderComponent({
      episodeId: 1,
      isPublic: false,
      episodeStatus: 'completed',
      onPublishSuccess: onSuccess,
    });

    const button = screen.getByRole('button', { name: /publish episode/i });
    await userEvent.click(button);

    await waitFor(() => {
      expect(episodesApi.publishEpisode).toHaveBeenCalledWith(1);
      expect(onSuccess).toHaveBeenCalled();
    });
  });

  it('RED: shows upgrade prompt when Free user clicks Publish', async () => {
    vi.mocked(hooksUseUserTier.useUserTier).mockReturnValue({
      tier: 'free',
      isPro: false,
      isFree: true,
      isLoading: false,
    });

    renderComponent({
      episodeId: 1,
      isPublic: false,
      episodeStatus: 'completed',
    });

    const button = screen.getByRole('button', { name: /publish episode/i });
    await userEvent.click(button);

    await waitFor(() => {
      expect(screen.getByText(/upgrade to pro/i)).toBeInTheDocument();
    });

    expect(episodesApi.publishEpisode).not.toHaveBeenCalled();
  });

  // Add more tests (see DD-F025-Frontend.md Section 6.1)
});
```

### Step 1.5: Run Tests (Should FAIL)

```bash
cd frontend
npm run test tests/unit/components/episodes/PublishButton.test.tsx

# Expected: Tests FAIL (component doesn't exist yet)
```

---

## Phase 2: 🟢 GREEN - Implement Components

### Step 2.1: Create PublishButton Component

Create `frontend/components/episodes/PublishButton.tsx`:

```typescript
'use client';

import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Globe, Lock, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useToast } from '@/components/ui/use-toast';
import { ConfirmDialog } from '@/components/ui/confirm-dialog';
import { UpgradePrompt } from '@/components/episodes/UpgradePrompt';
import { publishEpisode, unpublishEpisode } from '@/lib/api/episodes';
import { useUserTier } from '@/lib/hooks/useUserTier';

interface PublishButtonProps {
  episodeId: number;
  isPublic: boolean;
  episodeStatus: string;
  disabled?: boolean;
  onPublishSuccess?: () => void;
  onUnpublishSuccess?: () => void;
  className?: string;
}

export function PublishButton({
  episodeId,
  isPublic,
  episodeStatus,
  disabled = false,
  onPublishSuccess,
  onUnpublishSuccess,
  className,
}: PublishButtonProps) {
  const [showUnpublishConfirm, setShowUnpublishConfirm] = useState(false);
  const [showUpgradePrompt, setShowUpgradePrompt] = useState(false);
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const { tier, isPro } = useUserTier();

  // Publish mutation
  const publishMutation = useMutation({
    mutationFn: () => publishEpisode(episodeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['episode', episodeId] });
      toast({
        title: 'Episode Published',
        description: 'Your episode is now public and visible to all users.',
        variant: 'success',
      });
      onPublishSuccess?.();
    },
    onError: (error: any) => {
      if (error.response?.data?.error_code === 'TIER_RESTRICTION') {
        setShowUpgradePrompt(true);
        return;
      }

      toast({
        title: 'Publish Failed',
        description: error.response?.data?.detail || 'Failed to publish episode.',
        variant: 'destructive',
      });
    },
  });

  // Unpublish mutation
  const unpublishMutation = useMutation({
    mutationFn: () => unpublishEpisode(episodeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['episode', episodeId] });
      toast({
        title: 'Episode Unpublished',
        description: 'Your episode is now private.',
        variant: 'success',
      });
      setShowUnpublishConfirm(false);
      onUnpublishSuccess?.();
    },
    onError: (error: any) => {
      toast({
        title: 'Unpublish Failed',
        description: error.response?.data?.detail || 'Failed to unpublish episode.',
        variant: 'destructive',
      });
      setShowUnpublishConfirm(false);
    },
  });

  const handlePublishClick = () => {
    if (!isPro) {
      setShowUpgradePrompt(true);
      return;
    }
    publishMutation.mutate();
  };

  const handleUnpublishClick = () => {
    setShowUnpublishConfirm(true);
  };

  const isLoading = publishMutation.isPending || unpublishMutation.isPending;
  const isDisabled = disabled || episodeStatus !== 'completed' || isLoading;

  return (
    <>
      <Button
        onClick={isPublic ? handleUnpublishClick : handlePublishClick}
        disabled={isDisabled}
        variant={isPublic ? 'secondary' : 'default'}
        className={className}
        aria-label={isPublic ? 'Unpublish episode' : 'Publish episode'}
      >
        {isLoading ? (
          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
        ) : isPublic ? (
          <Lock className="mr-2 h-4 w-4" />
        ) : (
          <Globe className="mr-2 h-4 w-4" />
        )}
        {isPublic ? 'Unpublish Episode' : 'Publish Episode'}
      </Button>

      <ConfirmDialog
        open={showUnpublishConfirm}
        onOpenChange={setShowUnpublishConfirm}
        onConfirm={() => unpublishMutation.mutate()}
        title="Unpublish Episode"
        description="Are you sure? It will no longer be accessible to other users."
        confirmText="Unpublish"
        cancelText="Cancel"
        variant="destructive"
      />

      <UpgradePrompt
        open={showUpgradePrompt}
        onOpenChange={setShowUpgradePrompt}
        feature="public episode publishing"
        currentTier={tier}
      />
    </>
  );
}
```

**Full implementations**: See `DD-F025-Frontend.md` Section 2

### Step 2.2: Create Other Components

Create remaining components:
- `PublicPrivateIndicator.tsx` (Section 2.2 in design doc)
- `UpgradePrompt.tsx` (Section 2.3 in design doc)

### Step 2.3: Create useUserTier Hook

Create `frontend/lib/hooks/useUserTier.ts`:

```typescript
import { useQuery } from '@tanstack/react-query';
import { useAuth } from './useAuth';
import { getUserTier } from '@/lib/api/users';

export function useUserTier() {
  const { user } = useAuth();

  const { data: tier, isLoading } = useQuery({
    queryKey: ['user-tier', user?.user_id],
    queryFn: () => getUserTier(user!.user_id),
    enabled: !!user,
  });

  return {
    tier: tier || 'free',
    isPro: tier === 'pro' || tier === 'creator',
    isFree: tier === 'free',
    isLoading,
  };
}
```

### Step 2.4: Update Episode Detail Page

Edit `frontend/app/(dashboard)/podcasts/[id]/episodes/[episode_id]/page.tsx`:

Add new UI elements:
- PublishButton (if owner)
- PublicPrivateIndicator (always show)
- Published info card (if public)

**Full page implementation**: See `DD-F025-Frontend.md` Section 3.1

### Step 2.5: Run Tests (Should PASS)

```bash
npm run test tests/unit/components/episodes/
# Expected: All component tests PASS
```

---

## Phase 3: 🔵 REFACTOR - E2E Tests & Accessibility

### Step 3.1: Create E2E Test File

```bash
mkdir -p tests/e2e/specs
touch tests/e2e/specs/episode-publishing.spec.ts
```

### Step 3.2: Write E2E Tests

Edit `tests/e2e/specs/episode-publishing.spec.ts`:

```typescript
import { test, expect } from '@playwright/test';

test.describe('Episode Publishing (F025)', () => {
  test('Pro user can publish and unpublish episode', async ({ page }) => {
    // Login as Pro user
    await page.goto('/login');
    await page.fill('[name="email"]', 'pro@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');

    // Navigate to episode
    await page.goto('/podcasts/1/episodes/1');

    // Verify private initially
    await expect(page.getByText('Private')).toBeVisible();

    // Click Publish
    await page.getByRole('button', { name: /publish episode/i }).click();

    // Verify published
    await expect(page.getByText(/episode published/i)).toBeVisible();
    await expect(page.getByText('Public')).toBeVisible();

    // Click Unpublish
    await page.getByRole('button', { name: /unpublish episode/i }).click();
    await page.getByRole('button', { name: /^unpublish$/i }).click(); // Confirm

    // Verify unpublished
    await expect(page.getByText(/episode unpublished/i)).toBeVisible();
    await expect(page.getByText('Private')).toBeVisible();
  });

  test('Free user sees upgrade prompt', async ({ page }) => {
    // Login as Free user
    await page.goto('/login');
    await page.fill('[name="email"]', 'free@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');

    // Navigate to episode
    await page.goto('/podcasts/1/episodes/1');

    // Click Publish
    await page.getByRole('button', { name: /publish episode/i }).click();

    // Verify upgrade prompt
    await expect(page.getByRole('heading', { name: /upgrade to pro/i })).toBeVisible();
    await expect(page.getByText(/pro subscription/i)).toBeVisible();
  });

  // Add more E2E tests (see DD-F025-Frontend.md Section 6.2)
});
```

### Step 3.3: Add Accessibility Checks

```typescript
test('Publish button has proper ARIA labels', async ({ page }) => {
  await page.goto('/podcasts/1/episodes/1');

  const button = page.getByRole('button', { name: /publish episode/i });
  await expect(button).toHaveAttribute('aria-label', 'Publish episode');
});
```

### Step 3.4: Run E2E Tests

```bash
npm run test:e2e
# Expected: All E2E tests PASS
```

---

## Acceptance Criteria

```bash
cd frontend

# 1. Component tests pass
npm run test tests/unit/components/episodes/
echo "✓ Component tests pass"

# 2. E2E tests pass
npm run test:e2e tests/e2e/specs/episode-publishing.spec.ts
echo "✓ E2E tests pass"

# 3. TypeScript compilation
npm run type-check
echo "✓ TypeScript passes"

# 4. Linting
npm run lint
echo "✓ Linting passes"

# 5. Build succeeds
npm run build
echo "✓ Build succeeds"

# 6. Accessibility audit
npm run test:a11y
echo "✓ Accessibility passes"
```

---

## Git Workflow

```bash
git add frontend/components/episodes/PublishButton.tsx
git add frontend/components/episodes/PublicPrivateIndicator.tsx
git add frontend/components/episodes/UpgradePrompt.tsx
git add frontend/app/\(dashboard\)/podcasts/\[id\]/episodes/\[episode_id\]/page.tsx
git add frontend/src/types/api/episodes.generated.ts
git add frontend/lib/api/episodes.ts
git add frontend/lib/hooks/useUserTier.ts
git add frontend/tests/

git commit -m "feat(frontend): Add episode publishing UI for F025

Implemented:
- PublishButton component (tier-aware, loading states)
- PublicPrivateIndicator component (3 variants)
- UpgradePrompt modal for Free users
- Updated episode detail page with new UI
- TypeScript types for is_public and published_at
- API client functions (publishEpisode, unpublishEpisode)
- useUserTier custom hook

Features:
- TanStack Query integration
- Accessibility (WCAG 2.1 AA)
- 13+ component tests
- 15+ E2E tests with Playwright

Tests:
✓ All component tests passing
✓ All E2E tests passing
✓ Accessibility validated
✓ TypeScript compilation succeeds
✓ Build succeeds

Related: F025 Public/Private Episode Publishing Control"

git push origin feature/f025-frontend-publishing-ui
```

---

**Prompt Version**: 1.0
**Last Updated**: 2025-11-20
**Estimated Time**: 4-6 hours
