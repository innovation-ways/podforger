/**
 * Episode Detail Header Component
 * Displays episode number, title, status, and action buttons
 *
 * Back button navigation:
 * - Default: Returns to episodes list page
 * - With ?from=podcast: Returns to podcast detail page
 */

'use client';

import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import { Download, Share2, ChevronLeft } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { useMockRetryEpisode } from '@/lib/mock-data/episodes';
import { ShareButton } from '@/components/shared/ShareButton';
import { PublishButton } from '@/components/episodes/PublishButton';
import { PublicPrivateIndicator } from '@/components/episodes/PublicPrivateIndicator';
import type { EpisodeDetail } from '@/lib/types/episode';
import {
  formatEpisodeStatus,
  getEpisodeStatusColor,
  formatDuration,
} from '@/lib/types/episode';

interface EpisodeDetailHeaderProps {
  episode: EpisodeDetail;
  podcastId?: number | string;
  podcastTitle?: string;
}

export function EpisodeDetailHeader({ episode, podcastId, podcastTitle }: EpisodeDetailHeaderProps) {
  const searchParams = useSearchParams();
  const { mutate: retryEpisode, isLoading: isRetrying } = useMockRetryEpisode();

  const handleDownload = () => {
    if (!(episode as any).audio_url) return;

    // Trigger download
    const link = document.createElement('a');
    link.href = (episode as any).audio_url;
    link.download = `${episode.title}.mp3`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const handleRetry = () => {
    retryEpisode(episode.episodeId!);
  };

  const statusColor = getEpisodeStatusColor((episode as any).status || 'pending');
  const statusLabel = formatEpisodeStatus((episode as any).status || 'pending');

  // Get podcast info from props or episode data
  const backToPodcastId = podcastId || (episode as any).podcastId;
  const backToPodcastTitle = podcastTitle || episode.podcastTitle;

  // Determine back navigation based on origin
  // - ?from=podcast → Return to podcast detail page
  // - Default → Return to episodes list page
  const fromPodcast = searchParams.get('from') === 'podcast';
  const backUrl = fromPodcast
    ? `/podcasts/${backToPodcastId}`
    : `/podcasts/${backToPodcastId}/episodes`;
  const backLabel = fromPodcast
    ? `Back to ${backToPodcastTitle || 'Podcast'}`
    : 'Back to Episodes';

  return (
    <div data-testid="episode-detail-header" className="mb-8">
      {/* Back Link - navigates to episodes list or podcast detail based on origin */}
      {backToPodcastId && (
        <Link
          href={backUrl}
          className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-primary transition-colors mb-4 group"
        >
          <ChevronLeft className="w-4 h-4 transition-transform group-hover:-translate-x-0.5" />
          <span>{backLabel}</span>
        </Link>
      )}

      {/* Episode Number - Modernized Design */}
      <div className="flex items-center gap-3 mb-2 flex-wrap">
        <Badge
          variant="outline"
          className="px-4 py-2 text-base font-semibold bg-gradient-to-r from-primary/10 to-primary/5 border-primary/20"
        >
          Episode {episode.episodeNumber}
        </Badge>
      </div>

      {/* Episode Title */}
      <h1 className="text-4xl font-bold mb-4 text-foreground" style={{ fontFamily: 'var(--font-clash)' }}>{episode.title}</h1>

      {/* Episode Metadata */}
      <div className="flex flex-wrap items-center gap-4 text-sm text-muted-foreground mb-6">
        {episode.publishedDate && (
          <span>
            Published:{' '}
            {new Date(episode.publishedDate).toLocaleDateString('en-US', {
              year: 'numeric',
              month: 'short',
              day: 'numeric',
            })}
          </span>
        )}
        {episode.audioDurationSeconds && (
          <span>Duration: {formatDuration(episode.audioDurationSeconds)}</span>
        )}
      </div>

      {/* Action Buttons and Status */}
      <div className="flex flex-wrap items-center gap-3">
        {/* F025: Publish/Unpublish Button */}
        <PublishButton
          episodeId={episode.episodeId!}
          isPublic={(episode as any).isPublic || false}
          episodeStatus={(episode as any).status || 'pending'}
        />

        {/* Download Button */}
        {(episode as any).audio_url && (
          <Button
            data-testid="download-button"
            onClick={handleDownload}
            variant="outline"
            disabled={!(episode as any).audio_url}
          >
            <Download className="w-4 h-4 mr-2" />
            Download
          </Button>
        )}

        {/* Share Button */}
        <ShareButton
          title={(episode as any).title || undefined}
          url={typeof window !== 'undefined' ? window.location.href : ''}
        />

        {/* F025: Public/Private Indicator - Clear visibility next to Share button */}
        <div className="ml-auto">
          <PublicPrivateIndicator
            isPublic={(episode as any).isPublic || false}
            publicPublishedDate={(episode as any).publicPublishedDate || null}
            variant="compact"
            className="text-sm font-medium"
          />
        </div>

        {/* Retry Button (for failed episodes) */}
        {episode.status === 'failed' && (
          <Button
            data-testid="retry-button"
            onClick={handleRetry}
            disabled={isRetrying}
            variant="default"
          >
            {isRetrying ? 'Retrying...' : 'Retry Generation'}
          </Button>
        )}
      </div>
    </div>
  );
}
