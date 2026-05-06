/**
 * Episode Generation Floating Card
 *
 * F107: Manual Episode Generation Progress Feedback
 *
 * A floating UI component that shows real-time progress during manual
 * episode generation. Persists across page navigation within the dashboard.
 *
 * Features:
 * - Real-time progress updates via polling
 * - Minimize/expand toggle
 * - Auto-dismiss after completion
 * - Keyboard accessible (Escape to dismiss)
 */

'use client';

import { useState, useEffect, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import {
  X,
  Minus,
  Maximize2,
  Loader2,
  CheckCircle,
  XCircle,
  Radio,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { cn } from '@/lib/utils';
import { useEpisodeGeneration } from '@/lib/contexts/EpisodeGenerationContext';
import { useEpisodeStatus, useRetryEpisode } from '@/lib/hooks/useEpisodes';
import { formatEpisodeStatus, isEpisodeInProgress } from '@/lib/types/episode';
import type { EpisodeStatus } from '@/lib/types/episode';

// ============================================================================
// Constants
// ============================================================================

const AUTO_DISMISS_DELAY = 10000; // 10 seconds

/**
 * Status to progress percentage mapping
 * Reused from EpisodeGenerationProgress.tsx
 */
const STATUS_PROGRESS: Record<string, number> = {
  pending: 0,
  generating_content: 15,
  generating_topics: 30,
  writing_script: 50,
  generating_audio: 70,
  processing_audio: 85,
  concatenating_audio: 95,
  completed: 100,
  failed: 0,
};

// ============================================================================
// Component
// ============================================================================

export function EpisodeGenerationFloatingCard() {
  const router = useRouter();
  const { activeGeneration, stopTracking, isTracking } = useEpisodeGeneration();
  const [isMinimized, setIsMinimized] = useState(false);
  const [autoDismissTimer, setAutoDismissTimer] = useState<NodeJS.Timeout | null>(null);

  // Fetch episode status when tracking
  const { data: statusData } = useEpisodeStatus(
    isTracking ? activeGeneration?.episodeId : undefined
  );

  // Retry mutation
  const { mutate: retryEpisode, isPending: isRetrying } = useRetryEpisode();

  // Current status
  const currentStatus = (statusData?.status as EpisodeStatus) || 'pending';
  const isInProgress = isEpisodeInProgress(currentStatus);
  const isCompleted = currentStatus === 'completed';
  const isFailed = currentStatus === 'failed';

  // Progress percentage
  const progressPercent = STATUS_PROGRESS[currentStatus] || 0;

  // Handle dismiss
  const handleDismiss = useCallback(() => {
    if (autoDismissTimer) {
      clearTimeout(autoDismissTimer);
      setAutoDismissTimer(null);
    }
    stopTracking();
  }, [autoDismissTimer, stopTracking]);

  // Handle view episode
  const handleViewEpisode = useCallback(() => {
    if (activeGeneration) {
      router.push(
        `/podcasts/${activeGeneration.podcastId}/episodes/${activeGeneration.episodeId}`
      );
      handleDismiss();
    }
  }, [activeGeneration, router, handleDismiss]);

  // Handle retry
  const handleRetry = useCallback(() => {
    if (activeGeneration) {
      retryEpisode(activeGeneration.episodeId);
    }
  }, [activeGeneration, retryEpisode]);

  // Handle minimize toggle
  const handleToggleMinimize = useCallback(() => {
    setIsMinimized((prev) => !prev);
  }, []);

  // Handle Escape key
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && isTracking) {
        handleDismiss();
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [isTracking, handleDismiss]);

  // Auto-dismiss on completion
  useEffect(() => {
    if (isCompleted && !autoDismissTimer) {
      const timer = setTimeout(() => {
        stopTracking();
      }, AUTO_DISMISS_DELAY);
      setAutoDismissTimer(timer);
    }

    return () => {
      if (autoDismissTimer) {
        clearTimeout(autoDismissTimer);
      }
    };
  }, [isCompleted, autoDismissTimer, stopTracking]);

  // Don't render if not tracking
  if (!isTracking || !activeGeneration) {
    return null;
  }

  return (
    <div
      data-testid="episode-generation-floating-card"
      role="status"
      aria-live="polite"
      className={cn(
        'fixed bottom-6 right-6 z-50',
        'w-80 max-w-[calc(100vw-2rem)]',
        'bg-card border border-border rounded-lg shadow-lg',
        'transition-all duration-300 ease-out',
        'animate-in slide-in-from-right-full fade-in'
      )}
    >
      {/* Header */}
      <div className="flex items-center justify-between p-3 border-b border-border">
        <div className="flex items-center gap-2 min-w-0">
          <Radio className="h-4 w-4 text-primary flex-shrink-0" />
          <span className="font-medium text-sm truncate">
            {activeGeneration.podcastName}
          </span>
        </div>
        <div className="flex items-center gap-1 flex-shrink-0">
          <Button
            variant="ghost"
            size="icon"
            className="h-7 w-7"
            onClick={handleToggleMinimize}
            aria-label={isMinimized ? 'Expand' : 'Minimize'}
            data-testid="minimize-button"
          >
            {isMinimized ? (
              <Maximize2 className="h-3.5 w-3.5" />
            ) : (
              <Minus className="h-3.5 w-3.5" />
            )}
          </Button>
          <Button
            variant="ghost"
            size="icon"
            className="h-7 w-7"
            onClick={handleDismiss}
            aria-label="Dismiss"
            data-testid="dismiss-button"
          >
            <X className="h-3.5 w-3.5" />
          </Button>
        </div>
      </div>

      {/* Content (collapsible) */}
      {!isMinimized && (
        <div className="p-3 space-y-3" data-testid="card-content">
          <p className="text-xs text-muted-foreground">
            Episode #{activeGeneration.episodeNumber}
          </p>

          {/* Generating State */}
          {isInProgress && (
            <>
              <div className="flex items-center gap-2">
                <Loader2
                  className="h-4 w-4 animate-spin text-blue-500"
                  data-testid="generation-spinner"
                />
                <span className="text-sm">{formatEpisodeStatus(currentStatus)}</span>
              </div>
              <div className="space-y-1">
                <Progress value={progressPercent} className="h-2" />
                <p className="text-xs text-muted-foreground text-right">
                  {progressPercent}%
                </p>
              </div>
              <p className="text-xs text-muted-foreground">
                Estimated: 5-15 minutes remaining
              </p>
            </>
          )}

          {/* Completed State */}
          {isCompleted && (
            <>
              <div className="flex items-center gap-2 text-green-600">
                <CheckCircle
                  className="h-4 w-4"
                  data-testid="completed-icon"
                />
                <span className="text-sm font-medium">Episode Ready!</span>
              </div>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  className="flex-1"
                  onClick={handleViewEpisode}
                >
                  View Episode
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={handleDismiss}
                >
                  Dismiss
                </Button>
              </div>
            </>
          )}

          {/* Failed State */}
          {isFailed && (
            <>
              <div className="flex items-center gap-2 text-red-600">
                <XCircle
                  className="h-4 w-4"
                  data-testid="failed-icon"
                />
                <span className="text-sm font-medium">Generation Failed</span>
              </div>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  className="flex-1"
                  onClick={handleRetry}
                  disabled={isRetrying}
                >
                  {isRetrying ? (
                    <>
                      <Loader2 className="h-3 w-3 mr-1 animate-spin" />
                      Retrying...
                    </>
                  ) : (
                    'Retry'
                  )}
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={handleDismiss}
                >
                  Dismiss
                </Button>
              </div>
            </>
          )}
        </div>
      )}

      {/* Minimized indicator */}
      {isMinimized && (
        <div className="p-2 flex items-center gap-2">
          {isInProgress && (
            <Loader2 className="h-3 w-3 animate-spin text-blue-500" data-testid="generation-spinner" />
          )}
          {isCompleted && (
            <CheckCircle className="h-3 w-3 text-green-600" data-testid="completed-icon" />
          )}
          {isFailed && (
            <XCircle className="h-3 w-3 text-red-600" data-testid="failed-icon" />
          )}
          <span className="text-xs">
            {isInProgress && `Generating... ${progressPercent}%`}
            {isCompleted && 'Ready!'}
            {isFailed && 'Failed'}
          </span>
        </div>
      )}
    </div>
  );
}
