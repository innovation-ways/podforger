/**
 * Public Library Page
 * Browse public episodes with filtering and audio-first design
 * F026: Public Library Browsing Page
 */

'use client';

import { useState, useMemo, Suspense } from 'react';
import { useInfiniteQuery } from '@tanstack/react-query';
import { useSearchParams, useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Loader2 } from 'lucide-react';
import { EnhancedEpisodeCard } from '@/components/library/EnhancedEpisodeCard';
import { ContentAreaFilter } from '@/components/library/ContentAreaFilter';
import { InlineAudioPlayer } from '@/components/episodes/InlineAudioPlayer';
import { Waveform } from '@/components/library/Waveform';
import { fetchPublicEpisodes } from '@/lib/api/episodes';
import type { PublicEpisodeListResponse } from '@/lib/types/episode';

function LibraryContent() {
  const searchParams = useSearchParams();
  const router = useRouter();

  const [selectedContentArea, setSelectedContentArea] = useState<string | null>(
    searchParams.get('content_area')
  );
  const [activeEpisodeId, setActiveEpisodeId] = useState<number | null>(null);

  // Fetch public episodes with infinite query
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

        <div className="relative z-10 container mx-auto px-6 py-16">
          <div className="max-w-4xl">
            {/* Label */}
            <span className="label text-[var(--color-accent-primary)] mb-4 block">
              Discover Audio
            </span>

            {/* Headline */}
            <h1 className="heading-display text-[var(--color-text-primary)] mb-6">
              Public Library
            </h1>

            {/* Description */}
            <p className="body-large text-[var(--color-text-secondary)] max-w-2xl">
              Explore a curated collection of AI-generated podcast episodes from creators around the world.
              Discover new perspectives, dive into diverse topics, and find your next favorite listen.
            </p>

            {/* Stats */}
            <div className="flex gap-8 mt-8">
              <div>
                <div className="heading-card text-[var(--color-accent-primary)]">
                  {totalCount}
                </div>
                <p className="body-small text-[var(--color-text-tertiary)]">
                  Episodes
                </p>
              </div>
              <div>
                <div className="heading-card text-[var(--color-accent-secondary)]">
                  {/* Calculate unique podcasts */}
                  {episodes.length > 0 ? new Set(episodes.map(ep => ep.podcast_id)).size : 0}
                </div>
                <p className="body-small text-[var(--color-text-tertiary)]">
                  Podcasts
                </p>
              </div>
              <div>
                <div className="heading-card text-[var(--color-accent-tertiary)]">
                  {/* Calculate unique creators */}
                  {episodes.length > 0 ? new Set(episodes.map(ep => ep.creator.user_id)).size : 0}
                </div>
                <p className="body-small text-[var(--color-text-tertiary)]">
                  Creators
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Gradient Overlay Bottom */}
        <div className="absolute bottom-0 left-0 right-0 h-24 bg-gradient-to-t from-[var(--color-bg-primary)] to-transparent" />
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

      {/* Main Content */}
      <main className="container mx-auto px-6 py-12">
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
