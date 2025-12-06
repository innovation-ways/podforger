# Frontend Implementation Prompt: F083 - Public Library Subscriptions

**Feature ID**: F083
**Design Document**: `docs/design/DD-F083-Public-Library-Subscriptions.md`
**Target Agent**: Frontend Implementation Agent
**Created**: 2025-12-06
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## AI Development Strategy Context

This implementation follows the **AI Development Strategy** specialized agent prompts:
- **Primary Agent**: `docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`
- **Contract-First**: TypeScript types match OpenAPI contract in Design Document Section 4.3
- **TDD Mandatory**: RED-GREEN-REFACTOR cycle required
- **Coverage Target**: 85%+ required
- **Design Skill**: Use `frontend-design` skill for Spotify-inspired UI

**Reference Documents**:
- Design Document: `docs/design/DD-F083-Public-Library-Subscriptions.md`
- TypeScript Types: Design Document Section 4.3
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`

---

## Mission

You are an **AI Frontend Implementation Agent** tasked with implementing the Public Library Subscriptions UI for PodForger.

**Goal**: Create a Spotify-inspired library experience with:
- Tabbed library page (Discover / Subscribed / My Podcasts)
- Subscribe/unsubscribe buttons on public podcasts
- Subscriptions feed with red dot notifications (YouTube-style)
- Play tracking integration (30-second threshold)
- My Podcasts stats view (Pro) / Upgrade CTA (Free)

**Design Inspiration**: Spotify (tabs, dark aesthetic) + YouTube (red dot notifications)
**Skill Requirement**: Use `frontend-design` skill for all UI components

---

## Required Reading (Read These FIRST)

Before writing any code, read these documents completely:

1. **Design Document**: `docs/design/DD-F083-Public-Library-Subscriptions.md` (ALL sections)
2. **PodForger Guidelines**: `CLAUDE.md`
3. **Existing Code Reference**:
   - `frontend/app/library/page.tsx` - Current library page (refactor to tabs)
   - `frontend/components/library/` - Existing library components
   - `frontend/components/episodes/UnifiedAudioPlayer.tsx` - Audio player (add play tracking)
   - `frontend/lib/hooks/usePricing.ts` - Hook patterns
   - `frontend/components/ui/tabs.tsx` - shadcn tabs component

---

## Implementation Tasks

### Task 1: Create TypeScript Types

**File**: `frontend/src/types/api/subscriptions.generated.ts`

Create all types per Design Document Section 4.3:

```typescript
// Subscription types
export interface SubscriptionResponse {
  subscriptionId: number;
  podcastId: number;
  subscribedAt: string;
  message: string;
}

export interface MessageResponse {
  message: string;
}

export interface SubscribedPodcast {
  subscriptionId: number;
  podcastId: number;
  title: string;
  description: string | null;
  coverImageUrl: string | null;
  contentAreas: string[];
  subscribedAt: string;
  latestEpisodeAt: string | null;
  newEpisodeCount: number;
}

export interface SubscriptionListResponse {
  subscriptions: SubscribedPodcast[];
  total: number;
  limit: number;
  offset: number;
}

export interface FeedEpisode {
  episodeId: number;
  title: string;
  description: string | null;
  audioFilePath: string | null;
  duration: number | null;
  publishedAt: string;
  isNew: boolean;
  podcast: {
    podcastId: number;
    title: string;
    coverImageUrl: string | null;
  };
}

export interface SubscriptionFeedResponse {
  episodes: FeedEpisode[];
  total: number;
  limit: number;
  offset: number;
  hasMore: boolean;
}

export interface UnreadCountResponse {
  count: number;
}

export interface PlayRecordedResponse {
  message: string;
  playCount: number;
}

export interface EpisodeStats {
  episodeId: number;
  title: string;
  playCount: number;
  publishedAt: string | null;
}

export interface PodcastStatsResponse {
  podcastId: number;
  title: string;
  subscriberCount: number;
  totalPlayCount: number;
  episodes: EpisodeStats[];
}

export interface MyPublicPodcast {
  podcastId: number;
  title: string;
  coverImageUrl: string | null;
  subscriberCount: number;
  totalPlayCount: number;
  episodeCount: number;
  latestEpisodeAt: string | null;
}

export interface MyPublicPodcastsResponse {
  podcasts: MyPublicPodcast[];
  total: number;
}

