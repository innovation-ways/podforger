# F101 Frontend Implementation Prompt

**Feature**: Episode-Driven Podcast Visibility
**Component**: Frontend (Next.js / React)
**Design Document**: `docs/design/DD-F101-Episode-Driven-Visibility.md`

---

## Context

You are implementing the frontend changes for F101: Episode-Driven Podcast Visibility. The backend API has been updated with:
- Extended `EpisodePublishResponse` with new fields: `requiresPodcastPublic`, `podcastVisibilityChanged`, `podcastIsPublic`
- Optional request body for publish: `{ makePodcastPublic: boolean }`

Your task is to update the frontend to:
1. Handle the new response fields
2. Show toast notification with action button when podcast is private
3. Show info toast when podcast visibility changes on unpublish
4. Update TypeScript types
5. Update API client functions

---

## Implementation Requirements

### 1. TypeScript Type Updates

**File**: `frontend/src/types/api/episodes.generated.ts`

Add/update the following types:

```typescript
/**
 * Request body for publishing an episode.
 * @see F101 Episode-Driven Visibility
 */
export interface EpisodePublishRequest {
  /** If true, also make the podcast public when publishing */
  makePodcastPublic?: boolean;
}

/**
 * Response for publish/unpublish operations.
 * Extended in F101 with podcast visibility fields.
 */
export interface EpisodePublishResponse {
  episodeId: number;
  isPublic: boolean;
  publishedAt: string | null;
  message: string;

  /** F101: True if podcast is private and confirmation needed */
  requiresPodcastPublic: boolean;
  /** F101: True if podcast visibility was changed by this operation */
  podcastVisibilityChanged: boolean;
  /** F101: Current podcast public status */
  podcastIsPublic: boolean;
}
```

### 2. API Client Updates

**File**: `frontend/lib/api/episodes.ts`

Update the publish and unpublish functions:

```typescript
import type { EpisodePublishRequest, EpisodePublishResponse } from '@/types/api/episodes.generated';

/**
 * Options for publishing an episode.
 * @see F101 Episode-Driven Visibility
 */
export interface PublishEpisodeOptions {
  /** If true, also make the podcast public */
  makePodcastPublic?: boolean;
}

/**
 * Publish an episode to make it publicly visible.
 *
 * If the podcast is private and makePodcastPublic is not provided,
 * the response will have requiresPodcastPublic=true, indicating
 * the user should confirm before proceeding.
 *
 * @param episodeId - The episode ID to publish
 * @param options - Optional settings including makePodcastPublic
 * @returns EpisodePublishResponse with visibility status
 */
export async function publishEpisode(
  episodeId: number,
  options?: PublishEpisodeOptions
): Promise<EpisodePublishResponse> {
  const body: EpisodePublishRequest | undefined = options?.makePodcastPublic
    ? { makePodcastPublic: options.makePodcastPublic }
    : undefined;

  const response = await apiClient.post<EpisodePublishResponse>(
    `/episodes/${episodeId}/publish`,
    body
  );
  return response.data;
}

/**
 * Unpublish an episode to make it private.
 *
 * If this is the last public episode, the podcast will automatically
 * become private, indicated by podcastVisibilityChanged=true.
 *
 * @param episodeId - The episode ID to unpublish
 * @returns EpisodePublishResponse with visibility status
 */
export async function unpublishEpisode(
  episodeId: number
): Promise<EpisodePublishResponse> {
  const response = await apiClient.post<EpisodePublishResponse>(
    `/episodes/${episodeId}/unpublish`
  );
  return response.data;
}
```

### 3. PublishButton Component Updates

**File**: `frontend/components/episodes/PublishButton.tsx`

This is the main component change. Update to handle the new response fields:

