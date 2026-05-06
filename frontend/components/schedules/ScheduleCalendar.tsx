/**
 * ScheduleCalendar Component for F099: Schedule Calendar View
 *
 * Main container component that brings together all calendar components.
 * Manages state for view mode, filters, navigation, and event selection.
 */
'use client';

import { useState, useMemo, useCallback } from 'react';
import { StatsBar } from './StatsBar';
import { CalendarToolbar } from './CalendarToolbar';
import { WeekView } from './WeekView';
import { MonthView } from './MonthView';
import { DayView } from './DayView';
import { AgendaView } from './AgendaView';
import { MobileViewToggle, type MobileViewType } from './MobileViewToggle';
import { ScheduleSidePanel } from './ScheduleSidePanel';
import { useCalendarEvents, type CalendarEvent, type StatusFilter } from './useCalendarEvents';
import { getDateRangeForView, navigateDate, isSameDay, type ViewMode } from './calendar-utils';
import type { UserScheduleWithPodcast } from '@/lib/hooks/useSchedules';

export interface ScheduleCalendarProps {
  schedules: UserScheduleWithPodcast[];
  isLoading?: boolean;
  onCreateSchedule: () => void;
  onToggleActive: (
    podcastId: number,
    scheduleId: number,
    isActive: boolean
  ) => Promise<void>;
  onGenerateEpisode: (podcastId: number, scheduleId: number) => Promise<void>;
  isGenerating?: boolean;
  isTogglingStatus?: boolean;
}

export function ScheduleCalendar({
  schedules,
  isLoading = false,
  onCreateSchedule,
  onToggleActive,
  onGenerateEpisode,
  isGenerating = false,
  isTogglingStatus = false,
}: ScheduleCalendarProps) {
  // View state
  const [viewMode, setViewMode] = useState<ViewMode>('week');
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');
  const [currentDate, setCurrentDate] = useState(new Date());
  const [selectedEvent, setSelectedEvent] = useState<CalendarEvent | null>(null);
  const [mobileView, setMobileView] = useState<MobileViewType>('calendar');

  // Calculate date range for current view
  const dateRange = useMemo(
    () => getDateRangeForView(currentDate, viewMode),
    [currentDate, viewMode]
  );

  // Get calendar events using the hook
  const { events, stats } = useCalendarEvents({
    schedules,
    startDate: dateRange.start,
    endDate: dateRange.end,
    statusFilter,
  });

  // Calculate running today count - count unique schedules that have events today
  const runningToday = useMemo(() => {
    const today = new Date();
    const todayEvents = events.filter((event) => isSameDay(event.date, today));
    // Count unique schedules, not total events (in case a schedule runs multiple times per day)
    const uniqueScheduleIds = new Set(todayEvents.map((event) => event.scheduleId));
    return uniqueScheduleIds.size;
  }, [events]);

  // Navigation handler
  const handleNavigate = useCallback(
    (direction: 'prev' | 'next' | 'today') => {
      setCurrentDate(navigateDate(currentDate, direction, viewMode));
    },
    [currentDate, viewMode]
  );

  // Event click handler
  const handleEventClick = useCallback((event: CalendarEvent) => {
    setSelectedEvent(event);
  }, []);

  // Close panel handler
  const handleClosePanel = useCallback(() => {
    setSelectedEvent(null);
  }, []);

  // Toggle active handler
  const handleToggleActive = useCallback(
    async (scheduleId: number, isActive: boolean) => {
      if (selectedEvent) {
        await onToggleActive(
          selectedEvent.schedule.podcastId,
          scheduleId,
          isActive
        );
      }
    },
    [selectedEvent, onToggleActive]
  );

  // Generate episode handler
  const handleGenerateEpisode = useCallback(
    async (scheduleId: number) => {
      if (selectedEvent) {
        await onGenerateEpisode(
          selectedEvent.schedule.podcastId,
          scheduleId
        );
      }
    },
    [selectedEvent, onGenerateEpisode]
  );

  // Render calendar view based on mode
  const renderCalendarView = () => {
    const commonProps = {
      currentDate,
      events,
      onEventClick: handleEventClick,
      selectedEventId: selectedEvent?.id ?? null,
    };

    switch (viewMode) {
      case 'month':
        return <MonthView {...commonProps} />;
      case 'day':
        return <DayView {...commonProps} />;
      case 'week':
      default:
        return <WeekView {...commonProps} />;
    }
  };

  // Render mobile view based on toggle
  const renderMobileView = () => {
    if (mobileView === 'agenda') {
      return (
        <AgendaView
          events={events}
          onEventClick={handleEventClick}
          selectedEventId={selectedEvent?.id ?? null}
        />
      );
    }
    return renderCalendarView();
  };

  return (
    <div
      className="h-full flex flex-col bg-background"
      data-testid="schedule-calendar"
    >
      {/* Stats Bar */}
      <StatsBar
        total={stats.total}
        active={stats.active}
        paused={stats.paused}
        runningToday={runningToday}
      />

      {/* Toolbar */}
      <CalendarToolbar
        viewMode={viewMode}
        onViewModeChange={setViewMode}
        statusFilter={statusFilter}
        onStatusFilterChange={setStatusFilter}
        currentDate={currentDate}
        onNavigate={handleNavigate}
        onCreateSchedule={onCreateSchedule}
      />

      {/* Mobile View Toggle (hidden on md+) */}
      <MobileViewToggle view={mobileView} onViewChange={setMobileView} />

      {/* Calendar Content */}
      <div className="flex-1 overflow-hidden">
        {isLoading ? (
          <div className="flex items-center justify-center h-full">
            <div className="flex flex-col items-center gap-4">
              <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin" />
              <p className="text-sm text-muted-foreground">Loading schedules...</p>
            </div>
          </div>
        ) : (
          <>
            {/* Desktop: Show calendar view */}
            <div className="hidden md:flex h-full">{renderCalendarView()}</div>

            {/* Mobile: Show based on toggle */}
            <div className="md:hidden h-full">{renderMobileView()}</div>
          </>
        )}
      </div>

      {/* Side Panel */}
      <ScheduleSidePanel
        event={selectedEvent}
        onClose={handleClosePanel}
        onToggleActive={handleToggleActive}
        onGenerateEpisode={handleGenerateEpisode}
        isGenerating={isGenerating}
        isTogglingStatus={isTogglingStatus}
      />
    </div>
  );
}

export default ScheduleCalendar;