// Query params
export interface SubscriptionFeedParams {
  limit?: number;
  offset?: number;
  podcastId?: number;
}
```

---

### Task 2: Create API Client

**File**: `frontend/lib/api/subscriptions.ts`

```typescript
import { apiClient } from "./client";
import type {
  SubscriptionResponse,
  SubscriptionListResponse,
  SubscriptionFeedResponse,
  UnreadCountResponse,
  PlayRecordedResponse,
  PodcastStatsResponse,
  MyPublicPodcastsResponse,
  SubscriptionFeedParams,
} from "@/src/types/api/subscriptions.generated";

export const subscriptionsApi = {
  // Subscribe to a podcast
  subscribe: async (podcastId: number): Promise<SubscriptionResponse> => {
    const response = await apiClient.post(`/api/v1/subscriptions/${podcastId}`);
    return response.data;
  },

  // Unsubscribe from a podcast
  unsubscribe: async (podcastId: number): Promise<void> => {
    await apiClient.delete(`/api/v1/subscriptions/${podcastId}`);
  },

  // List subscribed podcasts
  list: async (params?: { limit?: number; offset?: number }): Promise<SubscriptionListResponse> => {
    const response = await apiClient.get("/api/v1/subscriptions", { params });
    return response.data;
  },

  // Get subscription feed
  getFeed: async (params?: SubscriptionFeedParams): Promise<SubscriptionFeedResponse> => {
    const response = await apiClient.get("/api/v1/subscriptions/feed", { params });
    return response.data;
  },

  // Get unread count
  getUnreadCount: async (): Promise<UnreadCountResponse> => {
    const response = await apiClient.get("/api/v1/subscriptions/unread-count");
    return response.data;
  },

  // Mark episode as viewed
  markViewed: async (episodeId: number): Promise<void> => {
    await apiClient.post(`/api/v1/episodes/${episodeId}/view`);
  },

  // Record play (30s threshold)
  recordPlay: async (episodeId: number): Promise<PlayRecordedResponse> => {
    const response = await apiClient.post(`/api/v1/episodes/${episodeId}/play`);
    return response.data;
  },

  // Get podcast stats (owner only)
  getPodcastStats: async (podcastId: number): Promise<PodcastStatsResponse> => {
    const response = await apiClient.get(`/api/v1/podcasts/${podcastId}/stats`);
    return response.data;
  },

  // Get my public podcasts with stats (Pro only)
  getMyPublicPodcasts: async (): Promise<MyPublicPodcastsResponse> => {
    const response = await apiClient.get("/api/v1/podcasts/my-public");
    return response.data;
  },

  // Check if subscribed to a podcast
  isSubscribed: async (podcastId: number): Promise<boolean> => {
    const response = await apiClient.get("/api/v1/subscriptions");
    return response.data.subscriptions.some(
      (sub: { podcastId: number }) => sub.podcastId === podcastId
    );
  },
};
```

---

### Task 3: Create Hooks (TDD)

**File**: `frontend/lib/hooks/useSubscriptions.ts`
**Test File**: `frontend/tests/unit/hooks/useSubscriptions.test.ts`

```typescript
import { useQuery, useMutation, useQueryClient, useInfiniteQuery } from "@tanstack/react-query";
import { subscriptionsApi } from "@/lib/api/subscriptions";
import { toast } from "sonner";

// List subscribed podcasts
export function useSubscriptions(limit = 20, offset = 0) {
  return useQuery({
    queryKey: ["subscriptions", { limit, offset }],
    queryFn: () => subscriptionsApi.list({ limit, offset }),
  });
}

// Subscription feed with infinite scroll
export function useSubscriptionFeed(podcastId?: number) {
  return useInfiniteQuery({
    queryKey: ["subscription-feed", { podcastId }],
    queryFn: ({ pageParam = 0 }) =>
      subscriptionsApi.getFeed({ limit: 20, offset: pageParam, podcastId }),
    getNextPageParam: (lastPage, allPages) =>
      lastPage.hasMore ? allPages.length * 20 : undefined,
    initialPageParam: 0,
  });
}

// Unread count (for red dot)
export function useUnreadCount() {
  return useQuery({
    queryKey: ["unread-count"],
    queryFn: () => subscriptionsApi.getUnreadCount(),
    refetchInterval: 60000, // Refetch every minute
    staleTime: 30000, // Consider stale after 30s
  });
}

// Check subscription status for a specific podcast
export function useIsSubscribed(podcastId: number) {
  const { data } = useSubscriptions(100, 0);
  return data?.subscriptions.some((sub) => sub.podcastId === podcastId) ?? false;
}

