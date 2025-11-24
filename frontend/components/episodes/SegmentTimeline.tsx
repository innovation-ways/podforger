/**
 * Segment Timeline Component
 * Visual timeline of episode segments with modal details
 */

'use client';

import { useState } from 'react';
import type { EpisodeSegment } from '@/lib/types/episode';
import { formatSegmentType, formatDuration } from '@/lib/types/episode';
import { SegmentDetailsModal } from './SegmentDetailsModal';

interface SegmentTimelineProps {
  segments: EpisodeSegment[];
}

// Color mapping for segment types - Sonic Noir theme with primary green
const segmentColors: Record<string, string> = {
  intro: 'bg-primary/60',
  news: 'bg-primary/80',
  main_transition: 'bg-muted-foreground/40',
  topic: 'bg-primary/70',
  quick_transition: 'bg-muted-foreground/30',
  outro: 'bg-primary/60',
};

export function SegmentTimeline({ segments }: SegmentTimelineProps) {
  const [selectedSegment, setSelectedSegment] = useState<EpisodeSegment | null>(null);

  // Calculate total duration for proportional sizing
  const totalDuration = segments.reduce(
    (sum, seg) => sum + (seg.durationSeconds || 0),
    0
  );

  return (
    <>
      <div data-testid="segment-timeline" className="space-y-3">
        {/* Timeline visualization */}
        <div className="flex gap-1 h-12 rounded-lg overflow-hidden">
          {segments.map((segment) => {
            const widthPercent =
              totalDuration > 0
                ? ((segment.durationSeconds || 0) / totalDuration) * 100
                : 100 / segments.length;

            return (
              <button
                key={segment.segmentId}
                data-testid="segment-block"
                onClick={() => setSelectedSegment(segment)}
                className={`
                  ${segmentColors[segment.segmentType!] || 'bg-primary/50'}
                  hover:opacity-80 transition-opacity
                  cursor-pointer
                  relative
                  group
                `}
                style={{ width: `${widthPercent}%` }}
                title={formatSegmentType(segment.segmentType!)}
              >
                {/* Tooltip on hover */}
                <span className="absolute top-full left-1/2 -translate-x-1/2 mt-2 px-2 py-1 bg-black text-white text-xs rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap pointer-events-none z-10">
                  {formatSegmentType(segment.segmentType!)}
                </span>
              </button>
            );
          })}
        </div>

        {/* Segment list */}
        <div className="grid gap-2 md:grid-cols-2 lg:grid-cols-3">
          {segments.map((segment) => (
            <button
              key={segment.segmentId}
              onClick={() => setSelectedSegment(segment)}
              className="flex items-center gap-3 p-3 rounded-lg border bg-card hover:bg-accent transition-colors text-left"
            >
              <div
                className={`w-3 h-3 rounded-full ${
                  segmentColors[segment.segmentType!] || 'bg-primary/50'
                }`}
              />
              <div className="flex-1 min-w-0">
                <p className="font-medium text-sm truncate">
                  {formatSegmentType(segment.segmentType!)}
                </p>
                <p className="text-xs text-muted-foreground">
                  {segment.durationSeconds
                    ? formatDuration(segment.durationSeconds)
                    : '--:--'}
                </p>
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Segment Details Modal */}
      {selectedSegment && (
        <SegmentDetailsModal
          segment={selectedSegment}
          isOpen={Boolean(selectedSegment)}
          onClose={() => setSelectedSegment(null)}
        />
      )}
    </>
  );
}
