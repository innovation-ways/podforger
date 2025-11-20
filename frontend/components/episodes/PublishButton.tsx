/**
 * F025: PublishButton Component
 * Button to publish/unpublish episodes with tier-based access control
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

  // Publish mutation
  const publishMutation = useMutation({
    mutationFn: () => publishEpisode(episodeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['episode', episodeId] });
      queryClient.invalidateQueries({ queryKey: ['episodes'] });
      toast.success('Episode Published', {
        description: 'Your episode is now public and visible to all users.',
      });
      onPublishSuccess?.();
    },
    onError: (error: Error) => {
      // Check for tier restriction error
      const errorResponse = (error as any).response;
      if (errorResponse?.data?.error_code === 'TIER_RESTRICTION' ||
          errorResponse?.data?.detail?.error_code === 'TIER_RESTRICTION') {
        setShowUpgradePrompt(true);
        return;
      }

      toast.error('Publish Failed', {
        description: errorResponse?.data?.detail || 'Failed to publish episode.',
      });
    },
  });

  // Unpublish mutation
  const unpublishMutation = useMutation({
    mutationFn: () => unpublishEpisode(episodeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['episode', episodeId] });
      queryClient.invalidateQueries({ queryKey: ['episodes'] });
      toast.success('Episode Unpublished', {
        description: 'Your episode is now private.',
      });
      setShowUnpublishConfirm(false);
      onUnpublishSuccess?.();
    },
    onError: (error: Error) => {
      const errorResponse = (error as any).response;
      toast.error('Unpublish Failed', {
        description: errorResponse?.data?.detail || 'Failed to unpublish episode.',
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

  const isLoading = publishMutation.isPending || unpublishMutation.isPending;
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
