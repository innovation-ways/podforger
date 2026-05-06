/**
 * Episode Generation Progress Component
 * Displays progress indicator for in-progress episodes
 */

'use client';

import { Progress } from '@/components/ui/progress';
import { Loader2 } from 'lucide-react';
import type { EpisodeStatus } from '@/lib/types/episode';
import { formatEpisodeStatus } from '@/lib/types/episode';

interface EpisodeGenerationProgressProps {
  status: EpisodeStatus;
}

// Map status to progress percentage
const statusProgressMap: Record<string, number> = {
  pending: 0,
  generating_content: 15,
  generating_topics: 30,
  writing_script: 50,
  generating_audio: 70,
  processing_audio: 85,
  concatenating_audio: 95,
  completed: 100,
};

export function EpisodeGenerationProgress({
  status,
}: EpisodeGenerationProgressProps) {
  const progress = statusProgressMap[status] || 0;
  const statusLabel = formatEpisodeStatus(status);

  return (
    <div
      data-testid="episode-generation-progress"
      className="bg-card border rounded-lg p-6 mb-8"
    >
      <div className="flex items-center gap-3 mb-4">
        <Loader2 className="w-5 h-5 animate-spin text-blue-500" />
        <h3 className="font-semibold text-lg">Generating Episode</h3>
      </div>

      <div className="space-y-3">
        {/* Status Text */}
        <p className="text-sm text-muted-foreground">
          Current step: <span className="font-medium text-foreground">{statusLabel}</span>
        </p>

        {/* Progress Bar */}
        <Progress value={progress} className="h-2" />

        {/* Progress Percentage */}
        <p className="text-xs text-muted-foreground text-right">
          {progress}% complete
        </p>
      </div>

      {/* Info Message */}
      <p className="text-sm text-muted-foreground mt-4">
        This page will automatically update when the episode is ready. Estimated time: 5-15 minutes.
      </p>
    </div>
  );
}