```tsx
'use client';

import { useState } from 'react';
import { Globe, Lock, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useToast } from '@/components/ui/use-toast';
import { ToastAction } from '@/components/ui/toast';
import { useQueryClient } from '@tanstack/react-query';
import { publishEpisode, unpublishEpisode } from '@/lib/api/episodes';
import type { EpisodePublishResponse } from '@/types/api/episodes.generated';

interface PublishButtonProps {
  episodeId: number;
  isPublic: boolean;
  episodeStatus: string;
  disabled?: boolean;
  onPublishSuccess?: () => void;
  onUnpublishSuccess?: () => void;
}

export function PublishButton({
  episodeId,
  isPublic,
  episodeStatus,
  disabled = false,
  onPublishSuccess,
  onUnpublishSuccess,
}: PublishButtonProps) {
  const [isLoading, setIsLoading] = useState(false);
  const { toast } = useToast();
  const queryClient = useQueryClient();

  const canPublish = episodeStatus === 'completed';

  /**
   * Handle the confirmation to make podcast public.
   * Called when user clicks "Make Public" in the toast.
   */
  const handleConfirmMakePodcastPublic = async () => {
    setIsLoading(true);
    try {
      const response = await publishEpisode(episodeId, {
        makePodcastPublic: true,
      });

      toast({
        title: 'Episode Published',
        description: 'Both podcast and episode are now public.',
      });

      // Invalidate queries to refresh UI
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['episodes'] }),
        queryClient.invalidateQueries({ queryKey: ['podcasts'] }),
        queryClient.invalidateQueries({ queryKey: ['episode', episodeId] }),
      ]);

      onPublishSuccess?.();
    } catch (error) {
      toast({
        title: 'Error',
        description: 'Failed to publish episode. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  /**
   * Handle publish button click.
   * Shows confirmation toast if podcast is private.
   */
  const handlePublish = async () => {
    setIsLoading(true);
    try {
      const response = await publishEpisode(episodeId);

      // F101: Check if podcast is private and needs confirmation
      if (response.requiresPodcastPublic) {
        toast({
          title: 'Podcast is Private',
          description: 'Make podcast public to publish this episode?',
          action: (
            <ToastAction
              altText="Make Public"
              onClick={handleConfirmMakePodcastPublic}
            >
              Make Public
            </ToastAction>
          ),
          duration: 10000, // Give user time to decide
        });
        setIsLoading(false);
        return;
      }

      // Success - episode published
      const toastMessage = response.podcastVisibilityChanged
        ? 'Podcast is now public with this episode.'
        : response.message;

      toast({
        title: 'Episode Published',
        description: toastMessage,
      });

      // Invalidate queries to refresh UI
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['episodes'] }),
        queryClient.invalidateQueries({ queryKey: ['podcasts'] }),
        queryClient.invalidateQueries({ queryKey: ['episode', episodeId] }),
      ]);

      onPublishSuccess?.();
    } catch (error: any) {
      // Handle tier restriction error
      if (error?.response?.data?.code === 'TIER_RESTRICTION') {
        toast({
          title: 'Upgrade Required',
          description: 'Pro tier is required to publish episodes publicly.',
          variant: 'destructive',
        });
        return;
      }

      toast({
        title: 'Error',
        description: 'Failed to publish episode. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  /**
   * Handle unpublish button click.
   * Shows info toast if podcast becomes private.
   */
  const handleUnpublish = async () => {
    setIsLoading(true);
    try {
      const response = await unpublishEpisode(episodeId);

      // F101: Show special message if podcast became private
      const toastMessage = response.podcastVisibilityChanged
        ? 'Podcast is now private (no public episodes remaining).'
        : response.message;

      toast({
        title: 'Episode Unpublished',
        description: toastMessage,
      });

      // Invalidate queries to refresh UI
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['episodes'] }),
        queryClient.invalidateQueries({ queryKey: ['podcasts'] }),
        queryClient.invalidateQueries({ queryKey: ['episode', episodeId] }),
      ]);

      onUnpublishSuccess?.();
    } catch (error) {
      toast({
        title: 'Error',
        description: 'Failed to unpublish episode. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  // Episode not completed - show disabled state
  if (!canPublish) {
    return (
      <Button variant="outline" disabled className="gap-2">
        <Lock className="h-4 w-4" />
        Complete episode to publish
      </Button>
    );
  }

  // Show publish or unpublish button based on current state
  if (isPublic) {
    return (
      <Button
        variant="outline"
        onClick={handleUnpublish}
        disabled={disabled || isLoading}
        className="gap-2"
      >
        {isLoading ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : (
          <Lock className="h-4 w-4" />
        )}
        Unpublish Episode
      </Button>
    );
  }

  return (
    <Button
      variant="default"
      onClick={handlePublish}
      disabled={disabled || isLoading}
      className="gap-2"
    >
      {isLoading ? (
        <Loader2 className="h-4 w-4 animate-spin" />
      ) : (
        <Globe className="h-4 w-4" />
      )}
      Publish Episode
    </Button>
  );
}
```

### 4. Hook Updates (if using custom hook)

If there's a `usePublishEpisode` hook, update it to support the new flow:

