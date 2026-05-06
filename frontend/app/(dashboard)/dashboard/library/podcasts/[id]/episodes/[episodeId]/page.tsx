/**
 * Public Episode Detail Page
 * F083: Public Library Subscriptions
 *
 * Displays details for a published episode from the public library.
 * Allows users to listen to episodes from podcasts they've subscribed to
 * or are browsing in the discover tab.
 *
 * @route /dashboard/library/podcasts/[id]/episodes/[episodeId]
 */

'use client';

import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { usePublicEpisodeDetail, usePublicPodcast } from '@/lib/hooks/usePublicPodcasts';
import { useEpisodeCasters } from '@/lib/hooks/useEpisodeCasters';
import { UnifiedAudioPlayer } from '@/components/episodes/UnifiedAudioPlayer';
import { TopicCards } from '@/components/episodes/TopicCards';
import { getEpisodeAudioUrl } from '@/lib/api/episodes';
import type { EpisodeSegmentResponse, CasterInfo, EpisodeTopicResponse, SegmentType } from '@/lib/types/episode';
import {
  ArrowLeft,
  AlertCircle,
  Music,
  Calendar,
  Clock,
  ExternalLink,
} from 'lucide-react';

export default function PublicEpisodeDetailPage() {
  const router = useRouter();
  const params = useParams();
  const podcastId = params?.id ? parseInt(params.id as string, 10) : 0;
  const episodeId = params?.episodeId ? parseInt(params.episodeId as string, 10) : 0;

  // Fetch episode data
  const { data: episode, isLoading, error } = usePublicEpisodeDetail(podcastId, episodeId);

  // Fetch podcast data for additional context
  const { data: podcast } = usePublicPodcast(podcastId);

  // Fetch casters for segment display
  const { data: castersData } = useEpisodeCasters(episodeId);

  // Format date for display
  const formatDate = (dateString: string | null | undefined) => {
    if (!dateString) return 'Unknown date';
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  // Format duration for display
  const formatDuration = (seconds: number | null | undefined) => {
    if (!seconds) return 'Unknown duration';
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = seconds % 60;
    if (minutes >= 60) {
      const hours = Math.floor(minutes / 60);
      const remainingMinutes = minutes % 60;
      return `${hours}h ${remainingMinutes}m`;
    }
    return `${minutes}m ${remainingSeconds}s`;
  };

  // Loading state
  if (isLoading) {
    return (
      <div className="container py-8 max-w-7xl animate-fade-in">
        <Skeleton className="h-10 w-40 mb-6" />
        <Skeleton className="h-20 w-full mb-4" />
        <Skeleton className="h-64 w-full mb-6" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  // Error state
  if (error || !episode) {
    return (
      <div className="container py-8 max-w-7xl">
        <div className="flex flex-col items-center justify-center py-16 px-4 rounded-2xl bg-destructive/10 border border-destructive/20">
          <div className="p-4 rounded-full bg-destructive/20 mb-6">
            <AlertCircle className="w-12 h-12 text-destructive" />
          </div>
          <h2 className="text-2xl font-bold text-foreground mb-2">
            Episode not found
          </h2>
          <p className="text-muted-foreground mb-8 text-center max-w-md">
            The episode you&apos;re looking for doesn&apos;t exist, is not published, or the podcast is no longer public.
          </p>
          <Button
            onClick={() => router.push(`/dashboard/library/podcasts/${podcastId}`)}
            className="gap-2"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Podcast
          </Button>
        </div>
      </div>
    );
  }

  // Convert public segments to EpisodeSegmentResponse format for UnifiedAudioPlayer
  const segments: EpisodeSegmentResponse[] = episode.segments.map((seg) => ({
    segmentId: seg.segmentId,
    episodeId: episode.episodeId,
    topicId: seg.topicId,
    segmentType: seg.segmentType as SegmentType,
    segmentOrder: seg.segmentOrder,
    scriptText: seg.scriptText,
    participatingCasters: seg.participatingCasters,
    audioFilePath: null, // Not needed for playback
    audioStreamUrl: null, // Audio streamed from main episode
    durationSeconds: seg.audioDurationSeconds,
    status: 'completed',
    llmConfigId: null,
    llmCost: null,
    createdAt: episode.createdAt,
    updatedAt: episode.createdAt,
  }));

  // Convert topics to EpisodeTopicResponse format for TopicCards
  const topics: EpisodeTopicResponse[] = episode.topics.map((topic) => ({
    topicId: topic.topicId,
    podcastId: episode.podcastId,
    title: topic.title,
    description: topic.description,
    topicSource: 'llm' as const,
    isUsed: true,
    usedInEpisodeId: episode.episodeId,
    status: 'used' as const,
    relevanceScore: null,
    sourceArticleCount: topic.researchSources.length,
    createdDate: episode.createdAt,
    researchSources: topic.researchSources.map((src) => ({
      sourceId: src.sourceId,
      url: src.url,
      title: src.title,
      description: src.description,
      retrievedAt: undefined,
    })),
  }));

  // Generate audio URL
  const audioStreamUrl = getEpisodeAudioUrl(episode.episodeId);

  // Build casters map
  const casters: Record<string, CasterInfo> = castersData?.casters || {};

  return (
    <div className="container py-8 max-w-7xl animate-fade-in-up">
      {/* Back Navigation */}
      <div className="mb-6">
        <Link href={`/dashboard/library/podcasts/${podcastId}`}>
          <Button variant="ghost" size="sm" className="gap-2 text-muted-foreground hover:text-foreground">
            <ArrowLeft className="w-4 h-4" />
            Back to {podcast?.title || 'Podcast'}
          </Button>
        </Link>
      </div>

      {/* Episode Header */}
      <div className="mb-8">
        <div className="flex items-center gap-2 text-sm text-muted-foreground mb-2">
          <span className="text-primary font-medium uppercase tracking-wider">
            Episode {episode.episodeNumber}
          </span>
          <span>•</span>
          <span className="flex items-center gap-1">
            <Calendar className="h-3.5 w-3.5" />
            {formatDate(episode.publicPublishedDate || episode.createdAt)}
          </span>
          {episode.audioDurationSeconds && (
            <>
              <span>•</span>
              <span className="flex items-center gap-1">
                <Clock className="h-3.5 w-3.5" />
                {formatDuration(episode.audioDurationSeconds)}
              </span>
            </>
          )}
        </div>

        <h1
          className="text-3xl md:text-4xl font-bold mb-4"
          style={{ fontFamily: 'var(--font-clash)' }}
        >
          {episode.title || `Episode ${episode.episodeNumber}`}
        </h1>

        {episode.description && (
          <p className="text-muted-foreground text-lg max-w-3xl">
            {episode.description}
          </p>
        )}
      </div>

      {/* Audio Player */}
      {segments.length > 0 && (
        <UnifiedAudioPlayer
          audioUrl={audioStreamUrl}
          episodeId={episode.episodeId}
          episodeTitle={episode.title || `Episode ${episode.episodeNumber}`}
          podcastId={String(podcastId)}
          durationSeconds={episode.audioDurationSeconds || undefined}
          downloadUrl={audioStreamUrl}
          segments={segments}
          casters={casters}
        />
      )}

      {/* No Audio Available Message */}
      {segments.length === 0 && (
        <Card className="mb-8">
          <CardContent className="py-12">
            <div className="flex flex-col items-center justify-center text-center">
              <div className="p-4 rounded-full bg-muted mb-4">
                <Music className="h-8 w-8 text-muted-foreground" />
              </div>
              <h3 className="font-semibold mb-2">No Audio Available</h3>
              <p className="text-sm text-muted-foreground max-w-md">
                This episode doesn&apos;t have audio segments available yet.
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Topics Section with Research Sources */}
      {topics.length > 0 && <TopicCards topics={topics} />}

      {/* Podcast Info */}
      <div className="border-t pt-6 mt-6">
        <div className="flex items-center justify-between">
          <p className="text-sm text-muted-foreground">
            From podcast:{' '}
            <Link
              href={`/dashboard/library/podcasts/${podcastId}`}
              className="font-medium text-foreground hover:text-primary transition-colors"
            >
              {episode.podcastTitle}
            </Link>
          </p>
          <Link href={`/dashboard/library/podcasts/${podcastId}`}>
            <Button variant="outline" size="sm" className="gap-2">
              <ExternalLink className="h-4 w-4" />
              View Podcast
            </Button>
          </Link>
        </div>
      </div>
    </div>
  );
}
