/**
 * Episode Audio Player Component
 * Full-featured HTML5 audio player with controls
 * Refactored to use shared useAudioPlayer hook
 */

'use client';

import { Play, Pause, Volume2, VolumeX } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { formatDuration } from '@/lib/types/episode';
import { useAudioPlayer } from '@/lib/hooks/useAudioPlayer';

interface EpisodeAudioPlayerProps {
  audioUrl: string;
  episodeTitle: string;
  durationSeconds: number | null;
}

export function EpisodeAudioPlayer({
  audioUrl,
  episodeTitle,
  durationSeconds,
}: EpisodeAudioPlayerProps) {
  const {
    audioRef,
    isPlaying,
    currentTime,
    duration,
    volume,
    isMuted,
    togglePlayPause,
    handleSeek,
    handleVolumeChange,
    toggleMute,
  } = useAudioPlayer({
    audioUrl,
    initialVolume: 1,
  });

  return (
    <div
      data-testid="episode-audio-player"
      className="bg-card border rounded-lg p-6 mb-8"
    >
      {/* Hidden audio element */}
      <audio ref={audioRef} src={audioUrl} preload="metadata" />

      {/* Player Title */}
      <h3 className="font-semibold mb-4">Now Playing</h3>

      {/* Player Controls */}
      <div className="space-y-4">
        {/* Play/Pause and Time Display */}
        <div className="flex items-center gap-4">
          <Button
            data-testid="main-play-pause-button"
            onClick={togglePlayPause}
            size="lg"
            variant="default"
            className="w-12 h-12 rounded-full"
            aria-label={isPlaying ? 'Pause' : 'Play'}
          >
            {isPlaying ? (
              <Pause className="w-6 h-6" />
            ) : (
              <Play className="w-6 h-6 ml-1" />
            )}
          </Button>

          <div className="flex-1">
            <div className="text-sm text-muted-foreground mb-2">
              <span>{formatDuration(Math.floor(currentTime))}</span>
              <span className="mx-2">/</span>
              <span>{formatDuration(Math.floor(duration))}</span>
            </div>

            {/* Seek Slider */}
            <Slider
              data-testid="main-seek-slider"
              value={[currentTime]}
              max={duration || 100}
              step={0.1}
              onValueChange={handleSeek}
              className="cursor-pointer"
              aria-label="Seek"
            />
          </div>
        </div>

        {/* Volume Controls */}
        <div className="flex items-center gap-4">
          <Button
            data-testid="main-mute-button"
            onClick={toggleMute}
            size="sm"
            variant="ghost"
            className="w-10 h-10"
            aria-label={isMuted ? 'Unmute' : 'Mute'}
          >
            {isMuted || volume === 0 ? (
              <VolumeX className="w-5 h-5" />
            ) : (
              <Volume2 className="w-5 h-5" />
            )}
          </Button>

          <Slider
            data-testid="main-volume-slider"
            value={[volume]}
            max={1}
            step={0.01}
            onValueChange={handleVolumeChange}
            className="w-32 cursor-pointer"
            aria-label="Volume"
          />
        </div>
      </div>
    </div>
  );
}
