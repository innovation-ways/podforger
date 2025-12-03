"use client";

import { useState, useRef, useCallback } from "react";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { useRecentEpisodes, type RecentEpisodeWithAudio } from "@/lib/hooks/useRecentEpisodes";
import { useDashboardData } from "@/lib/hooks/useDashboardData";
import { EpisodeRow } from "./EpisodeRow";
import { NoEpisodesEmptyState } from "./NoEpisodesEmptyState";
import { toast } from "sonner";

interface RecentEpisodesSectionProps {
  className?: string;
}

export function RecentEpisodesSection({ className }: RecentEpisodesSectionProps) {
  const { episodes, isLoading, error } = useRecentEpisodes(10);
  const { hasPodcasts, isLoading: dashboardLoading } = useDashboardData();
  const [currentlyPlayingId, setCurrentlyPlayingId] = useState<number | null>(null);
  const audioRef = useRef<HTMLAudioElement>(null);

  const handleTogglePlay = useCallback(async (episode: RecentEpisodeWithAudio) => {
    if (episode.status !== 'completed') {
      toast.info('Episode is still being generated');
      return;
    }

    if (!episode.audioFileUrl) {
      toast.error('Audio file not available');
      return;
    }

    if (currentlyPlayingId === episode.episodeId) {
      // Pause if same episode
      if (audioRef.current) {
        audioRef.current.pause();
      }
      setCurrentlyPlayingId(null);
    } else {
      // Play new episode - fetch with credentials and create blob URL
      // F070: Authentication is handled via httpOnly session cookie
      try {
        const response = await fetch(episode.audioFileUrl, {
          credentials: 'include', // Send httpOnly session cookie
        });

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const blob = await response.blob();
        const blobUrl = URL.createObjectURL(blob);

        if (audioRef.current) {
          // Revoke previous blob URL to prevent memory leaks
          if (audioRef.current.src.startsWith('blob:')) {
            URL.revokeObjectURL(audioRef.current.src);
          }
          audioRef.current.src = blobUrl;
          await audioRef.current.play();
        }
        setCurrentlyPlayingId(episode.episodeId ?? null);
        toast.success(`Now playing: ${episode.title || `Episode ${episode.episodeNumber}`}`);
      } catch (err) {
        console.error('Failed to play audio:', err);
        toast.error('Failed to play audio');
      }
    }
  }, [currentlyPlayingId]);

  // Handle audio ended
  const handleAudioEnded = useCallback(() => {
    setCurrentlyPlayingId(null);
  }, []);

  if (isLoading || dashboardLoading) {
    return <div>Loading...</div>;
  }

  if (error) {
    return (
      <div className="text-center py-8">
        <p className="text-red-600 dark:text-red-400">
          Failed to load recent episodes. Please try again.
        </p>
      </div>
    );
  }

  if (episodes.length === 0) {
    return <NoEpisodesEmptyState hasPodcasts={hasPodcasts} />;
  }

  return (
    <section className={cn("", className)} data-testid="recent-episodes-section">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold">Recent Episodes</h2>
        <Button variant="link" asChild>
          <Link href="/dashboard/episodes">View All</Link>
        </Button>
      </div>

      <div className="space-y-3">
        {episodes.map((episode) => (
          <EpisodeRow
            key={episode.episodeId}
            episode={episode}
            isPlaying={currentlyPlayingId === episode.episodeId}
            onTogglePlay={() => handleTogglePlay(episode)}
          />
        ))}
      </div>

      {/* Hidden audio element for playback */}
      <audio ref={audioRef} onEnded={handleAudioEnded} className="hidden" />
    </section>
  );
}