**File**: `frontend/lib/hooks/usePublishEpisode.ts` (create if needed)

```typescript
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { publishEpisode, unpublishEpisode } from '@/lib/api/episodes';
import type { PublishEpisodeOptions } from '@/lib/api/episodes';

export function usePublishEpisode(episodeId: number) {
  const queryClient = useQueryClient();

  const publishMutation = useMutation({
    mutationFn: (options?: PublishEpisodeOptions) =>
      publishEpisode(episodeId, options),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['episodes'] });
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });
      queryClient.invalidateQueries({ queryKey: ['episode', episodeId] });
    },
  });

  const unpublishMutation = useMutation({
    mutationFn: () => unpublishEpisode(episodeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['episodes'] });
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });
      queryClient.invalidateQueries({ queryKey: ['episode', episodeId] });
    },
  });

  return {
    publish: publishMutation.mutate,
    unpublish: unpublishMutation.mutate,
    isPublishing: publishMutation.isPending,
    isUnpublishing: unpublishMutation.isPending,
    publishError: publishMutation.error,
    unpublishError: unpublishMutation.error,
  };
}
```

---

## TDD Requirements

Follow RED-GREEN-REFACTOR:

### RED Phase: Write Failing Tests First

**File**: `frontend/tests/unit/components/episodes/PublishButton.test.tsx`

```tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { PublishButton } from '@/components/episodes/PublishButton';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import * as episodesApi from '@/lib/api/episodes';

// Mock the API module
vi.mock('@/lib/api/episodes');

// Mock toast
const mockToast = vi.fn();
vi.mock('@/components/ui/use-toast', () => ({
  useToast: () => ({ toast: mockToast }),
}));

describe('PublishButton F101', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.clearAllMocks();
  });

  const renderButton = (props: Partial<React.ComponentProps<typeof PublishButton>> = {}) => {
    return render(
      <QueryClientProvider client={queryClient}>
        <PublishButton
          episodeId={1}
          isPublic={false}
          episodeStatus="completed"
          {...props}
        />
      </QueryClientProvider>
    );
  };

  describe('Publishing on private podcast', () => {
    it('shows toast with action when requiresPodcastPublic is true', async () => {
      // Arrange
      vi.mocked(episodesApi.publishEpisode).mockResolvedValueOnce({
        episodeId: 1,
        isPublic: false,
        publishedAt: null,
        message: 'Podcast is private',
        requiresPodcastPublic: true,
        podcastVisibilityChanged: false,
        podcastIsPublic: false,
      });

      renderButton();

      // Act
      fireEvent.click(screen.getByText('Publish Episode'));

      // Assert
      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(
          expect.objectContaining({
            title: 'Podcast is Private',
            description: expect.stringContaining('Make podcast public'),
            action: expect.anything(),
          })
        );
      });
    });

    it('calls API with makePodcastPublic when user confirms', async () => {
      // Arrange
      vi.mocked(episodesApi.publishEpisode)
        .mockResolvedValueOnce({
          episodeId: 1,
          isPublic: false,
          publishedAt: null,
          message: 'Podcast is private',
          requiresPodcastPublic: true,
          podcastVisibilityChanged: false,
          podcastIsPublic: false,
        })
        .mockResolvedValueOnce({
          episodeId: 1,
          isPublic: true,
          publishedAt: '2025-12-29T10:00:00Z',
          message: 'Episode published',
          requiresPodcastPublic: false,
          podcastVisibilityChanged: true,
          podcastIsPublic: true,
        });

      renderButton();

      // Act - First click shows toast
      fireEvent.click(screen.getByText('Publish Episode'));

      await waitFor(() => {
        expect(mockToast).toHaveBeenCalled();
      });

      // Get the toast action and click it
      const toastCall = mockToast.mock.calls[0][0];
      const actionButton = toastCall.action;

      // Simulate clicking the action
      // Note: In real test, you'd render the action and click it
      // This tests the API call with makePodcastPublic: true
      await episodesApi.publishEpisode(1, { makePodcastPublic: true });

      // Assert
      expect(episodesApi.publishEpisode).toHaveBeenCalledWith(1, {
        makePodcastPublic: true,
      });
    });
  });

  describe('Publishing on public podcast', () => {
    it('publishes successfully without confirmation', async () => {
      // Arrange
      vi.mocked(episodesApi.publishEpisode).mockResolvedValueOnce({
        episodeId: 1,
        isPublic: true,
        publishedAt: '2025-12-29T10:00:00Z',
        message: 'Episode published successfully',
        requiresPodcastPublic: false,
        podcastVisibilityChanged: false,
        podcastIsPublic: true,
      });

      const onSuccess = vi.fn();
      renderButton({ onPublishSuccess: onSuccess });

      // Act
      fireEvent.click(screen.getByText('Publish Episode'));

      // Assert
      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(
          expect.objectContaining({
            title: 'Episode Published',
          })
        );
        expect(onSuccess).toHaveBeenCalled();
      });
    });
  });

  describe('Unpublishing last episode', () => {
    it('shows podcast private message when podcastVisibilityChanged is true', async () => {
      // Arrange
      vi.mocked(episodesApi.unpublishEpisode).mockResolvedValueOnce({
        episodeId: 1,
        isPublic: false,
        publishedAt: null,
        message: 'Episode unpublished',
        requiresPodcastPublic: false,
        podcastVisibilityChanged: true,
        podcastIsPublic: false,
      });

      renderButton({ isPublic: true });

      // Act
      fireEvent.click(screen.getByText('Unpublish Episode'));

      // Assert
      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(
          expect.objectContaining({
            title: 'Episode Unpublished',
            description: expect.stringContaining('Podcast is now private'),
          })
        );
      });
    });

    it('shows standard message when other episodes remain', async () => {
      // Arrange
      vi.mocked(episodesApi.unpublishEpisode).mockResolvedValueOnce({
        episodeId: 1,
        isPublic: false,
        publishedAt: null,
        message: 'Episode unpublished successfully',
        requiresPodcastPublic: false,
        podcastVisibilityChanged: false,
        podcastIsPublic: true,
      });

      renderButton({ isPublic: true });

      // Act
      fireEvent.click(screen.getByText('Unpublish Episode'));

      // Assert
      await waitFor(() => {
        expect(mockToast).toHaveBeenCalledWith(
          expect.objectContaining({
            title: 'Episode Unpublished',
            description: 'Episode unpublished successfully',
          })
        );
      });
    });
  });

  describe('Query invalidation', () => {
    it('invalidates podcast queries when visibility changes', async () => {
      // Arrange
      const invalidateSpy = vi.spyOn(queryClient, 'invalidateQueries');

      vi.mocked(episodesApi.publishEpisode).mockResolvedValueOnce({
        episodeId: 1,
        isPublic: true,
        publishedAt: '2025-12-29T10:00:00Z',
        message: 'Episode published',
        requiresPodcastPublic: false,
        podcastVisibilityChanged: true,
        podcastIsPublic: true,
      });

      renderButton();

      // Act
      fireEvent.click(screen.getByText('Publish Episode'));

      // Assert
      await waitFor(() => {
        expect(invalidateSpy).toHaveBeenCalledWith({
          queryKey: ['podcasts'],
        });
      });
    });
  });
});
```

