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
import { Skeleton } from '@/components/ui/skeleton';
import { AlertCircle } from 'lucide-react';
import { usePodcasts } from '@/lib/hooks/usePodcasts';
import { cn } from '@/lib/utils';

/**
 * Get the full URL for a podcast cover image.
 * Converts relative API paths to absolute URLs pointing to the backend.
 */
function getCoverImageUrl(coverImageUrl: string | undefined | null): string {
  if (!coverImageUrl) {
    return '/placeholder-podcast.png';
  }

  // If it's already an absolute URL, return as-is
  if (coverImageUrl.startsWith('http://') || coverImageUrl.startsWith('https://')) {
    return coverImageUrl;
  }

  // For relative API paths, prepend the backend base URL
  const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL?.replace('/api/v1', '') || 'http://localhost:8000';
  return `${apiBaseUrl}${coverImageUrl}`;
}

type FilterValue = 'all' | 'active' | 'archived';

interface FilterTabsProps {
  value: FilterValue;
  onValueChange: (value: FilterValue) => void;
}

const FILTER_OPTIONS: { value: FilterValue; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'active', label: 'Active' },
  { value: 'archived', label: 'Archived' },
];

/**
 * Spotify-style pill filter tabs
 * Matches the design system used in settings layout
 */
function FilterTabs({ value, onValueChange }: FilterTabsProps) {
  return (
    <nav className="flex gap-1" role="tablist" aria-label="Filter podcasts">
      {FILTER_OPTIONS.map((option) => {
        const isActive = value === option.value;
        return (
          <button
            key={option.value}
            role="tab"
            aria-selected={isActive}
            onClick={() => onValueChange(option.value)}
            className={cn(
              'relative flex-1 px-4 py-2 rounded-full text-sm font-medium transition-all duration-200',
              isActive
                ? 'bg-card text-foreground shadow-sm'
                : 'text-muted-foreground hover:text-foreground hover:bg-card/50'
            )}
          >
            {option.label}
            {/* Active indicator dot */}
            {isActive && (
              <span className="absolute -bottom-0.5 left-1/2 -translate-x-1/2 w-1 h-1 rounded-full bg-primary" />
            )}
          </button>
        );
      })}
    </nav>
  );
}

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
        className="w-[300px] border-r border-border bg-background overflow-y-auto"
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
      <aside className="w-[300px] border-r border-border bg-background overflow-y-auto">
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
      <aside className="w-[300px] border-r border-border bg-background overflow-y-auto">
        {/* Filter Tabs - Spotify-style pills */}
        <div className="p-4 border-b border-border">
          <FilterTabs value={filter} onValueChange={onFilterChange} />
        </div>

        {/* Empty State */}
        <div className="p-4 flex flex-col items-center justify-center py-12">
          <p className="text-sm text-muted-foreground text-center">
            No podcasts found
          </p>
        </div>
      </aside>
    );
  }

  return (
    <aside className="w-[300px] border-r border-border bg-background overflow-y-auto">
      {/* Filter Tabs - Spotify-style pills */}
      <div className="p-4 border-b border-border">
        <FilterTabs value={filter} onValueChange={onFilterChange} />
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
                'flex gap-3 p-3 rounded-lg hover:bg-muted transition-colors',
                isSelected && 'bg-primary/10 border-2 border-primary'
              )}
            >
              {/* Thumbnail */}
              <div className="relative w-12 h-12 flex-shrink-0">
                <Image
                  src={getCoverImageUrl(podcast.coverImageUrl)}
                  alt={podcast.title}
                  fill
                  className="rounded-md object-cover"
                  sizes="48px"
                  unoptimized
                />
              </div>

              {/* Metadata */}
              <div className="flex-1 min-w-0">
                <h3 className="font-semibold text-sm truncate text-foreground">
                  {podcast.title}
                </h3>
                <p className="text-xs text-muted-foreground">
                  {podcast.episodeStats?.total || 0} episodes
                </p>
                {podcast.episodeStats?.lastGeneratedDate && (
                  <p className="text-xs text-muted-foreground/70">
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
