/**
 * WaveformAudioPlayer Component
 * Audio player with visual waveform, playback controls, and seeking
 */

'use client';

import { useState, useRef, useEffect, useMemo } from 'react';
import { Play, Pause, Volume2, VolumeX, Download, SkipForward, SkipBack } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { formatDuration } from '@/lib/types/episode';

interface WaveformAudioPlayerProps {
  audioUrl: string;
  episodeTitle: string;
  durationSeconds?: number;
  downloadUrl?: string;
}

export function WaveformAudioPlayer({
  audioUrl,
  episodeTitle,
  durationSeconds,
  downloadUrl,
}: WaveformAudioPlayerProps) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(durationSeconds || 0);
  const [volume, setVolume] = useState(1);
  const [isMuted, setIsMuted] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const audioRef = useRef<HTMLAudioElement>(null);

  // Generate waveform heights (100 bars with random heights for visual effect)
  // In a real implementation, these would be calculated from audio analysis
  const waveformHeights = useMemo(() => {
    return Array.from({ length: 100 }, () => Math.random() * 60 + 40); // 40-100% height
  }, []);

  // Handle audio metadata loaded
  const handleLoadedMetadata = () => {
    if (audioRef.current) {
      setDuration(audioRef.current.duration);
      setIsLoading(false);
    }
  };

  // Handle time update
  const handleTimeUpdate = () => {
    if (audioRef.current) {
      setCurrentTime(audioRef.current.currentTime);
    }
  };

  // Handle audio ended
  const handleEnded = () => {
    setIsPlaying(false);
    if (audioRef.current) {
      audioRef.current.currentTime = 0;
    }
  };

  // Handle audio error
  const handleError = () => {
    setError('Failed to load audio file');
    setIsLoading(false);
  };

  // Handle play/pause
  const togglePlayPause = () => {
    if (audioRef.current) {
      if (isPlaying) {
        audioRef.current.pause();
      } else {
        audioRef.current.play().catch((err) => {
          console.error('Error playing audio:', err);
          setError('Failed to play audio');
        });
      }
      setIsPlaying(!isPlaying);
    }
  };

  // Handle seek by clicking waveform bar
  const handleSeek = (barIndex: number) => {
    if (audioRef.current && duration) {
      const seekTime = (barIndex / 100) * duration;
      audioRef.current.currentTime = seekTime;
      setCurrentTime(seekTime);
    }
  };

  // Handle skip forward/backward
  const handleSkip = (seconds: number) => {
    if (audioRef.current) {
      const newTime = Math.max(0, Math.min(duration, audioRef.current.currentTime + seconds));
      audioRef.current.currentTime = newTime;
      setCurrentTime(newTime);
    }
  };

  // Handle volume change
  const handleVolumeChange = (value: number[]) => {
    const newVolume = value[0];
    setVolume(newVolume);
    if (audioRef.current) {
      audioRef.current.volume = newVolume;
    }
    if (newVolume === 0) {
      setIsMuted(true);
    } else if (isMuted) {
      setIsMuted(false);
    }
  };

  // Toggle mute
  const toggleMute = () => {
    if (audioRef.current) {
      if (isMuted) {
        audioRef.current.volume = volume;
        setIsMuted(false);
      } else {
        audioRef.current.volume = 0;
        setIsMuted(true);
      }
    }
  };

  // Handle download - fetch audio via authenticated API endpoint
  const handleDownload = async () => {
    if (!downloadUrl) return;

    try {
      // Get JWT token from localStorage (same as apiClient)
      const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;

      // Build headers with Authorization if token exists
      const headers: Record<string, string> = {};
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }

      // Fetch as blob with auth header for authenticated API endpoint
      const response = await fetch(downloadUrl, {
        mode: 'cors',
        credentials: 'include',
        headers,
      });
      if (!response.ok) {
        throw new Error(`Download failed: ${response.status}`);
      }
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${episodeTitle}.mp3`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (err) {
      // Fallback: open in new tab (user can right-click to save)
      console.info('Blob download failed, falling back to new tab:', err);
      window.open(downloadUrl, '_blank', 'noopener,noreferrer');
    }
  };

  // Calculate progress percentage
  const progressPercent = duration > 0 ? (currentTime / duration) * 100 : 0;

  return (
    <div data-testid="waveform-audio-player" className="bg-card rounded-lg p-6 border mb-8">
      {/* Hidden audio element */}
      <audio
        ref={audioRef}
        src={audioUrl}
        onLoadedMetadata={handleLoadedMetadata}
        onTimeUpdate={handleTimeUpdate}
        onEnded={handleEnded}
        onError={handleError}
        data-testid="audio-element"
      />

      {/* Title */}
      <h3 className="font-semibold mb-4">{episodeTitle}</h3>

      {/* Error message */}
      {error && (
        <div className="bg-destructive/10 text-destructive rounded-lg p-3 mb-4">
          <p className="text-sm">{error}</p>
        </div>
      )}

      {/* Waveform Visualization */}
      <div
        data-testid="waveform"
        className="flex items-end gap-0.5 h-24 mb-6 cursor-pointer"
        role="group"
        aria-label="Audio waveform visualization and seek control"
      >
        {waveformHeights.map((height, i) => {
          const isActive = progressPercent > i;

          return (
            <button
              key={i}
              data-testid={`waveform-bar-${i}`}
              className={`flex-1 rounded-sm transition-all duration-150 hover:opacity-80 ${
                isActive ? 'bg-primary' : 'bg-muted hover:bg-muted-foreground/30'
              }`}
              style={{ height: `${height}%` }}
              onClick={() => handleSeek(i)}
              aria-label={`Seek to ${i}%`}
              disabled={isLoading || Boolean(error)}
            />
          );
        })}
      </div>

      {/* Controls */}
      <div className="flex items-center gap-4 mb-4">
        {/* Skip backward */}
        <Button
          variant="ghost"
          size="icon"
          onClick={() => handleSkip(-10)}
          disabled={isLoading || Boolean(error)}
          aria-label="Skip backward 10 seconds"
        >
          <SkipBack className="h-5 w-5" />
        </Button>

        {/* Play/Pause Button */}
        <Button
          variant="default"
          size="icon"
          className="h-12 w-12"
          onClick={togglePlayPause}
          disabled={isLoading || Boolean(error)}
          aria-label={isPlaying ? 'Pause' : 'Play'}
          data-testid="play-pause-button"
        >
          {isPlaying ? (
            <Pause className="h-6 w-6" />
          ) : (
            <Play className="h-6 w-6 ml-0.5" />
          )}
        </Button>

        {/* Skip forward */}
        <Button
          variant="ghost"
          size="icon"
          onClick={() => handleSkip(10)}
          disabled={isLoading || Boolean(error)}
          aria-label="Skip forward 10 seconds"
        >
          <SkipForward className="h-5 w-5" />
        </Button>

        {/* Time Display */}
        <div className="flex gap-2 text-sm text-muted-foreground min-w-[100px]">
          <span data-testid="current-time">{formatDuration(Math.floor(currentTime))}</span>
          <span>/</span>
          <span data-testid="duration">{formatDuration(Math.floor(duration))}</span>
        </div>

        <div className="flex-1" />

        {/* Volume Control */}
        <div className="flex items-center gap-3">
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleMute}
            aria-label={isMuted ? 'Unmute' : 'Mute'}
          >
            {isMuted || volume === 0 ? (
              <VolumeX className="h-5 w-5" />
            ) : (
              <Volume2 className="h-5 w-5" />
            )}
          </Button>
          <Slider
            value={[isMuted ? 0 : volume]}
            min={0}
            max={1}
            step={0.1}
            onValueChange={handleVolumeChange}
            className="w-24"
            aria-label="Volume"
          />
        </div>

        {/* Download Button */}
        {downloadUrl && (
          <Button
            variant="outline"
            size="sm"
            onClick={handleDownload}
            data-testid="download-button"
          >
            <Download className="h-4 w-4 mr-2" />
            Download
          </Button>
        )}
      </div>

      {/* Loading indicator */}
      {isLoading && (
        <div className="text-sm text-muted-foreground text-center">
          Loading audio...
        </div>
      )}
    </div>
  );
}
