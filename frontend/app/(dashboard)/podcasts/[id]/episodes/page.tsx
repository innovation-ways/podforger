/**
 * Episodes List Page
 * Displays only completed episodes for a podcast with date filtering
 * Layout matches dashboard/episodes page design
 *
 * Fixed: Server-side filtering with status=completed for proper pagination
 * Fixed: Cover image URL conversion via getCoverImageUrl() utility
 */

'use client';

import { useState, useMemo } from 'react';
import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import Image from 'next/image';
import { usePodcast } from '@/lib/hooks/usePodcasts';
import { useEpisodes } from '@/lib/hooks/useEpisodes';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { DateRangePicker, type DateRange } from '@/components/ui/date-range-picker';
import {
  ArrowLeft,
  Plus,
  Clock,
  AlertCircle,
  ChevronRight,
  ChevronDown,
  Music,
  Globe,
  Lock,
  Calendar as CalendarIcon,
} from 'lucide-react';
import type { EpisodeListItem } from '@/lib/types/episode';
import { formatDuration } from '@/lib/types/episode';
import { cn } from '@/lib/utils';
import { getCoverImageUrl } from '@/lib/utils/cover-image';
import { format, subDays, isWithinInterval, startOfDay, endOfDay } from 'date-fns';

const DEFAULT_PODCAST_COVER = '/assets/default_podcast_logo.png';

// Date filter presets
type DatePreset = 'all' | 'week' | 'month' | 'custom';

const DATE_PRESETS: { value: DatePreset; label: string }[] = [
  { value: 'all', label: 'All time' },
  { value: 'week', label: 'Last 7 days' },
  { value: 'month', label: 'Last 30 days' },
  { value: 'custom', label: 'Custom range' },
];

// Visibility filter presets
type VisibilityFilter = 'all' | 'public' | 'private';

const VISIBILITY_PRESETS: { value: VisibilityFilter; label: string; icon: typeof Globe }[] = [
  { value: 'all', label: 'All episodes', icon: Music },
  { value: 'public', label: 'Public only', icon: Globe },
  { value: 'private', label: 'Private only', icon: Lock },
];

// Helper function to format duration in readable text
function formatReadableDuration(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined) {
    return '';
  }

  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = Math.round(seconds % 60);

  if (minutes === 0) {
    return `Duration: ${remainingSeconds} second${remainingSeconds !== 1 ? 's' : ''}`;
  }

  if (remainingSeconds === 0) {
    return `Duration: ${minutes} minute${minutes !== 1 ? 's' : ''}`;
  }

  return `Duration: ${minutes} minute${minutes !== 1 ? 's' : ''} and ${remainingSeconds} second${remainingSeconds !== 1 ? 's' : ''}`;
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