// Subscribe mutation
export function useSubscribe() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (podcastId: number) => subscriptionsApi.subscribe(podcastId),
    onSuccess: (data) => {
      toast.success(data.message || "Subscribed successfully!");
      queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
      queryClient.invalidateQueries({ queryKey: ["public-podcasts"] });
      queryClient.invalidateQueries({ queryKey: ["unread-count"] });
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || "Failed to subscribe");
    },
  });
}

// Unsubscribe mutation
export function useUnsubscribe() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (podcastId: number) => subscriptionsApi.unsubscribe(podcastId),
    onSuccess: () => {
      toast.success("Unsubscribed successfully");
      queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
      queryClient.invalidateQueries({ queryKey: ["subscription-feed"] });
      queryClient.invalidateQueries({ queryKey: ["unread-count"] });
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || "Failed to unsubscribe");
    },
  });
}

// Mark episode as viewed
export function useMarkViewed() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (episodeId: number) => subscriptionsApi.markViewed(episodeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["subscription-feed"] });
      queryClient.invalidateQueries({ queryKey: ["unread-count"] });
    },
  });
}

// Record play (30s threshold)
export function useRecordPlay() {
  return useMutation({
    mutationFn: (episodeId: number) => subscriptionsApi.recordPlay(episodeId),
  });
}

// My public podcasts (Pro only)
export function useMyPublicPodcasts() {
  return useQuery({
    queryKey: ["my-public-podcasts"],
    queryFn: () => subscriptionsApi.getMyPublicPodcasts(),
    retry: false, // Don't retry on 403 (not Pro)
  });
}

// Podcast stats (owner only)
export function usePodcastStats(podcastId: number) {
  return useQuery({
    queryKey: ["podcast-stats", podcastId],
    queryFn: () => subscriptionsApi.getPodcastStats(podcastId),
    enabled: !!podcastId,
  });
}
```

**Required Tests**:
```typescript
describe("useSubscriptions", () => {
  it("fetches subscriptions list");
  it("handles empty subscriptions");
});

describe("useSubscriptionFeed", () => {
  it("fetches feed with pagination");
  it("handles infinite scroll");
});

describe("useUnreadCount", () => {
  it("fetches unread count");
  it("refetches periodically");
});

describe("useSubscribe", () => {
  it("subscribes to podcast");
  it("invalidates related queries on success");
  it("shows toast on success");
  it("shows error toast on failure");
});

describe("useUnsubscribe", () => {
  it("unsubscribes from podcast");
  it("invalidates related queries on success");
});

describe("useMarkViewed", () => {
  it("marks episode as viewed");
  it("invalidates feed and unread count");
});

describe("useRecordPlay", () => {
  it("records play successfully");
});

describe("useMyPublicPodcasts", () => {
  it("fetches Pro user's public podcasts");
  it("handles 403 for Free users");
});
```

---

### Task 4: Create Library Tab Components (TDD)

#### DiscoverTab

**File**: `frontend/components/library/DiscoverTab.tsx`
**Test File**: `frontend/tests/unit/components/library/DiscoverTab.test.tsx`

Refactor existing library browse functionality:
- Display public podcasts grid
- Add SubscribeButton to each podcast card
- Filter by content area
- Search functionality

```tsx
"use client";

import { useState } from "react";
import { usePublicPodcasts } from "@/lib/hooks/usePublicPodcasts";
import { ContentAreaFilter } from "./ContentAreaFilter";
import { PodcastCard } from "./PodcastCard";
import { SubscribeButton } from "./SubscribeButton";
import { Input } from "@/components/ui/input";
import { Search } from "lucide-react";

export function DiscoverTab() {
  const [search, setSearch] = useState("");
  const [contentArea, setContentArea] = useState<string | null>(null);

  const { data, isLoading, fetchNextPage, hasNextPage } = usePublicPodcasts({
    search,
    contentArea,
  });

  return (
    <div className="flex gap-6">
      {/* Sidebar filters */}
      <aside className="w-64 shrink-0">
        <div className="relative mb-4">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search podcasts..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-10"
          />
        </div>
        <ContentAreaFilter
          selected={contentArea}
          onSelect={setContentArea}
        />
      </aside>

      {/* Podcast grid */}
      <main className="flex-1">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {data?.pages.flatMap((page) =>
            page.items.map((podcast) => (
              <PodcastCard
                key={podcast.podcast_id}
                podcast={podcast}
                action={<SubscribeButton podcastId={podcast.podcast_id} />}
              />
            ))
          )}
        </div>

        {hasNextPage && (
          <button
            onClick={() => fetchNextPage()}
            className="mt-4 w-full py-2 text-center text-muted-foreground hover:text-foreground"
          >
            Load More
          </button>
        )}
      </main>
    </div>
  );
}
```

#### SubscribedTab

**File**: `frontend/components/library/SubscribedTab.tsx`
**Test File**: `frontend/tests/unit/components/library/SubscribedTab.test.tsx`

Display subscription feed with red dots:

```tsx
"use client";

