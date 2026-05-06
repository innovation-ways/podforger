/**
 * BrowseTab Component
 * Browse interface for discovering public podcasts
 *
 * Features:
 * - Search functionality
 * - Content area filtering
 * - Grid layout with BrowsePodcastCard
 * - Infinite scroll pagination
 * - Proper theme-aware styling
 */

'use client';

import { useState, useMemo } from 'react';
import { useInfiniteQuery } from '@tanstack/react-query';
import { Card, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Search,
  Radio,
  Loader2,
  X,
  Filter,
} from 'lucide-react';
import { BrowsePodcastCard } from './BrowsePodcastCard';
import { listPublicPodcasts } from '@/lib/api/public-podcasts';
import { useContentAreas } from '@/lib/hooks/useContentAreas';
import { cn } from '@/lib/utils';
import type { PublicPodcastListResponse } from '@/src/types/api/public-podcasts.generated';

/**
 * Browse public podcasts tab
 *
 * Features:
 * - Search podcasts by title/description
 * - Filter by content area/topic
 * - Display podcast cards with stats
 * - Infinite scroll for pagination
 */
export function BrowseTab() {
  const [searchTerm, setSearchTerm] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [selectedTopic, setSelectedTopic] = useState<string | null>(null);

  // Fetch content areas for filtering
  const { data: contentAreas = [] } = useContentAreas();

  // Debounce search input
  const handleSearchChange = (value: string) => {
    setSearchTerm(value);
    setTimeout(() => setDebouncedSearch(value), 300);
  };

  // Clear topic filter
  const clearTopicFilter = () => setSelectedTopic(null);

  // Fetch podcasts with infinite query
  const {
    data,
    isLoading,
    error,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage,
    refetch,
  } = useInfiniteQuery<PublicPodcastListResponse>({
    queryKey: ['browse-podcasts', debouncedSearch, selectedTopic],
    queryFn: async ({ pageParam = 0 }) => {
      const result = await listPublicPodcasts({
        search: debouncedSearch || undefined,
        topic: selectedTopic || undefined,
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
        <div className="flex flex-col gap-4">
          <div>
            <h2 className="text-xl font-semibold flex items-center gap-2">
              <Filter className="h-5 w-5 text-primary" />
              Browse Podcasts
            </h2>
            <p className="text-sm text-muted-foreground mt-1">
              Discover podcasts from the community
            </p>
          </div>

          {/* Search */}
          <div className="relative max-w-md">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              placeholder="Search podcasts..."
              className="pl-10"
              disabled
            />
          </div>

          {/* Topic filter skeleton */}
          <div className="flex flex-wrap gap-2">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-8 w-20 rounded-full" />
            ))}
          </div>
        </div>

        {/* Loading Grid */}
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <Card key={i} className="animate-pulse">
              <CardContent className="p-4">
                <div className="flex gap-4">
                  <Skeleton className="h-20 w-20 rounded-lg" />
                  <div className="flex-1 space-y-2">
                    <Skeleton className="h-5 w-3/4" />
                    <Skeleton className="h-3 w-1/2" />
                    <Skeleton className="h-3 w-2/3" />
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <Card className="border-dashed">
        <CardContent className="flex flex-col items-center justify-center py-16">
          <div className="p-4 rounded-full bg-destructive/10 mb-4">
            <Radio className="h-8 w-8 text-destructive" />
          </div>
          <h3 className="text-lg font-medium mb-2">
            Failed to load podcasts
          </h3>
          <p className="text-sm text-muted-foreground mb-4">
            Please try again later
          </p>
          <Button
            variant="outline"
            size="sm"
            onClick={() => refetch()}
          >
            Retry
          </Button>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header with Search and Filters */}
      <div className="flex flex-col gap-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-semibold flex items-center gap-2">
              <Filter className="h-5 w-5 text-primary" />
              Browse Podcasts
            </h2>
            <p className="text-sm text-muted-foreground mt-1">
              {totalCount} {totalCount === 1 ? 'podcast' : 'podcasts'} available
              {selectedTopic && (
                <span className="ml-1">
                  in {contentAreas.find(ca => ca.slug === selectedTopic)?.name || selectedTopic}
                </span>
              )}
            </p>
          </div>

          {/* Search */}
          <div className="relative w-full sm:w-72">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              placeholder="Search podcasts..."
              value={searchTerm}
              onChange={(e) => handleSearchChange(e.target.value)}
              className="pl-10"
            />
          </div>
        </div>

        {/* Topic Filter Chips */}
        {contentAreas.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm text-muted-foreground mr-1">Filter by topic:</span>

            {/* All Topics Chip */}
            <Badge
              variant={selectedTopic === null ? 'default' : 'outline'}
              className={cn(
                'cursor-pointer transition-colors',
                selectedTopic === null
                  ? 'bg-primary text-primary-foreground hover:bg-primary/90'
                  : 'hover:bg-muted'
              )}
              onClick={clearTopicFilter}
            >
              All
            </Badge>

            {/* Topic Chips */}
            {contentAreas.map((area) => (
              <Badge
                key={area.contentAreaId}
                variant={selectedTopic === area.slug ? 'default' : 'outline'}
                className={cn(
                  'cursor-pointer transition-colors',
                  selectedTopic === area.slug
                    ? 'bg-primary text-primary-foreground hover:bg-primary/90'
                    : 'hover:bg-muted'
                )}
                onClick={() => setSelectedTopic(area.slug)}
              >
                {area.name}
              </Badge>
            ))}

            {/* Clear filter button when active */}
            {selectedTopic && (
              <Button
                variant="ghost"
                size="sm"
                onClick={clearTopicFilter}
                className="h-6 px-2 text-muted-foreground hover:text-foreground"
              >
                <X className="h-3 w-3 mr-1" />
                Clear
              </Button>
            )}
          </div>
        )}
      </div>

      {/* Empty state */}
      {podcasts.length === 0 ? (
        <Card className="border-dashed">
          <CardContent className="flex flex-col items-center justify-center py-16 text-center">
            <div className="p-4 rounded-full bg-muted mb-4">
              <Radio className="h-8 w-8 text-muted-foreground" />
            </div>
            <h3 className="text-lg font-medium mb-2">
              No podcasts found
            </h3>
            <p className="text-sm text-muted-foreground max-w-md">
              {searchTerm
                ? `No podcasts match "${searchTerm}". Try a different search term.`
                : selectedTopic
                  ? `No podcasts in this topic yet. Try selecting a different topic.`
                  : 'No public podcasts available yet. Check back later for new content.'}
            </p>
            {(searchTerm || selectedTopic) && (
              <Button
                variant="outline"
                size="sm"
                className="mt-4"
                onClick={() => {
                  setSearchTerm('');
                  setDebouncedSearch('');
                  setSelectedTopic(null);
                }}
              >
                Clear filters
              </Button>
            )}
          </CardContent>
        </Card>
      ) : (
        <>
          {/* Podcast Grid */}
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {podcasts.map((podcast, index) => (
              <div
                key={podcast.id}
                className="animate-in fade-in slide-in-from-bottom-2"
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
                variant="outline"
                size="lg"
                onClick={() => fetchNextPage()}
                disabled={isFetchingNextPage}
                className="px-8"
              >
                {isFetchingNextPage ? (
                  <>
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    Loading...
                  </>
                ) : (
                  'Load More'
                )}
              </Button>
              <p className="text-xs text-muted-foreground mt-3">
                Showing {podcasts.length} of {totalCount} podcasts
              </p>
            </div>
          )}
        </>
      )}
    </div>
  );
}
