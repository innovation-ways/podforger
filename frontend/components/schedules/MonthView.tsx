/**
 * MonthView Component for F099: Schedule Calendar View
 *
 * Monthly calendar grid showing all days of the month with compact event cards.
 */
'use client';

import { useMemo } from 'react';
import { getMonthDays, isToday, isSameDay } from './calendar-utils';
import { ScheduleEventCard } from './ScheduleEventCard';
import type { CalendarEvent } from './useCalendarEvents';

export interface MonthViewProps {
  currentDate: Date;
  events: CalendarEvent[];
  onEventClick: (event: CalendarEvent) => void;
  selectedEventId: string | null;
}

const WEEKDAY_NAMES = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MAX_VISIBLE_EVENTS = 3;

export function MonthView({
  currentDate,
  events,
  onEventClick,
  selectedEventId,
}: MonthViewProps) {
  const monthDays = useMemo(() => getMonthDays(currentDate), [currentDate]);
  const currentMonth = currentDate.getMonth();

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Header with weekday names */}
      <div className="grid grid-cols-7 bg-secondary/80 border-b border-border">
        {WEEKDAY_NAMES.map((day) => (
          <div
            key={day}
            className="p-3 text-center text-xs font-medium text-muted-foreground uppercase tracking-wider border-r border-border last:border-r-0"
          >
            {day}
          </div>
        ))}
      </div>

      {/* Calendar grid */}
      <div className="flex-1 grid grid-cols-7 auto-rows-fr overflow-auto schedule-calendar-scroll">
        {monthDays.map((day, index) => {
          const isTodayDay = isToday(day);
          const isCurrentMonth = day.getMonth() === currentMonth;
          const dayEvents = events.filter((event) => isSameDay(event.date, day));
          const visibleEvents = dayEvents.slice(0, MAX_VISIBLE_EVENTS);
          const hiddenCount = dayEvents.length - MAX_VISIBLE_EVENTS;

          return (
            <div
              key={index}
              className={`
                min-h-[100px] p-2 border-r border-b border-border last:border-r-0
                ${isTodayDay ? 'bg-primary/5' : ''}
                ${!isCurrentMonth ? 'bg-muted/30' : ''}
              `}
            >
              {/* Day number */}
              <div className="flex items-center justify-between mb-1">
                <span
                  className={`
                    text-sm font-medium tabular-nums
                    ${isTodayDay ? 'w-7 h-7 rounded-full bg-primary text-primary-foreground flex items-center justify-center' : ''}
                    ${!isCurrentMonth ? 'text-muted-foreground' : 'text-foreground'}
                  `}
                >
                  {day.getDate()}
                </span>
              </div>

              {/* Events */}
              <div className="space-y-1">
                {visibleEvents.map((event) => (
                  <ScheduleEventCard
                    key={event.id}
                    event={event}
                    onClick={() => onEventClick(event)}
                    isSelected={selectedEventId === event.id}
                    compact
                  />
                ))}

                {/* More events indicator */}
                {hiddenCount > 0 && (
                  <p className="text-xs text-muted-foreground font-medium px-2">
                    +{hiddenCount} more
                  </p>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default MonthView;
