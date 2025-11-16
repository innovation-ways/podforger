/**
 * Episode Detail Page
 * Displays complete episode information with audio player, segments, topics, and sources
 */

'use client';

import { useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { useMockEpisode } from '@/lib/mock-data/episodes';
import { isEpisodeInProgress, type EpisodeStatus } from '@/lib/types/episode';
import { EpisodeDetailHeader } from '@/components/episodes/EpisodeDetailHeader';
import { EpisodeAudioPlayer } from '@/components/episodes/EpisodeAudioPlayer';
import { EpisodeGenerationProgress } from '@/components/episodes/EpisodeGenerationProgress';
import { SegmentTimeline } from '@/components/episodes/SegmentTimeline';
import { TopicSummary } from '@/components/episodes/TopicSummary';
import { SourceArticlesSection } from '@/components/episodes/SourceArticlesSection';

export default function EpisodeDetailPage() {
  const params = useParams();
  const router = useRouter();
  const episodeId = Number(params.episode_id);

  // Fetch episode data
  const { data: episodeData, isLoading, error, refetch } = useMockEpisode(episodeId);
  const episode = episodeData as any;

  // Polling for in-progress episodes with Visibility API optimization
  useEffect(() => {
    if (!episode || !episode.status || !isEpisodeInProgress(episode.status as EpisodeStatus)) {
      return;
    }

    // Poll every 5 seconds for status updates, but only when tab is visible
    const intervalId = setInterval(() => {
      // Check if page is visible before polling
      if (document.visibilityState === 'visible') {
        refetch();
      }
    }, 5000);

    // Also refetch immediately when tab becomes visible
    const handleVisibilityChange = () => {
      if (document.visibilityState === 'visible') {
        refetch();
      }
    };

    document.addEventListener('visibilitychange', handleVisibilityChange);

    return () => {
      clearInterval(intervalId);
      document.removeEventListener('visibilitychange', handleVisibilityChange);
    };
  }, [episode, refetch]);

  // Loading state
  if (isLoading) {
    return (
      <div className="container py-8">
        <div className="animate-pulse">
          <div className="h-12 bg-muted rounded w-1/3 mb-4" />
          <div className="h-64 bg-muted rounded mb-6" />
          <div className="h-32 bg-muted rounded mb-6" />
          <div className="h-48 bg-muted rounded" />
        </div>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="container py-8">
        <div className="bg-destructive/10 text-destructive rounded-lg p-6">
          <p className="font-semibold">Error loading episode</p>
          <p className="text-sm mt-1">{String(error)}</p>
        </div>
      </div>
    );
  }

  // Not found state
  if (!episode) {
    return (
      <div className="container py-8">
        <div className="bg-muted rounded-lg p-6 text-center">
          <p className="font-semibold">Episode not found</p>
          <button
            onClick={() => router.back()}
            className="text-primary underline mt-2"
          >
            Go back
          </button>
        </div>
      </div>
    );
  }

  const isInProgress = episode.status ? isEpisodeInProgress(episode.status as EpisodeStatus) : false;
  const isFailed = episode.status === 'failed';
  const isCompleted = episode.status === 'completed';

  return (
    <div className="container py-8 max-w-7xl">
      {/* Episode Header */}
      <EpisodeDetailHeader episode={episode} />

      {/* Failed Episode Error Message */}
      {isFailed && (episode as any).error_message && (
        <div className="bg-destructive/10 text-destructive rounded-lg p-6 mb-6">
          <p className="font-semibold mb-2">Episode Generation Failed</p>
          <p className="text-sm">{(episode as any).error_message}</p>
        </div>
      )}

      {/* In-Progress Episode: Generation Progress */}
      {isInProgress && episode.status && (
        <EpisodeGenerationProgress status={episode.status as EpisodeStatus} />
      )}

      {/* Completed Episode: Audio Player */}
      {isCompleted && (episode as any).audio_url && (
        <EpisodeAudioPlayer
          audioUrl={(episode as any).audio_url}
          episodeTitle={(episode as any).title || ''}
          durationSeconds={(episode as any).duration_seconds || undefined}
        />
      )}

      {/* Segment Timeline (only for completed episodes with segments) */}
      {isCompleted && episode.segments && episode.segments.length > 0 && (
        <div className="mb-8">
          <h2 className="text-2xl font-bold mb-4">Episode Segments</h2>
          <SegmentTimeline segments={episode.segments} />
        </div>
      )}

      {/* Topics Section */}
      {episode.topics.length > 0 && (
        <div className="mb-8">
          <TopicSummary topics={episode.topics} />
        </div>
      )}

      {/* Source Articles Section */}
      {episode.source_articles.length > 0 && (
        <div className="mb-8">
          <SourceArticlesSection articles={episode.source_articles} />
        </div>
      )}

      {/* Podcast Info */}
      <div className="border-t pt-6">
        <p className="text-sm text-muted-foreground">
          From podcast:{' '}
          <span className="font-medium text-foreground">
            {episode.podcast.title}
          </span>
        </p>
      </div>
    </div>
  );
}
