/**
 * SegmentBlock Component (F058 Phase 2)
 *
 * Color-coded segment visualization for episode timeline
 * Features: Hover effects, play state, color by segment type
 */

'use client';

import { cn } from '@/lib/utils';
import type { SegmentType } from '@/lib/types/episode';

interface SegmentBlockProps {
  segmentId: number;
  segmentType: SegmentType;
  widthPercent: number;
  isHovered: boolean;
  isPlaying: boolean;
  onHover: () => void;
  onLeave: () => void;
  onPlay: () => void;
}

/**
 * Get color class based on segment type
 */
function getSegmentColor(type: SegmentType): string {
  switch (type) {
    case 'intro':
    case 'outro':
      return 'bg-slate-400 dark:bg-slate-600';
    case 'news':
      return 'bg-blue-500 dark:bg-blue-600';
    case 'topic':
      return 'bg-green-500 dark:bg-green-600';
    case 'main_transition':
    case 'quick_transition':
      return 'bg-slate-500 dark:bg-slate-700';
    default:
      return 'bg-slate-400 dark:bg-slate-600';
  }
}

export function SegmentBlock({
  segmentId,
  segmentType,
  widthPercent,
  isHovered,
  isPlaying,
  onHover,
  onLeave,
  onPlay,
}: SegmentBlockProps) {
  return (
    <div
      style={{ width: `${widthPercent}%` }}
      className={cn(
        'h-full inline-block cursor-pointer transition-all duration-200',
        getSegmentColor(segmentType),
        isHovered && 'opacity-80 transform scale-y-110',
        isPlaying && 'ring-2 ring-purple-500 ring-inset'
      )}
      onMouseEnter={onHover}
      onMouseLeave={onLeave}
      onClick={onPlay}
      data-testid={`segment-block-${segmentId}`}
    />
  );
}
