/**
 * InteractiveSegmentTimeline Component
 * Visual timeline and grid of episode segments with playback functionality
 */

'use client';

import { useState } from 'react';
import { Play, Clock } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { formatDuration, formatSegmentType, type EpisodeSegmentResponse, type SegmentType } from '@/lib/types/episode';
import { getSegmentAudioUrl } from '@/lib/api/episodes';

interface InteractiveSegmentTimelineProps {
  segments: EpisodeSegmentResponse[];
  episodeId?: number;
}

// Segment type colors
const segmentColors: Record<SegmentType, { bg: string; border: string; text: string }> = {
  intro: { bg: 'bg-blue-500/10', border: 'border-blue-500/30', text: 'text-blue-700 dark:text-blue-400' },
  news: { bg: 'bg-green-500/10', border: 'border-green-500/30', text: 'text-green-700 dark:text-green-400' },
  main_transition: { bg: 'bg-yellow-500/10', border: 'border-yellow-500/30', text: 'text-yellow-700 dark:text-yellow-400' },
  topic: { bg: 'bg-purple-500/10', border: 'border-purple-500/30', text: 'text-purple-700 dark:text-purple-400' },
  quick_transition: { bg: 'bg-orange-500/10', border: 'border-orange-500/30', text: 'text-orange-700 dark:text-orange-400' },
  outro: { bg: 'bg-pink-500/10', border: 'border-pink-500/30', text: 'text-pink-700 dark:text-pink-400' },
};

export function InteractiveSegmentTimeline({ segments, episodeId }: InteractiveSegmentTimelineProps) {
  const [playingSegmentId, setPlayingSegmentId] = useState<number | null>(null);
  const [audioElement, setAudioElement] = useState<HTMLAudioElement | null>(null);

  // Calculate total duration for proportional widths
  const totalDuration = segments.reduce((sum, seg) => sum + (seg.durationSeconds || 0), 0);

  // Handle segment playback
  const handlePlaySegment = (segment: EpisodeSegmentResponse) => {
    // Stop currently playing audio
    if (audioElement) {
      audioElement.pause();
      audioElement.currentTime = 0;
    }

    // If clicking the same segment, just stop
    if (playingSegmentId === segment.segmentId) {
      setPlayingSegmentId(null);
      setAudioElement(null);
      return;
    }

    // Get segment audio URL
    const audioUrl = segment.audioStreamUrl ||
      (episodeId && segment.segmentId ? getSegmentAudioUrl(episodeId, segment.segmentId) : null);

    if (!audioUrl) {
      console.warn('No audio URL available for segment', segment.segmentId);
      return;
    }

    // Create and play new audio element
    const audio = new Audio(audioUrl);
    audio.addEventListener('ended', () => {
      setPlayingSegmentId(null);
      setAudioElement(null);
    });
    audio.addEventListener('error', () => {
      console.error('Error playing segment audio');
      setPlayingSegmentId(null);
      setAudioElement(null);
    });

    audio.play().catch((err) => {
      console.error('Failed to play segment:', err);
      setPlayingSegmentId(null);
      setAudioElement(null);
    });

    setPlayingSegmentId(segment.segmentId!);
    setAudioElement(audio);
  };

  if (segments.length === 0) {
    return null;
  }

  return (
    <div data-testid="interactive-segment-timeline" className="mb-8">
      <h2 className="text-2xl font-bold mb-4">Episode Segments</h2>

      {/* Visual Timeline */}
      <div className="mb-6">
        <div className="flex gap-1 h-12 rounded-lg overflow-hidden" data-testid="segment-timeline">
          {segments.map((segment) => {
            const widthPercent = totalDuration > 0 ? ((segment.durationSeconds || 0) / totalDuration) * 100 : 0;
            const segmentType = segment.segmentType as SegmentType;
            const colors = segmentColors[segmentType] || segmentColors.topic;

            return (
              <button
                key={segment.segmentId}
                data-testid={`segment-block-${segment.segmentId}`}
                className={`group relative ${colors.bg} ${colors.border} border-2 transition-all hover:opacity-80 hover:scale-105`}
                style={{ width: `${widthPercent}%` }}
                onClick={() => handlePlaySegment(segment)}
                aria-label={`${formatSegmentType(segmentType)} - ${formatDuration(segment.durationSeconds)}`}
              >
                {/* Play icon on hover */}
                <div className="absolute inset-0 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                  <div className="bg-background/90 rounded-full p-1">
                    <Play className="h-4 w-4 fill-primary text-primary" />
                  </div>
                </div>
              </button>
            );
          })}
        </div>

        {/* Timeline labels */}
        <div className="flex justify-between text-xs text-muted-foreground mt-1">
          <span>0:00</span>
          <span>{formatDuration(Math.floor(totalDuration))}</span>
        </div>
      </div>

      {/* Segment Cards Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {segments.map((segment) => {
          const segmentType = segment.segmentType as SegmentType;
          const colors = segmentColors[segmentType] || segmentColors.topic;
          const isPlaying = playingSegmentId === segment.segmentId;

          return (
            <div
              key={segment.segmentId}
              data-testid={`segment-card-${segment.segmentId}`}
              className={`group relative bg-card border rounded-lg p-4 transition-all hover:shadow-md ${
                isPlaying ? 'ring-2 ring-primary' : ''
              }`}
            >
              {/* Segment Header */}
              <div className="flex items-start justify-between mb-3">
                <div>
                  <Badge className={`${colors.bg} ${colors.text} ${colors.border} border mb-2`}>
                    {formatSegmentType(segmentType)}
                  </Badge>
                  <div className="text-xs text-muted-foreground">
                    Segment {segment.segmentOrder}
                  </div>
                </div>

                <Button
                  variant={isPlaying ? 'default' : 'outline'}
                  size="icon"
                  className="h-10 w-10"
                  onClick={() => handlePlaySegment(segment)}
                  data-testid={`segment-play-button-${segment.segmentId}`}
                  aria-label={isPlaying ? 'Stop' : 'Play segment'}
                >
                  <Play className={`h-5 w-5 ${isPlaying ? 'fill-current' : ''}`} />
                </Button>
              </div>

              {/* Segment Duration */}
              <div className="flex items-center gap-2 text-sm text-muted-foreground mb-3">
                <Clock className="h-4 w-4" />
                <span>{formatDuration(segment.durationSeconds)}</span>
              </div>

              {/* Segment Script Preview */}
              {segment.scriptText && (
                <p className="text-sm text-muted-foreground line-clamp-3">
                  {segment.scriptText}
                </p>
              )}

              {/* Playing indicator */}
              {isPlaying && (
                <div className="absolute top-2 right-2">
                  <div className="flex gap-1">
                    <div className="w-1 h-4 bg-primary animate-pulse rounded" style={{ animationDelay: '0ms' }} />
                    <div className="w-1 h-4 bg-primary animate-pulse rounded" style={{ animationDelay: '150ms' }} />
                    <div className="w-1 h-4 bg-primary animate-pulse rounded" style={{ animationDelay: '300ms' }} />
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
