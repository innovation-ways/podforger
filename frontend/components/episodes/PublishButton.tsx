/**
 * F025: PublishButton Component
 * F101: Episode-Driven Podcast Visibility
 * Button to publish/unpublish episodes with tier-based access control
 * and automatic podcast visibility management
 */

'use client';

import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Globe, Lock, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';
import { toast } from 'sonner';
import { publishEpisode, unpublishEpisode } from '@/lib/api/episodes';
import { useUserTier } from '@/lib/hooks/useUserTier';
import { UpgradePrompt } from './UpgradePrompt';
import type { EpisodePublishResponse } from '@/lib/types/episode';

/** Error response shape from API client */
interface ApiErrorResponse {
  response?: {
    data?: {
      error_code?: string;
      detail?: string | { error_code?: string };
    };
  };
}

interface PublishButtonProps {
  episodeId: number;
  isPublic: boolean;
  episodeStatus: string;
  disabled?: boolean;
  onPublishSuccess?: () => void;
  onUnpublishSuccess?: () => void;
  className?: string;
}

export function PublishButton({
  episodeId,
  isPublic,
  episodeStatus,
  disabled = false,
  onPublishSuccess,
  onUnpublishSuccess,
  className,
}: PublishButtonProps) {
  const [showUnpublishConfirm, setShowUnpublishConfirm] = useState(false);
  const [showUpgradePrompt, setShowUpgradePrompt] = useState(false);
  const queryClient = useQueryClient();
  const { tier, isPro } = useUserTier();

  /**
   * Invalidate relevant queries after publish/unpublish
   * F101: Also invalidate podcast queries when visibility changes
   */
  const invalidateQueries = (podcastVisibilityChanged: boolean) => {
    // Always invalidate episode queries
    queryClient.invalidateQueries({ queryKey: ['episode', episodeId] });
    queryClient.invalidateQueries({ queryKey: ['episodes'] });

    // F101: Invalidate podcast queries when visibility changed
    if (podcastVisibilityChanged) {
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });
      queryClient.invalidateQueries({ queryKey: ['podcast'] });
    }
  };

  /**
   * Handle successful publish response
   * F101: Show appropriate message based on visibility changes
   */
  const handlePublishSuccess = (response: EpisodePublishResponse) => {
    invalidateQueries(response.podcastVisibilityChanged);

    if (response.podcastVisibilityChanged) {
      // Podcast was made public along with the episode
      toast.success('Episode Published', {
        description: 'Both podcast and episode are now public. Podcast is now public and visible in the library.',
      });
    } else {
      toast.success('Episode Published', {
        description: 'Your episode is now public and visible to all users.',
      });
    }

    onPublishSuccess?.();
  };

  /**
   * Handle publish when podcast requires being made public
   * F101: Shows toast with action to make podcast public
   */
  const handleRequiresPodcastPublic = () => {
    toast.info('Podcast is Private', {
      description: 'Make podcast public to publish this episode.',
      action: {
        label: 'Make Public',
        onClick: () => {
          // Retry publish with makePodcastPublic: true
          publishWithPodcastPublicMutation.mutate();
        },
      },
      duration: 10000, // Give user time to click
    });
  };

  // Publish mutation (initial attempt)
  const publishMutation = useMutation({
    mutationFn: () => publishEpisode(episodeId),
    onSuccess: (response) => {
      // F101: Check if podcast needs to be made public
      if (response.requiresPodcastPublic) {
        handleRequiresPodcastPublic();
        return;
      }

      handlePublishSuccess(response);
    },
    onError: (error: Error) => {
      // Check for tier restriction error
      const apiError = error as Error & ApiErrorResponse;
      const errorResponse = apiError.response;
      const errorCode = errorResponse?.data?.error_code;
      const detailErrorCode = typeof errorResponse?.data?.detail === 'object'
        ? errorResponse?.data?.detail?.error_code
        : undefined;

      if (errorCode === 'TIER_RESTRICTION' || detailErrorCode === 'TIER_RESTRICTION') {
        setShowUpgradePrompt(true);
        return;
      }

      const errorMessage = typeof errorResponse?.data?.detail === 'string'
        ? errorResponse.data.detail
        : 'Failed to publish episode.';
      toast.error('Publish Failed', {
        description: errorMessage,
      });
    },
  });

  // F101: Publish with makePodcastPublic option
  const publishWithPodcastPublicMutation = useMutation({
    mutationFn: () => publishEpisode(episodeId, { makePodcastPublic: true }),
    onSuccess: handlePublishSuccess,
    onError: (error: Error) => {
      const apiError = error as Error & ApiErrorResponse;
      const errorMessage = typeof apiError.response?.data?.detail === 'string'
        ? apiError.response.data.detail
        : 'Failed to publish episode and podcast.';
      toast.error('Publish Failed', {
        description: errorMessage,
      });
    },
  });

  /**
   * Handle successful unpublish response
   * F101: Show appropriate message if podcast became private
   */
  const handleUnpublishSuccess = (response: EpisodePublishResponse) => {
    invalidateQueries(response.podcastVisibilityChanged);

    if (response.podcastVisibilityChanged && !response.podcastIsPublic) {
      // Podcast became private (no more public episodes)
      toast.success('Episode Unpublished', {
        description: 'Podcast is now private (no public episodes remaining).',
      });
    } else {
      toast.success('Episode Unpublished', {
        description: 'Your episode is now private.',
      });
    }

    setShowUnpublishConfirm(false);
    onUnpublishSuccess?.();
  };

  // Unpublish mutation
  const unpublishMutation = useMutation({
    mutationFn: () => unpublishEpisode(episodeId),
    onSuccess: handleUnpublishSuccess,
    onError: (error: Error) => {
      const apiError = error as Error & ApiErrorResponse;
      const errorMessage = typeof apiError.response?.data?.detail === 'string'
        ? apiError.response.data.detail
        : 'Failed to unpublish episode.';
      toast.error('Unpublish Failed', {
        description: errorMessage,
      });
      setShowUnpublishConfirm(false);
    },
  });

  const handlePublishClick = () => {
    if (!isPro) {
      setShowUpgradePrompt(true);
      return;
    }
    publishMutation.mutate();
  };

  const handleUnpublishClick = () => {
    setShowUnpublishConfirm(true);
  };

  const handleConfirmUnpublish = () => {
    unpublishMutation.mutate();
  };

  const isLoading = publishMutation.isPending || unpublishMutation.isPending || publishWithPodcastPublicMutation.isPending;
  const isDisabled = disabled || episodeStatus !== 'completed' || isLoading;
  const disabledReason =
    episodeStatus !== 'completed'
      ? 'Only available for completed episodes'
      : disabled
      ? 'Currently unavailable'
      : undefined;

  return (
    <>
      <Button
        onClick={isPublic ? handleUnpublishClick : handlePublishClick}
        disabled={isDisabled}
        variant={isPublic ? 'outline' : 'default'}
        className={className}
        aria-label={isPublic ? 'Unpublish episode' : 'Publish episode'}
        title={isDisabled ? disabledReason : undefined}
      >
        {isLoading ? (
          <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
        ) : isPublic ? (
          <Lock className="mr-2 h-4 w-4" aria-hidden="true" />
        ) : (
          <Globe className="mr-2 h-4 w-4" aria-hidden="true" />
        )}
        {isPublic ? 'Unpublish Episode' : 'Publish Episode'}
      </Button>

      {/* Unpublish Confirmation Dialog */}
      <AlertDialog open={showUnpublishConfirm} onOpenChange={setShowUnpublishConfirm}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Unpublish Episode</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to unpublish this episode? It will no longer be accessible to other users.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleConfirmUnpublish} className="bg-destructive hover:bg-destructive/90">
              Unpublish
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Upgrade Prompt */}
      <UpgradePrompt
        open={showUpgradePrompt}
        onOpenChange={setShowUpgradePrompt}
        feature="public episode publishing"
        currentTier={tier}
      />
    </>
  );
}