import { useSubscriptionFeed, useMarkViewed } from "@/lib/hooks/useSubscriptions";
import { FeedEpisodeCard } from "./FeedEpisodeCard";
import { EmptyState } from "@/components/ui/empty-state";
import { Button } from "@/components/ui/button";
import { useRouter } from "next/navigation";

export function SubscribedTab() {
  const router = useRouter();
  const { data, isLoading, fetchNextPage, hasNextPage } = useSubscriptionFeed();
  const { mutate: markViewed } = useMarkViewed();

  const episodes = data?.pages.flatMap((page) => page.episodes) ?? [];

  if (!isLoading && episodes.length === 0) {
    return (
      <EmptyState
        icon="podcast"
        title="No subscriptions yet"
        description="Subscribe to public podcasts to see new episodes here"
        action={
          <Button onClick={() => router.push("/library?tab=discover")}>
            Discover Podcasts
          </Button>
        }
      />
    );
  }

  return (
    <div className="space-y-4">
      {episodes.map((episode) => (
        <FeedEpisodeCard
          key={episode.episodeId}
          episode={episode}
          onView={() => markViewed(episode.episodeId)}
        />
      ))}

      {hasNextPage && (
        <Button
          variant="ghost"
          onClick={() => fetchNextPage()}
          className="w-full"
        >
          Load More
        </Button>
      )}
    </div>
  );
}
```

#### MyPodcastsTab

**File**: `frontend/components/library/MyPodcastsTab.tsx`
**Test File**: `frontend/tests/unit/components/library/MyPodcastsTab.test.tsx`

Show stats for Pro, upgrade CTA for Free:

```tsx
"use client";

import { useMyPublicPodcasts } from "@/lib/hooks/useSubscriptions";
import { useSession } from "next-auth/react";
import { PodcastStatsCard } from "./PodcastStatsCard";
import { UpgradeCTA } from "./UpgradeCTA";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";

export function MyPodcastsTab() {
  const { data: session } = useSession();
  const { data, isLoading, error } = useMyPublicPodcasts();

  // Show upgrade CTA for Free users (403 error)
  if (error?.response?.status === 403) {
    return <UpgradeCTA />;
  }

  if (isLoading) {
    return (
      <div className="space-y-4">
        {[1, 2, 3].map((i) => (
          <Skeleton key={i} className="h-32 w-full" />
        ))}
      </div>
    );
  }

  if (!data?.podcasts.length) {
    return (
      <EmptyState
        icon="podcast"
        title="No public podcasts"
        description="Make your podcasts public to see subscriber and play statistics here"
      />
    );
  }

  return (
    <div className="space-y-4">
      <div className="mb-6">
        <h2 className="text-xl font-semibold">Your Public Podcasts</h2>
        <p className="text-sm text-muted-foreground">
          View subscriber counts and play statistics for your public podcasts
        </p>
      </div>

      <div className="grid gap-4">
        {data.podcasts.map((podcast) => (
          <PodcastStatsCard key={podcast.podcastId} podcast={podcast} />
        ))}
      </div>
    </div>
  );
}
```

---

### Task 5: Create Supporting Components

#### SubscribeButton

**File**: `frontend/components/library/SubscribeButton.tsx`
**Test File**: `frontend/tests/unit/components/library/SubscribeButton.test.tsx`

```tsx
"use client";

