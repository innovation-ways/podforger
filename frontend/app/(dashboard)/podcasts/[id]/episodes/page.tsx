/**
 * Episodes List Page
 * Displays all episodes for a podcast with Spotify-inspired design
 */

'use client';

import { useState, useEffect, useCallback } from 'react';
import { useParams, useSearchParams, useRouter } from 'next/navigation';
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
import { InlineAudioPlayer } from '@/components/episodes/InlineAudioPlayer';
import { EpisodeStatusBadge } from '@/components/episodes/EpisodeStatusBadge';
import {
  ArrowLeft,
  Plus,
  Play,
  Clock,
  Calendar,
  FileAudio,
  AlertCircle,
  ChevronRight,
  Music,
} from 'lucide-react';
import type { EpisodeStatus, EpisodeListItem } from '@/lib/types/episode';
import { formatDuration } from '@/lib/types/episode';

const DEFAULT_PODCAST_COVER = '/assets/default_podcast_logo.png';

export default function EpisodesPage() {
  const params = useParams();
  const searchParams = useSearchParams();
  const router = useRouter();
  const podcastId = Number(params.id);

  // Fetch podcast data for title and cover
  const { data: podcast, isLoading: isPodcastLoading } = usePodcast(podcastId);

  // Initialize state from URL params or defaults
  const [selectedStatus, setSelectedStatus] = useState<EpisodeStatus | 'all'>(
    (searchParams.get('status') as EpisodeStatus | 'all') || 'all'
  );
  const [selectedSort, setSelectedSort] = useState<'date_desc' | 'date_asc'>(
    (searchParams.get('sort') as 'date_desc' | 'date_asc') || 'date_desc'
  );
  const [activePlayerEpisodeId, setActivePlayerEpisodeId] = useState<number | null>(
    searchParams.get('playing') ? Number(searchParams.get('playing')) : null
  );

  // Fetch episodes with filters
  const {
    data: episodes,
    isLoading: isEpisodesLoading,
    error,
  } = useEpisodes(podcastId, {
    status: selectedStatus,
    sortBy: selectedSort,
  });

  // Sync state changes to URL
  const updateURL = useCallback(
    (newStatus: EpisodeStatus | 'all', newSort: 'date_desc' | 'date_asc', playingId: number | null) => {
      const params = new URLSearchParams();

      if (newStatus !== 'all') {
        params.set('status', newStatus);
      }

      if (newSort !== 'date_desc') {
        params.set('sort', newSort);
      }

      if (playingId) {
        params.set('playing', String(playingId));
      }

      const queryString = params.toString();
      const newURL = queryString ? `?${queryString}` : window.location.pathname;
      router.replace(newURL, { scroll: false });
    },
    [router]
  );

  // Update URL when filters change
  useEffect(() => {
    updateURL(selectedStatus, selectedSort, activePlayerEpisodeId);
  }, [selectedStatus, selectedSort, activePlayerEpisodeId, updateURL]);

  // Handle play button click
  const handlePlayClick = (episodeId: number) => {
    setActivePlayerEpisodeId(episodeId);
  };

  // Handle player close
  const handlePlayerClose = () => {
    setActivePlayerEpisodeId(null);
  };

  // Get active episode for player
  const activeEpisode = episodes?.find((ep) => ep.episodeId === activePlayerEpisodeId);

  const isLoading = isPodcastLoading || isEpisodesLoading;

  // Loading state with Spotify-style skeleton
  if (isLoading) {
    return (
      <div className="container-sonic py-8 animate-fade-in-up">
        {/* Back button skeleton */}
        <Skeleton className="h-10 w-40 mb-6" />

        {/* Hero skeleton */}
        <div className="rounded-2xl bg-secondary/20 p-6 md:p-8 mb-8">
          <div className="flex items-center gap-6">
            <Skeleton className="w-32 h-32 rounded-xl" />
            <div className="flex-1 space-y-3">
              <Skeleton className="h-4 w-20" />
              <Skeleton className="h-10 w-64" />
              <Skeleton className="h-5 w-48" />
            </div>
          </div>
        </div>

        {/* Filters skeleton */}
        <div className="flex gap-4 mb-6">
          <Skeleton className="h-10 w-40" />
          <Skeleton className="h-10 w-40" />
        </div>

        {/* Episodes skeleton */}
        <div className="space-y-3">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-24 w-full rounded-xl" />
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

  const episodeList = episodes || [];
  const completedCount = episodeList.filter((e) => e.status === 'completed').length;
  const podcastTitle = podcast?.title || 'Podcast';
  const podcastCover = podcast?.coverImageUrl || DEFAULT_PODCAST_COVER;

  return (
    <div className="container-sonic py-8 animate-fade-in-up">
      {/* Back button */}
      <div className="mb-6">
        <Link href={`/podcasts/${podcastId}`}>
          <Button variant="ghost" size="sm" className="gap-2 text-muted-foreground hover:text-foreground">
            <ArrowLeft className="w-4 h-4" />
            Back to Podcast
          </Button>
        </Link>
      </div>

      {/* Hero Section */}
      <div className="relative overflow-hidden rounded-2xl mb-8">
        {/* Gradient Background */}
        <div className="absolute inset-0 bg-gradient-to-b from-primary/20 via-background/80 to-background" />

        {/* Content */}
        <div className="relative z-10 p-6 md:p-8">
          <div className="flex items-center gap-6">
            {/* Podcast Cover */}
            <div className="relative w-32 h-32 md:w-40 md:h-40 rounded-xl overflow-hidden shadow-2xl flex-shrink-0">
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
                  {episodeList.length} episode{episodeList.length !== 1 ? 's' : ''}
                </span>
                <span className="flex items-center gap-1.5">
                  <FileAudio className="w-4 h-4" />
                  {completedCount} completed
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
      <div className="flex flex-wrap items-center gap-4 mb-6">
        <Select
          value={selectedStatus}
          onValueChange={(value) => setSelectedStatus(value as EpisodeStatus | 'all')}
        >
          <SelectTrigger className="w-[180px]">
            <SelectValue placeholder="Filter by status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Episodes</SelectItem>
            <SelectItem value="completed">Completed</SelectItem>
            <SelectItem value="generating">Generating</SelectItem>
            <SelectItem value="pending">Pending</SelectItem>
            <SelectItem value="failed">Failed</SelectItem>
          </SelectContent>
        </Select>

        <Select
          value={selectedSort}
          onValueChange={(value) => setSelectedSort(value as 'date_desc' | 'date_asc')}
        >
          <SelectTrigger className="w-[180px]">
            <SelectValue placeholder="Sort by" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="date_desc">Newest First</SelectItem>
            <SelectItem value="date_asc">Oldest First</SelectItem>
          </SelectContent>
        </Select>

        {selectedStatus !== 'all' && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setSelectedStatus('all')}
            className="text-muted-foreground"
          >
            Clear filter
          </Button>
        )}
      </div>

      {/* Inline Audio Player */}
      {activeEpisode && (activeEpisode as EpisodeListItem & { audioFilePath?: string }).audioFilePath && (
        <InlineAudioPlayer
          episodeTitle={activeEpisode.title || ''}
          audioUrl={(activeEpisode as EpisodeListItem & { audioFilePath?: string }).audioFilePath!}
          onClose={handlePlayerClose}
          isVisible={Boolean(activePlayerEpisodeId)}
        />
      )}

      {/* Episodes List */}
      {episodeList.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 px-4 rounded-2xl bg-secondary/30 border border-border">
          <div className="p-4 rounded-full bg-primary/10 mb-4">
            <FileAudio className="w-12 h-12 text-primary" />
          </div>
          <h3 className="text-display-sm text-foreground mb-2">No episodes yet</h3>
          <p className="text-body-md text-muted-foreground mb-6 text-center max-w-md">
            {selectedStatus !== 'all'
              ? `No episodes found with status "${selectedStatus}"`
              : 'Generate your first episode to get started'}
          </p>
          {selectedStatus !== 'all' ? (
            <Button variant="outline" onClick={() => setSelectedStatus('all')}>
              Clear filter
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
          {episodeList.map((episode, index) => (
            <EpisodeRow
              key={episode.episodeId}
              episode={episode}
              index={index + 1}
              podcastId={podcastId}
              onPlayClick={() => handlePlayClick(episode.episodeId!)}
              isPlaying={activePlayerEpisodeId === episode.episodeId}
            />
          ))}
        </div>
      )}
    </div>
  );
}

// Spotify-style episode row component
interface EpisodeRowProps {
  episode: EpisodeListItem;
  index: number;
  podcastId: number;
  onPlayClick: () => void;
  isPlaying: boolean;
}

function EpisodeRow({ episode, index, podcastId, onPlayClick, isPlaying }: EpisodeRowProps) {
  const ep = episode as EpisodeListItem & {
    audioFilePath?: string;
    thumbnailUrl?: string;
    publishedDate?: string;
    episodeNumber?: number;
  };
  const hasAudio = Boolean(ep.audioFilePath);

  return (
    <div
      className={`group flex items-center gap-4 p-4 rounded-xl transition-colors hover:bg-secondary/50 ${
        isPlaying ? 'bg-primary/10' : ''
      }`}
    >
      {/* Episode Number / Play Button */}
      <div className="w-10 flex items-center justify-center">
        {hasAudio ? (
          <button
            onClick={onPlayClick}
            className="w-10 h-10 rounded-full bg-primary flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity shadow-lg hover:scale-105"
            aria-label="Play episode"
          >
            <Play className="w-4 h-4 text-primary-foreground ml-0.5" />
          </button>
        ) : (
          <span className="text-body-sm text-muted-foreground group-hover:hidden">
            {ep.episodeNumber || index}
          </span>
        )}
        {hasAudio && (
          <span className="text-body-sm text-muted-foreground group-hover:hidden">
            {ep.episodeNumber || index}
          </span>
        )}
      </div>

      {/* Thumbnail */}
      <div className="w-12 h-12 rounded-lg overflow-hidden bg-secondary flex-shrink-0">
        {ep.thumbnailUrl ? (
          <Image
            src={ep.thumbnailUrl}
            alt={episode.title || ''}
            width={48}
            height={48}
            className="object-cover w-full h-full"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center bg-secondary">
            <FileAudio className="w-5 h-5 text-muted-foreground" />
          </div>
        )}
      </div>

      {/* Title and Info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <Link
            href={`/podcasts/${podcastId}/episodes/${episode.episodeId}`}
            className="text-body-md font-medium text-foreground truncate hover:text-primary transition-colors"
          >
            {episode.title || `Episode ${ep.episodeNumber || index}`}
          </Link>
          <EpisodeStatusBadge status={(episode.status || 'pending') as EpisodeStatus} />
        </div>
        <div className="flex items-center gap-3 text-body-sm text-muted-foreground">
          {ep.publishedDate && (
            <span className="flex items-center gap-1">
              <Calendar className="w-3.5 h-3.5" />
              {new Date(ep.publishedDate).toLocaleDateString('en-US', {
                month: 'short',
                day: 'numeric',
                year: 'numeric',
              })}
            </span>
          )}
          {episode.audioDurationSeconds && (
            <span className="flex items-center gap-1">
              <Clock className="w-3.5 h-3.5" />
              {formatDuration(episode.audioDurationSeconds)}
            </span>
          )}
        </div>
      </div>

      {/* View Details */}
      <Link href={`/podcasts/${podcastId}/episodes/${episode.episodeId}`}>
        <Button
          variant="ghost"
          size="sm"
          className="opacity-0 group-hover:opacity-100 transition-opacity"
        >
          <ChevronRight className="w-4 h-4" />
        </Button>
      </Link>
    </div>
  );
}
