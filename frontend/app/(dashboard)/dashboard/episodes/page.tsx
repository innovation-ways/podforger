/**
 * All Episodes Page
 * Displays all episodes across all user podcasts (excluding failed)
 * Accessible from the "View All" link in the dashboard Recent Episodes section
 */

'use client';

import { useState, useRef, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import Image from 'next/image';
import { ArrowLeft, Calendar, Clock, PlayCircle, Pause, Filter, Disc3, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { EpisodeStatusBadge } from '@/components/shared/EpisodeStatusBadge';
import { useAllEpisodes, type EpisodeWithPodcast } from '@/lib/hooks/useAllEpisodes';
import { formatDuration, type EpisodeStatus } from '@/lib/types/episode';
import { cn } from '@/lib/utils';
import defaultPodcastLogo from '@/assets/default_podcast_logo.png';
import { toast } from 'sonner';

type StatusFilter = 'all' | 'completed' | 'in_progress' | 'pending';

const STATUS_MAP: Record<StatusFilter, EpisodeStatus | 'all' | undefined> = {
  all: 'all',
  completed: 'completed',
  in_progress: undefined, // Will be filtered separately
  pending: 'pending',
};

export default function AllEpisodesPage() {
  const router = useRouter();
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');
  const [currentlyPlayingId, setCurrentlyPlayingId] = useState<number | null>(null);
  const audioRef = useRef<HTMLAudioElement>(null);

  // Fetch all episodes (excludes failed by default)
  const { episodes, totalEpisodes, isLoading, error } = useAllEpisodes({
    excludeFailed: true,
    sortBy: 'date_desc',
  });

  // Apply status filter
  const filteredEpisodes = filterEpisodesByStatus(episodes, statusFilter);

  const handleEpisodeClick = (episode: EpisodeWithPodcast) => {
    router.push(`/podcasts/${episode.podcastId}/episodes/${episode.episodeId}`);
  };

  const handleTogglePlay = useCallback(async (e: React.MouseEvent, episode: EpisodeWithPodcast) => {
    e.stopPropagation();

    if (episode.status !== 'completed') {
      toast.info('Episode is still being generated');
      return;
    }

    if (!episode.audioFileUrl) {
      toast.error('Audio file not available');
      return;
    }

    if (currentlyPlayingId === episode.episodeId) {
      // Pause if same episode
      if (audioRef.current) {
        audioRef.current.pause();
      }
      setCurrentlyPlayingId(null);
    } else {
      // Play new episode - fetch with credentials and create blob URL
      // F070: Authentication is handled via httpOnly session cookie
      try {
        const response = await fetch(episode.audioFileUrl, {
          credentials: 'include', // Send httpOnly session cookie
        });

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const blob = await response.blob();
        const blobUrl = URL.createObjectURL(blob);

        if (audioRef.current) {
          // Revoke previous blob URL to prevent memory leaks
          if (audioRef.current.src.startsWith('blob:')) {
            URL.revokeObjectURL(audioRef.current.src);
          }
          audioRef.current.src = blobUrl;
          await audioRef.current.play();
        }
        setCurrentlyPlayingId(episode.episodeId ?? null);
        toast.success(`Now playing: ${episode.title || `Episode ${episode.episodeNumber}`}`);
      } catch (err) {
        console.error('Failed to play audio:', err);
        toast.error('Failed to play audio');
      }
    }
  }, [currentlyPlayingId]);

  // Handle audio ended
  const handleAudioEnded = useCallback(() => {
    setCurrentlyPlayingId(null);
  }, []);

  return (
    <div className="space-y-8" data-testid="all-episodes-page">
      {/* Header */}
      <div className="flex flex-col gap-4">
        <div className="flex items-center gap-4">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => router.push('/dashboard')}
            className="shrink-0 hover:bg-muted"
            aria-label="Back to dashboard"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div>
            <h1
              className="text-3xl font-bold tracking-tight"
              style={{ fontFamily: 'var(--font-clash)' }}
            >
              All Episodes
            </h1>
            <p className="text-muted-foreground mt-1">
              {totalEpisodes} episode{totalEpisodes !== 1 ? 's' : ''} across all your podcasts
            </p>
          </div>
        </div>
      </div>

      {/* Filter Tabs */}
      <Tabs
        value={statusFilter}
        onValueChange={(value) => setStatusFilter(value as StatusFilter)}
        className="w-full"
        data-testid="episodes-filter-tabs"
      >
        <TabsList className="bg-muted/50 p-1">
          <TabsTrigger value="all" className="gap-2">
            <Filter className="w-4 h-4" />
            All
          </TabsTrigger>
          <TabsTrigger value="completed" className="gap-2">
            <Disc3 className="w-4 h-4" />
            Completed
          </TabsTrigger>
          <TabsTrigger value="in_progress" className="gap-2">
            <Loader2 className="w-4 h-4" />
            In Progress
          </TabsTrigger>
          <TabsTrigger value="pending" className="gap-2">
            <Clock className="w-4 h-4" />
            Pending
          </TabsTrigger>
        </TabsList>
      </Tabs>

      {/* Episodes List */}
      <div className="space-y-4">
        {isLoading ? (
          <EpisodesListSkeleton />
        ) : error ? (
          <div className="text-center py-16">
            <p className="text-red-600 dark:text-red-400">
              Failed to load episodes. Please try again.
            </p>
          </div>
        ) : filteredEpisodes.length > 0 ? (
          <div className="grid gap-4">
            {filteredEpisodes.map((episode) => (
              <EpisodeCard
                key={`${episode.podcastId}-${episode.episodeId}`}
                episode={episode}
                onClick={() => handleEpisodeClick(episode)}
                currentlyPlayingId={currentlyPlayingId}
                onTogglePlay={handleTogglePlay}
              />
            ))}
          </div>
        ) : (
          <EmptyState statusFilter={statusFilter} />
        )}
      </div>

      {/* Hidden audio element for playback */}
      <audio ref={audioRef} onEnded={handleAudioEnded} className="hidden" />
    </div>
  );
}

interface EpisodeCardProps {
  episode: EpisodeWithPodcast;
  onClick: () => void;
  currentlyPlayingId: number | null;
  onTogglePlay: (e: React.MouseEvent, episode: EpisodeWithPodcast) => void;
}

function EpisodeCard({ episode, onClick, currentlyPlayingId, onTogglePlay }: EpisodeCardProps) {
  const [imageError, setImageError] = useState(false);
  const isCompleted = episode.status === 'completed';
  const isPlaying = currentlyPlayingId === episode.episodeId;

  // Use default logo if no cover URL or if image failed to load
  const showDefaultLogo = !episode.podcastCoverUrl || imageError;

  return (
    <Card
      className={cn(
        'group cursor-pointer transition-all duration-300',
        'hover:shadow-lg hover:shadow-primary/5',
        'border-border/50 hover:border-primary/30',
        'bg-card/50 backdrop-blur-sm',
        isPlaying && 'ring-2 ring-primary/50'
      )}
      onClick={onClick}
      data-testid={`episode-card-${episode.episodeId}`}
    >
      <CardContent className="flex items-center gap-4 p-4">
        {/* Thumbnail with Play Overlay */}
        <div className="relative w-16 h-16 rounded-xl overflow-hidden shrink-0 bg-muted">
          {showDefaultLogo ? (
            <Image
              src={defaultPodcastLogo}
              alt={episode.podcastTitle}
              fill
              className="object-cover transition-transform duration-300 group-hover:scale-105"
            />
          ) : (
            <Image
              src={episode.podcastCoverUrl!}
              alt={episode.podcastTitle}
              fill
              className="object-cover transition-transform duration-300 group-hover:scale-105"
              onError={() => setImageError(true)}
            />
          )}
          {isCompleted && (
            <button
              onClick={(e) => onTogglePlay(e, episode)}
              className={cn(
                'absolute inset-0 flex items-center justify-center',
                'bg-black/40',
                isPlaying ? 'opacity-100' : 'opacity-0 group-hover:opacity-100',
                'transition-opacity duration-200'
              )}
              aria-label={isPlaying ? `Pause ${episode.title}` : `Play ${episode.title}`}
            >
              {isPlaying ? (
                <Pause className="w-8 h-8 text-white drop-shadow-lg" />
              ) : (
                <PlayCircle className="w-8 h-8 text-white drop-shadow-lg" />
              )}
            </button>
          )}
        </div>

        {/* Episode Info */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-medium text-muted-foreground">
              Episode {episode.episodeNumber}
            </span>
            <EpisodeStatusBadge
              status={episode.status || 'pending'}
              color={getStatusColor(episode.status)}
            />
          </div>
          <h3 className="font-semibold truncate text-foreground group-hover:text-primary transition-colors">
            {episode.title || `Episode ${episode.episodeNumber}`}
          </h3>
          <Link
            href={`/dashboard/podcasts/${episode.podcastId}`}
            onClick={(e) => e.stopPropagation()}
            className="text-sm text-muted-foreground hover:text-primary transition-colors truncate block"
          >
            {episode.podcastTitle}
          </Link>
        </div>

        {/* Metadata */}
        <div className="hidden sm:flex flex-col items-end gap-1 shrink-0 text-sm text-muted-foreground">
          {episode.audioDurationSeconds && (
            <span className="flex items-center gap-1.5">
              <Clock className="w-4 h-4" />
              {formatDuration(episode.audioDurationSeconds)}
            </span>
          )}
          <span className="flex items-center gap-1.5">
            <Calendar className="w-4 h-4" />
            {formatDate(episode.createdDate)}
          </span>
        </div>

        {/* Mobile Play Button */}
        {isCompleted && (
          <Button
            size="icon"
            variant="ghost"
            onClick={(e) => onTogglePlay(e, episode)}
            className="sm:hidden shrink-0"
            aria-label={isPlaying ? `Pause ${episode.title}` : `Play ${episode.title}`}
          >
            {isPlaying ? (
              <Pause className="w-6 h-6" />
            ) : (
              <PlayCircle className="w-6 h-6" />
            )}
          </Button>
        )}
      </CardContent>
    </Card>
  );
}

function EpisodesListSkeleton() {
  return (
    <div className="grid gap-4">
      {[1, 2, 3, 4, 5].map((i) => (
        <Card key={i} className="border-border/50 bg-card/50">
          <CardContent className="flex items-center gap-4 p-4">
            <Skeleton className="w-16 h-16 rounded-xl" />
            <div className="flex-1 space-y-2">
              <Skeleton className="h-4 w-24" />
              <Skeleton className="h-5 w-48" />
              <Skeleton className="h-4 w-32" />
            </div>
            <div className="hidden sm:flex flex-col gap-2">
              <Skeleton className="h-4 w-16" />
              <Skeleton className="h-4 w-20" />
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

interface EmptyStateProps {
  statusFilter: StatusFilter;
}

function EmptyState({ statusFilter }: EmptyStateProps) {
  const messages: Record<StatusFilter, { title: string; description: string }> = {
    all: {
      title: 'No episodes yet',
      description: 'Create a podcast and generate your first episode to get started.',
    },
    completed: {
      title: 'No completed episodes',
      description: 'Episodes will appear here once they finish generating.',
    },
    in_progress: {
      title: 'No episodes in progress',
      description: 'Generate a new episode to see it appear here.',
    },
    pending: {
      title: 'No pending episodes',
      description: 'Schedule an episode to see it in the pending state.',
    },
  };

  const { title, description } = messages[statusFilter];

  return (
    <div className="text-center py-16 space-y-4">
      <div className="w-16 h-16 rounded-full bg-muted/50 flex items-center justify-center mx-auto">
        <Disc3 className="w-8 h-8 text-muted-foreground" />
      </div>
      <div>
        <h3 className="text-lg font-semibold text-foreground">{title}</h3>
        <p className="text-muted-foreground mt-1">{description}</p>
      </div>
      <Button
        variant="outline"
        onClick={() => window.location.href = '/dashboard/podcasts'}
        className="mt-4"
      >
        Go to Podcasts
      </Button>
    </div>
  );
}

// Helper functions

function filterEpisodesByStatus(
  episodes: EpisodeWithPodcast[],
  filter: StatusFilter
): EpisodeWithPodcast[] {
  if (filter === 'all') return episodes;

  if (filter === 'in_progress') {
    // In progress statuses
    const inProgressStatuses: EpisodeStatus[] = [
      'generating_content',
      'generating_topics',
      'writing_script',
      'generating_audio',
      'processing_audio',
      'concatenating_audio',
    ];
    return episodes.filter((ep) => inProgressStatuses.includes(ep.status as EpisodeStatus));
  }

  return episodes.filter((ep) => ep.status === filter);
}

function getStatusColor(status: string | undefined): string {
  const colorMap: Record<string, string> = {
    pending: 'gray',
    generating_content: 'blue',
    generating_topics: 'blue',
    writing_script: 'blue',
    generating_audio: 'blue',
    processing_audio: 'blue',
    concatenating_audio: 'blue',
    completed: 'green',
    failed: 'red',
    cancelled: 'orange',
    archived: 'gray',
  };
  return colorMap[status || 'pending'] || 'gray';
}

function formatDate(dateString: string | null | undefined): string {
  if (!dateString) return '--';
  const date = new Date(dateString);
  return date.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: date.getFullYear() !== new Date().getFullYear() ? 'numeric' : undefined,
  });
}
