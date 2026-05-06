/**
 * AgendaView Component for F099: Schedule Calendar View
 *
 * Mobile-optimized list view showing schedules in a vertical timeline.
 * Displays events grouped by date with time on left and podcast info on right.
 */
'use client';

import { useMemo } from 'react';
import Image from 'next/image';
import { Radio, Clock } from 'lucide-react';
import { getCoverImageUrl } from '@/lib/utils/cover-image';
import { formatTimeDisplay, isSameDay } from './calendar-utils';
import type { CalendarEvent } from './useCalendarEvents';

export interface AgendaViewProps {
  events: CalendarEvent[];
  onEventClick: (event: CalendarEvent) => void;
  selectedEventId: string | null;
}

interface DateGroup {
  date: Date;
  dateLabel: string;
  events: CalendarEvent[];
}

export function AgendaView({
  events,
  onEventClick,
  selectedEventId,
}: AgendaViewProps) {
  // Group events by date
  const groupedEvents = useMemo<DateGroup[]>(() => {
    const groups: Map<string, DateGroup> = new Map();

    // Sort events by date
    const sortedEvents = [...events].sort(
      (a, b) => a.date.getTime() - b.date.getTime()
    );

    for (const event of sortedEvents) {
      const dateKey = event.date.toDateString();

      if (!groups.has(dateKey)) {
        groups.set(dateKey, {
          date: event.date,
          dateLabel: formatDateLabel(event.date),
          events: [],
        });
      }

      groups.get(dateKey)!.events.push(event);
    }

    return Array.from(groups.values());
  }, [events]);

  if (events.length === 0) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-8">
        <div className="w-16 h-16 rounded-full bg-secondary flex items-center justify-center mb-4">
          <Clock className="w-8 h-8 text-muted-foreground" />
        </div>
        <p className="text-lg font-medium text-foreground">No scheduled events</p>
        <p className="text-sm text-muted-foreground mt-1">
          Create a schedule to see events here
        </p>
      </div>
    );
  }

  return (
    <div
      className="flex-1 overflow-auto schedule-calendar-scroll"
      data-testid="agenda-view"
    >
      {groupedEvents.map((group) => (
        <div key={group.dateLabel} className="border-b border-border last:border-b-0">
          {/* Date Header */}
          <div className="sticky top-0 z-10 px-4 py-2 bg-secondary/80 backdrop-blur-sm border-b border-border">
            <p className="text-sm font-medium text-foreground">
              {group.dateLabel}
            </p>
          </div>

          {/* Events */}
          <div className="divide-y divide-border/50">
            {group.events.map((event) => (
              <AgendaEventItem
                key={event.id}
                event={event}
                onClick={() => onEventClick(event)}
                isSelected={selectedEventId === event.id}
              />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

interface AgendaEventItemProps {
  event: CalendarEvent;
  onClick: () => void;
  isSelected: boolean;
}

function AgendaEventItem({ event, onClick, isSelected }: AgendaEventItemProps) {
  const { schedule, status, date } = event;
  const processedCoverUrl = getCoverImageUrl(schedule.podcastCoverUrl);

  // Status-based styles
  const statusColors = {
    upcoming: 'bg-blue-500',
    completed: 'bg-muted-foreground',
    running: 'bg-purple-500',
  };

  return (
    <button
      onClick={onClick}
      className={`
        w-full flex items-center gap-4 p-4
        hover:bg-secondary/50
        transition-colors
        ${isSelected ? 'bg-primary/5 ring-1 ring-primary ring-inset' : ''}
        ${!schedule.isActive ? 'opacity-50' : ''}
      `}
      data-testid="agenda-event-item"
    >
      {/* Time Column (60px fixed) */}
      <div className="w-[60px] flex-shrink-0 text-right">
        <p className="text-sm font-mono font-medium text-foreground">
          {formatTimeDisplay(date)}
        </p>
        <div className="flex items-center justify-end gap-1 mt-1">
          <div
            className={`w-2 h-2 rounded-full ${statusColors[status]} ${status === 'running' ? 'animate-pulse' : ''}`}
          />
          <span className="text-xs text-muted-foreground capitalize">
            {status}
          </span>
        </div>
      </div>

      {/* Divider */}
      <div className="w-px h-12 bg-border flex-shrink-0" />

      {/* Podcast Info */}
      <div className="flex items-center gap-3 flex-1 min-w-0">
        {/* Cover */}
        {processedCoverUrl ? (
          <Image
            src={processedCoverUrl}
            alt=""
            width={48}
            height={48}
            className="w-12 h-12 rounded-lg object-cover flex-shrink-0"
            unoptimized
          />
        ) : (
          <div className="w-12 h-12 rounded-lg bg-secondary flex items-center justify-center flex-shrink-0">
            <Radio className="w-5 h-5 text-muted-foreground" />
          </div>
        )}

        {/* Title & Description */}
        <div className="flex-1 min-w-0 text-left">
          <p className="text-sm font-medium text-foreground truncate">
            {schedule.podcastTitle}
          </p>
          <p className="text-xs text-muted-foreground truncate mt-0.5">
            {schedule.description || 'Scheduled episode'}
          </p>
        </div>

        {/* Paused Badge */}
        {!schedule.isActive && (
          <span className="px-2 py-0.5 text-xs font-medium uppercase tracking-wider rounded-full bg-amber-500/20 text-amber-500 flex-shrink-0">
            Paused
          </span>
        )}
      </div>
    </button>
  );
}

/**
 * Format date for agenda view headers
 */
function formatDateLabel(date: Date): string {
  const now = new Date();
  const tomorrow = new Date(now);
  tomorrow.setDate(tomorrow.getDate() + 1);

  if (isSameDay(date, now)) {
    return 'Today';
  }

  if (isSameDay(date, tomorrow)) {
    return 'Tomorrow';
  }

  return date.toLocaleDateString('en-US', {
    weekday: 'long',
    month: 'short',
    day: 'numeric',
  });
}

export default AgendaView;
