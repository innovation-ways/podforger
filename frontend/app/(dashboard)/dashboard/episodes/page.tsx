/**
 * All Episodes Page - Spotify-Inspired Redesign
 * Displays all completed episodes across all user podcasts
 * Features: Responsive grid, podcast/date filtering, modern aesthetic
 */

'use client';

import { useState, useMemo } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import Image from 'next/image';
import {
  ArrowLeft,
  ChevronDown,
  Globe,
  Lock,
  X,
  Calendar as CalendarIcon,
  Music2
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
} from '@/components/ui/dropdown-menu';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { DateRangePicker, type DateRange } from '@/components/ui/date-range-picker';
import { useAllEpisodes, type EpisodeWithPodcast } from '@/lib/hooks/useAllEpisodes';
import { formatDuration } from '@/lib/types/episode';
import { cn } from '@/lib/utils';
import defaultPodcastLogo from '@/assets/default_podcast_logo.png';
import { getCoverImageUrl } from '@/lib/utils/cover-image';
import { format, subDays, isWithinInterval, startOfDay, endOfDay } from 'date-fns';

// Date filter presets
type DatePreset = 'all' | 'week' | 'month' | 'custom';

const DATE_PRESETS: { value: DatePreset; label: string }[] = [
  { value: 'all', label: 'All time' },
  { value: 'week', label: 'Last 7 days' },
  { value: 'month', label: 'Last 30 days' },
  { value: 'custom', label: 'Custom range' },
];

