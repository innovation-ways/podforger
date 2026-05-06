/**
 * Public Podcast Detail Page
 * F083: Public Library Subscriptions
 *
 * Displays details for a public podcast from the library.
 * Users can view podcast info and subscribe/unsubscribe.
 *
 * @route /dashboard/library/podcasts/[id]
 */

'use client';

import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import Image from 'next/image';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { SubscribeButton } from '@/components/library/SubscribeButton';
import { ExpandableDescription } from '@/components/library/ExpandableDescription';
import { usePublicPodcast, usePublicPodcastEpisodes } from '@/lib/hooks/usePublicPodcasts';
import {
  ArrowLeft,
  AlertCircle,
  Music,
  Users,
  Calendar,
  Globe,
  Tag,
  Play,
  Clock,
  Headphones,
} from 'lucide-react';

export default function PublicPodcastDetailPage() {
  const router = useRouter();
  const params = useParams();
  const podcastId = params?.id ? parseInt(params.id as string, 10) : 0;

  const { data: podcast, isLoading, error } = usePublicPodcast(podcastId);
  const { data: episodesData, isLoading: episodesLoading } = usePublicPodcastEpisodes(podcastId);

  // Loading state
  if (isLoading) {
    return (
      <div className="container-sonic py-8 animate-fade-in">
        {/* Back button skeleton */}
        <Skeleton className="h-10 w-40 mb-6" />

        {/* Hero skeleton */}
        <div className="rounded-2xl bg-secondary/20 p-8 md:p-12 mb-8">
          <div className="flex flex-col lg:flex-row gap-8">
            <Skeleton className="w-56 h-56 md:w-64 md:h-64 rounded-xl" />
            <div className="flex-1 space-y-4">
              <Skeleton className="h-6 w-20" />
              <Skeleton className="h-12 w-3/4" />
              <Skeleton className="h-6 w-full" />
              <div className="flex gap-4 mt-6">
                <Skeleton className="h-8 w-24" />
                <Skeleton className="h-8 w-24" />
              </div>
              <div className="flex gap-3 mt-4">
                <Skeleton className="h-10 w-32" />
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Error state
  if (error || !podcast) {
    return (
      <div className="container-sonic py-8">
        <div
          className="flex flex-col items-center justify-center py-16 px-4 rounded-2xl bg-destructive/10 border border-destructive/20"
        >
          <div className="p-4 rounded-full bg-destructive/20 mb-6">
            <AlertCircle className="w-12 h-12 text-destructive" />
          </div>
          <h2 className="text-display-sm text-foreground mb-2">
            Podcast not found
          </h2>
          <p className="text-body-md text-muted-foreground mb-8 text-center max-w-md">
            The podcast you&apos;re looking for doesn&apos;t exist or is no longer public.
          </p>
          <Button
            onClick={() => router.push('/dashboard/library?tab=discover')}
            className="gap-2"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Library
          </Button>
        </div>
      </div>
    );
  }

  // Format date for display
  const formatDate = (dateString: string | null) => {
    if (!dateString) return 'No episodes yet';
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  return (
    <div className="container-sonic py-8 animate-fade-in-up">
      {/* Back button */}
      <div className="mb-6">
        <Link href="/dashboard/library?tab=discover">
          <Button variant="ghost" size="sm" className="gap-2 text-muted-foreground hover:text-foreground">
            <ArrowLeft className="w-4 h-4" />
            Back to Library
          </Button>
        </Link>
      </div>

      {/* Hero Section */}
      <div className="relative overflow-hidden rounded-2xl mb-8">
        {/* Background gradient */}
        <div className="absolute inset-0 bg-gradient-to-br from-primary/30 via-primary/10 to-transparent" />
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,_var(--tw-gradient-stops))] from-emerald-500/20 via-transparent to-transparent" />

        <div className="relative z-10 p-8 md:p-12">
          <div className="flex flex-col lg:flex-row gap-8">
            {/* Podcast Cover */}
            <div className="relative w-56 h-56 md:w-64 md:h-64 rounded-xl overflow-hidden shrink-0 bg-muted shadow-xl">
              {podcast.coverImageUrl ? (
                <Image
                  src={podcast.coverImageUrl}
                  alt={podcast.title}
                  fill
                  className="object-cover"
                  priority
                />
              ) : (
                <div className="h-full w-full flex items-center justify-center bg-secondary">
                  <Music className="h-20 w-20 text-muted-foreground" />
                </div>
              )}
            </div>

            {/* Podcast Info */}
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-primary uppercase tracking-wider mb-2">
                Public Podcast
              </p>
              <h1
                className="text-3xl md:text-4xl font-bold mb-4 line-clamp-2"
                style={{ fontFamily: 'var(--font-clash)' }}
              >
                {podcast.title}
              </h1>

              {podcast.description && (
                <div className="mb-6 max-w-2xl">
                  <ExpandableDescription
                    text={podcast.description}
                    dialogTitle={podcast.title}
                  />
                </div>
              )}

              {/* Stats */}
              <div className="flex flex-wrap items-center gap-4 mb-6 text-sm text-muted-foreground">
                <span className="flex items-center gap-1.5">
                  <Users className="h-4 w-4" />
                  {podcast.subscriberCount.toLocaleString()} subscriber{podcast.subscriberCount !== 1 ? 's' : ''}
                </span>
                <span className="flex items-center gap-1.5">
                  <Music className="h-4 w-4" />
                  {podcast.episodeCount} episode{podcast.episodeCount !== 1 ? 's' : ''}
                </span>
                {podcast.latestEpisodeAt && (
                  <span className="flex items-center gap-1.5">
                    <Calendar className="h-4 w-4" />
                    Latest: {formatDate(podcast.latestEpisodeAt)}
                  </span>
                )}
              </div>

              {/* Actions */}
              <div className="flex flex-wrap gap-3">
                <SubscribeButton
                  podcastId={podcast.id}
                  variant="default"
                  size="lg"
                />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Additional Info Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Details Card */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Podcast Details</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {podcast.ownerUsername && (
              <div className="flex items-center gap-3">
                <Users className="h-5 w-5 text-muted-foreground" />
                <div>
                  <p className="text-sm text-muted-foreground">Created by</p>
                  <p className="font-medium">{podcast.ownerUsername}</p>
                </div>
              </div>
            )}

            {podcast.languageCode && (
              <div className="flex items-center gap-3">
                <Globe className="h-5 w-5 text-muted-foreground" />
                <div>
                  <p className="text-sm text-muted-foreground">Language</p>
                  <p className="font-medium">{podcast.languageCode.toUpperCase()}</p>
                </div>
              </div>
            )}

            <div className="flex items-center gap-3">
              <Calendar className="h-5 w-5 text-muted-foreground" />
              <div>
                <p className="text-sm text-muted-foreground">Latest Episode</p>
                <p className="font-medium">{formatDate(podcast.latestEpisodeAt)}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Topics Card */}
        {podcast.topicKeywords && podcast.topicKeywords.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <Tag className="h-5 w-5" />
                Topics
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex flex-wrap gap-2">
                {podcast.topicKeywords.map((topic, index) => (
                  <span
                    key={index}
                    className="px-3 py-1 rounded-full bg-secondary text-secondary-foreground text-sm"
                  >
                    {topic}
                  </span>
                ))}
              </div>
            </CardContent>
          </Card>
        )}
      </div>

      {/* Episodes Section */}
      <div className="mt-8">
        <div className="flex items-center justify-between mb-6">
          <h2
            className="text-2xl font-bold flex items-center gap-2"
            style={{ fontFamily: 'var(--font-clash)' }}
          >
            <Headphones className="h-6 w-6" />
            Episodes
          </h2>
          {episodesData && (
            <span className="text-sm text-muted-foreground">
              {episodesData.total} published episode{episodesData.total !== 1 ? 's' : ''}
            </span>
          )}
        </div>

        {/* Episodes Loading State */}
        {episodesLoading && (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <Card key={i}>
                <CardContent className="p-4">
                  <div className="flex items-center gap-4">
                    <Skeleton className="h-12 w-12 rounded-lg" />
                    <div className="flex-1 space-y-2">
                      <Skeleton className="h-5 w-2/3" />
                      <Skeleton className="h-4 w-1/3" />
                    </div>
                    <Skeleton className="h-8 w-24" />
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        {/* Episodes List */}
        {!episodesLoading && episodesData && episodesData.episodes.length > 0 && (
          <div className="space-y-3">
            {episodesData.episodes.map((episode) => (
              <Link
                key={episode.episodeId}
                href={`/dashboard/library/podcasts/${podcastId}/episodes/${episode.episodeId}`}
              >
                <Card className="hover:bg-secondary/50 transition-colors cursor-pointer group">
                  <CardContent className="p-4">
                    <div className="flex items-center gap-4">
                      {/* Play Button */}
                      <div className="h-12 w-12 rounded-lg bg-primary/10 flex items-center justify-center group-hover:bg-primary/20 transition-colors">
                        <Play className="h-5 w-5 text-primary" />
                      </div>

                      {/* Episode Info */}
                      <div className="flex-1 min-w-0">
                        <h3 className="font-semibold truncate group-hover:text-primary transition-colors">
                          {episode.title || `Episode ${episode.episodeNumber}`}
                        </h3>
                        <div className="flex items-center gap-3 text-sm text-muted-foreground mt-1">
                          <span className="flex items-center gap-1">
                            <Music className="h-3.5 w-3.5" />
                            Ep {episode.episodeNumber}
                          </span>
                          {episode.audioDurationSeconds && (
                            <span className="flex items-center gap-1">
                              <Clock className="h-3.5 w-3.5" />
                              {Math.floor(episode.audioDurationSeconds / 60)}m
                            </span>
                          )}
                          <span className="flex items-center gap-1">
                            <Calendar className="h-3.5 w-3.5" />
                            {formatDate(episode.createdAt)}
                          </span>
                        </div>
                      </div>

                      {/* Action Hint */}
                      <div className="hidden sm:flex items-center gap-2 text-sm text-muted-foreground group-hover:text-primary transition-colors">
                        <span>Listen</span>
                        <ArrowLeft className="h-4 w-4 rotate-180" />
                      </div>
                    </div>

                    {/* Episode Description */}
                    {episode.description && (
                      <p className="text-sm text-muted-foreground mt-3 line-clamp-2">
                        {episode.description}
                      </p>
                    )}
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        )}

        {/* No Episodes State */}
        {!episodesLoading && episodesData && episodesData.episodes.length === 0 && (
          <Card>
            <CardContent className="py-12">
              <div className="flex flex-col items-center justify-center text-center">
                <div className="p-4 rounded-full bg-muted mb-4">
                  <Music className="h-8 w-8 text-muted-foreground" />
                </div>
                <h3 className="font-semibold mb-2">No Published Episodes Yet</h3>
                <p className="text-sm text-muted-foreground max-w-md">
                  This podcast doesn&apos;t have any published episodes available for listening.
                  Check back later for new content!
                </p>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
