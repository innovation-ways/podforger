/**
 * BrowseTab Component
 * Spotify-inspired browse interface for discovering public podcasts
 *
 * Features:
 * - Search functionality
 * - Grid layout with BrowsePodcastCard
 * - Infinite scroll pagination
 * - Loading and empty states
 */

'use client';

import { useState, useMemo } from 'react';
import { useInfiniteQuery } from '@tanstack/react-query';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Search,
  Radio,
  Loader2,
  Sparkles,
} from 'lucide-react';
import { BrowsePodcastCard } from './BrowsePodcastCard';
import { listPublicPodcasts } from '@/lib/api/public-podcasts';
import { cn } from '@/lib/utils';
import type { PublicPodcastListResponse } from '@/src/types/api/public-podcasts.generated';

/**
 * Browse public podcasts tab
 *
 * Features:
 * - Search podcasts by title/description
 * - Display podcast cards with stats
 * - Infinite scroll for pagination
 *
 * @example
 * <BrowseTab />
 */
export function BrowseTab() {
  const [searchTerm, setSearchTerm] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');

  // Debounce search input
  const handleSearchChange = (value: string) => {
    setSearchTerm(value);
    // Simple debounce - in production would use useDebouncedValue hook
    setTimeout(() => setDebouncedSearch(value), 300);
  };

  // Fetch podcasts with infinite query
  const {
    data,
    isLoading,
    error,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage,
  } = useInfiniteQuery<PublicPodcastListResponse>({
    queryKey: ['browse-podcasts', debouncedSearch],
    queryFn: async ({ pageParam = 0 }) => {
      const result = await listPublicPodcasts({
        search: debouncedSearch || undefined,
        limit: 12,
        offset: pageParam as number,
        orderBy: 'createdAt',
        orderDirection: 'desc',
      });
      return result;
    },
    getNextPageParam: (lastPage, allPages) => {
      const totalFetched = allPages.reduce((sum, page) => sum + page.podcasts.length, 0);
      if (totalFetched < lastPage.total) {
        return totalFetched;
      }
      return undefined;
    },
    initialPageParam: 0,
  });

  // Flatten pages into single array
  const podcasts = useMemo(() => {
    return data?.pages.flatMap(page => page.podcasts) ?? [];
  }, [data]);

  const totalCount = data?.pages[0]?.total ?? 0;

  // Loading state
  if (isLoading) {
    return (
      <div className="space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-semibold text-zinc-100 flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-emerald-500" />
              Browse All Podcasts
            </h2>
            <p className="text-sm text-zinc-500 mt-1">
              Discover podcasts from the community
            </p>
          </div>
          <div className="relative w-full sm:w-72">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-500" />
            <Input
              placeholder="Search podcasts..."
              className="pl-10 bg-zinc-900/50 border-zinc-800 text-zinc-100 placeholder:text-zinc-500"
              disabled
            />
          </div>
        </div>

        {/* Loading Grid */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <div
              key={i}
              className="p-5 rounded-xl bg-zinc-900/50 border border-zinc-800/50"
            >
              <div className="flex gap-4">
                <Skeleton className="h-24 w-24 rounded-lg bg-zinc-800" />
                <div className="flex-1 space-y-2">
                  <Skeleton className="h-5 w-3/4 bg-zinc-800" />
                  <Skeleton className="h-3 w-1/2 bg-zinc-800" />
                  <Skeleton className="h-3 w-2/3 bg-zinc-800" />
                </div>
              </div>
              <Skeleton className="h-10 w-full mt-4 bg-zinc-800" />
            </div>
          ))}
        </div>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-16">
        <div className="p-4 rounded-full bg-red-500/10 mb-4">
          <Radio className="h-8 w-8 text-red-400" />
        </div>
        <h3 className="text-lg font-medium text-zinc-100 mb-2">
          Failed to load podcasts
        </h3>
        <p className="text-sm text-zinc-500 mb-4">
          Please try again later
        </p>
        <Button
          variant="outline"
          size="sm"
          onClick={() => window.location.reload()}
          className="border-zinc-700 text-zinc-300 hover:bg-zinc-800"
        >
          Retry
        </Button>
      </div>
    );
  }

  // Empty state (no search results)
  if (podcasts.length === 0) {
    return (
      <div className="space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-semibold text-zinc-100 flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-emerald-500" />
              Browse All Podcasts
            </h2>
            <p className="text-sm text-zinc-500 mt-1">
              Discover podcasts from the community
            </p>
          </div>
          <div className="relative w-full sm:w-72">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-500" />
            <Input
              placeholder="Search podcasts..."
              value={searchTerm}
              onChange={(e) => handleSearchChange(e.target.value)}
              className="pl-10 bg-zinc-900/50 border-zinc-800 text-zinc-100 placeholder:text-zinc-500 focus:border-emerald-500/50 focus:ring-emerald-500/20"
            />
          </div>
        </div>

        {/* Empty State */}
        <div className="flex flex-col items-center justify-center py-16 px-4 rounded-xl bg-zinc-900/30 border border-zinc-800/50 border-dashed">
          <div className="p-4 rounded-full bg-zinc-800/50 mb-4">
            <Radio className="h-8 w-8 text-zinc-500" />
          </div>
          <h3 className="text-lg font-medium text-zinc-300 mb-2">
            No podcasts found
          </h3>
          <p className="text-sm text-zinc-500 text-center max-w-md">
            {searchTerm
              ? `No podcasts match "${searchTerm}". Try a different search term.`
              : 'No public podcasts available yet. Check back later for new content.'}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header with Search */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-zinc-100 flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-emerald-500" />
            Browse All Podcasts
          </h2>
          <p className="text-sm text-zinc-500 mt-1">
            {totalCount} {totalCount === 1 ? 'podcast' : 'podcasts'} available
          </p>
        </div>
        <div className="relative w-full sm:w-72">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-500" />
          <Input
            placeholder="Search podcasts..."
            value={searchTerm}
            onChange={(e) => handleSearchChange(e.target.value)}
            className="pl-10 bg-zinc-900/50 border-zinc-800 text-zinc-100 placeholder:text-zinc-500 focus:border-emerald-500/50 focus:ring-emerald-500/20"
          />
        </div>
      </div>

      {/* Podcast Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {podcasts.map((podcast, index) => (
          <div
            key={podcast.id}
            className="animate-in fade-in slide-in-from-bottom-4"
            style={{
              animationDelay: `${Math.min(index * 50, 300)}ms`,
              animationFillMode: 'backwards',
            }}
          >
            <BrowsePodcastCard podcast={podcast} />
          </div>
        ))}
      </div>

      {/* Load More */}
      {hasNextPage && (
        <div className="flex flex-col items-center pt-4">
          <Button
            size="lg"
            onClick={() => fetchNextPage()}
            disabled={isFetchingNextPage}
            className={cn(
              'px-10 rounded-full',
              'bg-emerald-600 hover:bg-emerald-500',
              'text-white font-medium',
              'shadow-lg shadow-emerald-500/20',
              'hover:shadow-xl hover:shadow-emerald-500/30',
              'transition-all duration-300',
              'hover:scale-105',
              'disabled:opacity-50 disabled:hover:scale-100'
            )}
          >
            {isFetchingNextPage ? (
              <>
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                Loading...
              </>
            ) : (
              'Load More Podcasts'
            )}
          </Button>
          <p className="text-xs text-zinc-500 mt-3">
            Showing {podcasts.length} of {totalCount} podcasts
          </p>
        </div>
      )}
    </div>
  );
}