export default function AllEpisodesPage() {
  const router = useRouter();
  const [selectedPodcastId, setSelectedPodcastId] = useState<number | null>(null);
  const [datePreset, setDatePreset] = useState<DatePreset>('all');
  const [customDateRange, setCustomDateRange] = useState<DateRange | undefined>(undefined);
  const [isCalendarOpen, setIsCalendarOpen] = useState(false);

  // Fetch all episodes (only completed ones for this view)
  const { episodes, isLoading, error } = useAllEpisodes({
    excludeFailed: true,
    sortBy: 'date_desc',
  });

  // Filter to only show completed episodes
  const completedEpisodes = useMemo(() =>
    episodes.filter(ep => ep.status === 'completed'),
    [episodes]
  );

  // Get unique podcasts for filter dropdown
  const uniquePodcasts = useMemo(() => {
    const podcastMap = new Map<number, { id: number; title: string; coverUrl: string | null }>();
    completedEpisodes.forEach(ep => {
      if (!podcastMap.has(ep.podcastId!)) {
        podcastMap.set(ep.podcastId!, {
          id: ep.podcastId!,
          title: ep.podcastTitle,
          coverUrl: ep.podcastCoverUrl,
        });
      }
    });
    return Array.from(podcastMap.values());
  }, [completedEpisodes]);

  // Apply filters
  const filteredEpisodes = useMemo(() => {
    let filtered = completedEpisodes;

    // Filter by podcast
    if (selectedPodcastId !== null) {
      filtered = filtered.filter(ep => ep.podcastId === selectedPodcastId);
    }

    // Filter by date
    if (datePreset !== 'all') {
      const now = new Date();
      let startDate: Date;
      let endDate: Date = endOfDay(now);

      if (datePreset === 'week') {
        startDate = startOfDay(subDays(now, 7));
      } else if (datePreset === 'month') {
        startDate = startOfDay(subDays(now, 30));
      } else if (datePreset === 'custom' && customDateRange?.from) {
        startDate = startOfDay(customDateRange.from);
        if (customDateRange.to) {
          endDate = endOfDay(customDateRange.to);
        }
      } else {
        return filtered;
      }

      filtered = filtered.filter(ep => {
        if (!ep.createdDate) return false;
        const epDate = new Date(ep.createdDate);
        return isWithinInterval(epDate, { start: startDate, end: endDate });
      });
    }

    return filtered;
  }, [completedEpisodes, selectedPodcastId, datePreset, customDateRange]);

  const handleEpisodeClick = (episode: EpisodeWithPodcast) => {
    router.push(`/podcasts/${episode.podcastId}/episodes/${episode.episodeId}`);
  };

  const handleDatePresetChange = (preset: DatePreset) => {
    setDatePreset(preset);
    if (preset !== 'custom') {
      setCustomDateRange(undefined);
      setIsCalendarOpen(false);
    } else {
      // Open calendar when custom is selected
      setIsCalendarOpen(true);
    }
  };

  const handleCustomDateSelect = (range: DateRange | undefined) => {
    setCustomDateRange(range);
    if (range?.from && range?.to) {
      setIsCalendarOpen(false);
    }
  };

  const clearFilters = () => {
    setSelectedPodcastId(null);
    setDatePreset('all');
    setCustomDateRange(undefined);
  };

  const hasActiveFilters = selectedPodcastId !== null || datePreset !== 'all';

  const selectedPodcast = uniquePodcasts.find(p => p.id === selectedPodcastId);

  const getDateFilterLabel = () => {
    if (datePreset === 'custom' && customDateRange?.from) {
      if (customDateRange.to) {
        return `${format(customDateRange.from, 'MMM d')} - ${format(customDateRange.to, 'MMM d')}`;
      }
      return `From ${format(customDateRange.from, 'MMM d')}`;
    }
    return DATE_PRESETS.find(p => p.value === datePreset)?.label || 'All time';
  };

  return (
    <div className="space-y-6 pb-8 overflow-x-hidden" data-testid="all-episodes-page">
      {/* Header */}
      <div className="flex flex-col gap-4">
        <div className="flex items-center gap-3">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => router.push('/dashboard')}
            className="shrink-0 h-9 w-9 rounded-full hover:bg-white/10 transition-colors"
            aria-label="Back to dashboard"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div className="flex-1 min-w-0">
            <h1
              className="text-2xl sm:text-3xl font-bold tracking-tight truncate"
              style={{ fontFamily: 'var(--font-clash)' }}
            >
              All Episodes
            </h1>
            <p className="text-muted-foreground text-sm mt-0.5">
              {filteredEpisodes.length} episode{filteredEpisodes.length !== 1 ? 's' : ''}
              {hasActiveFilters && ' (filtered)'}
            </p>
          </div>
        </div>
      </div>

      {/* Filter Bar - Spotify-inspired */}
      <div className="flex flex-wrap items-center gap-2">
        {/* Podcast Filter */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button
              variant="outline"
              size="sm"
              className={cn(
                "h-8 px-3 rounded-full border-white/20 bg-white/5 hover:bg-white/10 hover:border-white/30 transition-all",
                selectedPodcastId !== null && "bg-primary/20 border-primary/50 text-primary"
              )}
            >
              <Music2 className="w-3.5 h-3.5 mr-1.5" />
              <span className="truncate max-w-[120px] sm:max-w-[180px]">
                {selectedPodcast?.title || 'All Podcasts'}
              </span>
              <ChevronDown className="w-3.5 h-3.5 ml-1.5 opacity-60" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start" className="w-64">
            <DropdownMenuItem
              onClick={() => setSelectedPodcastId(null)}
              className={cn(!selectedPodcastId && "bg-primary/10")}
            >
              <Music2 className="w-4 h-4 mr-2 opacity-60" />
              All Podcasts
            </DropdownMenuItem>
            {uniquePodcasts.length > 0 && <DropdownMenuSeparator />}
            {uniquePodcasts.map(podcast => {
              const coverUrl = getCoverImageUrl(podcast.coverUrl);
              return (
                <DropdownMenuItem
                  key={podcast.id}
                  onClick={() => setSelectedPodcastId(podcast.id)}
                  className={cn(selectedPodcastId === podcast.id && "bg-primary/10")}
                >
                  <div className="w-6 h-6 rounded overflow-hidden mr-2 shrink-0 bg-muted relative">
                    {coverUrl ? (
                      <Image
                        src={coverUrl}
                        alt={podcast.title}
                        width={24}
                        height={24}
                        className="object-cover w-full h-full"
                        unoptimized
                      />
                    ) : (
                      <Image
                        src={defaultPodcastLogo}
                        alt={podcast.title}
                        width={24}
                        height={24}
                        className="object-cover w-full h-full"
                      />
                    )}
                  </div>
                  <span className="truncate">{podcast.title}</span>
                </DropdownMenuItem>
              );
            })}
          </DropdownMenuContent>
        </DropdownMenu>

        {/* Date Filter - Conditional: DropdownMenu for presets OR Popover for custom calendar */}
        {datePreset === 'custom' ? (
          /* When custom is selected, show a Popover with calendar */
          <Popover open={isCalendarOpen} onOpenChange={setIsCalendarOpen}>
            <PopoverTrigger asChild>
              <Button
                variant="outline"
                size="sm"
                className={cn(
                  "h-8 px-3 rounded-full border-white/20 bg-white/5 hover:bg-white/10 hover:border-white/30 transition-all",
                  "bg-primary/20 border-primary/50 text-primary"
                )}
              >
                <CalendarIcon className="w-3.5 h-3.5 mr-1.5" />
                <span className="truncate max-w-[100px] sm:max-w-[140px]">
                  {getDateFilterLabel()}
                </span>
                <ChevronDown className="w-3.5 h-3.5 ml-1.5 opacity-60" />
              </Button>
            </PopoverTrigger>
            <PopoverContent className="w-auto p-0 border-0 bg-transparent shadow-none" align="start">
              <DateRangePicker
                value={customDateRange}
                onChange={(range) => {
                  setCustomDateRange(range);
                  // Auto-close when both dates are selected
                  if (range?.from && range?.to) {
                    setIsCalendarOpen(false);
                  }
                }}
                onClose={() => {
                  if (!customDateRange?.from) {
                    // If no date selected, go back to presets
                    setDatePreset('all');
                  }
                  setIsCalendarOpen(false);
                }}
                maxDate={new Date()}
              />
            </PopoverContent>
          </Popover>
        ) : (
          /* Default: DropdownMenu with preset options */
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                variant="outline"
                size="sm"
                className={cn(
                  "h-8 px-3 rounded-full border-white/20 bg-white/5 hover:bg-white/10 hover:border-white/30 transition-all",
                  datePreset !== 'all' && "bg-primary/20 border-primary/50 text-primary"
                )}
              >
                <CalendarIcon className="w-3.5 h-3.5 mr-1.5" />
                <span className="truncate max-w-[100px] sm:max-w-[140px]">
                  {getDateFilterLabel()}
                </span>
                <ChevronDown className="w-3.5 h-3.5 ml-1.5 opacity-60" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start">
              {DATE_PRESETS.map(preset => (
                <DropdownMenuItem
                  key={preset.value}
                  onClick={() => handleDatePresetChange(preset.value)}
                  className={cn(datePreset === preset.value && "bg-primary/10")}
                >
                  <CalendarIcon className="w-4 h-4 mr-2 opacity-60" />
                  {preset.label}
                </DropdownMenuItem>
              ))}
            </DropdownMenuContent>
          </DropdownMenu>
        )}

        {/* Clear Filters */}
        {hasActiveFilters && (
          <Button
            variant="ghost"
            size="sm"
            onClick={clearFilters}
            className="h-8 px-2 rounded-full hover:bg-white/10 text-muted-foreground hover:text-foreground"
          >
            <X className="w-3.5 h-3.5 mr-1" />
            Clear
          </Button>
        )}
      </div>

      {/* Episodes Grid */}
      <div className="space-y-3">
        {isLoading ? (
          <EpisodesListSkeleton />
        ) : error ? (
          <div className="text-center py-16">
            <p className="text-red-400">
              Failed to load episodes. Please try again.
            </p>
          </div>
        ) : filteredEpisodes.length > 0 ? (
          <div className="grid gap-2">
            {filteredEpisodes.map((episode) => (
              <EpisodeRow
                key={`${episode.podcastId}-${episode.episodeId}`}
                episode={episode}
                onClick={() => handleEpisodeClick(episode)}
              />
            ))}
          </div>
        ) : (
          <EmptyState hasFilters={hasActiveFilters} onClearFilters={clearFilters} />
        )}
      </div>

    </div>
  );
}

