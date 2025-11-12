/**
 * PodcastDetailView Component (F058)
 *
 * Main container for podcast detail view
 * Shows podcast header and episodes list
 */

'use client';

import { useState } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { PodcastHeader } from './PodcastHeader';
import { EpisodesList } from './EpisodesList';
import { PodcastEditForm } from './PodcastEditForm';
import { EpisodeDetailDrawer } from '@/components/episodes/EpisodeDetailDrawer';
import { useUpdatePodcast } from '@/lib/hooks/usePodcasts';
import type { Podcast } from '@/lib/types/wizard';
import type { EpisodeListItem } from '@/lib/types/episode';

interface PodcastDetailViewProps {
  podcast: Podcast;
  episodes: EpisodeListItem[];
  isLoadingEpisodes: boolean;
  podcastId: number;
}

export function PodcastDetailView({
  podcast,
  episodes,
  isLoadingEpisodes,
  podcastId,
}: PodcastDetailViewProps) {
  const [isEditMode, setIsEditMode] = useState(false);
  const [selectedEpisodeId, setSelectedEpisodeId] = useState<number | null>(null);
  const updatePodcast = useUpdatePodcast(podcast.podcastId);
  const router = useRouter();
  const pathname = usePathname();

  const handleSave = async (data: any) => {
    try {
      // Map form data to API format
      const updateData = {
        title: data.title,
        description: data.description,
        episodeFrequency: data.schedule.frequency,
        publicationSchedule: {
          dayOfWeek: data.schedule.day_of_week,
          timeOfDay: data.schedule.time_of_day,
        },
        hostId: data.caster_ids[0], // First caster is host
        guestIds: data.caster_ids.slice(1), // Rest are guests
        contentAreaIds: data.content_area_ids,
        coverImageUrl: data.coverImageUrl, // Include updated cover image
      };

      await updatePodcast.mutateAsync(updateData);
      setIsEditMode(false);
    } catch (error) {
      console.error('Failed to save podcast:', error);
      // Error toast is handled by the mutation hook
    }
  };

  const handleCancel = () => {
    setIsEditMode(false);
  };

  const handleEpisodeClick = (episodeId: number) => {
    setSelectedEpisodeId(episodeId);
    // Optionally update URL for bookmarking
    router.push(`/dashboard/podcasts/${podcastId}?episode=${episodeId}`);
  };

  const handleCloseDrawer = () => {
    setSelectedEpisodeId(null);
    router.push(`/dashboard/podcasts/${podcastId}`);
  };

  return (
    <>
      <main className="flex-1 flex flex-col overflow-hidden bg-white dark:bg-slate-900">
        {/* Podcast Header */}
        <PodcastHeader
          podcast={podcast}
          isEditMode={isEditMode}
          onToggleEdit={() => setIsEditMode(!isEditMode)}
        />

        {/* Edit Form (shown when edit mode is active) */}
        {isEditMode && (
          <PodcastEditForm
            podcast={podcast}
            onSave={handleSave}
            onCancel={handleCancel}
          />
        )}

        {/* Episodes List */}
        <EpisodesList
          podcastId={podcast.podcastId}
          episodes={episodes}
          isLoading={isLoadingEpisodes}
          onEpisodeClick={handleEpisodeClick}
        />
      </main>

      {/* Episode Detail Drawer */}
      {selectedEpisodeId && (
        <EpisodeDetailDrawer
          episodeId={selectedEpisodeId}
          podcastId={podcastId}
          onClose={handleCloseDrawer}
        />
      )}
    </>
  );
}