import { Button } from "@/components/ui/button";
import { useSubscribe, useUnsubscribe, useSubscriptions } from "@/lib/hooks/useSubscriptions";
import { Bell, BellOff, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

interface SubscribeButtonProps {
  podcastId: number;
  variant?: "default" | "outline" | "ghost";
  size?: "default" | "sm" | "icon";
  className?: string;
}

export function SubscribeButton({
  podcastId,
  variant = "outline",
  size = "sm",
  className,
}: SubscribeButtonProps) {
  const { data: subscriptions } = useSubscriptions(100, 0);
  const { mutate: subscribe, isPending: isSubscribing } = useSubscribe();
  const { mutate: unsubscribe, isPending: isUnsubscribing } = useUnsubscribe();

  const isSubscribed = subscriptions?.subscriptions.some(
    (sub) => sub.podcastId === podcastId
  );
  const isPending = isSubscribing || isUnsubscribing;

  const handleClick = () => {
    if (isSubscribed) {
      unsubscribe(podcastId);
    } else {
      subscribe(podcastId);
    }
  };

  return (
    <Button
      variant={isSubscribed ? "secondary" : variant}
      size={size}
      onClick={handleClick}
      disabled={isPending}
      className={cn(className)}
    >
      {isPending ? (
        <Loader2 className="h-4 w-4 animate-spin" />
      ) : isSubscribed ? (
        <>
          <BellOff className="h-4 w-4 mr-2" />
          Subscribed
        </>
      ) : (
        <>
          <Bell className="h-4 w-4 mr-2" />
          Subscribe
        </>
      )}
    </Button>
  );
}
```

#### FeedEpisodeCard

**File**: `frontend/components/library/FeedEpisodeCard.tsx`
**Test File**: `frontend/tests/unit/components/library/FeedEpisodeCard.test.tsx`

Episode card with red dot indicator:

```tsx
"use client";

import { Card, CardContent } from "@/components/ui/card";
import { formatDistanceToNow } from "date-fns";
import { Play } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import type { FeedEpisode } from "@/src/types/api/subscriptions.generated";
import { cn } from "@/lib/utils";

interface FeedEpisodeCardProps {
  episode: FeedEpisode;
  onView: () => void;
}

export function FeedEpisodeCard({ episode, onView }: FeedEpisodeCardProps) {
  return (
    <Link
      href={`/podcasts/${episode.podcast.podcastId}/episodes/${episode.episodeId}`}
      onClick={onView}
    >
      <Card className="hover:bg-accent transition-colors">
        <CardContent className="flex gap-4 p-4">
          {/* Podcast cover */}
          <div className="relative h-20 w-20 shrink-0 rounded overflow-hidden">
            {episode.podcast.coverImageUrl ? (
              <Image
                src={episode.podcast.coverImageUrl}
                alt={episode.podcast.title}
                fill
                className="object-cover"
              />
            ) : (
              <div className="h-full w-full bg-muted flex items-center justify-center">
                <Play className="h-8 w-8 text-muted-foreground" />
              </div>
            )}
          </div>

          {/* Episode info */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              {/* Red dot for new episodes */}
              {episode.isNew && (
                <span className="h-2 w-2 rounded-full bg-red-500 shrink-0" />
              )}
              <h3 className={cn(
                "font-medium truncate",
                episode.isNew && "font-semibold"
              )}>
                {episode.title}
              </h3>
            </div>

            <p className="text-sm text-muted-foreground truncate">
              {episode.podcast.title}
            </p>

            {episode.description && (
              <p className="text-sm text-muted-foreground line-clamp-2 mt-1">
                {episode.description}
              </p>
            )}

            <div className="flex items-center gap-4 mt-2 text-xs text-muted-foreground">
              <span>
                {formatDistanceToNow(new Date(episode.publishedAt), {
                  addSuffix: true,
                })}
              </span>
              {episode.duration && (
                <span>{Math.round(episode.duration / 60)} min</span>
              )}
            </div>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}
```

#### PodcastStatsCard

**File**: `frontend/components/library/PodcastStatsCard.tsx`
**Test File**: `frontend/tests/unit/components/library/PodcastStatsCard.test.tsx`

```tsx
"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Users, Play, Music } from "lucide-react";
import Image from "next/image";
import type { MyPublicPodcast } from "@/src/types/api/subscriptions.generated";
import { formatNumber } from "@/lib/utils/format";

interface PodcastStatsCardProps {
  podcast: MyPublicPodcast;
}

export function PodcastStatsCard({ podcast }: PodcastStatsCardProps) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center gap-4">
        {/* Podcast cover */}
        <div className="relative h-16 w-16 rounded overflow-hidden shrink-0">
          {podcast.coverImageUrl ? (
            <Image
              src={podcast.coverImageUrl}
              alt={podcast.title}
              fill
              className="object-cover"
            />
          ) : (
            <div className="h-full w-full bg-muted flex items-center justify-center">
              <Music className="h-6 w-6 text-muted-foreground" />
            </div>
          )}
        </div>

        <div>
          <CardTitle className="text-lg">{podcast.title}</CardTitle>
          <p className="text-sm text-muted-foreground">
            {podcast.episodeCount} episodes
          </p>
        </div>
      </CardHeader>

      <CardContent>
        <div className="grid grid-cols-2 gap-4">
          {/* Subscriber count */}
          <div className="flex items-center gap-2">
            <Users className="h-5 w-5 text-muted-foreground" />
            <div>
              <p className="text-2xl font-bold">
                {formatNumber(podcast.subscriberCount)}
              </p>
              <p className="text-xs text-muted-foreground">Subscribers</p>
            </div>
          </div>

          {/* Total plays */}
          <div className="flex items-center gap-2">
            <Play className="h-5 w-5 text-muted-foreground" />
            <div>
              <p className="text-2xl font-bold">
                {formatNumber(podcast.totalPlayCount)}
              </p>
              <p className="text-xs text-muted-foreground">Total Plays</p>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
```

#### UpgradeCTA

**File**: `frontend/components/library/UpgradeCTA.tsx`

```tsx
"use client";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Crown, Users, BarChart3, Radio } from "lucide-react";
import Link from "next/link";

export function UpgradeCTA() {
  return (
    <Card className="border-dashed">
      <CardHeader className="text-center">
        <Crown className="h-12 w-12 mx-auto text-amber-500 mb-4" />
        <CardTitle>Unlock Podcast Analytics</CardTitle>
      </CardHeader>

      <CardContent className="text-center space-y-6">
        <p className="text-muted-foreground">
          Upgrade to Pro to see subscriber counts, play statistics, and more for
          your public podcasts.
        </p>

        <div className="grid grid-cols-3 gap-4 text-sm">
          <div className="flex flex-col items-center gap-2">
            <Users className="h-6 w-6 text-muted-foreground" />
            <span>Subscriber Count</span>
          </div>
          <div className="flex flex-col items-center gap-2">
            <BarChart3 className="h-6 w-6 text-muted-foreground" />
            <span>Play Statistics</span>
          </div>
          <div className="flex flex-col items-center gap-2">
            <Radio className="h-6 w-6 text-muted-foreground" />
            <span>Publish Publicly</span>
          </div>
        </div>

        <Button asChild className="w-full">
          <Link href="/pricing">Upgrade to Pro</Link>
        </Button>
      </CardContent>
    </Card>
  );
}
```

---

### Task 6: Refactor Library Page with Tabs

**File**: `frontend/app/library/page.tsx`

```tsx
"use client";

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { DiscoverTab } from "@/components/library/DiscoverTab";
import { SubscribedTab } from "@/components/library/SubscribedTab";
import { MyPodcastsTab } from "@/components/library/MyPodcastsTab";
import { useUnreadCount } from "@/lib/hooks/useSubscriptions";
import { useSearchParams, useRouter } from "next/navigation";

export default function LibraryPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { data: unreadData } = useUnreadCount();

  const unreadCount = unreadData?.count ?? 0;
  const currentTab = searchParams.get("tab") ?? "discover";

  const handleTabChange = (value: string) => {
    router.push(`/library?tab=${value}`, { scroll: false });
  };

  return (
    <div className="container mx-auto py-8">
      <h1 className="text-3xl font-bold mb-8">Library</h1>

      <Tabs value={currentTab} onValueChange={handleTabChange} className="w-full">
        <TabsList className="grid w-full grid-cols-3 mb-8">
          <TabsTrigger value="discover">Discover</TabsTrigger>
          <TabsTrigger value="subscribed" className="relative">
            Subscribed
            {unreadCount > 0 && (
              <span className="absolute -top-1 -right-1 h-5 w-5 min-w-5 rounded-full bg-red-500 text-white text-xs flex items-center justify-center">
                {unreadCount > 99 ? "99+" : unreadCount}
              </span>
            )}
          </TabsTrigger>
          <TabsTrigger value="my-podcasts">My Podcasts</TabsTrigger>
        </TabsList>

        <TabsContent value="discover">
          <DiscoverTab />
        </TabsContent>

        <TabsContent value="subscribed">
          <SubscribedTab />
        </TabsContent>

        <TabsContent value="my-podcasts">
          <MyPodcastsTab />
        </TabsContent>
      </Tabs>
    </div>
  );
}
```

---

### Task 7: Add Nav Red Dot Indicator

**Modify sidebar/nav component** to show red dot on Library icon:

```tsx
// In sidebar or nav component
import { useUnreadCount } from "@/lib/hooks/useSubscriptions";
import { Library } from "lucide-react";
import Link from "next/link";

function LibraryNavItem() {
  const { data } = useUnreadCount();
  const hasUnread = (data?.count ?? 0) > 0;

  return (
    <Link href="/library" className="relative flex items-center gap-2 px-3 py-2 rounded-md hover:bg-accent">
      <Library className="h-5 w-5" />
      <span>Library</span>
      {hasUnread && (
        <span className="absolute top-1 left-6 h-2 w-2 rounded-full bg-red-500" />
      )}
    </Link>
  );
}
```

---

### Task 8: Integrate Play Tracking in Audio Player

**Modify**: `frontend/components/episodes/UnifiedAudioPlayer.tsx`

Add 30-second play tracking:

```tsx
// Add to existing UnifiedAudioPlayer component
import { useRef, useCallback } from "react";
import { useRecordPlay } from "@/lib/hooks/useSubscriptions";

// Inside component:
const { mutate: recordPlay } = useRecordPlay();
const playRecordedRef = useRef<Set<number>>(new Set());

const handleTimeUpdate = useCallback(() => {
  if (!audioRef.current || !currentEpisodeId) return;

  const currentTime = audioRef.current.currentTime;

  // Record play at 30-second threshold (once per session)
  if (
    currentTime >= 30 &&
    !playRecordedRef.current.has(currentEpisodeId)
  ) {
    playRecordedRef.current.add(currentEpisodeId);
    recordPlay(currentEpisodeId);
  }
}, [currentEpisodeId, recordPlay]);

// Add to audio element:
// <audio onTimeUpdate={handleTimeUpdate} ... />
```

---

### Task 9: Create E2E Tests

**File**: `frontend/tests/e2e/specs/subscriptions.spec.ts`

```typescript
import { test, expect } from "@playwright/test";
import { authenticatedPage } from "../fixtures";

test.describe("Public Library Subscriptions", () => {
  test("should display library with tabs", async ({ page }) => {
    await authenticatedPage(page);
    await page.goto("/library");

    await expect(page.getByRole("tab", { name: "Discover" })).toBeVisible();
    await expect(page.getByRole("tab", { name: "Subscribed" })).toBeVisible();
    await expect(page.getByRole("tab", { name: "My Podcasts" })).toBeVisible();
  });

  test("should subscribe to a public podcast", async ({ page }) => {
    await authenticatedPage(page);
    await page.goto("/library?tab=discover");

    // Find and click subscribe button
    const subscribeButton = page.getByRole("button", { name: /subscribe/i }).first();
    await subscribeButton.click();

    // Should show success toast
    await expect(page.getByText(/subscribed successfully/i)).toBeVisible();

    // Button should now show "Subscribed"
    await expect(subscribeButton).toHaveText(/subscribed/i);
  });

  test("should show subscription feed", async ({ page }) => {
    await authenticatedPage(page);
    // First subscribe to a podcast
    await page.goto("/library?tab=discover");
    await page.getByRole("button", { name: /subscribe/i }).first().click();

    // Navigate to subscribed tab
    await page.getByRole("tab", { name: "Subscribed" }).click();

    // Should show episodes
    await expect(page.locator("[data-testid='feed-episode-card']")).toBeVisible();
  });

  test("should show red dot on new episodes", async ({ page }) => {
    await authenticatedPage(page);
    await page.goto("/library?tab=subscribed");

    // Red dot should be visible on new episode
    const newIndicator = page.locator(".rounded-full.bg-red-500");
    await expect(newIndicator.first()).toBeVisible();
  });

  test("should clear red dot when clicking episode", async ({ page }) => {
    await authenticatedPage(page);
    await page.goto("/library?tab=subscribed");

    // Click episode card
    await page.locator("[data-testid='feed-episode-card']").first().click();

    // Navigate back
    await page.goto("/library?tab=subscribed");

    // Red dot should be cleared (or count reduced)
  });

  test("should show upgrade CTA for free users on My Podcasts", async ({ page }) => {
    await authenticatedPage(page, "free"); // Authenticate as free user
    await page.goto("/library?tab=my-podcasts");

    await expect(page.getByText(/upgrade to pro/i)).toBeVisible();
    await expect(page.getByRole("link", { name: /upgrade/i })).toBeVisible();
  });

  test("should show stats for Pro users on My Podcasts", async ({ page }) => {
    await authenticatedPage(page, "pro"); // Authenticate as pro user
    await page.goto("/library?tab=my-podcasts");

    // Should show stats cards
    await expect(page.getByText(/subscribers/i)).toBeVisible();
    await expect(page.getByText(/total plays/i)).toBeVisible();
  });
});
```

---

## Implementation Workflow

```
Step 1: Create Feature Branch
git checkout -b feature/F083-subscriptions-frontend

Step 2: Verify Backend API
# Ensure backend is running and endpoints work
curl http://localhost:8000/api/v1/subscriptions

Step 3: Create Types and API Client
# Create TypeScript types
# Create API client

Step 4: RED Phase - Write Failing Tests
# Write ALL tests first for:
# - Hooks, Components, E2E

Step 5: GREEN Phase - Implement to Pass Tests
# Implement in order:
# 1. Hooks
# 2. SubscribeButton
# 3. Tab components (Discover, Subscribed, MyPodcasts)
# 4. Library page refactor
# 5. Nav red dot integration
# 6. Audio player play tracking

Step 6: REFACTOR Phase - Clean Up
# Style with frontend-design skill
# Ensure Spotify-inspired aesthetic

Step 7: Verify
npm run test
npm run test:e2e
npm run type-check
npm run lint

Step 8: Generate Report
# Create docs/reports/F083-frontend-implementation-report.md
```

---

## Critical Requirements Checklist

### Must Complete (AUTO-FAIL if missing):
- [ ] Tests written BEFORE implementation (TDD)
- [ ] Test coverage >= 85% for new code
- [ ] All tests passing
- [ ] No TypeScript errors (npm run type-check)
- [ ] No ESLint errors (npm run lint)
- [ ] E2E tests passing
- [ ] Tabbed library working (Discover / Subscribed / My Podcasts)
- [ ] Red dot on Library nav when unread episodes
- [ ] Red dot on individual episode cards
- [ ] Subscribe/Unsubscribe toggle working
- [ ] 30-second play tracking in audio player
- [ ] Pro/Free differentiation on My Podcasts tab
- [ ] Spotify-inspired design using frontend-design skill

### Forbidden Practices (DO NOT DO):
- No skip writing tests
- No leave TODO comments
- No TypeScript any types
- No hardcoded data (use API)
- No skip loading/error states
- No forget accessibility (WCAG 2.1 AA)

---

## Output Deliverables

1. **New Files Created**:
   - `frontend/src/types/api/subscriptions.generated.ts`
   - `frontend/lib/api/subscriptions.ts`
   - `frontend/lib/hooks/useSubscriptions.ts`
   - `frontend/components/library/DiscoverTab.tsx`
   - `frontend/components/library/SubscribedTab.tsx`
   - `frontend/components/library/MyPodcastsTab.tsx`
   - `frontend/components/library/SubscribeButton.tsx`
   - `frontend/components/library/FeedEpisodeCard.tsx`
   - `frontend/components/library/PodcastStatsCard.tsx`
   - `frontend/components/library/UpgradeCTA.tsx`
   - `frontend/tests/unit/hooks/useSubscriptions.test.ts`
   - `frontend/tests/unit/components/library/DiscoverTab.test.tsx`
   - `frontend/tests/unit/components/library/SubscribedTab.test.tsx`
   - `frontend/tests/unit/components/library/MyPodcastsTab.test.tsx`
   - `frontend/tests/unit/components/library/SubscribeButton.test.tsx`
   - `frontend/tests/e2e/specs/subscriptions.spec.ts`

2. **Files Modified**:
   - `frontend/app/library/page.tsx`
   - `frontend/components/episodes/UnifiedAudioPlayer.tsx`
   - Sidebar/nav component (add red dot)

3. **Verification Results**:
   - npm test output with coverage
   - npm run test:e2e output
   - npm run type-check output
   - npm run lint output

4. **Implementation Report**:
   - `docs/reports/F083-frontend-implementation-report.md`

---

## Success Criteria

Your implementation is successful if:
- All tests pass (100% pass rate)
- Test coverage >= 85%
- No TypeScript or ESLint errors
- E2E tests pass
- Library has 3 working tabs
- Red dots appear correctly for new content
- Subscribe/Unsubscribe works smoothly
- Play tracking at 30s works
- My Podcasts shows stats (Pro) or upgrade CTA (Free)
- Design is Spotify-inspired and polished
