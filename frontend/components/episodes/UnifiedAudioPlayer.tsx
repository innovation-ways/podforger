/**
 * UnifiedAudioPlayer Component
 *
 * Episode Detail Redesign: Unified audio player with integrated segment timeline.
 * Combines waveform visualization with color-coded segment blocks that sync
 * with playback and allow seeking by clicking segments.
 */

'use client';

import { useState, useRef, useEffect, useMemo, useCallback } from 'react';
import {
  Play,
  Pause,
  Volume2,
  VolumeX,
  Download,
  SkipForward,
  SkipBack,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import {
  formatDuration,
  formatSegmentType,
  SEGMENT_TYPE_COLORS,
  getTopicVariantColor,
  type EpisodeSegmentResponse,
  type SegmentType,
  type CasterInfo,
} from '@/lib/types/episode';
import { getSegmentAudioUrl } from '@/lib/api/episodes';
import { useRecordPlay } from '@/lib/hooks/useSubscriptions';
import { SegmentDetailPanel } from './SegmentDetailPanel';
import { EpisodeNavigation } from './EpisodeNavigation';

/** Minimum playback time (seconds) before recording a play */
const PLAY_TRACKING_THRESHOLD = 30;

interface SegmentWithTiming extends EpisodeSegmentResponse {
  startTimeSeconds: number;
  endTimeSeconds: number;
  topicIndex?: number; // For varying topic colors
}

interface UnifiedAudioPlayerProps {
  audioUrl: string;
  episodeId: number;
  episodeTitle: string;
  podcastId: string;
  durationSeconds?: number;
  downloadUrl?: string;
  segments: EpisodeSegmentResponse[];
  casters: Record<string, CasterInfo>;
}

export function UnifiedAudioPlayer({
  audioUrl,
  episodeId,
  episodeTitle,
  podcastId,
  durationSeconds,
  downloadUrl,
  segments,
  casters,
}: UnifiedAudioPlayerProps) {
  // Audio state
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(durationSeconds || 0);
  const [volume, setVolume] = useState(1);
  const [isMuted, setIsMuted] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Segment state
  const [activeSegmentIndex, setActiveSegmentIndex] = useState<number | null>(null);
  const [isPinned, setIsPinned] = useState(false); // When user clicks a segment, pin it

  // Play tracking state (F083)
  const [playTracked, setPlayTracked] = useState(false);
  const totalPlayTimeRef = useRef(0);
  const lastTimeUpdateRef = useRef(0);

  const audioRef = useRef<HTMLAudioElement>(null);

  // Play tracking mutation (F083)
  const recordPlayMutation = useRecordPlay();

  // Calculate segment timings
  // Uses backend-provided startTimeSeconds (which accounts for delays and crossfade)
  // Falls back to cumulative calculation if not provided
  const segmentsWithTiming = useMemo((): SegmentWithTiming[] => {
    let fallbackCumulativeTime = 0;
    let topicCounter = 0;

    return segments.map((segment, index) => {
      const segmentDuration = segment.durationSeconds || 0;

      // Use backend's startTimeSeconds if available (accounts for delays/crossfade)
      // Otherwise fall back to cumulative duration calculation
      const startTime = (segment as { startTimeSeconds?: number }).startTimeSeconds ?? fallbackCumulativeTime;

      // Calculate end time for this segment
      // Note: The actual audio may have delays, but for seeking purposes,
      // we calculate end time as start + duration (the content duration)
      const endTime = startTime + segmentDuration;

      // Update fallback cumulative time for segments without startTimeSeconds
      fallbackCumulativeTime += segmentDuration;

      // Track topic index for color variation
      const isTopicSegment = segment.segmentType === 'topic';
      const topicIndex = isTopicSegment ? topicCounter++ : undefined;

      return {
        ...segment,
        startTimeSeconds: startTime,
        endTimeSeconds: endTime,
        topicIndex,
      };
    });
  }, [segments]);

  // Find current segment based on playback time
  const getCurrentSegmentIndex = useCallback(
    (time: number): number | null => {
      for (let i = 0; i < segmentsWithTiming.length; i++) {
        const seg = segmentsWithTiming[i];
        if (time >= seg.startTimeSeconds && time < seg.endTimeSeconds) {
          return i;
        }
      }
      // If past all segments, return last segment
      if (
        segmentsWithTiming.length > 0 &&
        time >= segmentsWithTiming[segmentsWithTiming.length - 1].endTimeSeconds
      ) {
        return segmentsWithTiming.length - 1;
      }
      return null;
    },
    [segmentsWithTiming]
  );

  // Update active segment when not pinned
  useEffect(() => {
    if (!isPinned) {
      const currentIdx = getCurrentSegmentIndex(currentTime);
      setActiveSegmentIndex(currentIdx);
    }
  }, [currentTime, isPinned, getCurrentSegmentIndex]);

  // Generate waveform heights (visual effect)
  const waveformHeights = useMemo(() => {
    return Array.from({ length: 100 }, () => Math.random() * 60 + 40);
  }, []);

  // Audio event handlers
  const handleLoadedMetadata = () => {
    if (audioRef.current) {
      setDuration(audioRef.current.duration);
      setIsLoading(false);
    }
  };

  const handleTimeUpdate = () => {
    if (audioRef.current) {
      const newTime = audioRef.current.currentTime;
      setCurrentTime(newTime);

      // F083: Track total playback time for play recording
      // Only track forward progress (not seeking backward or paused time)
      if (isPlaying && !playTracked) {
        const timeDelta = newTime - lastTimeUpdateRef.current;
        // Only count positive, small deltas (normal playback, not seeking)
        if (timeDelta > 0 && timeDelta < 2) {
          totalPlayTimeRef.current += timeDelta;

          // Record play after 30 seconds of total listening
          if (totalPlayTimeRef.current >= PLAY_TRACKING_THRESHOLD) {
            setPlayTracked(true);
            recordPlayMutation.mutate(episodeId);
          }
        }
      }
      lastTimeUpdateRef.current = newTime;
    }
  };

  const handleEnded = () => {
    setIsPlaying(false);
    if (audioRef.current) {
      audioRef.current.currentTime = 0;
    }
  };

  const handleError = () => {
    setError('Failed to load audio file');
    setIsLoading(false);
  };

  // Playback controls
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

  const handleSeek = (barIndex: number) => {
    if (audioRef.current && duration) {
      const seekTime = (barIndex / 100) * duration;
      audioRef.current.currentTime = seekTime;
      setCurrentTime(seekTime);
    }
  };

  const handleSkip = (seconds: number) => {
    if (audioRef.current) {
      const newTime = Math.max(0, Math.min(duration, audioRef.current.currentTime + seconds));
      audioRef.current.currentTime = newTime;
      setCurrentTime(newTime);
    }
  };

  // Seek to segment start time
  const seekToSegment = (segmentIndex: number) => {
    const segment = segmentsWithTiming[segmentIndex];
    if (audioRef.current && segment) {
      audioRef.current.currentTime = segment.startTimeSeconds;
      setCurrentTime(segment.startTimeSeconds);
      setActiveSegmentIndex(segmentIndex);
      setIsPinned(true); // Pin the selected segment

      // Auto-play if not playing
      if (!isPlaying) {
        audioRef.current.play().catch(console.error);
        setIsPlaying(true);
      }
    }
  };

  // Unpin to resume auto-follow
  const handleUnpin = () => {
    setIsPinned(false);
    const currentIdx = getCurrentSegmentIndex(currentTime);
    setActiveSegmentIndex(currentIdx);
  };

  // Volume controls
  const handleVolumeChange = (value: number[]) => {
    const newVolume = value[0];
    setVolume(newVolume);
    if (audioRef.current) {
      audioRef.current.volume = newVolume;
    }
    setIsMuted(newVolume === 0);
  };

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

  // Download handler
  // F070: Authentication is handled via httpOnly session cookies
  const handleDownload = async () => {
    if (!downloadUrl) return;

    try {
      // Authentication is handled via httpOnly session cookie (F070)
      const response = await fetch(downloadUrl, {
        mode: 'cors',
        credentials: 'include', // Send httpOnly session cookie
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
      console.info('Blob download failed, falling back to new tab:', err);
      window.open(downloadUrl, '_blank', 'noopener,noreferrer');
    }
  };

  // Get segment color based on type
  const getSegmentColor = (segment: SegmentWithTiming) => {
    if (segment.segmentType === 'topic' && segment.topicIndex !== undefined) {
      return getTopicVariantColor(segment.topicIndex);
    }
    return SEGMENT_TYPE_COLORS[segment.segmentType as SegmentType] || SEGMENT_TYPE_COLORS.topic;
  };

  // Progress percentage
  const progressPercent = duration > 0 ? (currentTime / duration) * 100 : 0;

  // Active segment data
  const activeSegment =
    activeSegmentIndex !== null ? segmentsWithTiming[activeSegmentIndex] : null;

  return (
    <div className="space-y-6 mb-8">
      {/* Episode Navigation */}
      <EpisodeNavigation episodeId={episodeId} podcastId={podcastId} />

      {/* Main Audio Player Card */}
      <div
        data-testid="unified-audio-player"
        className="bg-card rounded-lg p-6 border"
      >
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
          className="flex items-end gap-0.5 h-24 mb-4 cursor-pointer"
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

        {/* Segment Timeline */}
        <div className="mb-6">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-sm text-muted-foreground">Segments</span>
            {isPinned && (
              <button
                onClick={handleUnpin}
                className="text-xs text-primary hover:underline"
              >
                Resume auto-follow
              </button>
            )}
          </div>
          <TooltipProvider>
            <div
              data-testid="segment-timeline"
              className="flex gap-1 h-12"
            >
              {segmentsWithTiming.map((segment, index) => {
                const colors = getSegmentColor(segment);
                const widthPercent =
                  duration > 0
                    ? ((segment.durationSeconds || 0) / duration) * 100
                    : 100 / segmentsWithTiming.length;
                const isBehind = segment.endTimeSeconds <= currentTime;
                const isCurrent = activeSegmentIndex === index;

                return (
                  <Tooltip key={segment.segmentId}>
                    <TooltipTrigger asChild>
                      <button
                        data-testid={`segment-block-${index}`}
                        className={`
                          relative rounded-md border-2 transition-all
                          ${colors.bg} ${colors.border}
                          ${isBehind ? 'opacity-40' : 'opacity-100'}
                          ${isCurrent ? 'ring-2 ring-primary ring-offset-2 ring-offset-background scale-105' : ''}
                          hover:scale-105 hover:z-10
                        `}
                        style={{ width: `${widthPercent}%`, minWidth: '16px' }}
                        onClick={() => seekToSegment(index)}
                        aria-label={`${formatSegmentType(segment.segmentType as SegmentType)}: ${
                          segment.durationSeconds ? formatDuration(segment.durationSeconds) : 'Unknown'
                        }`}
                      >
                        {/* Only show text for News and Topic segments */}
                        {(segment.segmentType === 'news' || segment.segmentType === 'topic') && (
                          <span
                            className={`absolute inset-0 flex items-center justify-center text-xs font-medium truncate px-1 ${colors.text}`}
                          >
                            {formatSegmentType(segment.segmentType as SegmentType)}
                          </span>
                        )}
                      </button>
                    </TooltipTrigger>
                    <TooltipContent>
                      <div className="text-sm">
                        <p className="font-medium">
                          {formatSegmentType(segment.segmentType as SegmentType)}
                        </p>
                        <p className="text-muted-foreground">
                          {formatDuration(segment.startTimeSeconds)} -{' '}
                          {formatDuration(segment.endTimeSeconds)}
                        </p>
                        <p className="text-muted-foreground text-xs">
                          Click to seek
                        </p>
                      </div>
                    </TooltipContent>
                  </Tooltip>
                );
              })}
            </div>
          </TooltipProvider>
        </div>

        {/* Playback Controls */}
        <div className="flex items-center gap-4 mb-4">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => handleSkip(-10)}
            disabled={isLoading || Boolean(error)}
            aria-label="Skip backward 10 seconds"
          >
            <SkipBack className="h-5 w-5" />
          </Button>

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

          <Button
            variant="ghost"
            size="icon"
            onClick={() => handleSkip(10)}
            disabled={isLoading || Boolean(error)}
            aria-label="Skip forward 10 seconds"
          >
            <SkipForward className="h-5 w-5" />
          </Button>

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

      {/* Active Segment Detail Panel */}
      {activeSegment && (
        <SegmentDetailPanel
          segment={activeSegment}
          casters={casters}
          episodeId={episodeId}
          isPinned={isPinned}
          onUnpin={handleUnpin}
        />
      )}
    </div>
  );
}