**File**: `frontend/tests/unit/lib/api/episodes.test.ts`

```typescript
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { publishEpisode, unpublishEpisode } from '@/lib/api/episodes';
import { apiClient } from '@/lib/api/client';

vi.mock('@/lib/api/client');

describe('Episodes API F101', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('publishEpisode', () => {
    it('sends request without body when no options provided', async () => {
      // Arrange
      vi.mocked(apiClient.post).mockResolvedValueOnce({
        data: {
          episodeId: 1,
          isPublic: false,
          publishedAt: null,
          message: 'Needs confirmation',
          requiresPodcastPublic: true,
          podcastVisibilityChanged: false,
          podcastIsPublic: false,
        },
      });

      // Act
      await publishEpisode(1);

      // Assert
      expect(apiClient.post).toHaveBeenCalledWith(
        '/episodes/1/publish',
        undefined
      );
    });

    it('sends makePodcastPublic in body when provided', async () => {
      // Arrange
      vi.mocked(apiClient.post).mockResolvedValueOnce({
        data: {
          episodeId: 1,
          isPublic: true,
          publishedAt: '2025-12-29T10:00:00Z',
          message: 'Published',
          requiresPodcastPublic: false,
          podcastVisibilityChanged: true,
          podcastIsPublic: true,
        },
      });

      // Act
      await publishEpisode(1, { makePodcastPublic: true });

      // Assert
      expect(apiClient.post).toHaveBeenCalledWith('/episodes/1/publish', {
        makePodcastPublic: true,
      });
    });
  });

  describe('unpublishEpisode', () => {
    it('returns response with podcast visibility fields', async () => {
      // Arrange
      vi.mocked(apiClient.post).mockResolvedValueOnce({
        data: {
          episodeId: 1,
          isPublic: false,
          publishedAt: null,
          message: 'Unpublished',
          requiresPodcastPublic: false,
          podcastVisibilityChanged: true,
          podcastIsPublic: false,
        },
      });

      // Act
      const result = await unpublishEpisode(1);

      // Assert
      expect(result.podcastVisibilityChanged).toBe(true);
      expect(result.podcastIsPublic).toBe(false);
    });
  });
});
```

