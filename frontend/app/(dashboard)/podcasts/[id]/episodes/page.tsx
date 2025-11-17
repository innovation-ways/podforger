/**
 * Episodes List Page
 * Displays all episodes for a podcast with filtering and sorting
 */

'use client';

import { useState, useEffect, useCallback } from 'react';
import { useParams, useSearchParams, useRouter } from 'next/navigation';
import { useMockEpisodes } from '@/lib/mock-data/episodes';
import { EpisodeListHeader } from '@/components/episodes/EpisodeListHeader';
import { EpisodeListFilters } from '@/components/episodes/EpisodeListFilters';
import { EpisodeCard } from '@/components/episodes/EpisodeCard';
import { InlineAudioPlayer } from '@/components/episodes/InlineAudioPlayer';
import { EpisodesEmptyState } from '@/components/episodes/EpisodesEmptyState';
import type { EpisodeStatus } from '@/lib/types/episode';

export default function EpisodesPage() {
  const params = useParams();
  const searchParams = useSearchParams();
  const router = useRouter();
  const podcastId = Number(params.id);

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

  // Fetch episodes with filters
  // Special case: podcast 999 has no episodes (for testing empty state)
  const { data: episodes, isLoading, error } = podcastId === 999
    ? { data: [], isLoading: false, error: null }
    : useMockEpisodes(podcastId, {
        status: selectedStatus,
        sortBy: selectedSort,
      });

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

  // Mock podcast data (in real app, fetch from API)
  const podcastTitle = 'Tech News Daily';

  // Loading state
  if (isLoading) {
    return (
      <div className="container py-8">
        <div className="animate-pulse">
          <div className="h-12 bg-muted rounded w-1/3 mb-4" />
          <div className="h-8 bg-muted rounded w-1/2 mb-8" />
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-32 bg-muted rounded" />
            ))}
          </div>
        </div>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="container py-8">
        <div className="bg-destructive/10 text-destructive rounded-lg p-6">
          <p className="font-semibold">Error loading episodes</p>
          <p className="text-sm mt-1">{String(error)}</p>
        </div>
      </div>
    );
  }

  // Empty state
  if (!episodes || episodes.length === 0) {
    return (
      <div className="container py-8">
        <EpisodeListHeader podcastTitle={podcastTitle} podcastId={podcastId} />
        <EpisodesEmptyState podcastId={podcastId} />
      </div>
    );
  }

  return (
    <div className="container py-8">
      {/* Header */}
      <EpisodeListHeader podcastTitle={podcastTitle} podcastId={podcastId} />

      {/* Filters */}
      <EpisodeListFilters
        selectedStatus={selectedStatus}
        onStatusChange={setSelectedStatus}
        selectedSort={selectedSort}
        onSortChange={setSelectedSort}
      />

      {/* Inline Audio Player */}
      {activeEpisode && activeEpisode.audioFilePath && (
        <InlineAudioPlayer
          episodeTitle={activeEpisode.title || ''}
          audioUrl={activeEpisode.audioFilePath}
          onClose={handlePlayerClose}
          isVisible={Boolean(activePlayerEpisodeId)}
        />
      )}

      {/* Episodes List */}
      <div className="space-y-4">
        {episodes.map((episode) => (
          <EpisodeCard
            key={episode.episodeId}
            episode={episode}
            podcastId={podcastId}
            onPlayClick={() => handlePlayClick(episode.episodeId!)}

          />
        ))}
      </div>

      {/* No results state */}
      {episodes.length === 0 && selectedStatus !== 'all' && (
        <div className="text-center py-12">
          <p className="text-muted-foreground">
            No episodes found with status "{selectedStatus}"
          </p>
          <button
            onClick={() => setSelectedStatus('all')}
            className="text-primary underline mt-2"
          >
            Clear filters
          </button>
        </div>
      )}
    </div>
  );
}
