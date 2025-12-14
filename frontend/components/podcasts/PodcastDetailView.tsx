/**
 * PodcastDetailView Component (F058)
 *
 * Main container for podcast detail view
 * Shows podcast header and episodes list
 */

'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { PodcastHeader } from './PodcastHeader';
import { EpisodesList } from './EpisodesList';
import { PodcastEditForm } from './PodcastEditForm';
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
  const updatePodcast = useUpdatePodcast(podcastId); // Use podcastId prop instead of podcast.podcastId
  const router = useRouter();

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
    // Navigate directly to the modern episode detail page with from=podcast
    // so the back button returns to the podcast detail page
    router.push(`/podcasts/${podcastId}/episodes/${episodeId}?from=podcast`);
  };

  return (
    <main className="flex-1 flex flex-col overflow-hidden bg-background">
      {/* Podcast Header */}
      <PodcastHeader
        podcast={podcast}
        isEditMode={isEditMode}
        onToggleEdit={() => setIsEditMode(!isEditMode)}
      />

      {/* Conditional Content: Edit Form OR Episodes List */}
      {isEditMode ? (
        <div className="flex-1 overflow-y-auto p-6">
          <PodcastEditForm
            podcast={podcast}
            onSave={handleSave}
            onCancel={handleCancel}
          />
        </div>
      ) : (
        <EpisodesList
          podcastId={podcast.podcastId}
          episodes={episodes}
          isLoading={isLoadingEpisodes}
          onEpisodeClick={handleEpisodeClick}
        />
      )}
    </main>
  );
}
