/**
 * My Podcasts Dashboard Page
 * Comprehensive view showing user's podcasts with episode management
 */

'use client';

import { useState } from 'react';
import { usePodcasts, usePodcast } from '@/lib/hooks/usePodcasts';
import { useEpisodes, useGenerateEpisode } from '@/lib/hooks/useEpisodes';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import {
  Mic,
  Plus,
  Play,
  Calendar,
  Clock,
  AlertCircle,
  Loader2,
  ChevronRight,
} from 'lucide-react';
import { EpisodeCreationDialog } from '@/components/episodes/EpisodeCreationDialog';
import { EpisodeCard } from '@/components/episodes/EpisodeCard';
import { EpisodeStatusBadge } from '@/components/episodes/EpisodeStatusBadge';
import { formatDuration, isEpisodeInProgress } from '@/lib/types/episode';
import { useRouter } from 'next/navigation';
import type { Podcast } from '@/lib/types/podcast';
import type { EpisodeListItem } from '@/lib/types/episode';

export default function MyPodcastsDashboardPage() {
  const router = useRouter();
  const [selectedPodcastId, setSelectedPodcastId] = useState<number | null>(null);
  const [showEpisodeDialog, setShowEpisodeDialog] = useState(false);
  const [selectedEpisodeId, setSelectedEpisodeId] = useState<number | null>(null);

  // Fetch all podcasts
  const { data: podcasts, isLoading: loadingPodcasts, error: podcastsError } = usePodcasts();

  // Fetch selected podcast details
  const { data: selectedPodcast, isLoading: loadingPodcast } = usePodcast(
    selectedPodcastId ?? undefined
  );

  // Fetch episodes for selected podcast
  const { data: episodes, isLoading: loadingEpisodes } = useEpisodes(selectedPodcastId ?? undefined);

  // Episode generation mutation
  const generateEpisode = useGenerateEpisode();

  // Get selected episode details
  const selectedEpisode = episodes?.find((ep) => ep.episode_id === selectedEpisodeId);

  // Handle podcast selection
  const handlePodcastSelect = (podcastId: number) => {
    setSelectedPodcastId(podcastId);
    setSelectedEpisodeId(null); // Reset episode selection
  };

  // Handle episode creation
  const handleCreateEpisode = () => {
    setShowEpisodeDialog(true);
  };

  // Handle episode generation
  const handleGenerateNow = () => {
    if (!selectedPodcastId) return;

    generateEpisode.mutate(
      { podcast_id: selectedPodcastId },
      {
        onSuccess: () => {
          setShowEpisodeDialog(false);
        },
      }
    );
  };

  // Handle episode click
  const handleEpisodeClick = (episodeId: number) => {
    setSelectedEpisodeId(episodeId);
  };

  // Navigate to podcast creation
  const handleCreatePodcast = () => {
    router.push('/dashboard/podcasts/new');
  };

  return (
    <div className="h-[calc(100vh-4rem)] flex" data-testid="my-podcasts-dashboard">
      {/* Left Sidebar - Podcasts List */}
      <div className="w-80 border-r border-slate-200 dark:border-slate-800 flex flex-col bg-white dark:bg-slate-900">
        <div className="p-4 border-b border-slate-200 dark:border-slate-800">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold flex items-center gap-2">
              <Mic className="w-5 h-5 text-purple-600" />
              My Podcasts
            </h2>
            <Button
              size="sm"
              onClick={handleCreatePodcast}
              className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
            >
              <Plus className="w-4 h-4" />
            </Button>
          </div>
        </div>

        <ScrollArea className="flex-1">
          {loadingPodcasts ? (
            <div className="p-4 space-y-3">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-20 w-full" />
              ))}
            </div>
          ) : podcastsError ? (
            <div className="p-4">
              <div className="bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400 rounded-lg p-4 text-sm">
                <AlertCircle className="w-4 h-4 inline mr-2" />
                Failed to load podcasts
              </div>
            </div>
          ) : !podcasts || podcasts.length === 0 ? (
            <div className="p-4">
              <Card className="border-dashed">
                <CardContent className="pt-6 text-center">
                  <Mic className="w-12 h-12 mx-auto mb-3 text-slate-400" />
                  <p className="text-sm text-slate-600 dark:text-slate-400 mb-3">
                    No podcasts yet
                  </p>
                  <Button size="sm" onClick={handleCreatePodcast} variant="outline">
                    <Plus className="w-4 h-4 mr-2" />
                    Create your first podcast
                  </Button>
                </CardContent>
              </Card>
            </div>
          ) : (
            <div className="p-2 space-y-2">
              {podcasts.map((podcast) => (
                <button
                  key={podcast.podcastId}
                  onClick={() => handlePodcastSelect(podcast.podcastId)}
                  className={`w-full text-left p-3 rounded-lg transition-colors ${
                    selectedPodcastId === podcast.podcastId
                      ? 'bg-purple-100 dark:bg-purple-900/30 border border-purple-300 dark:border-purple-700'
                      : 'hover:bg-slate-100 dark:hover:bg-slate-800 border border-transparent'
                  }`}
                  data-testid={`podcast-item-${podcast.podcastId}`}
                >
                  <div className="flex items-start gap-3">
                    <div className="w-12 h-12 rounded-lg bg-gradient-to-br from-purple-500 to-pink-500 flex-shrink-0 flex items-center justify-center">
                      {podcast.coverImageUrl ? (
                        <img
                          src={podcast.coverImageUrl}
                          alt={podcast.title}
                          className="w-full h-full rounded-lg object-cover"
                        />
                      ) : (
                        <Mic className="w-6 h-6 text-white" />
                      )}
                    </div>
                    <div className="flex-1 min-w-0">
                      <h3 className="font-medium text-sm truncate">{podcast.title}</h3>
                      <div className="flex items-center gap-2 mt-1">
                        <Badge
                          variant={podcast.status === 'active' ? 'default' : 'secondary'}
                          className="text-xs"
                        >
                          {podcast.status}
                        </Badge>
                        <span className="text-xs text-slate-500 dark:text-slate-400">
                          {podcast.episodeStats?.total || 0} episodes
                        </span>
                      </div>
                    </div>
                    {selectedPodcastId === podcast.podcastId && (
                      <ChevronRight className="w-4 h-4 text-purple-600 flex-shrink-0" />
                    )}
                  </div>
                </button>
              ))}
            </div>
          )}
        </ScrollArea>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {!selectedPodcastId ? (
          <div className="flex-1 flex items-center justify-center p-8">
            <div className="text-center max-w-md">
              <Mic className="w-16 h-16 mx-auto mb-4 text-slate-300 dark:text-slate-700" />
              <h3 className="text-xl font-semibold mb-2 text-slate-700 dark:text-slate-300">
                Select a podcast
              </h3>
              <p className="text-slate-500 dark:text-slate-400">
                Choose a podcast from the list to view its details and manage episodes
              </p>
            </div>
          </div>
        ) : (
          <div className="flex-1 flex flex-col overflow-hidden">
            {/* Podcast Header */}
            {loadingPodcast ? (
              <div className="p-6 border-b border-slate-200 dark:border-slate-800">
                <Skeleton className="h-8 w-64 mb-2" />
                <Skeleton className="h-4 w-96" />
              </div>
            ) : selectedPodcast ? (
              <div className="p-6 border-b border-slate-200 dark:border-slate-800 bg-gradient-to-r from-purple-50 to-pink-50 dark:from-purple-950/20 dark:to-pink-950/20">
                <div className="flex items-start justify-between">
                  <div className="flex items-start gap-4">
                    <div className="w-16 h-16 rounded-lg bg-gradient-to-br from-purple-500 to-pink-500 flex-shrink-0 flex items-center justify-center">
                      {selectedPodcast.coverImageUrl ? (
                        <img
                          src={selectedPodcast.coverImageUrl}
                          alt={selectedPodcast.title}
                          className="w-full h-full rounded-lg object-cover"
                        />
                      ) : (
                        <Mic className="w-8 h-8 text-white" />
                      )}
                    </div>
                    <div>
                      <h1 className="text-2xl font-bold mb-1">{selectedPodcast.title}</h1>
                      <p className="text-sm text-slate-600 dark:text-slate-400 max-w-2xl">
                        {selectedPodcast.description}
                      </p>
                      <div className="flex items-center gap-4 mt-2">
                        <Badge
                          variant={selectedPodcast.status === 'active' ? 'default' : 'secondary'}
                        >
                          {selectedPodcast.status}
                        </Badge>
                        <span className="text-sm text-slate-500 dark:text-slate-400">
                          {selectedPodcast.language}
                        </span>
                      </div>
                    </div>
                  </div>
                  <Button
                    onClick={handleCreateEpisode}
                    className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
                    data-testid="create-episode-button"
                  >
                    <Plus className="w-4 h-4 mr-2" />
                    Create Episode
                  </Button>
                </div>
              </div>
            ) : null}

            {/* Episodes Content */}
            <div className="flex-1 overflow-hidden flex">
              {/* Episodes List */}
              <div className={`${selectedEpisodeId ? 'w-1/2' : 'w-full'} border-r border-slate-200 dark:border-slate-800 flex flex-col`}>
                <div className="p-4 border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
                  <h2 className="text-lg font-semibold">Episodes</h2>
                </div>

                <ScrollArea className="flex-1">
                  {loadingEpisodes ? (
                    <div className="p-4 space-y-3">
                      {[1, 2, 3].map((i) => (
                        <Skeleton key={i} className="h-24 w-full" />
                      ))}
                    </div>
                  ) : !episodes || episodes.length === 0 ? (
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
                      {episodes.map((episode) => (
                        <button
                          key={episode.episode_id}
                          onClick={() => handleEpisodeClick(episode.episode_id)}
                          className={`w-full text-left p-4 rounded-lg border transition-all ${
                            selectedEpisodeId === episode.episode_id
                              ? 'bg-purple-50 dark:bg-purple-900/20 border-purple-300 dark:border-purple-700'
                              : 'bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700 hover:border-purple-300 dark:hover:border-purple-700'
                          }`}
                          data-testid={`episode-item-${episode.episode_id}`}
                        >
                          <div className="flex items-start justify-between gap-3">
                            <div className="flex-1 min-w-0">
                              <div className="flex items-center gap-2 mb-1">
                                <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                                  Episode {episode.episode_number}
                                </span>
                                <EpisodeStatusBadge status={episode.status} />
                              </div>
                              <h3 className="font-medium text-sm mb-1 truncate">
                                {episode.title || `Episode ${episode.episode_number}`}
                              </h3>
                              <div className="flex items-center gap-3 text-xs text-slate-500 dark:text-slate-400">
                                <span className="flex items-center gap-1">
                                  <Clock className="w-3 h-3" />
                                  {formatDuration(episode.duration_seconds)}
                                </span>
                                <span className="flex items-center gap-1">
                                  <Calendar className="w-3 h-3" />
                                  {new Date(episode.created_at).toLocaleDateString()}
                                </span>
                              </div>
                            </div>
                            {episode.audio_url && episode.status === 'completed' && (
                              <Button
                                size="sm"
                                variant="ghost"
                                className="flex-shrink-0"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  // Play audio
                                }}
                              >
                                <Play className="w-4 h-4" />
                              </Button>
                            )}
                            {isEpisodeInProgress(episode.status) && (
                              <Loader2 className="w-4 h-4 animate-spin text-blue-600 flex-shrink-0" />
                            )}
                          </div>
                        </button>
                      ))}
                    </div>
                  )}
                </ScrollArea>
              </div>

              {/* Episode Details Panel */}
              {selectedEpisodeId && selectedEpisode && (
                <div className="w-1/2 flex flex-col bg-slate-50 dark:bg-slate-900/50">
                  <div className="p-4 border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 flex items-center justify-between">
                    <h2 className="text-lg font-semibold">Episode Details</h2>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setSelectedEpisodeId(null)}
                    >
                      Close
                    </Button>
                  </div>

                  <ScrollArea className="flex-1">
                    <div className="p-6 space-y-6">
                      <Card>
                        <CardHeader>
                          <div className="flex items-center justify-between">
                            <CardTitle className="text-base">
                              Episode {selectedEpisode.episode_number}
                            </CardTitle>
                            <EpisodeStatusBadge status={selectedEpisode.status} />
                          </div>
                          <CardDescription>
                            {selectedEpisode.title || `Episode ${selectedEpisode.episode_number}`}
                          </CardDescription>
                        </CardHeader>
                        <CardContent className="space-y-4">
                          <div className="grid grid-cols-2 gap-4">
                            <div>
                              <p className="text-xs text-slate-500 dark:text-slate-400 mb-1">
                                Duration
                              </p>
                              <p className="font-medium">
                                {formatDuration(selectedEpisode.duration_seconds)}
                              </p>
                            </div>
                            <div>
                              <p className="text-xs text-slate-500 dark:text-slate-400 mb-1">
                                Created
                              </p>
                              <p className="font-medium">
                                {new Date(selectedEpisode.created_at).toLocaleDateString()}
                              </p>
                            </div>
                          </div>

                          <Separator />

                          {selectedEpisode.audio_url && selectedEpisode.status === 'completed' && (
                            <div>
                              <p className="text-sm font-medium mb-2">Audio</p>
                              <audio controls className="w-full">
                                <source src={selectedEpisode.audio_url} type="audio/mpeg" />
                                Your browser does not support the audio element.
                              </audio>
                            </div>
                          )}

                          {selectedEpisode.status === 'failed' && (
                            <div className="bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400 rounded-lg p-3 text-sm">
                              <AlertCircle className="w-4 h-4 inline mr-2" />
                              Episode generation failed
                            </div>
                          )}

                          {isEpisodeInProgress(selectedEpisode.status) && (
                            <div className="bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400 rounded-lg p-3 text-sm">
                              <Loader2 className="w-4 h-4 inline mr-2 animate-spin" />
                              Episode is being generated...
                            </div>
                          )}

                          <div className="flex gap-2">
                            <Button
                              variant="outline"
                              size="sm"
                              className="w-full"
                              onClick={() =>
                                router.push(
                                  `/podcasts/${selectedPodcastId}/episodes/${selectedEpisode.episode_id}`
                                )
                              }
                            >
                              View Full Details
                            </Button>
                          </div>
                        </CardContent>
                      </Card>
                    </div>
                  </ScrollArea>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Episode Creation Dialog */}
      <EpisodeCreationDialog
        open={showEpisodeDialog}
        onOpenChange={setShowEpisodeDialog}
        podcastId={selectedPodcastId ?? undefined}
        podcastTitle={selectedPodcast?.title}
        onGenerateNow={handleGenerateNow}
        isGenerating={generateEpisode.isPending}
      />
    </div>
  );
}
