/**
 * PodcastListSidebar Component (F058)
 *
 * Sidebar displaying podcast list with filter tabs and selection highlighting.
 * Part of the Spotify-inspired master-detail interface.
 *
 * Features:
 * - Filter tabs (All / Active / Archived)
 * - Podcast list with thumbnails, titles, episode counts
 * - Selected podcast highlighting
 * - Loading and error states
 * - Responsive design
 */

'use client';

import React from 'react';
import Link from 'next/link';
import Image from 'next/image';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Skeleton } from '@/components/ui/skeleton';
import { AlertCircle } from 'lucide-react';
import { usePodcasts } from '@/lib/hooks/usePodcasts';
import { cn } from '@/lib/utils';

interface PodcastListSidebarProps {
  filter: 'all' | 'active' | 'archived';
  onFilterChange: (filter: 'all' | 'active' | 'archived') => void;
  selectedPodcastId: number | null;
}

/**
 * Format date as "MMM DD" (e.g., "Nov 10")
 */
function formatLastGeneratedDate(dateString: string | null): string {
  if (!dateString) return 'N/A';

  const date = new Date(dateString);
  const month = date.toLocaleDateString('en-US', { month: 'short' });
  const day = date.getDate();

  return `${month} ${day}`;
}

export function PodcastListSidebar({
  filter,
  onFilterChange,
  selectedPodcastId,
}: PodcastListSidebarProps) {
  // Determine query filters based on selected tab
  const queryFilters = filter === 'all' ? undefined : { status: filter };

  // Fetch podcasts with current filter
  const { data: podcasts, isLoading, error } = usePodcasts(queryFilters);

  // Loading state
  if (isLoading) {
    return (
      <aside
        data-testid="sidebar-skeleton"
        className="w-[300px] border-r bg-gray-50 dark:bg-gray-900 overflow-y-auto"
      >
        <div className="p-4 border-b">
          <Skeleton className="h-8 w-full" />
        </div>
        <div className="p-4 space-y-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="flex gap-3">
              <Skeleton className="w-12 h-12 rounded-md" />
              <div className="flex-1 space-y-2">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-3 w-24" />
              </div>
            </div>
          ))}
        </div>
      </aside>
    );
  }

  // Error state
  if (error) {
    return (
      <aside className="w-[300px] border-r bg-gray-50 dark:bg-gray-900 overflow-y-auto">
        <div className="p-4 flex flex-col items-center justify-center py-12">
          <AlertCircle className="w-12 h-12 text-red-600 dark:text-red-400 mb-2" />
          <p className="text-sm text-red-600 dark:text-red-400 text-center">
            Failed to load podcasts. Please try again.
          </p>
        </div>
      </aside>
    );
  }

  // Empty state
  if (!podcasts || podcasts.length === 0) {
    return (
      <aside className="w-[300px] border-r bg-gray-50 dark:bg-gray-900 overflow-y-auto">
        {/* Filter Tabs */}
        <div className="p-4 border-b">
          <Tabs value={filter} onValueChange={(value) => onFilterChange(value as any)}>
            <TabsList className="w-full grid grid-cols-3">
              <TabsTrigger value="all">All</TabsTrigger>
              <TabsTrigger value="active">Active</TabsTrigger>
              <TabsTrigger value="archived">Archived</TabsTrigger>
            </TabsList>
          </Tabs>
        </div>

        {/* Empty State */}
        <div className="p-4 flex flex-col items-center justify-center py-12">
          <p className="text-sm text-gray-600 dark:text-gray-400 text-center">
            No podcasts found
          </p>
        </div>
      </aside>
    );
  }

  return (
    <aside className="w-[300px] border-r bg-gray-50 dark:bg-gray-900 overflow-y-auto">
      {/* Filter Tabs */}
      <div className="p-4 border-b">
        <Tabs value={filter} onValueChange={(value) => onFilterChange(value as any)}>
          <TabsList className="w-full grid grid-cols-3">
            <TabsTrigger value="all">All</TabsTrigger>
            <TabsTrigger value="active">Active</TabsTrigger>
            <TabsTrigger value="archived">Archived</TabsTrigger>
          </TabsList>
        </Tabs>
      </div>

      {/* Podcast List */}
      <div className="p-4 space-y-2">
        {podcasts.map((podcast) => {
          const isSelected = podcast.podcastId === selectedPodcastId;

          return (
            <Link
              key={podcast.podcastId}
              href={`/dashboard/podcasts/${podcast.podcastId}`}
              className={cn(
                'flex gap-3 p-3 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors',
                isSelected && 'bg-primary-50 dark:bg-primary-900/20 border-2 border-primary-500'
              )}
            >
              {/* Thumbnail */}
              <div className="relative w-12 h-12 flex-shrink-0">
                <Image
                  src={podcast.coverImageUrl || '/placeholder-podcast.png'}
                  alt={podcast.title}
                  fill
                  className="rounded-md object-cover"
                  sizes="48px"
                />
              </div>

              {/* Metadata */}
              <div className="flex-1 min-w-0">
                <h3 className="font-semibold text-sm truncate text-gray-900 dark:text-white">
                  {podcast.title}
                </h3>
                <p className="text-xs text-gray-500 dark:text-gray-400">
                  {podcast.episodeStats?.total || 0} episodes
                </p>
                {podcast.episodeStats?.lastGeneratedDate && (
                  <p className="text-xs text-gray-400 dark:text-gray-500">
                    Last: {formatLastGeneratedDate(podcast.episodeStats.lastGeneratedDate)}
                  </p>
                )}
              </div>
            </Link>
          );
        })}
      </div>
    </aside>
  );
}
