/**
 * SegmentMiniPlayer Component (F058 Phase 2)
 *
 * Hover-activated mini player for episode segments
 * Features: Play/pause, segment preview, duration display
 */

'use client';

import { useState, useRef, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Play, Pause } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { formatDuration } from '@/lib/types/episode';
import type { EpisodeSegment } from '@/lib/types/episode';

interface SegmentMiniPlayerProps {
  segment: EpisodeSegment;
  isPlaying: boolean;
  onPlay: () => void;
  onPause: () => void;
}

export function SegmentMiniPlayer({
  segment: segmentProp,
  isPlaying,
  onPlay,
  onPause,
}: SegmentMiniPlayerProps) {
  const segment = segmentProp as any;
  const audioRef = useRef<HTMLAudioElement>(null);
  const [currentTime, setCurrentTime] = useState(0);

  // Sync audio playing state
  useEffect(() => {
    if (!audioRef.current || !segment.audio_url) return;

    if (isPlaying) {
      audioRef.current.play().catch((error) => {
        console.error('Failed to play segment audio:', error);
        onPause();
      });
    } else {
      audioRef.current.pause();
    }
  }, [isPlaying, segment.audio_url, onPause]);

  // Update current time
  const handleTimeUpdate = () => {
    if (audioRef.current) {
      setCurrentTime(audioRef.current.currentTime);
    }
  };

  // Handle segment end
  const handleEnded = () => {
    onPause();
    setCurrentTime(0);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -10 }}
      className="bg-card border border-border rounded-lg shadow-lg p-3"
      data-testid={`segment-mini-player-${segment.segmentId}`}
    >
      <div className="flex items-center gap-3">
        {/* Play/Pause Button */}
        <Button
          variant="ghost"
          size="sm"
          onClick={isPlaying ? onPause : onPlay}
          disabled={!segment.audio_url}
          className="flex-shrink-0"
        >
          {isPlaying ? (
            <Pause className="w-4 h-4" />
          ) : (
            <Play className="w-4 h-4" />
          )}
        </Button>

        {/* Segment Info */}
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-foreground truncate">
            {segment.script?.slice(0, 60) || segment.scriptText?.slice(0, 60) || 'No script available'}
            {(segment.script?.length > 60 || segment.scriptText?.length > 60) && '...'}
          </p>
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <span>
              {formatDuration(Math.floor(currentTime))} / {formatDuration(segment.duration_seconds || segment.durationSeconds || 0)}
            </span>
            {segment.casters?.length > 0 && (
              <>
                <span>•</span>
                <span>{segment.casters.map((c: { name: string }) => c.name).join(', ')}</span>
              </>
            )}
          </div>
        </div>

        {/* Hidden Audio Element */}
        {segment.audio_url && (
          <audio
            ref={audioRef}
            src={segment.audio_url}
            onTimeUpdate={handleTimeUpdate}
            onEnded={handleEnded}
            preload="metadata"
          />
        )}
      </div>
    </motion.div>
  );
}
