/**
 * Create Episode Page
 * Allows users to trigger episode generation for a specific podcast
 */

'use client';

import { use } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { ArrowLeft, Loader2, Sparkles, Radio } from 'lucide-react';

import { usePodcast } from '@/lib/hooks/usePodcasts';
import { useGenerateEpisode } from '@/lib/hooks/useEpisodes';
import { useEpisodeGeneration } from '@/lib/contexts/EpisodeGenerationContext';

import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';

interface CreateEpisodePageProps {
  params: Promise<{ id: string }>;
}

export default function CreateEpisodePage({ params }: CreateEpisodePageProps) {
  const resolvedParams = use(params);
  const router = useRouter();
  const podcastId = parseInt(resolvedParams.id, 10);

  // Fetch podcast details
  const { data: podcast, isLoading: loadingPodcast, error: podcastError } = usePodcast(podcastId);

  // Episode generation mutation
  const generateEpisode = useGenerateEpisode();

  // F107: Episode generation progress tracking
  const { startTracking } = useEpisodeGeneration();

  const handleGenerate = () => {
    generateEpisode.mutate(
      { podcastId },
      {
        onSuccess: (response) => {
          // F107: Start tracking episode generation progress
          if (response.episodeId && response.episodeNumber && podcast?.title) {
            startTracking(
              response.episodeId,
              podcastId,
              podcast.title,
              response.episodeNumber
            );
          }
          // Navigate back to podcast detail
          router.push(`/dashboard/podcasts/${podcastId}`);
        },
      }
    );
  };

  // Loading state
  if (loadingPodcast) {
    return (
      <div className="max-w-2xl mx-auto" data-testid="create-episode-skeleton">
        <Skeleton className="h-8 w-48 mb-6" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  // Error state
  if (podcastError || !podcast) {
    return (
      <div className="max-w-2xl mx-auto">
        <div className="text-center py-12">
          <Radio className="w-16 h-16 mx-auto mb-4 text-muted-foreground/50" />
          <h2 className="text-xl font-semibold mb-2 text-foreground">Podcast not found</h2>
          <p className="text-muted-foreground mb-6">
            The podcast you're looking for doesn't exist or you don't have permission to view it.
          </p>
          <Button onClick={() => router.push('/dashboard/podcasts')}>
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to Podcasts
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto" data-testid="create-episode-page">
      {/* Back Navigation */}
      <div className="mb-6">
        <Link href={`/dashboard/podcasts/${podcastId}`}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to {podcast.title}
          </Button>
        </Link>
      </div>

      {/* Page Header */}
      <div className="mb-8">
        <div className="flex items-center gap-3 mb-2">
          <div className="p-2 rounded-xl bg-primary/10">
            <Sparkles className="w-6 h-6 text-primary" />
          </div>
          <h1 className="text-2xl font-bold text-foreground">Create New Episode</h1>
        </div>
        <p className="text-muted-foreground">
          Generate a new episode for <span className="font-medium text-foreground">{podcast.title}</span>
        </p>
      </div>

      {/* Form Card */}
      <div className="rounded-2xl border border-border bg-card p-6 space-y-6">
        {/* Info Box */}
        <div className="rounded-xl bg-muted/50 p-4 border border-border/50">
          <h3 className="text-sm font-medium text-foreground mb-2">What happens next?</h3>
          <ul className="text-sm text-muted-foreground space-y-1">
            <li className="flex items-start gap-2">
              <span className="text-primary mt-1">1.</span>
              <span>RSS feeds will be fetched and articles classified</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-primary mt-1">2.</span>
              <span>AI will generate a script based on selected topics</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-primary mt-1">3.</span>
              <span>Text-to-speech will convert the script to audio</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-primary mt-1">4.</span>
              <span>Your episode will be ready to listen!</span>
            </li>
          </ul>
        </div>

        {/* Podcast Info */}
        <div className="rounded-xl bg-primary/5 p-4 border border-primary/20">
          <p className="text-sm text-foreground">
            A new episode will be generated using the latest content from your configured RSS feeds
            for <span className="font-medium">{podcast.title}</span>.
          </p>
        </div>

        {/* Actions */}
        <div className="flex items-center justify-end gap-3 pt-2">
          <Button
            variant="outline"
            onClick={() => router.push(`/dashboard/podcasts/${podcastId}`)}
            disabled={generateEpisode.isPending}
          >
            Cancel
          </Button>
          <Button
            onClick={handleGenerate}
            disabled={generateEpisode.isPending}
            data-testid="generate-episode-button"
          >
            {generateEpisode.isPending ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Starting Generation...
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4 mr-2" />
                Generate Episode
              </>
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}
