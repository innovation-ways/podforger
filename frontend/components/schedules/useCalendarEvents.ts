/**
 * useCalendarEvents Hook for F099: Schedule Calendar View
 *
 * Transforms schedules into calendar events by parsing CRON expressions
 * and calculating future run dates.
 */
'use client';

import { useMemo } from 'react';
import CronExpressionParser from 'cron-parser';
import type { UserScheduleWithPodcast } from '@/lib/hooks/useSchedules';

export type RunStatus = 'upcoming' | 'completed' | 'running';
export type StatusFilter = 'all' | 'active' | 'paused';

export interface CalendarEvent {
  id: string;
  scheduleId: number;
  schedule: UserScheduleWithPodcast;
  date: Date;
  status: RunStatus;
}

export interface ScheduleStats {
  total: number;
  active: number;
  paused: number;
}

export interface UseCalendarEventsOptions {
  schedules: UserScheduleWithPodcast[];
  startDate: Date;
  endDate: Date;
  statusFilter?: StatusFilter;
}

export interface UseCalendarEventsResult {
  events: CalendarEvent[];
  stats: ScheduleStats;
  isLoading: boolean;
}

/**
 * Custom hook that transforms schedules into calendar events
 * by parsing CRON expressions and calculating future run dates.
 */
export function useCalendarEvents({
  schedules,
  startDate,
  endDate,
  statusFilter = 'all',
}: UseCalendarEventsOptions): UseCalendarEventsResult {
  // Calculate stats from all schedules (not filtered)
  const stats = useMemo<ScheduleStats>(() => {
    if (!schedules) {
      return { total: 0, active: 0, paused: 0 };
    }
    return {
      total: schedules.length,
      active: schedules.filter((s) => s.isActive).length,
      paused: schedules.filter((s) => !s.isActive).length,
    };
  }, [schedules]);

  const events = useMemo<CalendarEvent[]>(() => {
    if (!schedules || schedules.length === 0) {
      return [];
    }

    const now = new Date();
    const filteredSchedules = schedules.filter((schedule) => {
      if (statusFilter === 'active') return schedule.isActive;
      if (statusFilter === 'paused') return !schedule.isActive;
      return true;
    });

    const allEvents: CalendarEvent[] = [];

    filteredSchedules.forEach((schedule) => {
      const cronEvents = generateEventsFromCron(
        schedule,
        startDate,
        endDate,
        now
      );
      allEvents.push(...cronEvents);
    });

    // Sort events by date
    allEvents.sort((a, b) => a.date.getTime() - b.date.getTime());

    return allEvents;
  }, [schedules, startDate, endDate, statusFilter]);

  return {
    events,
    stats,
    isLoading: false,
  };
}

/**
 * Generate calendar events from a schedule's CRON expression.
 */
function generateEventsFromCron(
  schedule: UserScheduleWithPodcast,
  startDate: Date,
  endDate: Date,
  now: Date
): CalendarEvent[] {
  const events: CalendarEvent[] = [];

  try {
    const options = {
      currentDate: new Date(startDate),
      endDate: new Date(endDate),
      tz: schedule.userTimezone || 'UTC',
    };

    const interval = CronExpressionParser.parse(schedule.cronExpression, options);

    // Iterate through all occurrences in the date range
    // eslint-disable-next-line no-constant-condition
    while (true) {
      try {
        const next = interval.next();
        const runDate = next.toDate();

        if (runDate > endDate) break;

        const status = getEventStatus(runDate, now);
        const event: CalendarEvent = {
          id: `${schedule.scheduleId}-${runDate.toISOString()}`,
          scheduleId: schedule.scheduleId,
          schedule,
          date: runDate,
          status,
        };

        events.push(event);
      } catch {
        // No more dates in range
        break;
      }
    }
  } catch {
    // Invalid cron expression - return empty array
    console.warn(
      `Invalid cron expression for schedule ${schedule.scheduleId}: ${schedule.cronExpression}`
    );
  }

  return events;
}

/**
 * Determine the status of an event based on its date relative to now.
 */
function getEventStatus(date: Date, now: Date): RunStatus {
  // Within 1 hour before now to 1 hour after could be "running"
  const oneHourMs = 60 * 60 * 1000;
  if (date.getTime() >= now.getTime() - oneHourMs && date.getTime() <= now.getTime() + oneHourMs) {
    // Very close to now - could be running
    if (date.getTime() <= now.getTime() && date.getTime() > now.getTime() - oneHourMs) {
      return 'running';
    }
  }

  if (date < now) {
    return 'completed';
  }

  return 'upcoming';
}

export default useCalendarEvents;
