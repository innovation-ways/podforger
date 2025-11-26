/**
 * Podcast Detail Page (DD-F004 Phase 7)
 * Displays complete podcast information with actions
 */

'use client';

import { useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import Link from 'next/link';
import { usePodcast, useTogglePodcastStatus, useDeletePodcast } from '@/lib/hooks/usePodcasts';
import { PodcastDetailHeader } from '@/components/podcasts/PodcastDetailHeader';
import { PodcastConfigurationDisplay } from '@/components/podcasts/PodcastConfigurationDisplay';
import { CastersDisplay } from '@/components/podcasts/CastersDisplay';
import { ContentAreasDisplay } from '@/components/podcasts/ContentAreasDisplay';
import { EpisodeStatistics } from '@/components/podcasts/EpisodeStatistics';
import { ConfirmationDialog } from '@/components/podcasts/ConfirmationDialog';
import { Button } from '@/components/ui/button';
import { ArrowLeft, AlertCircle } from 'lucide-react';
import { Skeleton } from '@/components/ui/skeleton';

export default function PodcastDetailPage() {
  const router = useRouter();
  const params = useParams();
  const podcastId = params?.id ? parseInt(params.id as string, 10) : undefined;

  const { data: podcast, isLoading, error } = usePodcast(podcastId);
  const toggleStatus = useTogglePodcastStatus(podcastId!);
  const deletePodcast = useDeletePodcast();

  const [showArchiveDialog, setShowArchiveDialog] = useState(false);
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);

  // Handle archive action
  const handleArchive = () => {
    setShowArchiveDialog(true);
  };

  const confirmArchive = () => {
    toggleStatus.mutate(
      { status: 'archived' },
      {
        onSuccess: () => {
          setShowArchiveDialog(false);
        },
      }
    );
  };

  // Handle activate action (no confirmation needed)
  const handleActivate = () => {
    toggleStatus.mutate({ status: 'active' });
  };

  // Handle delete action
  const handleDelete = () => {
    setShowDeleteDialog(true);
  };

  const confirmDelete = () => {
    if (!podcastId) return;

    deletePodcast.mutate(podcastId, {
      onSuccess: () => {
        setShowDeleteDialog(false);
        router.push('/dashboard/podcasts');
      },
    });
  };

  // Loading state
  if (isLoading) {
    return (
      <div data-testid="podcast-detail-skeleton" className="container mx-auto py-8 px-4">
        <Skeleton className="h-8 w-48 mb-6" />
        <Skeleton className="h-64 w-full mb-6" />
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Skeleton className="h-96 w-full" />
          <Skeleton className="h-96 w-full" />
        </div>
      </div>
    );
  }

  // Error state
  if (error || !podcast) {
    return (
      <div className="container mx-auto py-8 px-4">
        <div
          data-testid="error-message"
          className="flex flex-col items-center justify-center py-12 px-4 bg-red-50 dark:bg-red-900/20 rounded-lg"
        >
          <AlertCircle className="w-16 h-16 text-red-600 dark:text-red-400 mb-4" />
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
            Podcast not found
          </h2>
          <p className="text-gray-600 dark:text-gray-300 mb-6 text-center">
            The podcast you're looking for doesn't exist or you don't have permission to view it.
          </p>
          <Button
            data-testid="back-to-list-button"
            onClick={() => router.push('/dashboard/podcasts')}
            variant="default"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to Podcasts
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div data-testid="podcast-detail-page" className="container mx-auto py-8 px-4">
      {/* Back button */}
      <div className="mb-6">
        <Link href="/dashboard/podcasts">
          <Button variant="ghost" size="sm">
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to Podcasts
          </Button>
        </Link>
      </div>

      {/* Header */}
      <PodcastDetailHeader
        podcast={podcast}
        onArchive={handleArchive}
        onActivate={handleActivate}
        onDelete={handleDelete}
      />

      {/* Content Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Left Column */}
        <div className="space-y-6">
          <EpisodeStatistics podcast={podcast} />
          <PodcastConfigurationDisplay podcast={podcast} />
        </div>

        {/* Right Column */}
        <div className="space-y-6">
          <CastersDisplay podcast={podcast} />
          <ContentAreasDisplay podcast={podcast} />
        </div>
      </div>

      {/* Archive Confirmation Dialog */}
      <ConfirmationDialog
        open={showArchiveDialog}
        onOpenChange={setShowArchiveDialog}
        title="Archive Podcast"
        description="Are you sure you want to archive this podcast? It will no longer generate new episodes automatically, but you can reactivate it at any time."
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
        description="Are you sure you want to permanently delete this podcast? This action cannot be undone. All episodes and configurations will be lost."
        confirmText="Delete Permanently"
        cancelText="Cancel"
        onConfirm={confirmDelete}
        onCancel={() => setShowDeleteDialog(false)}
        variant="destructive"
        isLoading={deletePodcast.isPending}
      />
    </div>
  );
}
