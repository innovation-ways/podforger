/**
 * EpisodesEmptyState Component
 * Displayed when no episodes exist for a podcast
 */

'use client';

import { Button } from '@/components/ui/button';
import { FileAudio, Plus } from 'lucide-react';
import Link from 'next/link';

interface EpisodesEmptyStateProps {
  podcastId: number;
}

export function EpisodesEmptyState({ podcastId }: EpisodesEmptyStateProps) {
  return (
    <div
      data-testid="episodes-empty-state"
      className="flex flex-col items-center justify-center py-16 px-4 text-center"
    >
      <div className="bg-muted rounded-full p-6 mb-6">
        <FileAudio className="h-12 w-12 text-muted-foreground" />
      </div>

      <h2 className="text-2xl font-semibold mb-2">No episodes yet</h2>
      <p className="text-muted-foreground mb-8 max-w-md">
        Generate your first episode to get started. Your episodes will appear here once they're ready.
      </p>

      <Link href={`/podcasts/${podcastId}/episodes/new`}>
        <Button data-testid="generate-episode-button" size="lg">
          <Plus className="mr-2 h-5 w-5" />
          Generate Your First Episode
        </Button>
      </Link>
    </div>
  );
}
