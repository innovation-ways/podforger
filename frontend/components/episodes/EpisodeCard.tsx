/**
 * EpisodeCard Component
 * Card displaying episode information with play and view details options
 * Optimized with React.memo to prevent unnecessary re-renders
 */

'use client';

import { memo } from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Play, Eye, FileAudio } from 'lucide-react';
import Image from 'next/image';
import Link from 'next/link';
import type { EpisodeListItem } from '@/lib/types/episode';
import { formatDuration } from '@/lib/types/episode';
import { EpisodeStatusBadge } from './EpisodeStatusBadge';

interface EpisodeCardProps {
  episode: EpisodeListItem;
  podcastId: number;
  onPlayClick?: () => void;
}

/**
 * Custom comparison function for React.memo
 * Prevents re-renders when props haven't meaningfully changed
 */
function areEpisodesEqual(
  prevProps: EpisodeCardProps,
  nextProps: EpisodeCardProps
): boolean {
  // Compare episode data
  if (prevProps.episode.episode_id !== nextProps.episode.episode_id) return false;
  if (prevProps.episode.title !== nextProps.episode.title) return false;
  if (prevProps.episode.status !== nextProps.episode.status) return false;
  if (prevProps.episode.duration_seconds !== nextProps.episode.duration_seconds) return false;
  if (prevProps.episode.audio_url !== nextProps.episode.audio_url) return false;
  if (prevProps.episode.publish_date !== nextProps.episode.publish_date) return false;
  if (prevProps.episode.updated_at !== nextProps.episode.updated_at) return false;

  // Compare other props
  if (prevProps.podcastId !== nextProps.podcastId) return false;

  // onPlayClick is a function reference - only re-render if it changed
  if (prevProps.onPlayClick !== nextProps.onPlayClick) return false;

  return true;
}

const EpisodeCardComponent = ({ episode, podcastId, onPlayClick }: EpisodeCardProps) => {
  const hasAudio = Boolean(episode.audio_url);
  const hasThumbnail = Boolean(episode.thumbnail_url);

  return (
    <Card data-testid="episode-card" className="overflow-hidden hover:shadow-lg transition-shadow">
      <CardContent className="p-6">
        <div className="flex gap-4">
          {/* Thumbnail */}
          <div className="shrink-0">
            {hasThumbnail && episode.thumbnail_url ? (
              <Image
                src={episode.thumbnail_url}
                alt={episode.title}
                width={120}
                height={120}
                className="rounded-lg object-cover"
              />
            ) : (
              <div
                data-testid="episode-thumbnail-placeholder"
                className="w-[120px] h-[120px] rounded-lg bg-muted flex items-center justify-center"
              >
                <FileAudio className="h-8 w-8 text-muted-foreground" />
              </div>
            )}
          </div>

          {/* Content */}
          <div className="flex-1 min-w-0">
            <div className="flex items-start justify-between gap-4 mb-2">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-sm text-muted-foreground font-medium">
                    Episode {episode.episode_number}
                  </span>
                  <EpisodeStatusBadge status={episode.status} />
                </div>
                <h3 className="text-lg font-semibold line-clamp-2 mb-1">
                  {episode.title}
                </h3>
              </div>
            </div>

            {/* Metadata */}
            <div className="flex items-center gap-4 text-sm text-muted-foreground mb-4">
              <span>Duration: {formatDuration(episode.duration_seconds)}</span>
              {episode.publish_date && (
                <span>
                  {new Date(episode.publish_date).toLocaleDateString('en-US', {
                    month: 'short',
                    day: 'numeric',
                    year: 'numeric',
                  })}
                </span>
              )}
            </div>

            {/* Actions */}
            <div className="flex items-center gap-2">
              <Button
                data-testid="play-button"
                variant="default"
                size="sm"
                disabled={!hasAudio}
                onClick={onPlayClick}
                className="shrink-0"
              >
                <Play className="mr-2 h-4 w-4" />
                Play
              </Button>

              <Link href={`/podcasts/${podcastId}/episodes/${episode.episode_id}`}>
                <Button
                  data-testid="view-details-button"
                  variant="outline"
                  size="sm"
                >
                  <Eye className="mr-2 h-4 w-4" />
                  View Details
                </Button>
              </Link>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};

// Export memoized component with custom comparison function
export const EpisodeCard = memo(EpisodeCardComponent, areEpisodesEqual);
