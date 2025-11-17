/**
 * EpisodesList Component (F058)
 *
 * Displays list of completed episodes for a podcast
 * Each episode card is clickable to open episode detail drawer
 */

'use client';

import { useRouter } from 'next/navigation';
import { Calendar, Clock, Plus } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Skeleton } from '@/components/ui/skeleton';
import { EpisodeStatusBadge } from '@/components/episodes/EpisodeStatusBadge';
import type { EpisodeListItem } from '@/lib/types/episode';
import { formatDuration } from '@/lib/types/episode';

interface EpisodesListProps {
  podcastId: number;
  episodes: EpisodeListItem[];
  isLoading: boolean;
  onEpisodeClick?: (episodeId: number) => void;
}

export function EpisodesList({
  podcastId,
  episodes,
  isLoading,
  onEpisodeClick
}: EpisodesListProps) {
  const router = useRouter();

  // Filter to show only completed episodes (as per F058 spec)
  const completedEpisodes = episodes.filter((ep) => ep.status === 'completed');

  const handleEpisodeClick = (episodeId: number) => {
    // Use provided callback or fall back to navigation
    if (onEpisodeClick) {
      onEpisodeClick(episodeId);
    } else {
      router.push(`/dashboard/podcasts/${podcastId}/${episodeId}`);
    }
  };

  const handleCreateEpisode = () => {
    router.push(`/dashboard/podcasts/${podcastId}/episodes/new`);
  };

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
          Episodes ({completedEpisodes.length})
        </h2>
        <Button
          onClick={handleCreateEpisode}
          size="sm"
          className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
        >
          <Plus className="w-4 h-4 mr-2" />
          Create Episode
        </Button>
      </div>

      {/* Episodes List */}
      <ScrollArea className="flex-1">
        {isLoading ? (
          <div className="p-4 space-y-3">
            {[1, 2, 3].map((i) => (
              <Skeleton key={i} className="h-24 w-full" />
            ))}
          </div>
        ) : completedEpisodes.length === 0 ? (
          <div className="p-8 text-center">
            <Calendar className="w-12 h-12 mx-auto mb-3 text-slate-300 dark:text-slate-700" />
            <p className="text-slate-600 dark:text-slate-400 mb-4">
              No episodes yet
            </p>
            <Button onClick={handleCreateEpisode} variant="outline" size="sm">
              <Plus className="w-4 h-4 mr-2" />
              Create first episode
            </Button>
          </div>
        ) : (
          <div className="p-4 space-y-3">
            {completedEpisodes.map((episode) => (
              <button
                key={episode.episodeId}
                onClick={() => handleEpisodeClick(episode.episodeId!)}
                className="w-full text-left p-4 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 hover:border-purple-300 dark:hover:border-purple-700 hover:shadow-md transition-all"
                data-testid={`episode-item-${episode.episodeId}`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                        Episode {episode.episodeNumber}
                      </span>
                      <EpisodeStatusBadge status={episode.status! as any} />
                    </div>
                    <h3 className="font-medium text-sm mb-1 truncate text-slate-900 dark:text-white">
                      {episode.title || `Episode ${episode.episodeNumber}`}
                    </h3>
                    <div className="flex items-center gap-3 text-xs text-slate-500 dark:text-slate-400">
                      <span className="flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {formatDuration(episode.audioDurationSeconds)}
                      </span>
                      <span className="flex items-center gap-1">
                        <Calendar className="w-3 h-3" />
                        {new Date(episode.createdDate || Date.now()).toLocaleDateString()}
                      </span>
                    </div>
                  </div>
                </div>
              </button>
            ))}
          </div>
        )}
      </ScrollArea>
    </div>
  );
}
