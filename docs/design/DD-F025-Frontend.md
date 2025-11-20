# DD-F025: Public/Private Episode Publishing Control - Frontend Design

**Status**: Draft
**Version**: 1.0
**Last Updated**: 2025-11-20
**Feature ID**: F025
**Module**: Frontend
**Related Docs**: `DD-F025-Overview.md`, `DD-F025-Database.md`, `DD-F025-Backend.md`

---

## 1. Overview

This document specifies the frontend UI changes required to support public/private episode publishing control. The implementation uses Next.js 16 App Router, React 19, TypeScript, and TanStack Query with Test-Driven Development (TDD) principles.

### Goals
- Add publish/unpublish button to episode detail page (Pro users only)
- Show public/private status indicator on episode detail page
- Display published date when episode is public
- Show upgrade prompt when Free users attempt to publish
- Integrate with backend publishing API
- Follow PodForger UI/UX conventions and accessibility standards (WCAG 2.1 AA)

### Non-Goals
- No public library browse interface (deferred to F026)
- No engagement metrics UI (views, likes) in F025
- No share functionality in F025
- No moderation interface for admins in F025

---

## 2. Component Specifications

### 2.1 PublishButton Component

**File**: `frontend/components/episodes/PublishButton.tsx`

#### Purpose
Toggle button to publish/unpublish episodes. Only visible to Pro users who own the episode.

#### Props

```typescript
interface PublishButtonProps {
  episodeId: number;
  isPublic: boolean;
  episodeStatus: string;
  disabled?: boolean;
  onPublishSuccess?: () => void;
  onUnpublishSuccess?: () => void;
  className?: string;
}
```

#### States

```typescript
type PublishButtonState =
  | 'idle'           // Ready to publish/unpublish
  | 'loading'        // API request in progress
  | 'success'        // Action succeeded (brief state)
  | 'error';         // Action failed

interface PublishButtonData {
  state: PublishButtonState;
  error: string | null;
}
```

#### Behavior

**When `isPublic = false` (Private Episode)**:
- Button label: "Publish Episode"
- Button icon: `<Globe />` (public icon)
- Button variant: `default` (primary blue)
- On click: Call `publishEpisode` mutation
- On success: Show success toast, update UI to show "Unpublish"
- On error: Show error toast with message

**When `isPublic = true` (Public Episode)**:
- Button label: "Unpublish Episode"
- Button icon: `<Lock />` (private icon)
- Button variant: `secondary` (gray)
- On click: Show confirmation dialog, then call `unpublishEpisode` mutation
- On success: Show success toast, update UI to show "Publish"
- On error: Show error toast with message

**Disabled States**:
- Episode status is not `completed`: Button disabled with tooltip "Complete episode first"
- API request in progress: Button shows loading spinner
- User is Free tier: Show UpgradePrompt modal instead of publish action

