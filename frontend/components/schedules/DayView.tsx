/**
 * DayView Component for F099: Schedule Calendar View
 *
 * Single day detailed view with wider event cards and full 24-hour timeline.
 */
'use client';

import { useMemo } from 'react';
import { getDayHours, isToday, isSameDay } from './calendar-utils';
import { ScheduleEventCard } from './ScheduleEventCard';
import type { CalendarEvent } from './useCalendarEvents';

export interface DayViewProps {
  currentDate: Date;
  events: CalendarEvent[];
  onEventClick: (event: CalendarEvent) => void;
  selectedEventId: string | null;
}

export function DayView({
  currentDate,
  events,
  onEventClick,
  selectedEventId,
}: DayViewProps) {
  const hours = useMemo(() => getDayHours(), []);
  const isTodayDay = isToday(currentDate);

  const dayEvents = useMemo(
    () => events.filter((event) => isSameDay(event.date, currentDate)),
    [events, currentDate]
  );

  // Format date for header
  const dateLabel = useMemo(() => {
    return currentDate.toLocaleDateString('en-US', {
      weekday: 'long',
      month: 'long',
      day: 'numeric',
      year: 'numeric',
    });
  }, [currentDate]);

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Day header */}
      <div className="sticky top-0 z-10 px-6 py-4 bg-secondary/80 backdrop-blur-sm border-b border-border">
        <div className="flex items-center gap-3">
          <span
            className={`
              text-3xl font-bold tabular-nums
              ${isTodayDay ? 'text-primary' : 'text-foreground'}
            `}
          >
            {currentDate.getDate()}
          </span>
          <div>
            <p className={`text-lg font-medium ${isTodayDay ? 'text-primary' : 'text-foreground'}`}>
              {currentDate.toLocaleDateString('en-US', { weekday: 'long' })}
            </p>
            <p className="text-sm text-muted-foreground">
              {currentDate.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })}
            </p>
          </div>
          {isTodayDay && (
            <div className="ml-2 px-3 py-1 rounded-full bg-primary/10 text-primary text-xs font-medium">
              Today
            </div>
          )}
        </div>
      </div>

      {/* Time grid */}
      <div className="flex-1 overflow-auto schedule-calendar-scroll">
        <div className="grid grid-cols-[80px_1fr]">
          {/* Time labels column */}
          <div className="border-r border-border">
            {hours.map((hour) => (
              <div
                key={hour}
                className="h-16 px-3 py-1 text-right border-b border-border/50"
              >
                <span className="text-xs text-muted-foreground font-mono">
                  {hour.toString().padStart(2, '0')}:00
                </span>
              </div>
            ))}
          </div>

          {/* Events column */}
          <div className={`relative ${isTodayDay ? 'bg-primary/[0.02]' : ''}`}>
            {/* Hour grid lines */}
            {hours.map((hour) => (
              <div
                key={hour}
                className="h-16 border-b border-border/50"
              />
            ))}

            {/* Events */}
            {dayEvents.map((event) => (
              <ScheduleEventCard
                key={event.id}
                event={event}
                onClick={() => onEventClick(event)}
                isSelected={selectedEventId === event.id}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default DayView;
