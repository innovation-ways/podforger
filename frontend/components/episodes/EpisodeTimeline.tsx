/**
 * EpisodeTimeline Component (F058 Phase 2)
 *
 * Interactive timeline visualization of episode segments
 * Features: Hover tooltips, play segments, color-coded blocks
 */

'use client';

import { useState } from 'react';
import { AnimatePresence } from 'framer-motion';
import { SegmentBlock } from './SegmentBlock';
import { SegmentMiniPlayer } from './SegmentMiniPlayer';
import type { EpisodeSegment } from '@/lib/types/episode';

interface EpisodeTimelineProps {
  segments: EpisodeSegment[];
}

export function EpisodeTimeline({ segments }: EpisodeTimelineProps) {
  const [hoveredSegmentId, setHoveredSegmentId] = useState<number | null>(null);
  const [playingSegmentId, setPlayingSegmentId] = useState<number | null>(null);

  // Calculate total duration
  const totalDuration = segments.reduce(
    (sum, seg) => sum + (seg.durationSeconds || 0),
    0
  );

  const handlePlaySegment = (segmentId: number) => {
    setPlayingSegmentId(segmentId);
  };

  const handlePauseSegment = () => {
    setPlayingSegmentId(null);
  };

  const hoveredSegment = segments.find(
    (s) => s.segmentId === hoveredSegmentId
  );

  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
        Episode Timeline
      </h3>

      {/* Timeline Visualization */}
      <div className="relative h-16 bg-slate-100 dark:bg-slate-900 rounded-lg overflow-hidden">
        {segments.length === 0 ? (
          <div className="flex items-center justify-center h-full text-sm text-slate-500 dark:text-slate-400">
            No segments available
          </div>
        ) : (
          segments.map((segment) => {
            const widthPercent = totalDuration > 0
              ? ((segment.durationSeconds || 0) / totalDuration) * 100
              : 0;

            return (
              <SegmentBlock
                key={segment.segmentId}
                segmentId={segment.segmentId!}
                segmentType={segment.segmentType!}
                widthPercent={widthPercent}
                isHovered={hoveredSegmentId === segment.segmentId}
                isPlaying={playingSegmentId === segment.segmentId}
                onHover={() => setHoveredSegmentId(segment.segmentId!)}
                onLeave={() => setHoveredSegmentId(null)}
                onPlay={() => handlePlaySegment(segment.segmentId!)}
              />
            );
          })
        )}
      </div>

      {/* Hover Mini Player */}
      <AnimatePresence>
        {hoveredSegment && (
          <SegmentMiniPlayer
            segment={hoveredSegment}
            isPlaying={playingSegmentId === hoveredSegment.segmentId}
            onPlay={() => handlePlaySegment(hoveredSegment.segmentId!)}
            onPause={handlePauseSegment}
          />
        )}
      </AnimatePresence>

      {/* Legend */}
      <div className="flex flex-wrap gap-3 text-xs text-slate-600 dark:text-slate-400">
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded bg-slate-400 dark:bg-slate-600" />
          <span>Intro/Outro</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded bg-blue-500" />
          <span>News</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded bg-green-500" />
          <span>Topic</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded bg-slate-500 dark:bg-slate-700" />
          <span>Transition</span>
        </div>
      </div>
    </div>
  );
}
