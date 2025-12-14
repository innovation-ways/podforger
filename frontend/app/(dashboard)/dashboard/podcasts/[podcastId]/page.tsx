/**
 * F058: Podcast Detail Page
 * Shows detailed view of selected podcast with episodes list
 */

'use client';

import { use } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { usePodcast } from '@/lib/hooks/usePodcasts';
import { useEpisodes } from '@/lib/hooks/useEpisodes';
import { PodcastListSidebar } from '@/components/podcasts/PodcastListSidebar';
import { PodcastDetailView } from '@/components/podcasts/PodcastDetailView';
import { Skeleton } from '@/components/ui/skeleton';
import { AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';

type FilterType = 'all' | 'active' | 'archived';

interface PodcastDetailPageProps {
  params: Promise<{ podcastId: string }>;
}

export default function PodcastDetailPage({ params }: PodcastDetailPageProps) {
  const resolvedParams = use(params);
  const router = useRouter();
  const searchParams = useSearchParams();

  const podcastId = parseInt(resolvedParams.podcastId, 10);
  const filter = (searchParams?.get('filter') as FilterType) || 'active';

  // Fetch podcast detail
  const { data: podcast, isLoading: loadingPodcast, error: podcastError } = usePodcast(podcastId);

  // Fetch only completed episodes for this podcast
  // (the EpisodesList component shows only completed episodes, so we filter at the API level
  // to ensure all completed episodes are fetched, not just those in the first page of mixed results)
  const { data: episodes, isLoading: loadingEpisodes } = useEpisodes(podcastId, { status: 'completed' });

  const handleFilterChange = (newFilter: FilterType) => {
    router.push(`/dashboard/podcasts/${podcastId}?filter=${newFilter}`);
  };

  // Loading state
  if (loadingPodcast) {
    return (
      <div className="h-screen flex bg-background">
        <PodcastListSidebar
          filter={filter}
          onFilterChange={handleFilterChange}
          selectedPodcastId={podcastId}
        />
        <div className="flex-1 p-6 space-y-6 bg-background">
          <Skeleton className="h-48 w-full" />
          <Skeleton className="h-96 w-full" />
        </div>
      </div>
    );
  }

  // Error state
  if (podcastError || !podcast) {
    return (
      <div className="h-screen flex bg-background">
        <PodcastListSidebar
          filter={filter}
          onFilterChange={handleFilterChange}
          selectedPodcastId={null}
        />
        <div className="flex-1 flex items-center justify-center p-8 bg-background">
          <div className="text-center max-w-md">
            <AlertCircle className="w-16 h-16 mx-auto mb-4 text-red-600 dark:text-red-400" />
            <h3 className="text-xl font-semibold mb-2 text-foreground">
              Podcast not found
            </h3>
            <p className="text-muted-foreground mb-4">
              The podcast you're looking for doesn't exist or you don't have permission to view it.
            </p>
            <Button onClick={() => router.push('/dashboard/podcasts')}>
              Back to Podcasts
            </Button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="h-[calc(100vh-4rem)] flex bg-background" data-testid="podcast-detail-page">
      {/* Left Sidebar */}
      <PodcastListSidebar
        filter={filter}
        onFilterChange={handleFilterChange}
        selectedPodcastId={podcastId}
      />

      {/* Main Content - Podcast Detail */}
      <PodcastDetailView
        podcast={podcast}
        episodes={episodes || []}
        isLoadingEpisodes={loadingEpisodes}
        podcastId={podcastId}
      />
    </div>
  );
}