interface EpisodeRowProps {
  episode: EpisodeWithPodcast;
  onClick: () => void;
}

function EpisodeRow({ episode, onClick }: EpisodeRowProps) {
  const [imageError, setImageError] = useState(false);
  const coverUrl = getCoverImageUrl(episode.podcastCoverUrl);
  const showDefaultLogo = !coverUrl || imageError;

  // F025: Use isPublic from API response (defaults to false if not present)
  const isPublic = episode.isPublic ?? false;

  return (
    <div
      className={cn(
        'group flex items-center gap-3 p-3 rounded-lg cursor-pointer transition-all duration-200',
        'hover:bg-primary/5 hover:border-primary/20 border border-transparent',
        'dark:hover:shadow-[0_0_20px_rgba(29,185,84,0.08)]',
        'active:bg-primary/10'
      )}
      onClick={onClick}
      data-testid={`episode-row-${episode.episodeId}`}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          onClick();
        }
      }}
    >
      {/* Thumbnail - No play overlay, users play from episode detail page */}
      <div className="relative w-12 h-12 sm:w-14 sm:h-14 rounded-md overflow-hidden shrink-0 bg-muted/50">
        {showDefaultLogo ? (
          <Image
            src={defaultPodcastLogo}
            alt={episode.podcastTitle}
            fill
            className="object-cover"
          />
        ) : (
          <Image
            src={coverUrl}
            alt={episode.podcastTitle}
            fill
            className="object-cover"
            onError={() => setImageError(true)}
            unoptimized
          />
        )}
      </div>

      {/* Episode Info */}
      <div className="flex-1 min-w-0 space-y-0.5 overflow-hidden">
        <h3 className="font-medium text-sm sm:text-base transition-colors text-foreground group-hover:text-primary break-words">
          {episode.title || `Episode ${episode.episodeNumber}`}
        </h3>
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <Link
            href={`/dashboard/podcasts/${episode.podcastId}`}
            onClick={(e) => e.stopPropagation()}
            className="hover:text-primary hover:underline truncate max-w-[150px] sm:max-w-none transition-colors"
          >
            {episode.podcastTitle}
          </Link>
          <span className="opacity-40">•</span>
          <span className="shrink-0">Ep. {episode.episodeNumber}</span>
        </div>
      </div>

      {/* Metadata - Right side */}
      <div className="hidden sm:flex items-center gap-4 shrink-0">
        {/* Public/Private indicator */}
        <div
          className={cn(
            "flex items-center gap-1.5 text-xs px-2 py-1 rounded-full",
            isPublic
              ? "bg-emerald-500/10 text-emerald-400"
              : "bg-white/5 text-muted-foreground"
          )}
          title={isPublic ? "Public episode" : "Private episode"}
        >
          {isPublic ? (
            <>
              <Globe className="w-3 h-3" />
              <span>Public</span>
            </>
          ) : (
            <>
              <Lock className="w-3 h-3" />
              <span>Private</span>
            </>
          )}
        </div>

        {/* Duration - Spotify style */}
        {episode.audioDurationSeconds && (
          <span className="text-sm text-muted-foreground tabular-nums w-12 text-right">
            {formatDuration(episode.audioDurationSeconds)}
          </span>
        )}

        {/* Date - Clean format */}
        <span className="text-sm text-muted-foreground w-16 text-right">
          {formatRelativeDate(episode.createdDate)}
        </span>
      </div>

      {/* Mobile: Compact metadata - duration only */}
      <div className="flex sm:hidden items-center gap-2 shrink-0">
        {episode.audioDurationSeconds && (
          <span className="text-xs text-muted-foreground tabular-nums">
            {formatDuration(episode.audioDurationSeconds)}
          </span>
        )}
      </div>
    </div>
  );
}

