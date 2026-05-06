/**
 * EpisodeListHeader Component
 * Header section for episode list with podcast title and generate button
 */

'use client';

import { Button } from '@/components/ui/button';
import { Plus } from 'lucide-react';
import Link from 'next/link';

interface EpisodeListHeaderProps {
  podcastTitle: string;
  podcastId: number;
}

export function EpisodeListHeader({ podcastTitle, podcastId }: EpisodeListHeaderProps) {
  return (
    <header data-testid="episode-list-header" className="mb-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Episodes</h1>
          <p className="text-muted-foreground mt-1">{podcastTitle}</p>
        </div>
        <Link href={`/podcasts/${podcastId}/episodes/new`}>
          <Button data-testid="generate-episode-button" size="default">
            <Plus className="mr-2 h-4 w-4" />
            Generate Episode
          </Button>
        </Link>
      </div>
    </header>
  );
}
