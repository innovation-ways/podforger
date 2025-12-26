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
import { ConfirmationDialog } from './ConfirmationDialog';
import { useUpdatePodcast, useTogglePodcastStatus, useDeletePodcast } from '@/lib/hooks/usePodcasts';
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
  const [showArchiveDialog, setShowArchiveDialog] = useState(false);
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);
  const updatePodcast = useUpdatePodcast(podcastId);
  const toggleStatus = useTogglePodcastStatus(podcastId);
  const deletePodcast = useDeletePodcast();
  const router = useRouter();

  // Handle archive action - show confirmation dialog
  const handleArchive = () => {
    setShowArchiveDialog(true);
  };

  // Confirm archive
  const confirmArchive = () => {
    toggleStatus.mutate(
      { status: 'archived' },
      {
        onSuccess: () => {
          setShowArchiveDialog(false);
          setIsEditMode(false);
          // Navigate back to podcasts list after archiving
          router.push('/dashboard/podcasts');
        },
      }
    );
  };

  // Handle delete action - show confirmation dialog
  const handleDelete = () => {
    setShowDeleteDialog(true);
  };

  // Confirm delete
  const confirmDelete = () => {
    deletePodcast.mutate(podcastId, {
      onSuccess: () => {
        setShowDeleteDialog(false);
        setIsEditMode(false);
        // Navigation to podcasts list is handled by the hook
      },
    });
  };

  const handleSave = async (data: any) => {
    console.log('[PodcastDetailView] handleSave called with data:', JSON.stringify(data, null, 2));
    try {
      // Convert form segment_mix format to database format
      const convertSegmentMixToDbFormat = (formMix: any) => {
        if (!formMix?.segments) return null;

        const segments = formMix.segments;
        return {
          totalDurationMinutes: data.target_duration_minutes || formMix.totalTargetDuration || 30,
          segments: {
            intro: {
              included: segments.introSegment?.enabled ?? true,
              targetMinutes: segments.introSegment?.targetDuration ?? 2,
              estimatedMinutes: segments.introSegment?.targetDuration ?? 2,
            },
            news: {
              included: segments.newsSegment?.enabled ?? true,
              targetMinutes: segments.newsSegment?.targetDuration ?? 10,
              estimatedMinutes: segments.newsSegment?.targetDuration ?? 10,
            },
            topics: {
              included: segments.topicSegments?.[0]?.enabled ?? true,
              targetMinutes: segments.topicSegments?.[0]?.targetDuration ?? 15,
              estimatedMinutes: segments.topicSegments?.[0]?.targetDuration ?? 15,
            },
            outro: {
              included: segments.outroSegment?.enabled ?? true,
              targetMinutes: segments.outroSegment?.targetDuration ?? 1,
              estimatedMinutes: segments.outroSegment?.targetDuration ?? 1,
            },
          },
        };
      };

      // Map form data to API format
      const updateData: any = {
        title: data.title,
        description: data.description,
        descriptionLlm: data.description_llm,  // F095: AI generation instructions
        episodeFrequency: data.schedule.frequency,
        publicationSchedule: {
          day_of_week: data.schedule.day_of_week,
          time_of_day: data.schedule.time_of_day,
        },
        // Ensure content_area_ids are integers, not strings
        contentAreaIds: data.content_area_ids.map((id: any) => parseInt(id, 10)),
        // Include target duration and segment configuration
        targetDurationMinutes: data.target_duration_minutes,
        segmentMix: convertSegmentMixToDbFormat(data.segment_mix),
      };

      // Include caster IDs if they were modified
      if (data.host_caster_id !== undefined) {
        updateData.hostCasterId = data.host_caster_id;
      }
      if (data.guest_caster_ids !== undefined) {
        updateData.guestCasterIds = data.guest_caster_ids;
      }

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
            onArchive={handleArchive}
            onDelete={handleDelete}
            isArchiving={toggleStatus.isPending}
            isDeleting={deletePodcast.isPending}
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

      {/* Archive Confirmation Dialog */}
      <ConfirmationDialog
        open={showArchiveDialog}
        onOpenChange={setShowArchiveDialog}
        title="Archive Podcast"
        description="Are you sure you want to archive this podcast? It will no longer generate new episodes automatically, but you can reactivate it at any time from the Archived tab."
        confirmText="Archive"
        cancelText="Cancel"
        onConfirm={confirmArchive}
        onCancel={() => setShowArchiveDialog(false)}
        variant="default"
        isLoading={toggleStatus.isPending}
      />

      {/* Delete Confirmation Dialog */}
      <ConfirmationDialog
        open={showDeleteDialog}
        onOpenChange={setShowDeleteDialog}
        title="Delete Podcast"
        description="Are you sure you want to permanently delete this podcast? This action cannot be undone. All episodes and configurations will be removed."
        confirmText="Delete Permanently"
        cancelText="Cancel"
        onConfirm={confirmDelete}
        onCancel={() => setShowDeleteDialog(false)}
        variant="destructive"
        isLoading={deletePodcast.isPending}
      />
    </main>
  );
}
