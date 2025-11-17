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
  const updatePodcast = useUpdatePodcast(podcastId); // Use podcastId prop instead of podcast.podcastId
  const router = useRouter();
  const pathname = usePathname();

  const handleSave = async (data: any) => {
    try {
      // Map form data to API format (F058 schema only accepts: title, description, episode_frequency, publication_schedule, content_area_ids)
      const updateData = {
        title: data.title,
        description: data.description,
        episodeFrequency: data.schedule.frequency,
        publicationSchedule: {
          dayOfWeek: data.schedule.dayOfWeek,
          timeOfDay: data.schedule.timeOfDay,
        },
        // Ensure content_area_ids are integers, not strings
        contentAreaIds: data.content_area_ids.map((id: any) => parseInt(id, 10)),
      };

      await updatePodcast.mutateAsync(updateData);
      // Don't close edit mode - let user stay in edit view after saving
      // setIsEditMode(false);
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
      {/* Fixed: Changed overflow-hidden to overflow-y-auto to enable scrolling */}
      <main className="flex-1 flex flex-col overflow-y-auto bg-white dark:bg-slate-900">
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
