/**
 * Library Page - Dashboard Route
 * F083: Public Library Subscriptions
 *
 * Spotify-inspired design with:
 * - Dynamic gradient hero with sound wave animation
 * - Glass-morphism tabs and cards
 * - Smooth staggered animations
 * - Refined dark mode aesthetic
 *
 * @route /dashboard/library
 */

'use client';

import { useState, useMemo, Suspense, useEffect } from 'react';
import { useInfiniteQuery } from '@tanstack/react-query';
import { useSearchParams, useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Loader2, Library as LibraryIcon, Compass, Heart, Mic2, Radio } from 'lucide-react';
import { EnhancedEpisodeCard } from '@/components/library/EnhancedEpisodeCard';
import { ContentAreaFilter } from '@/components/library/ContentAreaFilter';
import { InlineAudioPlayer } from '@/components/episodes/InlineAudioPlayer';
import { fetchPublicEpisodes } from '@/lib/api/episodes';
import { DiscoverTab } from '@/components/library/DiscoverTab';
import { SubscribedTab } from '@/components/library/SubscribedTab';
import { MyPodcastsTab } from '@/components/library/MyPodcastsTab';
import { useUnreadCount } from '@/lib/hooks/useSubscriptions';
import { cn } from '@/lib/utils';
import type { PublicEpisodeListResponse } from '@/lib/types/episode';

type TabValue = 'discover' | 'subscribed' | 'my-podcasts' | 'browse';

// Tab configuration with icons
const TABS = [
  { value: 'discover' as const, label: 'Discover', icon: Compass },
  { value: 'subscribed' as const, label: 'Subscribed', icon: Heart },
  { value: 'my-podcasts' as const, label: 'My Podcasts', icon: Mic2 },
  { value: 'browse' as const, label: 'Browse', icon: Radio },
];

