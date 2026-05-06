/**
 * InlineAudioPlayer Component
 * Simple audio player that appears inline when episode is played
 * Refactored to use shared useAudioPlayer hook
 */

'use client';

import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { X, Play, Pause, Volume2, VolumeX } from 'lucide-react';
import { formatDuration } from '@/lib/types/episode';
import { useAudioPlayer } from '@/lib/hooks/useAudioPlayer';

interface InlineAudioPlayerProps {
  episodeTitle: string;
  audioUrl: string;
  onClose: () => void;
  isVisible: boolean;
}

export function InlineAudioPlayer({
  episodeTitle,
  audioUrl,
  onClose,
  isVisible,
}: InlineAudioPlayerProps) {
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

  if (!isVisible) return null;

  return (
    <div
      data-testid="inline-audio-player"
      className="bg-card border rounded-lg p-4 shadow-lg mb-6 animate-in slide-in-from-top-5 duration-300"
    >
      <audio ref={audioRef} src={audioUrl} preload="metadata" />

      <div className="flex items-center justify-between gap-4">
        {/* Close Button */}
        <Button
          data-testid="close-player-button"
          variant="ghost"
          size="icon"
          onClick={onClose}
          className="shrink-0"
        >
          <X className="h-4 w-4" />
        </Button>

        {/* Episode Title */}
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium truncate">{episodeTitle}</p>
        </div>

        {/* Play/Pause Button */}
        <Button
          variant="default"
          size="icon"
          onClick={togglePlayPause}
          className="shrink-0"
        >
          {isPlaying ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
        </Button>

        {/* Seek Slider */}
        <div className="flex-1 flex items-center gap-2">
          <span className="text-xs text-muted-foreground whitespace-nowrap">
            {formatDuration(Math.floor(currentTime))}
          </span>
          <Slider
            value={[currentTime]}
            max={duration || 100}
            step={1}
            onValueChange={handleSeek}
            className="flex-1"
          />
          <span className="text-xs text-muted-foreground whitespace-nowrap">
            {formatDuration(Math.floor(duration))}
          </span>
        </div>

        {/* Volume Controls */}
        <div className="flex items-center gap-2 shrink-0">
          <Button variant="ghost" size="icon" onClick={toggleMute}>
            {isMuted ? <VolumeX className="h-4 w-4" /> : <Volume2 className="h-4 w-4" />}
          </Button>
          <Slider
            value={[isMuted ? 0 : volume]}
            max={1}
            step={0.01}
            onValueChange={handleVolumeChange}
            className="w-20"
          />
        </div>
      </div>
    </div>
  );
}
