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
 * Get color class based on segment type - Sonic Noir theme with primary green
 */
function getSegmentColor(type: SegmentType): string {
  switch (type) {
    case 'intro':
    case 'outro':
      return 'bg-primary/60';
    case 'news':
      return 'bg-primary/80';
    case 'topic':
      return 'bg-primary/70';
    case 'main_transition':
    case 'quick_transition':
      return 'bg-muted-foreground/40';
    default:
      return 'bg-primary/50';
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
        isPlaying && 'ring-2 ring-primary ring-inset'
      )}
      onMouseEnter={onHover}
      onMouseLeave={onLeave}
      onClick={onPlay}
      data-testid={`segment-block-${segmentId}`}
      data-segment-type={segmentType}
    />
  );
}