export default function EpisodesPage() {
  const params = useParams();
  const router = useRouter();
  const podcastId = Number(params.id);

  // Fetch podcast data for title and cover
  const { data: podcast, isLoading: isPodcastLoading } = usePodcast(podcastId);

  // State for sorting, date filtering, and visibility filtering
  const [selectedSort, setSelectedSort] = useState<'date_desc' | 'date_asc'>('date_desc');
  const [datePreset, setDatePreset] = useState<DatePreset>('all');
  const [customDateRange, setCustomDateRange] = useState<DateRange | undefined>(undefined);
  const [isCalendarOpen, setIsCalendarOpen] = useState(false);
  const [visibilityFilter, setVisibilityFilter] = useState<VisibilityFilter>('all');

  // Fetch completed episodes from API (server-side filtering for proper pagination)
  const {
    data: completedEpisodes,
    isLoading: isEpisodesLoading,
    error,
  } = useEpisodes(podcastId, {
    status: 'completed',
    sortBy: selectedSort,
  });

  // Apply date and visibility filtering
  const filteredEpisodes = useMemo(() => {
    let filtered = completedEpisodes || [];

    // Filter by visibility
    if (visibilityFilter !== 'all') {
      filtered = filtered.filter(ep => {
        const epWithPublic = ep as EpisodeListItem & { isPublic?: boolean };
        const isPublic = epWithPublic.isPublic ?? false;
        return visibilityFilter === 'public' ? isPublic : !isPublic;
      });
    }

    // Filter by date
    // Use completedDate for completed episodes, fallback to createdDate
    // Field names from EpisodeListItem: createdDate, completedDate, publishedAt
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
        // Use correct field names from EpisodeListItem schema
        const epWithDates = ep as EpisodeListItem & {
          completedDate?: string | null;
          createdDate?: string | null;
          publishedAt?: string | null;
        };
        // Prefer completedDate for completed episodes, then createdDate
        const dateString = epWithDates.completedDate || epWithDates.createdDate || '';
        const epDate = new Date(dateString);
        if (!dateString || isNaN(epDate.getTime())) return false;
        return isWithinInterval(epDate, { start: startDate, end: endDate });
      });
    }

    return filtered;
  }, [completedEpisodes, datePreset, customDateRange, visibilityFilter]);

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

  const getDateFilterLabel = () => {
    if (datePreset === 'custom' && customDateRange?.from) {
      if (customDateRange.to) {
        return `${format(customDateRange.from, 'MMM d')} - ${format(customDateRange.to, 'MMM d')}`;
      }
      return `From ${format(customDateRange.from, 'MMM d')}`;
    }
    return DATE_PRESETS.find(p => p.value === datePreset)?.label || 'All time';
  };

  const hasActiveFilters = datePreset !== 'all' || visibilityFilter !== 'all';

  const isLoading = isPodcastLoading || isEpisodesLoading;

  // Loading state with skeleton
  if (isLoading) {
    return (
      <div className="h-full flex flex-col">
        {/* Sticky Header Skeleton */}
        <div className="sticky top-0 z-10 bg-background border-b border-border pb-4">
          <Skeleton className="h-10 w-40 mb-6" />
          <div className="rounded-2xl bg-secondary/20 p-6">
            <div className="flex items-center gap-6">
              <Skeleton className="w-32 h-32 rounded-xl" />
              <div className="flex-1 space-y-3">
                <Skeleton className="h-4 w-20" />
                <Skeleton className="h-10 w-64" />
                <Skeleton className="h-5 w-48" />
              </div>
            </div>
          </div>
          <div className="flex gap-4 mt-6">
            <Skeleton className="h-8 w-32 rounded-full" />
            <Skeleton className="h-8 w-32 rounded-full" />
          </div>
        </div>

        {/* Episodes skeleton */}
        <div className="flex-1 overflow-y-auto space-y-2 pt-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-20 w-full rounded-lg" />
          ))}
        </div>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="container-sonic py-8">
        <div className="flex flex-col items-center justify-center py-16 px-4 rounded-2xl bg-destructive/10 border border-destructive/20">
          <AlertCircle className="w-12 h-12 text-destructive mb-4" />
          <h2 className="text-display-sm text-foreground mb-2">Error loading episodes</h2>
          <p className="text-body-md text-muted-foreground mb-6">{String(error)}</p>
          <Button onClick={() => router.back()}>Go Back</Button>
        </div>
      </div>
    );
  }

  const podcastTitle = podcast?.title || 'Podcast';
  const podcastCover = getCoverImageUrl(podcast?.coverImageUrl) || DEFAULT_PODCAST_COVER;

  return (
    <div className="h-full flex flex-col">
      {/* Sticky Header Section */}
      <div className="sticky top-0 z-10 bg-background pb-4">
        {/* Back button */}
        <div className="mb-4">
          <Link href={`/podcasts/${podcastId}`}>
            <Button variant="ghost" size="sm" className="gap-2 text-muted-foreground hover:text-foreground">
              <ArrowLeft className="w-4 h-4" />
              Back to Podcast
            </Button>
          </Link>
        </div>

        {/* Hero Section */}
        <div className="relative overflow-hidden rounded-2xl mb-6">
          {/* Gradient Background */}
          <div className="absolute inset-0 bg-gradient-to-b from-primary/20 via-background/80 to-background" />

          {/* Content */}
          <div className="relative z-10 p-6 md:p-8">
            <div className="flex items-center gap-6">
              {/* Podcast Cover */}
              <div className="relative w-24 h-24 md:w-32 md:h-32 rounded-xl overflow-hidden shadow-2xl flex-shrink-0">
                <Image
                  src={podcastCover}
                  alt={podcastTitle}
                  fill
                  className="object-cover"
                  unoptimized
                />
              </div>

              {/* Info */}
              <div className="flex-1 min-w-0">
                <span className="text-label text-primary mb-1 block">Episodes</span>
                <h1 className="text-display-md text-foreground mb-2 truncate">{podcastTitle}</h1>
                <div className="flex flex-wrap items-center gap-4 text-body-sm text-muted-foreground">
                  <span className="flex items-center gap-1.5">
                    <Music className="w-4 h-4" />
                    {filteredEpisodes.length} episode{filteredEpisodes.length !== 1 ? 's' : ''}
                    {hasActiveFilters && ' (filtered)'}
                  </span>
                </div>

                {/* Generate Button */}
                <div className="mt-4">
                  <Link href={`/podcasts/${podcastId}/episodes/new`}>
                    <Button className="bg-primary hover:bg-primary/90 text-primary-foreground gap-2">
                      <Plus className="w-4 h-4" />
                      Generate Episode
                    </Button>
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Filters */}
        <div className="flex flex-wrap items-center gap-2">
          {/* Date Filter */}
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

          {/* Visibility Filter */}
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                variant="outline"
                size="sm"
                className={cn(
                  "h-8 px-3 rounded-full border-white/20 bg-white/5 hover:bg-white/10 hover:border-white/30 transition-all",
                  visibilityFilter !== 'all' && "bg-primary/20 border-primary/50 text-primary"
                )}
              >
                {visibilityFilter === 'public' ? (
                  <Globe className="w-3.5 h-3.5 mr-1.5" />
                ) : visibilityFilter === 'private' ? (
                  <Lock className="w-3.5 h-3.5 mr-1.5" />
                ) : (
                  <Music className="w-3.5 h-3.5 mr-1.5" />
                )}
                <span className="truncate">
                  {VISIBILITY_PRESETS.find(p => p.value === visibilityFilter)?.label || 'All episodes'}
                </span>
                <ChevronDown className="w-3.5 h-3.5 ml-1.5 opacity-60" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start">
              {VISIBILITY_PRESETS.map(preset => {
                const Icon = preset.icon;
                return (
                  <DropdownMenuItem
                    key={preset.value}
                    onClick={() => setVisibilityFilter(preset.value)}
                    className={cn(visibilityFilter === preset.value && "bg-primary/10")}
                  >
                    <Icon className="w-4 h-4 mr-2 opacity-60" />
                    {preset.label}
                  </DropdownMenuItem>
                );
              })}
            </DropdownMenuContent>
          </DropdownMenu>

          {/* Sort Dropdown */}
          <Select
            value={selectedSort}
            onValueChange={(value) => setSelectedSort(value as 'date_desc' | 'date_asc')}
          >
            <SelectTrigger className="w-[140px] h-8 rounded-full border-white/20 bg-white/5">
              <SelectValue placeholder="Sort by" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="date_desc">Newest First</SelectItem>
              <SelectItem value="date_asc">Oldest First</SelectItem>
            </SelectContent>
          </Select>

          {/* Clear Filters */}
          {hasActiveFilters && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setDatePreset('all');
                setCustomDateRange(undefined);
                setVisibilityFilter('all');
              }}
              className="h-8 px-2 rounded-full hover:bg-white/10 text-muted-foreground hover:text-foreground"
            >
              Clear
            </Button>
          )}
        </div>
      </div>

      {/* Scrollable Episodes List */}
      <div className="flex-1 overflow-y-auto">
        {filteredEpisodes.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 px-4 rounded-2xl bg-secondary/30 border border-border">
            <div className="p-4 rounded-full bg-primary/10 mb-4">
              <Music className="w-12 h-12 text-primary" />
            </div>
            <h3 className="text-display-sm text-foreground mb-2">
              {hasActiveFilters ? 'No episodes match your filters' : 'No completed episodes yet'}
            </h3>
            <p className="text-body-md text-muted-foreground mb-6 text-center max-w-md">
              {hasActiveFilters
                ? 'Try adjusting your date filter to see more episodes.'
                : 'Generate your first episode to get started'}
            </p>
            {hasActiveFilters ? (
              <Button
                variant="outline"
                onClick={() => {
                  setDatePreset('all');
                  setCustomDateRange(undefined);
                  setVisibilityFilter('all');
                }}
              >
                Clear filters
              </Button>
            ) : (
              <Link href={`/podcasts/${podcastId}/episodes/new`}>
                <Button className="gap-2">
                  <Plus className="w-4 h-4" />
                  Generate Episode
                </Button>
              </Link>
            )}
          </div>
        ) : (
          <div className="space-y-2">
            {filteredEpisodes.map((episode) => (
              <EpisodeRow
                key={episode.episodeId}
                episode={episode}
                podcastId={podcastId}
                podcastCover={podcastCover}
                podcastTitle={podcastTitle}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

// Episode row component matching dashboard/episodes layout
interface EpisodeRowProps {
  episode: EpisodeListItem;
  podcastId: number;
  podcastCover: string;
  podcastTitle: string;
}

function EpisodeRow({ episode, podcastId, podcastCover, podcastTitle }: EpisodeRowProps) {
  const router = useRouter();
  // Use correct field names from EpisodeListItem schema
  const ep = episode as EpisodeListItem & {
    audioFilePath?: string;
    thumbnailUrl?: string;
    completedDate?: string | null;
    createdDate?: string | null;
    publishedAt?: string | null;
    episodeNumber?: number;
    isPublic?: boolean;
  };

  const isPublic = ep.isPublic ?? false;
  // Prefer completedDate for completed episodes, fallback to createdDate
  const dateString = ep.completedDate || ep.createdDate;

  const handleClick = () => {
    router.push(`/podcasts/${podcastId}/episodes/${episode.episodeId}`);
  };

  return (
    <div
      className={cn(
        'group flex items-center gap-3 p-3 rounded-lg cursor-pointer transition-all duration-200',
        'hover:bg-white/5 active:bg-white/10'
      )}
      onClick={handleClick}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          handleClick();
        }
      }}
    >
      {/* Episode Info */}
      <div className="flex-1 min-w-0 space-y-0.5 overflow-hidden">
        <h3 className="font-medium text-sm sm:text-base transition-colors text-foreground group-hover:text-primary break-words">
          {episode.title || `Episode ${ep.episodeNumber}`}
        </h3>
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <span className="shrink-0">Ep. {ep.episodeNumber}</span>
          {dateString && (
            <>
              <span className="opacity-40">•</span>
              <span className="shrink-0">{format(new Date(dateString), 'MMM d, yyyy')}</span>
            </>
          )}
        </div>
      </div>

      {/* Metadata - Right side (desktop) */}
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

        {/* Duration - moved to the end with readable format */}
        {episode.audioDurationSeconds && (
          <span className="text-sm text-muted-foreground">
            {formatReadableDuration(episode.audioDurationSeconds)}
          </span>
        )}
      </div>

      {/* Mobile: Compact metadata */}
      <div className="flex sm:hidden items-center gap-2 shrink-0">
        {/* Public/Private indicator */}
        {isPublic ? (
          <Globe className="w-3.5 h-3.5 text-emerald-400" />
        ) : (
          <Lock className="w-3.5 h-3.5 text-muted-foreground" />
        )}
        {/* Duration compact format on mobile */}
        {episode.audioDurationSeconds && (
          <span className="text-xs text-muted-foreground">
            {Math.floor(episode.audioDurationSeconds / 60)}m
          </span>
        )}
      </div>
    </div>
  );
}