function EpisodesListSkeleton() {
  return (
    <div className="grid gap-2">
      {[1, 2, 3, 4, 5, 6].map((i) => (
        <div key={i} className="flex items-center gap-3 p-3">
          <Skeleton className="w-12 h-12 sm:w-14 sm:h-14 rounded-md" />
          <div className="flex-1 space-y-2">
            <Skeleton className="h-4 w-3/4 max-w-[300px]" />
            <Skeleton className="h-3 w-1/3 max-w-[150px]" />
          </div>
          <div className="hidden sm:flex gap-4">
            <Skeleton className="h-6 w-16 rounded-full" />
            <Skeleton className="h-4 w-12" />
            <Skeleton className="h-4 w-16" />
          </div>
        </div>
      ))}
    </div>
  );
}

interface EmptyStateProps {
  hasFilters: boolean;
  onClearFilters: () => void;
}

function EmptyState({ hasFilters, onClearFilters }: EmptyStateProps) {
  return (
    <div className="text-center py-16 space-y-4">
      <div className="w-16 h-16 rounded-full bg-white/5 flex items-center justify-center mx-auto">
        <Music2 className="w-8 h-8 text-muted-foreground" />
      </div>
      <div>
        <h3 className="text-lg font-semibold text-foreground">
          {hasFilters ? 'No episodes match your filters' : 'No episodes yet'}
        </h3>
        <p className="text-muted-foreground mt-1 text-sm">
          {hasFilters
            ? 'Try adjusting your filters to see more episodes.'
            : 'Create a podcast and generate your first episode to get started.'}
        </p>
      </div>
      {hasFilters ? (
        <Button variant="outline" onClick={onClearFilters} className="mt-4">
          Clear Filters
        </Button>
      ) : (
        <Button
          variant="outline"
          onClick={() => window.location.href = '/dashboard/podcasts'}
          className="mt-4"
        >
          Go to Podcasts
        </Button>
      )}
    </div>
  );
}

// Helper function for relative date formatting
function formatRelativeDate(dateString: string | null | undefined): string {
  if (!dateString) return '--';

  const date = new Date(dateString);
  const now = new Date();
  const diffDays = Math.floor((now.getTime() - date.getTime()) / (1000 * 60 * 60 * 24));

  if (diffDays === 0) return 'Today';
  if (diffDays === 1) return 'Yesterday';
  if (diffDays < 7) return `${diffDays}d ago`;

  // Show month and day for older dates
  return format(date, 'MMM d');
}
