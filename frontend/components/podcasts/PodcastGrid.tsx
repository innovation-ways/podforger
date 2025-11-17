/**
 * PodcastGrid Component (DD-F004)
 * Responsive grid layout for displaying podcast cards
 */

'use client';

import { useRouter } from 'next/navigation';
import { PodcastCard } from './PodcastCard';
import { Podcast } from '@/lib/types/wizard';

interface PodcastGridProps {
  podcasts: Podcast[];
}

export function PodcastGrid({ podcasts }: PodcastGridProps) {
  const router = useRouter();

  const handlePodcastClick = (podcastId: number) => {
    router.push(`/podcasts/${podcastId}`);
  };

  return (
    <div
      className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6"
      data-testid="podcast-grid"
    >
      {podcasts.map(podcast => (
        <PodcastCard
          key={podcast.podcastId}
          podcast={podcast}
          onClick={handlePodcastClick}
        />
      ))}
    </div>
  );
}
