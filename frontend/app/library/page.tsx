/**
 * Public Library Page
 * F083: Public Library Subscriptions
 *
 * Tabbed library interface:
 * - Discover: Browse public podcasts and subscribe
 * - Subscribed: Feed of episodes from subscribed podcasts
 * - My Podcasts: Analytics for owned public podcasts (Pro only)
 */

'use client';

import { useState, useMemo, Suspense, useEffect } from 'react';
import { useInfiniteQuery } from '@tanstack/react-query';
import { useSearchParams, useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Loader2 } from 'lucide-react';
import { EnhancedEpisodeCard } from '@/components/library/EnhancedEpisodeCard';
import { ContentAreaFilter } from '@/components/library/ContentAreaFilter';
import { InlineAudioPlayer } from '@/components/episodes/InlineAudioPlayer';
import { Waveform } from '@/components/library/Waveform';
import { fetchPublicEpisodes } from '@/lib/api/episodes';
import { DiscoverTab } from '@/components/library/DiscoverTab';
import { SubscribedTab } from '@/components/library/SubscribedTab';
import { MyPodcastsTab } from '@/components/library/MyPodcastsTab';
import { useUnreadCount } from '@/lib/hooks/useSubscriptions';
import type { PublicEpisodeListResponse } from '@/lib/types/episode';

type TabValue = 'discover' | 'subscribed' | 'my-podcasts' | 'browse';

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
    // Remove content_area when switching to non-browse tabs
    if (newTab !== 'browse') {
      params.delete('content_area');
    }
    router.push(`/library?${params.toString()}`);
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

    // Update URL
    const params = new URLSearchParams(searchParams);
    if (slug) {
      params.set('content_area', slug);
    } else {
      params.delete('content_area');
    }
    router.push(`/library?${params.toString()}`);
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

    // Build a map of content area slug -> { name, count }
    const areaMap = new Map<string, { slug: string; name: string; count: number }>();

    episodes.forEach(episode => {
      episode.podcast.content_areas.forEach(area => {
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

    // Convert map to array and sort by count (descending)
    return Array.from(areaMap.values()).sort((a, b) => b.count - a.count);
  }, [episodes]);

  return (
    <div className="library-page min-h-screen bg-[var(--color-bg-primary)]">
      {/* Hero Header */}
      <header className="library-header relative overflow-hidden border-b border-[var(--color-border-subtle)]">
        {/* Animated Background Waveform */}
        <div className="absolute inset-0 opacity-20">
          <Waveform height={200} animated color="var(--color-accent-primary)" />
        </div>

        <div className="relative z-10 container mx-auto px-6 py-12">
          <div className="max-w-4xl">
            {/* Label */}
            <span className="label text-[var(--color-accent-primary)] mb-4 block">
              Discover Audio
            </span>

            {/* Headline */}
            <h1 className="heading-display text-[var(--color-text-primary)] mb-4">
              Public Library
            </h1>

            {/* Description */}
            <p className="body-large text-[var(--color-text-secondary)] max-w-2xl">
              Explore podcasts, subscribe to your favorites, and never miss an episode.
            </p>
          </div>
        </div>

        {/* Gradient Overlay Bottom */}
        <div className="absolute bottom-0 left-0 right-0 h-16 bg-gradient-to-t from-[var(--color-bg-primary)] to-transparent" />
      </header>

      {/* Inline Audio Player (Sticky) */}
      {activeEpisode && (
        <div className="sticky top-0 z-50">
          <InlineAudioPlayer
            episodeTitle={activeEpisode.title}
            audioUrl={activeEpisode.audio_file_path || ''}
            onClose={() => setActiveEpisodeId(null)}
            isVisible={Boolean(activeEpisodeId)}
          />
        </div>
      )}

      {/* Main Content with Tabs */}
      <main className="container mx-auto px-6 py-8">
        <Tabs value={activeTab} onValueChange={handleTabChange} className="w-full">
          <TabsList className="mb-6">
            <TabsTrigger value="discover">Discover</TabsTrigger>
            <TabsTrigger value="subscribed" className="relative">
              Subscribed
              {/* Red dot badge for unread episodes */}
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 h-3 w-3 rounded-full bg-red-500" />
              )}
            </TabsTrigger>
            <TabsTrigger value="my-podcasts">My Podcasts</TabsTrigger>
            <TabsTrigger value="browse">Browse Episodes</TabsTrigger>
          </TabsList>

          {/* Discover Tab - Public podcasts to subscribe */}
          <TabsContent value="discover" className="mt-0">
            <DiscoverTab />
          </TabsContent>

          {/* Subscribed Tab - Feed from subscribed podcasts */}
          <TabsContent value="subscribed" className="mt-0">
            <SubscribedTab />
          </TabsContent>

          {/* My Podcasts Tab - Analytics for Pro users */}
          <TabsContent value="my-podcasts" className="mt-0">
            <MyPodcastsTab />
          </TabsContent>

          {/* Browse Tab - Legacy episode browsing */}
          <TabsContent value="browse" className="mt-0">
            <div className="grid grid-cols-12 gap-8">
              {/* Filter Sidebar */}
              <div className="col-span-12 lg:col-span-3">
                <ContentAreaFilter
                  contentAreas={contentAreas}
                  selectedArea={selectedContentArea}
                  onSelectArea={handleContentAreaChange}
                />
              </div>

              {/* Episodes Grid */}
              <div className="col-span-12 lg:col-span-9">
                {/* Loading State */}
                {isLoading && (
                  <div className="flex items-center justify-center py-20">
                    <Loader2 className="w-8 h-8 animate-spin text-[var(--color-accent-primary)]" />
                  </div>
                )}

                {/* Error State */}
                {error && (
                  <div className="text-center py-20">
                    <p className="body-large text-[var(--color-text-secondary)]">
                      Failed to load episodes. Please try again.
                    </p>
                  </div>
                )}

                {/* Episodes Grid - Asymmetric Layout */}
                {!isLoading && episodes.length > 0 && (
                  <div className="library-grid grid grid-cols-12 gap-6">
                    {episodes.map((episode, index) => (
                      <div
                        key={episode.episode_id}
                        className={`
                          ${index === 0 ? 'col-span-12' : 'col-span-12 md:col-span-6'}
                        `}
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
                    <p className="heading-section text-[var(--color-text-secondary)] mb-4">
                      No episodes found
                    </p>
                    <p className="body-base text-[var(--color-text-tertiary)]">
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
                      className="
                        bg-[var(--color-accent-primary)]
                        hover:bg-[var(--color-accent-secondary)]
                        transition-all duration-300
                        hover:scale-105
                        px-12
                        disabled:opacity-50 disabled:cursor-not-allowed
                      "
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
                    <p className="body-small text-[var(--color-text-tertiary)] mt-4">
                      Showing {currentCount} of {totalCount} episodes
                    </p>
                  </div>
                )}
              </div>
            </div>
          </TabsContent>
        </Tabs>
      </main>
    </div>
  );
}

export default function LibraryPage() {
  return (
    <Suspense fallback={
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    }>
      <LibraryContent />
    </Suspense>
  );
}
