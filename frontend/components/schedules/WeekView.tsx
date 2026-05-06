/**
 * WeekView Component for F099: Schedule Calendar View
 *
 * 7-day calendar grid with time column. Default view for the schedule calendar.
 * Shows events positioned by time with today highlighting.
 */
'use client';

import { useMemo } from 'react';
import { getWeekDays, getDayHours, isToday, isSameDay } from './calendar-utils';
import { ScheduleEventCard } from './ScheduleEventCard';
import type { CalendarEvent } from './useCalendarEvents';

export interface WeekViewProps {
  currentDate: Date;
  events: CalendarEvent[];
  onEventClick: (event: CalendarEvent) => void;
  selectedEventId: string | null;
}

export function WeekView({
  currentDate,
  events,
  onEventClick,
  selectedEventId,
}: WeekViewProps) {
  const weekDays = useMemo(() => getWeekDays(currentDate), [currentDate]);
  const hours = useMemo(() => getDayHours(), []);

  return (
    <div className="flex-1 overflow-auto schedule-calendar-scroll">
      {/* Header with day names */}
      <div className="sticky top-0 z-10 grid grid-cols-[80px_repeat(7,1fr)] bg-secondary/80 backdrop-blur-sm border-b border-border">
        {/* Empty cell for time column */}
        <div className="p-4 border-r border-border" />

        {/* Day headers */}
        {weekDays.map((day, i) => {
          const isTodayDay = isToday(day);
          return (
            <div
              key={i}
              className={`
                p-4 text-center border-r border-border last:border-r-0
                ${isTodayDay ? 'bg-primary/5' : ''}
              `}
            >
              <p className="text-xs text-muted-foreground uppercase tracking-wider mb-1">
                {day.toLocaleDateString('en-US', { weekday: 'short' })}
              </p>
              <p className={`
                text-2xl font-semibold tabular-nums
                ${isTodayDay ? 'text-primary' : 'text-foreground'}
              `}>
                {day.getDate()}
              </p>
              {isTodayDay && (
                <div className="mt-2 mx-auto w-2 h-2 rounded-full bg-primary animate-pulse" />
              )}
            </div>
          );
        })}
      </div>

      {/* Time Grid */}
      <div className="grid grid-cols-[80px_repeat(7,1fr)]">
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

        {/* Day columns */}
        {weekDays.map((day, dayIndex) => {
          const isTodayDay = isToday(day);
          const dayEvents = events.filter((event) =>
            isSameDay(event.date, day)
          );

          return (
            <div
              key={dayIndex}
              className={`
                relative border-r border-border last:border-r-0
                ${isTodayDay ? 'bg-primary/[0.02]' : ''}
              `}
            >
              {/* Hour grid lines */}
              {hours.map((hour) => (
                <div
                  key={hour}
                  className="h-16 border-b border-border/50"
                />
              ))}

              {/* Events for this day */}
              {dayEvents.map((event) => (
                <ScheduleEventCard
                  key={event.id}
                  event={event}
                  onClick={() => onEventClick(event)}
                  isSelected={selectedEventId === event.id}
                />
              ))}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default WeekView;
