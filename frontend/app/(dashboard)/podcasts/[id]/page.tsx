/**
 * Podcast Detail Page (DD-F004 Phase 7)
 *
 * Redesigned with Spotify-inspired aesthetic.
 * Displays complete podcast information with actions.
 */

'use client';

import { useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import Link from 'next/link';
import { usePodcast, useTogglePodcastStatus, useDeletePodcast, useUpdatePodcast } from '@/lib/hooks/usePodcasts';
import { PodcastDetailHero } from '@/components/podcasts/PodcastDetailHero';
import { PodcastConfigurationDisplay } from '@/components/podcasts/PodcastConfigurationDisplay';
import { CastersDisplay } from '@/components/podcasts/CastersDisplay';
import { ContentAreasDisplay } from '@/components/podcasts/ContentAreasDisplay';
import { EpisodeStatistics } from '@/components/podcasts/EpisodeStatistics';
import { ConfirmationDialog } from '@/components/podcasts/ConfirmationDialog';
import { Button } from '@/components/ui/button';
import { ArrowLeft, AlertCircle, Podcast } from 'lucide-react';
import { Skeleton } from '@/components/ui/skeleton';
import { toast } from 'sonner';

export default function PodcastDetailPage() {
  const router = useRouter();
  const params = useParams();
  const podcastId = params?.id ? parseInt(params.id as string, 10) : undefined;

  const { data: podcast, isLoading, error } = usePodcast(podcastId);
  const toggleStatus = useTogglePodcastStatus(podcastId!);
  const updatePodcast = useUpdatePodcast(podcastId!);
  const deletePodcast = useDeletePodcast();

  const [showArchiveDialog, setShowArchiveDialog] = useState(false);
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);
  const [showToggleDialog, setShowToggleDialog] = useState(false);
  const [pendingActiveState, setPendingActiveState] = useState<boolean | null>(null);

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

  // Handle activate action (unarchive - no confirmation needed)
  const handleActivate = () => {
    toggleStatus.mutate({ status: 'active' });
  };

  // Handle toggle active/inactive (is_active field)
  const handleToggleActive = (isActive: boolean) => {
    // Show confirmation dialog for disabling (not for enabling)
    if (!isActive) {
      setPendingActiveState(isActive);
      setShowToggleDialog(true);
    } else {
      // Enable directly without confirmation
      confirmToggleActive(isActive);
    }
  };

  // Confirm toggle active status
  const confirmToggleActive = (isActive: boolean) => {
    updatePodcast.mutate(
      { isActive },
      {
        onSuccess: () => {
          setShowToggleDialog(false);
          setPendingActiveState(null);
          toast.success(
            isActive
              ? 'Podcast enabled - will generate episodes'
              : 'Podcast disabled - episode generation paused'
          );
        },
        onError: () => {
          setPendingActiveState(null);
        },
      }
    );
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
      <div data-testid="podcast-detail-skeleton" className="container-sonic py-8">
        {/* Back button skeleton */}
        <Skeleton className="h-10 w-40 mb-6" />

        {/* Hero skeleton */}
        <div className="rounded-2xl bg-secondary/20 p-8 md:p-12 mb-8">
          <div className="flex flex-col lg:flex-row gap-8">
            <Skeleton className="w-56 h-56 md:w-64 md:h-64 rounded-xl" />
            <div className="flex-1 space-y-4">
              <Skeleton className="h-6 w-20" />
              <Skeleton className="h-12 w-3/4" />
              <Skeleton className="h-6 w-full" />
              <div className="flex gap-4 mt-6">
                <Skeleton className="h-8 w-24" />
                <Skeleton className="h-8 w-24" />
                <Skeleton className="h-8 w-24" />
              </div>
              <div className="flex gap-3 mt-4">
                <Skeleton className="h-10 w-32" />
                <Skeleton className="h-10 w-28" />
                <Skeleton className="h-10 w-24" />
              </div>
            </div>
          </div>
        </div>

        {/* Content skeleton */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="space-y-6">
            <Skeleton className="h-64 w-full rounded-xl" />
            <Skeleton className="h-72 w-full rounded-xl" />
          </div>
          <div className="space-y-6">
            <Skeleton className="h-80 w-full rounded-xl" />
            <Skeleton className="h-64 w-full rounded-xl" />
          </div>
        </div>
      </div>
    );
  }

  // Error state
  if (error || !podcast) {
    return (
      <div className="container-sonic py-8">
        <div
          data-testid="error-message"
          className="flex flex-col items-center justify-center py-16 px-4 rounded-2xl bg-destructive/10 border border-destructive/20"
        >
          <div className="p-4 rounded-full bg-destructive/20 mb-6">
            <AlertCircle className="w-12 h-12 text-destructive" />
          </div>
          <h2 className="text-display-sm text-foreground mb-2">
            Podcast not found
          </h2>
          <p className="text-body-md text-muted-foreground mb-8 text-center max-w-md">
            The podcast you're looking for doesn't exist or you don't have permission to view it.
          </p>
          <Button
            data-testid="back-to-list-button"
            onClick={() => router.push('/dashboard/podcasts')}
            className="gap-2"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Podcasts
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div data-testid="podcast-detail-page" className="container-sonic py-8 animate-fade-in-up">
      {/* Back button */}
      <div className="mb-6">
        <Link href="/dashboard/podcasts">
          <Button variant="ghost" size="sm" className="gap-2 text-muted-foreground hover:text-foreground">
            <ArrowLeft className="w-4 h-4" />
            Back to Podcasts
          </Button>
        </Link>
      </div>

      {/* Hero Section */}
      <PodcastDetailHero
        podcast={podcast}
        onArchive={handleArchive}
        onActivate={handleActivate}
        onDelete={handleDelete}
        onToggleActive={handleToggleActive}
        isToggling={updatePodcast.isPending}
      />

      {/* Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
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

      {/* Toggle Active Confirmation Dialog */}
      <ConfirmationDialog
        open={showToggleDialog}
        onOpenChange={setShowToggleDialog}
        title="Disable Podcast"
        description="Are you sure you want to disable this podcast? Automatic episode generation will be paused. You can re-enable it at any time."
        confirmText="Disable"
        cancelText="Cancel"
        onConfirm={() => pendingActiveState !== null && confirmToggleActive(pendingActiveState)}
        onCancel={() => {
          setShowToggleDialog(false);
          setPendingActiveState(null);
        }}
        variant="default"
        isLoading={updatePodcast.isPending}
      />
    </div>
  );
}
