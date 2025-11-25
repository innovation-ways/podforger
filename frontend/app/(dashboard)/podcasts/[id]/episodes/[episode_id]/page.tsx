/**
 * Episode Detail Page
 * Displays complete episode information with audio player, segments, topics, and sources
 */

'use client';

import { useParams, useRouter } from 'next/navigation';
import { useEpisodeDetail } from '@/lib/hooks/useEpisodeDetail';
import { getEpisodeAudioUrl, getEpisodeAudioDownloadUrl } from '@/lib/api/episodes';
import { isEpisodeInProgress, type EpisodeStatus } from '@/lib/types/episode';
import { EpisodeDetailHeader } from '@/components/episodes/EpisodeDetailHeader';
import { WaveformAudioPlayer } from '@/components/episodes/WaveformAudioPlayer';
import { EpisodeGenerationProgress } from '@/components/episodes/EpisodeGenerationProgress';
import { InteractiveSegmentTimeline } from '@/components/episodes/InteractiveSegmentTimeline';
import { TopicCards } from '@/components/episodes/TopicCards';
import { SourceArticlesSection } from '@/components/episodes/SourceArticlesSection';

export default function EpisodeDetailPage() {
  const params = useParams();
  const router = useRouter();
  const podcastId = params.id as string;
  const episodeId = Number(params.episode_id);

  // Fetch episode data with automatic polling for in-progress episodes
  const { data: episode, isLoading, error } = useEpisodeDetail(episodeId, {
    enablePolling: true,
    pollingInterval: 5000,
    pollInBackground: false, // Pause polling when tab is not visible
  });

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

  // Generate audio URLs:
  // - Playback: Use streaming API endpoint (supports range requests for seeking)
  // - Download: Use authenticated API endpoint (requires JWT token for access control)
  // Transform static URL (/audio/...) to streaming API endpoint (/api/v1/audio/stream/...)
  const getStreamingUrl = (staticUrl: string | undefined | null): string | undefined => {
    if (!staticUrl) return undefined;
    // Transform /audio/path/to/file.mp3 to /api/v1/audio/stream/path/to/file.mp3
    if (staticUrl.startsWith('/audio/')) {
      const path = staticUrl.replace('/audio/', '');
      const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
      return `${baseUrl}/audio/stream/${path}`;
    }
    // If it's already a full URL with /audio/, transform it
    if (staticUrl.includes('/audio/') && !staticUrl.includes('/api/v1/audio/stream/')) {
      const audioIndex = staticUrl.indexOf('/audio/');
      const path = staticUrl.substring(audioIndex + 7); // +7 for '/audio/'
      const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
      return `${baseUrl}/audio/stream/${path}`;
    }
    return staticUrl;
  };
  const audioStreamUrl = getStreamingUrl(episode.audioStreamUrl) || (episode.episodeId ? getEpisodeAudioUrl(episode.episodeId) : undefined);
  const audioDownloadUrl = episode.episodeId ? getEpisodeAudioUrl(episode.episodeId) : undefined;

  return (
    <div className="container py-8 max-w-7xl">
      {/* Episode Header */}
      <EpisodeDetailHeader
        episode={episode}
        podcastId={podcastId}
        podcastTitle={episode.podcastTitle ?? undefined}
      />

      {/* Failed Episode Error Message */}
      {isFailed && (
        <div className="bg-destructive/10 text-destructive rounded-lg p-6 mb-6">
          <p className="font-semibold mb-2">Episode Generation Failed</p>
          <p className="text-sm">
            An error occurred during episode generation. Please try again or contact support.
          </p>
        </div>
      )}

      {/* In-Progress Episode: Generation Progress */}
      {isInProgress && episode.status && (
        <EpisodeGenerationProgress status={episode.status as EpisodeStatus} />
      )}

      {/* Completed Episode: Waveform Audio Player */}
      {isCompleted && audioStreamUrl && (
        <WaveformAudioPlayer
          audioUrl={audioStreamUrl}
          episodeTitle={episode.title || 'Episode Audio'}
          durationSeconds={episode.audioDurationSeconds || undefined}
          downloadUrl={audioDownloadUrl}
        />
      )}

      {/* Interactive Segment Timeline (only for completed episodes with segments) */}
      {isCompleted && episode.segments && episode.segments.length > 0 && (
        <InteractiveSegmentTimeline
          segments={episode.segments}
          episodeId={episode.episodeId}
        />
      )}

      {/* Topics Section with Research Sources */}
      {episode.topics && episode.topics.length > 0 && (
        <TopicCards topics={episode.topics} />
      )}

      {/* Source Articles Section */}
      {episode.articles && episode.articles.length > 0 && (
        <SourceArticlesSection articles={episode.articles as any} />
      )}

      {/* Podcast Info */}
      <div className="border-t pt-6">
        <p className="text-sm text-muted-foreground">
          From podcast:{' '}
          <span className="font-medium text-foreground">
            {episode.podcastTitle}
          </span>
        </p>
      </div>
    </div>
  );
}
