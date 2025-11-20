/**
 * Episode Detail Header Component
 * Displays episode number, title, status, and action buttons
 */

'use client';

import { Download, Share2 } from 'lucide-react';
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
}

export function EpisodeDetailHeader({ episode }: EpisodeDetailHeaderProps) {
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

  return (
    <div data-testid="episode-detail-header" className="mb-8">
      {/* Episode Number and Status */}
      <div className="flex items-center gap-3 mb-2 flex-wrap">
        <span className="text-sm text-muted-foreground">
          Episode {episode.episodeNumber}
        </span>
        <Badge
          data-testid="episode-status-badge"
          className={`
            ${statusColor === 'green' ? 'bg-green-500/10 text-green-500 hover:bg-green-500/20' : ''}
            ${statusColor === 'blue' ? 'bg-blue-500/10 text-blue-500 hover:bg-blue-500/20' : ''}
            ${statusColor === 'red' ? 'bg-red-500/10 text-red-500 hover:bg-red-500/20' : ''}
            ${statusColor === 'gray' ? 'bg-gray-500/10 text-gray-500 hover:bg-gray-500/20' : ''}
          `}
        >
          {statusLabel}
        </Badge>
        {/* F025: Public/Private Indicator */}
        <PublicPrivateIndicator
          isPublic={(episode as any).isPublic || false}
          publishedAt={(episode as any).publishedAt || null}
          variant="compact"
        />
      </div>

      {/* Episode Title */}
      <h1 className="text-4xl font-bold mb-4">{episode.title}</h1>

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

      {/* Action Buttons */}
      <div className="flex flex-wrap gap-3">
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
