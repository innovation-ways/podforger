/**
 * ScheduleEventCard Component for F099: Schedule Calendar View
 *
 * Compact card for displaying schedule events in the calendar grid.
 * Shows podcast cover, title, time, and status indicators.
 */
'use client';

import { memo } from 'react';
import Image from 'next/image';
import { Radio } from 'lucide-react';
import { getCoverImageUrl } from '@/lib/utils/cover-image';
import { formatTimeDisplay, getEventPosition } from './calendar-utils';
import type { CalendarEvent } from './useCalendarEvents';

export interface ScheduleEventCardProps {
  event: CalendarEvent;
  onClick: () => void;
  isSelected: boolean;
  /** Optional hour height for positioning (default: 64) */
  hourHeight?: number;
  /** Optional compact mode for month view */
  compact?: boolean;
}

export const ScheduleEventCard = memo(function ScheduleEventCard({
  event,
  onClick,
  isSelected,
  hourHeight = 64,
  compact = false,
}: ScheduleEventCardProps) {
  const { schedule, status, date } = event;

  // Calculate position based on time
  const top = getEventPosition(date, hourHeight);

  // Status-based styles
  const statusStyles = {
    upcoming: {
      bg: 'bg-gradient-to-br from-blue-500/20 to-blue-500/10',
      border: 'border-blue-500/40',
      glow: isSelected ? 'shadow-lg shadow-blue-500/30' : '',
      indicator: 'bg-blue-500',
    },
    completed: {
      bg: 'bg-secondary',
      border: 'border-border',
      glow: '',
      indicator: 'bg-muted-foreground',
    },
    running: {
      bg: 'bg-gradient-to-br from-purple-500/20 to-purple-500/10',
      border: 'border-purple-500/40',
      glow: 'shadow-lg shadow-purple-500/30',
      indicator: 'bg-purple-500',
    },
  };

  const styles = statusStyles[status];
  const pausedOverlay = !schedule.isActive ? 'opacity-50 grayscale' : '';
  const processedCoverUrl = getCoverImageUrl(schedule.podcastCoverUrl);

  if (compact) {
    // Compact mode for month view
    return (
      <button
        onClick={onClick}
        data-testid="schedule-event-card"
        className={`
          w-full px-2 py-1 rounded text-left border
          ${styles.bg} ${styles.border} ${styles.glow}
          ${pausedOverlay}
          ${status === 'running' ? 'animate-pulse' : ''}
          hover:scale-[1.02] hover:z-20
          transition-all duration-200 cursor-pointer
          ${isSelected ? 'ring-2 ring-primary ring-offset-2 ring-offset-background z-30' : ''}
        `}
      >
        <div className="flex items-center gap-1">
          <div className={`w-1.5 h-1.5 rounded-full ${styles.indicator}`} />
          <span className="text-xs font-medium truncate text-foreground">
            {schedule.podcastTitle}
          </span>
          <span className="text-[10px] text-muted-foreground font-mono ml-auto">
            {formatTimeDisplay(date)}
          </span>
        </div>
      </button>
    );
  }

  // Full mode for week/day view
  return (
    <button
      onClick={onClick}
      data-testid="schedule-event-card"
      className={`
        absolute left-1 right-1 p-2 rounded-lg border
        ${styles.bg} ${styles.border} ${styles.glow}
        ${pausedOverlay}
        ${status === 'running' ? 'animate-pulse' : ''}
        hover:scale-[1.02] hover:z-20
        transition-all duration-200 cursor-pointer
        text-left overflow-hidden
        ${isSelected ? 'ring-2 ring-primary ring-offset-2 ring-offset-background z-30' : ''}
      `}
      style={{
        top: `${top}px`,
        height: '56px',
      }}
    >
      {/* Status Indicator Line */}
      <div className={`absolute left-0 top-0 bottom-0 w-1 rounded-l-lg ${styles.indicator}`} />

      <div className="flex items-center gap-2 pl-2">
        {/* Podcast Cover */}
        {processedCoverUrl ? (
          <Image
            src={processedCoverUrl}
            alt=""
            width={32}
            height={32}
            className="w-8 h-8 rounded-md object-cover flex-shrink-0"
            unoptimized
          />
        ) : (
          <div
            className="w-8 h-8 rounded-md bg-secondary flex items-center justify-center flex-shrink-0"
            data-testid="fallback-icon"
          >
            <Radio className="w-4 h-4 text-muted-foreground" />
          </div>
        )}

        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-foreground truncate">
            {schedule.podcastTitle}
          </p>
          <p className="text-xs text-muted-foreground font-mono">
            {formatTimeDisplay(date)}
          </p>
        </div>

        {/* Paused Badge */}
        {!schedule.isActive && (
          <span className="px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider rounded-full bg-amber-500/20 text-amber-500">
            Paused
          </span>
        )}
      </div>
    </button>
  );
});

export default ScheduleEventCard;