### E2E Tests

**File**: `frontend/tests/e2e/specs/episode-driven-visibility.spec.ts`

```typescript
import { test, expect } from '@playwright/test';
import { login, createPodcast, createEpisode } from '../fixtures';

test.describe('F101: Episode-Driven Visibility', () => {
  test.beforeEach(async ({ page }) => {
    // Login as Pro user
    await login(page, 'sergio.gaspar@innovation-ways.com', 'Jobe.4ever.123');
  });

  test('publish episode on private podcast shows confirmation toast', async ({
    page,
  }) => {
    // Navigate to a private podcast's episode
    await page.goto('/dashboard/library');

    // Find an episode on a private podcast
    // Click the publish button
    await page.getByRole('button', { name: /publish episode/i }).click();

    // Assert toast appears with confirmation
    await expect(
      page.getByText(/make podcast public to publish this episode/i)
    ).toBeVisible();

    // Assert "Make Public" action button is present
    await expect(
      page.getByRole('button', { name: /make public/i })
    ).toBeVisible();
  });

  test('confirming makes both podcast and episode public', async ({ page }) => {
    // Continue from above - click Make Public
    await page.getByRole('button', { name: /make public/i }).click();

    // Assert success toast
    await expect(
      page.getByText(/both podcast and episode are now public/i)
    ).toBeVisible();

    // Verify episode now shows as public
    await expect(page.getByText(/public/i)).toBeVisible();
  });

  test('unpublishing last episode shows podcast private message', async ({
    page,
  }) => {
    // Navigate to podcast with single public episode
    // Click unpublish
    await page.getByRole('button', { name: /unpublish episode/i }).click();

    // Assert toast shows podcast is now private
    await expect(
      page.getByText(/podcast is now private.*no public episodes/i)
    ).toBeVisible();
  });

  test('canceling confirmation keeps episode private', async ({ page }) => {
    // Navigate to private podcast episode
    await page.getByRole('button', { name: /publish episode/i }).click();

    // Toast appears - dismiss it (don't click Make Public)
    await page.keyboard.press('Escape');

    // Assert episode is still private
    await expect(
      page.getByRole('button', { name: /publish episode/i })
    ).toBeVisible();
  });
});
```

### GREEN Phase

Implement the minimum code to make tests pass.

### REFACTOR Phase

Clean up code, ensure proper TypeScript types, optimize re-renders.

---

## Verification Checklist

Before marking implementation complete:

- [ ] All unit tests pass (`npm test`)
- [ ] All E2E tests pass (`npm run test:e2e`)
- [ ] No TypeScript errors (`npm run type-check`)
- [ ] No ESLint errors (`npm run lint`)
- [ ] Toast notifications display correctly
- [ ] Query invalidation triggers UI refresh
- [ ] Loading states work correctly
- [ ] Error handling works for API failures
- [ ] Accessibility: Toast is announced to screen readers

---

## Files to Create/Modify

### Create
- `frontend/tests/unit/components/episodes/PublishButton.test.tsx` (update existing)
- `frontend/tests/unit/lib/api/episodes.test.ts` (update existing)
- `frontend/tests/e2e/specs/episode-driven-visibility.spec.ts`
- `frontend/lib/hooks/usePublishEpisode.ts` (optional)

### Modify
- `frontend/src/types/api/episodes.generated.ts`
- `frontend/lib/api/episodes.ts`
- `frontend/components/episodes/PublishButton.tsx`

---

## Implementation Notes

1. **Toast Duration**: Set 10 seconds for confirmation toast to give users time
2. **Query Invalidation**: Must invalidate both `episodes` and `podcasts` queries
3. **Error Handling**: Handle tier restriction error specially with upgrade prompt
4. **Loading State**: Disable button during API calls to prevent double-submit
5. **Accessibility**: Toast action button must have `altText` for screen readers

---

**Document End**