#### Implementation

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
      // Check if tier restriction error
      if (error.response?.data?.error_code === 'TIER_RESTRICTION') {
        setShowUpgradePrompt(true);
        return;
      }

      toast({
        title: 'Publish Failed',
        description: error.response?.data?.detail || 'Failed to publish episode. Please try again.',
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
        description: error.response?.data?.detail || 'Failed to unpublish episode. Please try again.',
        variant: 'destructive',
      });
      setShowUnpublishConfirm(false);
    },
  });

  const handlePublishClick = () => {
    // Check if Pro user
    if (!isPro) {
      setShowUpgradePrompt(true);
      return;
    }

    publishMutation.mutate();
  };

  const handleUnpublishClick = () => {
    setShowUnpublishConfirm(true);
  };

  const handleUnpublishConfirm = () => {
    unpublishMutation.mutate();
  };

  const isLoading = publishMutation.isPending || unpublishMutation.isPending;
  const isDisabled = disabled || episodeStatus !== 'completed' || isLoading;

  // Get tooltip message for disabled state
  const getTooltip = () => {
    if (episodeStatus !== 'completed') {
      return 'Complete episode generation first';
    }
    if (isLoading) {
      return 'Processing...';
    }
    return undefined;
  };

  return (
    <>
      <Button
        onClick={isPublic ? handleUnpublishClick : handlePublishClick}
        disabled={isDisabled}
        variant={isPublic ? 'secondary' : 'default'}
        className={className}
        title={getTooltip()}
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

      {/* Unpublish confirmation dialog */}
      <ConfirmDialog
        open={showUnpublishConfirm}
        onOpenChange={setShowUnpublishConfirm}
        onConfirm={handleUnpublishConfirm}
        title="Unpublish Episode"
        description="Are you sure you want to unpublish this episode? It will no longer be accessible to other users."
        confirmText="Unpublish"
        cancelText="Cancel"
        variant="destructive"
      />

      {/* Upgrade prompt for Free users */}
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

---

### 2.2 PublicPrivateIndicator Component

**File**: `frontend/components/episodes/PublicPrivateIndicator.tsx`

#### Purpose
Visual indicator showing episode's public/private status and published date.

#### Props

```typescript
interface PublicPrivateIndicatorProps {
  isPublic: boolean;
  publishedAt: string | null;
  variant?: 'badge' | 'inline' | 'detailed';
  showLabel?: boolean;
  className?: string;
}
```

#### Variants

**Badge Variant** (default):
- Shows colored badge with icon
- Public: Green badge with `<Globe />` icon + "Public"
- Private: Gray badge with `<Lock />` icon + "Private"

**Inline Variant**:
- Compact text with icon (no badge background)
- For use in lists and compact layouts

**Detailed Variant**:
- Shows full details including published date
- Public: "Public • Published on Nov 20, 2025"
- Private: "Private • Not published"

#### Implementation

```typescript
'use client';

import { format } from 'date-fns';
import { Globe, Lock } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';

interface PublicPrivateIndicatorProps {
  isPublic: boolean;
  publishedAt: string | null;
  variant?: 'badge' | 'inline' | 'detailed';
  showLabel?: boolean;
  className?: string;
}

export function PublicPrivateIndicator({
  isPublic,
  publishedAt,
  variant = 'badge',
  showLabel = true,
  className,
}: PublicPrivateIndicatorProps) {
  const Icon = isPublic ? Globe : Lock;
  const label = isPublic ? 'Public' : 'Private';
  const badgeVariant = isPublic ? 'success' : 'secondary';

  if (variant === 'badge') {
    return (
      <Badge
        variant={badgeVariant}
        className={cn('flex items-center gap-1.5', className)}
        aria-label={`Episode is ${label.toLowerCase()}`}
      >
        <Icon className="h-3.5 w-3.5" />
        {showLabel && <span>{label}</span>}
      </Badge>
    );
  }

  if (variant === 'inline') {
    return (
      <span
        className={cn('flex items-center gap-1.5 text-sm text-muted-foreground', className)}
        aria-label={`Episode is ${label.toLowerCase()}`}
      >
        <Icon className="h-4 w-4" />
        {showLabel && <span>{label}</span>}
      </span>
    );
  }

  if (variant === 'detailed') {
    const publishedDate = publishedAt
      ? format(new Date(publishedAt), 'MMM d, yyyy')
      : null;

    return (
      <div
        className={cn('flex items-center gap-2 text-sm', className)}
        aria-label={isPublic ? `Public episode published on ${publishedDate}` : 'Private episode not published'}
      >
        <Badge variant={badgeVariant} className="flex items-center gap-1.5">
          <Icon className="h-3.5 w-3.5" />
          <span>{label}</span>
        </Badge>
        {isPublic && publishedDate ? (
          <span className="text-muted-foreground">Published on {publishedDate}</span>
        ) : (
          <span className="text-muted-foreground">Not published</span>
        )}
      </div>
    );
  }

  return null;
}
```

---

### 2.3 UpgradePrompt Component

**File**: `frontend/components/episodes/UpgradePrompt.tsx`

#### Purpose
Modal dialog prompting Free users to upgrade to Pro to access publishing features.

#### Props

```typescript
interface UpgradePromptProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  feature: string; // e.g., "public episode publishing"
  currentTier: 'free' | 'pro' | 'creator';
}
```

#### Content

**Title**: "Upgrade to Pro"

**Description**: "Publishing episodes publicly requires a Pro subscription. Upgrade to Pro to unlock this feature and more."

**Features List**:
- ✓ Publish unlimited public episodes
- ✓ Access analytics and insights
- ✓ RSS feed generation
- ✓ Priority support

**Actions**:
- Primary button: "View Pricing" → Links to `/pricing`
- Secondary button: "Maybe Later" → Closes modal

#### Implementation

```typescript
'use client';

import { useRouter } from 'next/navigation';
import { Check } from 'lucide-react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';

interface UpgradePromptProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  feature: string;
  currentTier: 'free' | 'pro' | 'creator';
}

export function UpgradePrompt({
  open,
  onOpenChange,
  feature,
  currentTier,
}: UpgradePromptProps) {
  const router = useRouter();

  const handleUpgradeClick = () => {
    onOpenChange(false);
    router.push('/pricing');
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Upgrade to Pro</DialogTitle>
          <DialogDescription>
            {feature} requires a Pro subscription. Upgrade to Pro to unlock this feature and more.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3 py-4">
          <p className="text-sm font-medium text-foreground">Pro features include:</p>
          <ul className="space-y-2">
            {[
              'Publish unlimited public episodes',
              'Access analytics and insights',
              'RSS feed generation',
              'Priority support',
            ].map((item) => (
              <li key={item} className="flex items-center gap-2 text-sm text-muted-foreground">
                <Check className="h-4 w-4 text-green-600" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        <DialogFooter className="sm:justify-between">
          <Button
            type="button"
            variant="ghost"
            onClick={() => onOpenChange(false)}
          >
            Maybe Later
          </Button>
          <Button type="button" onClick={handleUpgradeClick}>
            View Pricing
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
```

---

## 3. Page Updates

### 3.1 Episode Detail Page

**File**: `frontend/app/(dashboard)/podcasts/[id]/episodes/[episode_id]/page.tsx`

#### Current Page Structure

```tsx
<div className="episode-detail-page">
  <header>
    <h1>{episode.title}</h1>
    <p>{episode.description}</p>
  </header>

  <section className="episode-content">
    <AudioPlayer audioUrl={episode.audioUrl} />
    <SegmentsList segments={episode.segments} />
    <TopicsList topics={episode.topics} />
  </section>

  <aside className="episode-metadata">
    <StatusBadge status={episode.status} />
    <DateInfo createdAt={episode.createdAt} />
  </aside>
</div>
```

#### Updated Page Structure (F025)

```tsx
<div className="episode-detail-page">
  <header className="flex items-start justify-between">
    <div>
      <div className="flex items-center gap-3 mb-2">
        <h1>{episode.title}</h1>
        {/* NEW: Public/Private indicator */}
        <PublicPrivateIndicator
          isPublic={episode.isPublic}
          publishedAt={episode.publishedAt}
          variant="badge"
        />
      </div>
      <p>{episode.description}</p>
    </div>

    {/* NEW: Publish button (Pro users only, episode owner only) */}
    {isOwner && (
      <PublishButton
        episodeId={episode.episodeId}
        isPublic={episode.isPublic}
        episodeStatus={episode.status}
        onPublishSuccess={handlePublishSuccess}
        onUnpublishSuccess={handleUnpublishSuccess}
      />
    )}
  </header>

  <section className="episode-content">
    <AudioPlayer audioUrl={episode.audioUrl} />

    {/* NEW: Published date section (if public) */}
    {episode.isPublic && episode.publishedAt && (
      <div className="published-info-card">
        <PublicPrivateIndicator
          isPublic={true}
          publishedAt={episode.publishedAt}
          variant="detailed"
        />
        {/* Placeholder for future engagement metrics */}
        <div className="engagement-metrics">
          <MetricPlaceholder label="Views" value="—" />
          <MetricPlaceholder label="Likes" value="—" />
        </div>
      </div>
    )}

    <SegmentsList segments={episode.segments} />
    <TopicsList topics={episode.topics} />
  </section>

  <aside className="episode-metadata">
    <StatusBadge status={episode.status} />
    <DateInfo createdAt={episode.createdAt} />
  </aside>
</div>
```

#### Implementation Updates

```typescript
'use client';

import { useParams } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { PublishButton } from '@/components/episodes/PublishButton';
import { PublicPrivateIndicator } from '@/components/episodes/PublicPrivateIndicator';
import { MetricPlaceholder } from '@/components/episodes/MetricPlaceholder';
import { getEpisode } from '@/lib/api/episodes';
import { useAuth } from '@/lib/hooks/useAuth';

export default function EpisodeDetailPage() {
  const params = useParams();
  const episodeId = parseInt(params.episode_id as string);
  const { user } = useAuth();

  // Fetch episode data
  const { data: episode, isLoading, error } = useQuery({
    queryKey: ['episode', episodeId],
    queryFn: () => getEpisode(episodeId),
  });

  if (isLoading) return <LoadingSpinner />;
  if (error) return <ErrorState error={error} />;
  if (!episode) return <NotFoundState />;

  // Check if current user owns the episode
  const isOwner = user?.user_id === episode.podcast.user_id;

  const handlePublishSuccess = () => {
    // Optional: Additional logic after publish success
    console.log('Episode published successfully');
  };

  const handleUnpublishSuccess = () => {
    // Optional: Additional logic after unpublish success
    console.log('Episode unpublished successfully');
  };

  return (
    <div className="container mx-auto py-8">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Main content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Header with title and publish button */}
          <header className="flex items-start justify-between gap-4">
            <div className="flex-1">
              <div className="flex items-center gap-3 mb-2">
                <h1 className="text-3xl font-bold">{episode.title}</h1>
                <PublicPrivateIndicator
                  isPublic={episode.isPublic}
                  publishedAt={episode.publishedAt}
                  variant="badge"
                />
              </div>
              <p className="text-muted-foreground">{episode.description}</p>
            </div>

            {isOwner && (
              <PublishButton
                episodeId={episode.episodeId}
                isPublic={episode.isPublic}
                episodeStatus={episode.status}
                onPublishSuccess={handlePublishSuccess}
                onUnpublishSuccess={handleUnpublishSuccess}
              />
            )}
          </header>

          {/* Audio player */}
          <section className="audio-player-section">
            <AudioPlayer audioUrl={episode.audioUrl} duration={episode.audioDuration} />
          </section>

          {/* Published info (if public) */}
          {episode.isPublic && episode.publishedAt && (
            <section className="published-info-card p-6 border rounded-lg bg-muted/50">
              <PublicPrivateIndicator
                isPublic={true}
                publishedAt={episode.publishedAt}
                variant="detailed"
                className="mb-4"
              />
              <div className="flex gap-6">
                <MetricPlaceholder label="Views" value="—" />
                <MetricPlaceholder label="Likes" value="—" />
              </div>
              <p className="text-xs text-muted-foreground mt-3">
                Engagement metrics coming soon
              </p>
            </section>
          )}

          {/* Segments */}
          <section>
            <h2 className="text-xl font-semibold mb-4">Segments</h2>
            <SegmentsList segments={episode.segments} />
          </section>

          {/* Topics */}
          <section>
            <h2 className="text-xl font-semibold mb-4">Topics</h2>
            <TopicsList topics={episode.topics} />
          </section>
        </div>

        {/* Sidebar */}
        <aside className="lg:col-span-1 space-y-6">
          <EpisodeMetadataCard episode={episode} />
          <PodcastInfoCard podcast={episode.podcast} />
        </aside>
      </div>
    </div>
  );
}
```

---

## 4. API Client Updates

### 4.1 TypeScript Type Definitions

**File**: `frontend/src/types/api/episodes.generated.ts`

```typescript
// Updated Episode type with new fields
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

// NEW: Response type for publish/unpublish endpoints
export interface EpisodePublishResponse {
  episode_id: number;
  is_public: boolean;
  published_at: string | null;
  message: string;
}

// Existing types (unchanged)
export type EpisodeStatus =
  | 'pending'
  | 'classification_started'
  | 'classification_complete'
  | 'topic_generation_started'
  | 'topic_generation_complete'
  | 'script_generation_started'
  | 'script_generation_complete'
  | 'tts_started'
  | 'completed'
  | 'failed';
```

### 4.2 API Client Functions

**File**: `frontend/lib/api/episodes.ts`

```typescript
import { apiClient } from './client';
import { Episode, EpisodePublishResponse, EpisodeListResponse } from '@/types/api/episodes.generated';

/**
 * Publish an episode publicly.
 *
 * @param episodeId - ID of episode to publish
 * @returns EpisodePublishResponse with updated status
 * @throws APIError if publish fails (401, 403, 404, 400)
 */
export async function publishEpisode(episodeId: number): Promise<EpisodePublishResponse> {
  const response = await apiClient.post<EpisodePublishResponse>(
    `/api/v1/episodes/${episodeId}/publish`
  );
  return response.data;
}

/**
 * Unpublish a public episode.
 *
 * @param episodeId - ID of episode to unpublish
 * @returns EpisodePublishResponse with updated status
 * @throws APIError if unpublish fails (401, 403, 404, 400)
 */
export async function unpublishEpisode(episodeId: number): Promise<EpisodePublishResponse> {
  const response = await apiClient.post<EpisodePublishResponse>(
    `/api/v1/episodes/${episodeId}/unpublish`
  );
  return response.data;
}

/**
 * Get episode details with access control.
 *
 * @param episodeId - ID of episode to fetch
 * @returns Episode object with all details
 * @throws APIError if episode not found or access denied (401, 403, 404)
 */
export async function getEpisode(episodeId: number): Promise<Episode> {
  const response = await apiClient.get<Episode>(`/api/v1/episodes/${episodeId}`);
  return response.data;
}

/**
 * List episodes for a podcast with optional filtering.
 *
 * @param podcastId - ID of podcast
 * @param options - Optional filters (isPublic, status, page, perPage)
 * @returns Paginated list of episodes
 */
export async function listEpisodes(
  podcastId: number,
  options?: {
    isPublic?: boolean;
    status?: string;
    page?: number;
    perPage?: number;
  }
): Promise<EpisodeListResponse> {
  const params = new URLSearchParams();
  if (options?.isPublic !== undefined) params.append('is_public', String(options.isPublic));
  if (options?.status) params.append('status', options.status);
  if (options?.page) params.append('page', String(options.page));
  if (options?.perPage) params.append('per_page', String(options.perPage));

  const response = await apiClient.get<EpisodeListResponse>(
    `/api/v1/podcasts/${podcastId}/episodes?${params.toString()}`
  );
  return response.data;
}
```

---

## 5. Custom Hooks

### 5.1 useUserTier Hook

**File**: `frontend/lib/hooks/useUserTier.ts`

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

---

## 6. Test-Driven Development (TDD)

### 6.1 Component Unit Tests

**File**: `frontend/tests/unit/components/episodes/PublishButton.test.tsx`

```typescript
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { PublishButton } from '@/components/episodes/PublishButton';
import { publishEpisode, unpublishEpisode } from '@/lib/api/episodes';
import { useUserTier } from '@/lib/hooks/useUserTier';

// Mock API functions
vi.mock('@/lib/api/episodes');
vi.mock('@/lib/hooks/useUserTier');

describe('PublishButton', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
        mutations: { retry: false },
      },
    });
    vi.clearAllMocks();
  });

  const renderComponent = (props: any) => {
    return render(
      <QueryClientProvider client={queryClient}>
        <PublishButton {...props} />
      </QueryClientProvider>
    );
  };

  describe('Publish Action (Private → Public)', () => {
    it('RED: shows "Publish Episode" button when episode is private', () => {
      vi.mocked(useUserTier).mockReturnValue({ isPro: true, tier: 'pro', isFree: false, isLoading: false });

      renderComponent({
        episodeId: 1,
        isPublic: false,
        episodeStatus: 'completed',
      });

      expect(screen.getByRole('button', { name: /publish episode/i })).toBeInTheDocument();
    });

    it('RED: publishes episode when Pro user clicks Publish button', async () => {
      vi.mocked(useUserTier).mockReturnValue({ isPro: true, tier: 'pro', isFree: false, isLoading: false });
      vi.mocked(publishEpisode).mockResolvedValue({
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
        expect(publishEpisode).toHaveBeenCalledWith(1);
        expect(onSuccess).toHaveBeenCalled();
      });
    });

    it('RED: shows upgrade prompt when Free user clicks Publish button', async () => {
      vi.mocked(useUserTier).mockReturnValue({ isPro: false, tier: 'free', isFree: true, isLoading: false });

      renderComponent({
        episodeId: 1,
        isPublic: false,
        episodeStatus: 'completed',
      });

      const button = screen.getByRole('button', { name: /publish episode/i });
      await userEvent.click(button);

      // Should show upgrade prompt modal
      await waitFor(() => {
        expect(screen.getByText(/upgrade to pro/i)).toBeInTheDocument();
      });

      // Should NOT call publishEpisode
      expect(publishEpisode).not.toHaveBeenCalled();
    });

    it('RED: button is disabled when episode status is not completed', () => {
      vi.mocked(useUserTier).mockReturnValue({ isPro: true, tier: 'pro', isFree: false, isLoading: false });

      renderComponent({
        episodeId: 1,
        isPublic: false,
        episodeStatus: 'script_generation_started',
      });

      const button = screen.getByRole('button', { name: /publish episode/i });
      expect(button).toBeDisabled();
      expect(button).toHaveAttribute('title', 'Complete episode generation first');
    });
  });

  describe('Unpublish Action (Public → Private)', () => {
    it('RED: shows "Unpublish Episode" button when episode is public', () => {
      vi.mocked(useUserTier).mockReturnValue({ isPro: true, tier: 'pro', isFree: false, isLoading: false });

      renderComponent({
        episodeId: 1,
        isPublic: true,
        episodeStatus: 'completed',
      });

      expect(screen.getByRole('button', { name: /unpublish episode/i })).toBeInTheDocument();
    });

    it('RED: shows confirmation dialog when user clicks Unpublish button', async () => {
      vi.mocked(useUserTier).mockReturnValue({ isPro: true, tier: 'pro', isFree: false, isLoading: false });

      renderComponent({
        episodeId: 1,
        isPublic: true,
        episodeStatus: 'completed',
      });

      const button = screen.getByRole('button', { name: /unpublish episode/i });
      await userEvent.click(button);

      // Should show confirmation dialog
      await waitFor(() => {
        expect(screen.getByText(/are you sure you want to unpublish/i)).toBeInTheDocument();
      });
    });

    it('RED: unpublishes episode when user confirms', async () => {
      vi.mocked(useUserTier).mockReturnValue({ isPro: true, tier: 'pro', isFree: false, isLoading: false });
      vi.mocked(unpublishEpisode).mockResolvedValue({
        episode_id: 1,
        is_public: false,
        published_at: null,
        message: 'Episode unpublished successfully',
      });

      const onSuccess = vi.fn();
      renderComponent({
        episodeId: 1,
        isPublic: true,
        episodeStatus: 'completed',
        onUnpublishSuccess: onSuccess,
      });

      const button = screen.getByRole('button', { name: /unpublish episode/i });
      await userEvent.click(button);

      // Confirm in dialog
      const confirmButton = await screen.findByRole('button', { name: /^unpublish$/i });
      await userEvent.click(confirmButton);

      await waitFor(() => {
        expect(unpublishEpisode).toHaveBeenCalledWith(1);
        expect(onSuccess).toHaveBeenCalled();
      });
    });
  });
});
```

### 6.2 E2E Tests

**File**: `frontend/tests/e2e/specs/episode-publishing.spec.ts`

```typescript
import { test, expect } from '@playwright/test';
import { loginAsProUser, loginAsFreeUser, createTestEpisode } from '../helpers/auth';

test.describe('Episode Publishing (F025)', () => {
  test.describe('Pro User Publishing Workflow', () => {
    test('RED: Pro user can publish completed episode', async ({ page }) => {
      // Setup: Login as Pro user
      await loginAsProUser(page);

      // Navigate to completed episode
      await page.goto('/podcasts/1/episodes/1');

      // Verify episode is private
      await expect(page.getByText('Private')).toBeVisible();

      // Click Publish button
      await page.getByRole('button', { name: /publish episode/i }).click();

      // Verify success toast
      await expect(page.getByText(/episode published/i)).toBeVisible();

      // Verify UI updated to show Public
      await expect(page.getByText('Public')).toBeVisible();
      await expect(page.getByRole('button', { name: /unpublish episode/i })).toBeVisible();
    });

    test('RED: Pro user can unpublish episode', async ({ page }) => {
      await loginAsProUser(page);
      await page.goto('/podcasts/1/episodes/1'); // Already published

      // Click Unpublish button
      await page.getByRole('button', { name: /unpublish episode/i }).click();

      // Confirm in dialog
      await page.getByRole('button', { name: /^unpublish$/i }).click();

      // Verify success toast
      await expect(page.getByText(/episode unpublished/i)).toBeVisible();

      // Verify UI updated to show Private
      await expect(page.getByText('Private')).toBeVisible();
      await expect(page.getByRole('button', { name: /publish episode/i })).toBeVisible();
    });

    test('RED: Publish button disabled for incomplete episodes', async ({ page }) => {
      await loginAsProUser(page);
      await page.goto('/podcasts/1/episodes/2'); // Incomplete episode

      const button = page.getByRole('button', { name: /publish episode/i });
      await expect(button).toBeDisabled();
      await expect(button).toHaveAttribute('title', 'Complete episode generation first');
    });
  });

  test.describe('Free User Restrictions', () => {
    test('RED: Free user sees upgrade prompt when trying to publish', async ({ page }) => {
      await loginAsFreeUser(page);
      await page.goto('/podcasts/1/episodes/1');

      // Click Publish button
      await page.getByRole('button', { name: /publish episode/i }).click();

      // Verify upgrade prompt modal appears
      await expect(page.getByRole('heading', { name: /upgrade to pro/i })).toBeVisible();
      await expect(page.getByText(/publishing episodes publicly requires a pro subscription/i)).toBeVisible();

      // Click "View Pricing" button
      await page.getByRole('button', { name: /view pricing/i }).click();

      // Verify redirected to pricing page
      await expect(page).toHaveURL('/pricing');
    });

    test('RED: Free user can access public episodes', async ({ page }) => {
      await loginAsFreeUser(page);
      await page.goto('/podcasts/1/episodes/1'); // Public episode

      // Verify episode details visible
      await expect(page.getByRole('heading', { name: /episode title/i })).toBeVisible();
      await expect(page.getByText('Public')).toBeVisible();

      // Verify audio player visible
      await expect(page.getByRole('region', { name: /audio player/i })).toBeVisible();
    });

    test('RED: Free user cannot access private episodes', async ({ page }) => {
      await loginAsFreeUser(page);
      await page.goto('/podcasts/1/episodes/2'); // Private episode

      // Verify 403 Forbidden or redirect
      await expect(page.getByText(/you do not have permission/i)).toBeVisible();
    });
  });

  test.describe('Public/Private Indicators', () => {
    test('RED: Public indicator shows published date', async ({ page }) => {
      await loginAsProUser(page);
      await page.goto('/podcasts/1/episodes/1'); // Public episode

      // Verify badge shows "Public"
      await expect(page.getByRole('status', { name: /episode is public/i })).toBeVisible();

      // Verify published date shown
      await expect(page.getByText(/published on/i)).toBeVisible();
    });

    test('RED: Private indicator shows "Not published"', async ({ page }) => {
      await loginAsProUser(page);
      await page.goto('/podcasts/1/episodes/2'); // Private episode

      // Verify badge shows "Private"
      await expect(page.getByRole('status', { name: /episode is private/i })).toBeVisible();

      // Verify "Not published" text
      await expect(page.getByText(/not published/i)).toBeVisible();
    });
  });

  test.describe('Accessibility', () => {
    test('RED: Publish button has proper ARIA labels', async ({ page }) => {
      await loginAsProUser(page);
      await page.goto('/podcasts/1/episodes/1');

      const button = page.getByRole('button', { name: /publish episode/i });
      await expect(button).toHaveAttribute('aria-label', 'Publish episode');
    });

    test('RED: Status indicators have proper ARIA labels', async ({ page }) => {
      await loginAsProUser(page);
      await page.goto('/podcasts/1/episodes/1');

      const indicator = page.getByRole('status', { name: /episode is/i });
      await expect(indicator).toBeVisible();
    });

    test('RED: Keyboard navigation works for Publish button', async ({ page }) => {
      await loginAsProUser(page);
      await page.goto('/podcasts/1/episodes/1');

      // Tab to Publish button
      await page.keyboard.press('Tab');
      await page.keyboard.press('Tab');
      // ... tab until Publish button is focused

      // Press Enter to activate
      await page.keyboard.press('Enter');

      // Verify action triggered
      await expect(page.getByText(/episode published/i)).toBeVisible();
    });
  });
});
```

---

## 7. Accessibility (WCAG 2.1 AA)

### 7.1 Requirements

- **Keyboard Navigation**: All interactive elements (buttons, modals) must be keyboard accessible
- **Screen Reader Support**: Use proper ARIA labels and roles
- **Color Contrast**: Badges and indicators must meet 4.5:1 contrast ratio
- **Focus Indicators**: Visible focus outlines on all interactive elements
- **Alternative Text**: Icons must have descriptive labels

### 7.2 ARIA Attributes

```tsx
// PublishButton
<Button
  aria-label={isPublic ? 'Unpublish episode' : 'Publish episode'}
  aria-busy={isLoading}
  aria-describedby={isDisabled ? 'publish-button-disabled-reason' : undefined}
>
  ...
</Button>

// PublicPrivateIndicator
<Badge
  role="status"
  aria-label={`Episode is ${isPublic ? 'public' : 'private'}`}
>
  ...
</Badge>

// UpgradePrompt
<Dialog
  role="dialog"
  aria-labelledby="upgrade-dialog-title"
  aria-describedby="upgrade-dialog-description"
>
  ...
</Dialog>
```

---

## 8. Performance Considerations

### 8.1 Optimizations

- **React Query Caching**: Cache episode data, invalidate on publish/unpublish
- **Optimistic Updates**: Update UI immediately, rollback on error
- **Lazy Loading**: Load UpgradePrompt modal only when needed
- **Memoization**: Memoize expensive computations (date formatting)

### 8.2 Bundle Size

- Keep component bundle sizes small (<5KB gzipped per component)
- Use dynamic imports for rarely-used components (UpgradePrompt)
- Tree-shake unused icon imports

---

## 9. Error Handling

### 9.1 Error States

| Error Type | User Message | Action |
|------------|--------------|--------|
| Network Error | "Failed to publish episode. Please check your connection." | Retry button |
| Tier Restriction | Show upgrade prompt modal | Redirect to pricing |
| Invalid Status | "Complete episode generation first" | Disable button |
| 404 Not Found | "Episode not found" | Return to podcast page |
| 403 Forbidden | "You don't have permission" | Return to home |

### 9.2 Toast Notifications

```typescript
// Success
toast({
  title: 'Episode Published',
  description: 'Your episode is now public and visible to all users.',
  variant: 'success',
});

// Error
toast({
  title: 'Publish Failed',
  description: error.message || 'Failed to publish episode. Please try again.',
  variant: 'destructive',
});
```

---

## 10. Rollback Strategy

### 10.1 Backwards Compatibility

- New TypeScript types are additive (no breaking changes)
- New components are self-contained (no impact on existing pages)
- API client functions are new (no modifications to existing functions)

### 10.2 Feature Flag (Optional)

```typescript
// Add feature flag in environment config
const FEATURE_PUBLIC_PUBLISHING = process.env.NEXT_PUBLIC_FEATURE_PUBLIC_PUBLISHING === 'true';

// Conditionally render PublishButton
{FEATURE_PUBLIC_PUBLISHING && isOwner && (
  <PublishButton ... />
)}
```

---

## 11. Checklist

### Component Implementation
- [ ] Create PublishButton component with tier checking
- [ ] Create PublicPrivateIndicator component (3 variants)
- [ ] Create UpgradePrompt modal component
- [ ] Create MetricPlaceholder component for engagement metrics
- [ ] Update EpisodeDetailPage with new components
- [ ] Add useUserTier custom hook

### API Integration
- [ ] Update Episode TypeScript types with is_public and published_at
- [ ] Create EpisodePublishResponse type
- [ ] Implement publishEpisode() API client function
- [ ] Implement unpublishEpisode() API client function
- [ ] Update getEpisode() to handle new fields
- [ ] Update listEpisodes() with is_public filter

### Testing (TDD)
- [ ] Write unit tests for PublishButton (8 tests)
- [ ] Write unit tests for PublicPrivateIndicator (3 tests)
- [ ] Write unit tests for UpgradePrompt (2 tests)
- [ ] Write E2E tests for publish workflow (3 scenarios)
- [ ] Write E2E tests for Free user restrictions (3 scenarios)
- [ ] Write E2E tests for accessibility (3 scenarios)

### Accessibility
- [ ] Add ARIA labels to all interactive elements
- [ ] Verify keyboard navigation works
- [ ] Test with screen reader
- [ ] Verify color contrast ratios (4.5:1 minimum)
- [ ] Add visible focus indicators

### Documentation
- [ ] Update component documentation
- [ ] Update API client documentation
- [ ] Create E2E test documentation

---

## 12. References

### Related Documents
- **Overview**: `DD-F025-Overview.md`
- **Database**: `DD-F025-Database.md`
- **Backend**: `DD-F025-Backend.md`

### Implementation Prompts
- `F025-Frontend-Implementation-Prompt.md`
- `F025-Frontend-Code-Review-Prompt.md`
- `F025-Frontend-Code-Fix-Prompt.md`

### Existing Code
- `frontend/components/ui/` - shadcn/ui components
- `frontend/lib/api/client.ts` - API client wrapper
- `frontend/lib/hooks/useAuth.ts` - Authentication hook

---

**Document Version**: 1.0
**Approved By**: [Pending]
**Date**: 2025-11-20