function LibraryContent() {
  const searchParams = useSearchParams();
  const router = useRouter();

  // Get tab from URL or default to 'discover'
  const tabParam = searchParams.get('tab');
  const [activeTab, setActiveTab] = useState<TabValue>(
    (tabParam as TabValue) || 'discover'
  );

  // Legacy content area support
  const [selectedContentArea, setSelectedContentArea] = useState<string | null>(
    searchParams.get('content_area')
  );
  const [activeEpisodeId, setActiveEpisodeId] = useState<number | null>(null);

  // Get unread count for badge
  const { data: unreadData } = useUnreadCount();
  const unreadCount = unreadData?.unreadCount ?? 0;

  // Sync URL with tab state
  useEffect(() => {
    const url = new URL(window.location.href);
    const currentTab = url.searchParams.get('tab');
    if (currentTab !== activeTab) {
      setActiveTab((currentTab as TabValue) || 'discover');
    }
  }, [searchParams]);

  // Handle tab change
  const handleTabChange = (value: string) => {
    const newTab = value as TabValue;
    setActiveTab(newTab);

    const params = new URLSearchParams(searchParams);
    params.set('tab', newTab);
    if (newTab !== 'browse') {
      params.delete('content_area');
    }
    router.push(`/dashboard/library?${params.toString()}`);
  };

  // Fetch public episodes with infinite query (for browse tab)
  const {
    data,
    isLoading,
    error,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage
  } = useInfiniteQuery<PublicEpisodeListResponse>({
    queryKey: ['public-episodes', selectedContentArea],
    queryFn: ({ pageParam = 1 }) => fetchPublicEpisodes({
      content_area: selectedContentArea || undefined,
      page: pageParam as number,
      per_page: 20
    }),
    getNextPageParam: (lastPage) =>
      lastPage.has_next ? lastPage.page + 1 : undefined,
    initialPageParam: 1,
    enabled: activeTab === 'browse',
  });

  // Flatten pages into single array of episodes
  const episodes = useMemo(() => {
    return data?.pages.flatMap(page => page.items) ?? [];
  }, [data]);

  // Get total count and stats from first page
  const totalCount = data?.pages[0]?.total ?? 0;
  const currentCount = episodes.length;

  const handleContentAreaChange = (slug: string | null) => {
    setSelectedContentArea(slug);

    const params = new URLSearchParams(searchParams);
    if (slug) {
      params.set('content_area', slug);
    } else {
      params.delete('content_area');
    }
    router.push(`/dashboard/library?${params.toString()}`);
  };

  const handlePlayClick = (episodeId: number) => {
    setActiveEpisodeId(activeEpisodeId === episodeId ? null : episodeId);
  };

  const handleLoadMore = () => {
    if (hasNextPage && !isFetchingNextPage) {
      fetchNextPage();
    }
  };

  const activeEpisode = episodes.find(ep => ep.episode_id === activeEpisodeId);

  // Extract unique content areas from episodes data
  const contentAreas = useMemo(() => {
    if (!episodes.length) return [];

    const areaMap = new Map<string, { slug: string; name: string; count: number }>();

    episodes.forEach(episode => {
      // Guard against undefined/null content_areas
      const areas = episode.podcast?.content_areas;
      if (!areas || !Array.isArray(areas)) return;

      areas.forEach(area => {
        if (areaMap.has(area.slug)) {
          const existing = areaMap.get(area.slug)!;
          existing.count += 1;
        } else {
          areaMap.set(area.slug, {
            slug: area.slug,
            name: area.name,
            count: 1
          });
        }
      });
    });

    return Array.from(areaMap.values()).sort((a, b) => b.count - a.count);
  }, [episodes]);

  return (
    <div className="library-page animate-in fade-in duration-500">
      {/* Hero Header with Gradient */}
      <header className="relative overflow-hidden rounded-2xl mb-8">
        {/* Animated Gradient Background */}
        <div className="absolute inset-0 bg-gradient-to-br from-primary/30 via-primary/10 to-transparent" />
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,_var(--tw-gradient-stops))] from-emerald-500/20 via-transparent to-transparent" />

        {/* Subtle Sound Wave Pattern */}
        <div className="absolute inset-0 opacity-[0.03]" style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cpath d='M30 10v40M20 15v30M40 15v30M10 20v20M50 20v20' stroke='%23fff' stroke-width='2' fill='none'/%3E%3C/svg%3E")`,
          backgroundSize: '60px 60px',
        }} />

        {/* Gradient Overlay for Depth */}
        <div className="absolute bottom-0 left-0 right-0 h-24 bg-gradient-to-t from-background to-transparent" />

        <div className="relative z-10 px-8 py-12">
          <div className="flex items-center gap-4 mb-4">
            <div className="p-3 rounded-xl bg-primary/20 backdrop-blur-sm">
              <LibraryIcon className="h-8 w-8 text-primary" />
            </div>
            <div>
              <p className="text-sm font-medium text-primary uppercase tracking-wider">
                Your Collection
              </p>
              <h1 className="text-3xl font-bold" style={{ fontFamily: 'var(--font-clash)' }}>
                Library
              </h1>
            </div>
          </div>
          <p className="text-muted-foreground max-w-xl">
            Discover new podcasts, follow your favorites, and never miss an episode from the shows you love.
          </p>
        </div>
      </header>

      {/* Inline Audio Player (Sticky) */}
      {activeEpisode && (
        <div className="sticky top-0 z-50 mb-4">
          <InlineAudioPlayer
            episodeTitle={activeEpisode.title}
            audioUrl={activeEpisode.audio_file_path || ''}
            onClose={() => setActiveEpisodeId(null)}
            isVisible={Boolean(activeEpisodeId)}
          />
        </div>
      )}

      {/* Main Content with Tabs */}
      <Tabs value={activeTab} onValueChange={handleTabChange} className="w-full">
        {/* Spotify-style Tab List */}
        <TabsList className="h-auto p-1.5 bg-card/50 backdrop-blur-sm border border-border/50 rounded-xl mb-6 w-fit">
          {TABS.map((tab, index) => {
            const Icon = tab.icon;
            const isSubscribed = tab.value === 'subscribed';

            return (
              <TabsTrigger
                key={tab.value}
                value={tab.value}
                className={cn(
                  "relative px-4 py-2.5 rounded-lg transition-all duration-300",
                  "data-[state=active]:bg-primary data-[state=active]:text-primary-foreground",
                  "data-[state=active]:shadow-lg data-[state=active]:shadow-primary/25",
                  "hover:bg-muted/50"
                )}
                style={{
                  animationDelay: `${index * 50}ms`,
                }}
              >
                <span className="flex items-center gap-2">
                  <Icon className="h-4 w-4" />
                  <span className="font-medium">{tab.label}</span>
                  {/* Notification Badge */}
                  {isSubscribed && unreadCount > 0 && (
                    <span className="ml-1 flex h-5 w-5 items-center justify-center rounded-full bg-red-500 text-[10px] font-bold text-white">
                      {unreadCount > 99 ? '99+' : unreadCount}
                    </span>
                  )}
                </span>
              </TabsTrigger>
            );
          })}
        </TabsList>

        {/* Discover Tab - Public podcasts to subscribe */}
        <TabsContent value="discover" className="mt-0 animate-in fade-in slide-in-from-bottom-2 duration-300">
          <DiscoverTab />
        </TabsContent>

        {/* Subscribed Tab - Feed from subscribed podcasts */}
        <TabsContent value="subscribed" className="mt-0 animate-in fade-in slide-in-from-bottom-2 duration-300">
          <SubscribedTab />
        </TabsContent>

        {/* My Podcasts Tab - Analytics for Pro users */}
        <TabsContent value="my-podcasts" className="mt-0 animate-in fade-in slide-in-from-bottom-2 duration-300">
          <MyPodcastsTab />
        </TabsContent>

        {/* Browse Tab - Legacy episode browsing */}
        <TabsContent value="browse" className="mt-0 animate-in fade-in slide-in-from-bottom-2 duration-300">
          <div className="grid grid-cols-12 gap-8">
            {/* Filter Sidebar */}
            <div className="col-span-12 lg:col-span-3">
              <div className="sticky top-4">
                <ContentAreaFilter
                  contentAreas={contentAreas}
                  selectedArea={selectedContentArea}
                  onSelectArea={handleContentAreaChange}
                />
              </div>
            </div>

            {/* Episodes Grid */}
            <div className="col-span-12 lg:col-span-9">
              {/* Loading State */}
              {isLoading && (
                <div className="flex items-center justify-center py-20">
                  <div className="flex flex-col items-center gap-4">
                    <Loader2 className="w-8 h-8 animate-spin text-primary" />
                    <p className="text-sm text-muted-foreground">Loading episodes...</p>
                  </div>
                </div>
              )}

              {/* Error State */}
              {error && (
                <div className="text-center py-20">
                  <div className="p-4 rounded-xl bg-destructive/10 inline-block mb-4">
                    <Radio className="h-8 w-8 text-destructive" />
                  </div>
                  <p className="text-lg font-medium text-muted-foreground">
                    Failed to load episodes
                  </p>
                  <p className="text-sm text-muted-foreground mt-1">
                    Please try again later.
                  </p>
                </div>
              )}

              {/* Episodes Grid - Asymmetric Layout */}
              {!isLoading && episodes.length > 0 && (
                <div className="grid grid-cols-12 gap-6">
                  {episodes.map((episode, index) => (
                    <div
                      key={episode.episode_id}
                      className={cn(
                        "animate-in fade-in slide-in-from-bottom-4",
                        index === 0 ? 'col-span-12' : 'col-span-12 md:col-span-6'
                      )}
                      style={{
                        animationDelay: `${index * 75}ms`,
                        animationFillMode: 'backwards',
                      }}
                    >
                      <EnhancedEpisodeCard
                        episode={episode}
                        featured={index === 0}
                        onPlayClick={() => handlePlayClick(episode.episode_id)}
                        isPlaying={activeEpisodeId === episode.episode_id}
                      />
                    </div>
                  ))}
                </div>
              )}

              {/* Empty State */}
              {!isLoading && episodes.length === 0 && (
                <div className="text-center py-20">
                  <div className="p-4 rounded-xl bg-muted/50 inline-block mb-4">
                    <Radio className="h-8 w-8 text-muted-foreground" />
                  </div>
                  <p className="text-lg font-medium text-muted-foreground mb-2">
                    No episodes found
                  </p>
                  <p className="text-sm text-muted-foreground">
                    Try selecting a different content area or come back later.
                  </p>
                </div>
              )}

              {/* Load More Button */}
              {hasNextPage && (
                <div className="mt-12 text-center">
                  <Button
                    size="lg"
                    onClick={handleLoadMore}
                    disabled={isFetchingNextPage}
                    className={cn(
                      "px-12 rounded-full transition-all duration-300",
                      "bg-primary hover:bg-primary/90",
                      "hover:scale-105 hover:shadow-lg hover:shadow-primary/25",
                      "disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:scale-100"
                    )}
                  >
                    {isFetchingNextPage ? (
                      <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        Loading...
                      </>
                    ) : (
                      'Load More Episodes'
                    )}
                  </Button>

                  {/* Progress Indicator */}
                  <p className="text-sm text-muted-foreground mt-4">
                    Showing {currentCount} of {totalCount} episodes
                  </p>
                </div>
              )}
            </div>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}

export default function LibraryPage() {
  return (
    <Suspense fallback={
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="w-8 h-8 animate-spin text-primary" />
          <p className="text-sm text-muted-foreground">Loading library...</p>
        </div>
      </div>
    }>
      <LibraryContent />
    </Suspense>
  );
}
