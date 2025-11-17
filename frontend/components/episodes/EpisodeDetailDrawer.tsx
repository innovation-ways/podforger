/**
 * EpisodeDetailDrawer Component (F058 Phase 2)
 *
 * Slide-in drawer showing complete episode details
 * Features: Framer Motion animation, timeline, audio player, topics
 */

'use client';

import { useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Download, Share2, Edit, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { EpisodeTimeline } from './EpisodeTimeline';
import { AudioPlayer } from './AudioPlayer';
import { TopicsOverview } from './TopicsOverview';
import { Badge } from '@/components/ui/badge';
import { useEpisode } from '@/lib/hooks/useEpisodes';
import { Skeleton } from '@/components/ui/skeleton';
import { formatEpisodeStatus, getEpisodeStatusColor } from '@/lib/types/episode';

interface EpisodeDetailDrawerProps {
  episodeId: number;
  podcastId: number;
  onClose: () => void;
}

export function EpisodeDetailDrawer({
  episodeId,
  podcastId,
  onClose,
}: EpisodeDetailDrawerProps) {
  const { data: episode, isLoading, error } = useEpisode(episodeId);

  // Close on Escape key
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      }
    };

    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, [onClose]);

  const handleDownload = () => {
    if (!(episode as any)?.audio_url) return;
    window.open((episode as any).audio_url, '_blank');
  };

  const handleShare = async () => {
    const url = `${window.location.origin}/dashboard/podcasts/${podcastId}/${episodeId}`;

    if (navigator.share) {
      try {
        await navigator.share({
          title: episode?.title || 'Episode',
          url,
        });
      } catch (error) {
        // User cancelled or error occurred
        console.log('Share cancelled');
      }
    } else {
      // Fallback: Copy to clipboard
      navigator.clipboard.writeText(url);
      alert('Link copied to clipboard!');
    }
  };

  return (
    <AnimatePresence>
      <>
        {/* Backdrop */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 bg-black/50 z-40"
          onClick={onClose}
          data-testid="episode-drawer-backdrop"
        />

        {/* Drawer */}
        <motion.div
          initial={{ x: '100%' }}
          animate={{ x: 0 }}
          exit={{ x: '100%' }}
          transition={{ type: 'spring', damping: 30, stiffness: 300 }}
          className="fixed right-0 top-0 h-full w-full max-w-[600px] bg-white dark:bg-slate-900 z-50 shadow-2xl overflow-y-auto"
          data-testid={`episode-detail-drawer-${episodeId}`}
        >
          {isLoading ? (
            <div className="p-6 space-y-4">
              <Skeleton className="h-8 w-3/4" />
              <Skeleton className="h-4 w-1/2" />
              <Skeleton className="h-32 w-full" />
              <Skeleton className="h-48 w-full" />
            </div>
          ) : error ? (
            <div className="p-6">
              <div className="text-center py-12">
                <p className="text-red-600 dark:text-red-400">
                  Failed to load episode details
                </p>
                <Button variant="outline" onClick={onClose} className="mt-4">
                  Close
                </Button>
              </div>
            </div>
          ) : episode ? (
            <div className="p-6 space-y-6">
              {/* Header */}
              <div className="flex justify-between items-start gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-2">
                    <span className="text-sm font-medium text-slate-500 dark:text-slate-400">
                      Episode {episode.episodeNumber}
                    </span>
                    <Badge
                      variant={getEpisodeStatusColor((episode as any).status || 'pending') as any}
                      className="capitalize"
                    >
                      {formatEpisodeStatus((episode as any).status || 'pending')}
                    </Badge>
                  </div>
                  <h2 className="text-2xl font-bold text-slate-900 dark:text-white mb-1">
                    {episode.title}
                  </h2>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    {new Date((episode as any).createdDate || Date.now()).toLocaleDateString('en-US', {
                      year: 'numeric',
                      month: 'long',
                      day: 'numeric',
                    })}
                    {episode.audioDurationSeconds && (
                      <>
                        {' • '}
                        {Math.floor(episode.audioDurationSeconds / 60)} min
                      </>
                    )}
                  </p>
                </div>

                <Button
                  variant="ghost"
                  size="sm"
                  onClick={onClose}
                  className="flex-shrink-0"
                >
                  <X className="h-5 w-5" />
                </Button>
              </div>

              {/* Interactive Timeline */}
              {episode.segments && episode.segments.length > 0 && (
                <EpisodeTimeline segments={episode.segments} />
              )}

              {/* Full Episode Audio Player */}
              {(episode as any).audio_url && (
                <AudioPlayer
                  audioUrl={(episode as any).audio_url}
                  episodeTitle={(episode as any).title || ''}
                />
              )}

              {/* Topics Overview */}
              {(episode as any).topics && (episode as any).topics.length > 0 && (
                <TopicsOverview topics={(episode as any).topics} />
              )}

              {/* Episode Actions */}
              <div className="pt-4 border-t border-slate-200 dark:border-slate-800">
                <h3 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">
                  Actions
                </h3>
                <div className="flex flex-wrap gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleDownload}
                    disabled={!(episode as any).audio_url}
                  >
                    <Download className="w-4 h-4 mr-2" />
                    Download
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleShare}
                  >
                    <Share2 className="w-4 h-4 mr-2" />
                    Share
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    disabled
                  >
                    <Edit className="w-4 h-4 mr-2" />
                    Edit
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    disabled
                    className="text-red-600 hover:text-red-700"
                  >
                    <Trash2 className="w-4 h-4 mr-2" />
                    Delete
                  </Button>
                </div>
              </div>
            </div>
          ) : null}
        </motion.div>
      </>
    </AnimatePresence>
  );
}
