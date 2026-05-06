/**
 * CalendarToolbar Component for F099: Schedule Calendar View
 *
 * Navigation controls, status filters, and view mode selectors for the calendar.
 */
'use client';

import { useMemo } from 'react';
import { ChevronLeft, ChevronRight, Plus } from 'lucide-react';
import { Button } from '@/components/ui/button';
import type { ViewMode } from './calendar-utils';
import type { StatusFilter } from './useCalendarEvents';

export interface CalendarToolbarProps {
  viewMode: ViewMode;
  onViewModeChange: (mode: ViewMode) => void;
  statusFilter: StatusFilter;
  onStatusFilterChange: (filter: StatusFilter) => void;
  currentDate: Date;
  onNavigate: (direction: 'prev' | 'next' | 'today') => void;
  onCreateSchedule: () => void;
}

export function CalendarToolbar({
  viewMode,
  onViewModeChange,
  statusFilter,
  onStatusFilterChange,
  currentDate,
  onNavigate,
  onCreateSchedule,
}: CalendarToolbarProps) {
  const dateLabel = useMemo(() => {
    const formatter = new Intl.DateTimeFormat('en-US', {
      month: 'long',
      year: 'numeric',
      ...(viewMode === 'day' && { day: 'numeric' }),
    });
    return formatter.format(currentDate);
  }, [currentDate, viewMode]);

  return (
    <div className="flex items-center justify-between px-6 py-4 bg-secondary/50 border-b border-border">
      {/* Left: Create + Navigation */}
      <div className="flex items-center gap-4">
        <Button
          onClick={onCreateSchedule}
          className="bg-primary hover:bg-primary/90 text-primary-foreground font-semibold rounded-xl shadow-lg shadow-primary/20"
        >
          <Plus className="w-4 h-4 mr-2" />
          Create Schedule
        </Button>

        <div className="h-8 w-px bg-border" />

        {/* Date Navigation */}
        <div className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => onNavigate('prev')}
            aria-label="Previous"
            className="rounded-lg"
          >
            <ChevronLeft className="w-5 h-5 text-muted-foreground" />
          </Button>

          <Button
            variant="outline"
            size="sm"
            onClick={() => onNavigate('today')}
            aria-label="Today"
            className="px-4 rounded-lg"
          >
            Today
          </Button>

          <Button
            variant="ghost"
            size="icon"
            onClick={() => onNavigate('next')}
            aria-label="Next"
            className="rounded-lg"
          >
            <ChevronRight className="w-5 h-5 text-muted-foreground" />
          </Button>
        </div>

        <h2 className="text-xl font-semibold text-foreground min-w-[200px]">
          {dateLabel}
        </h2>
      </div>

      {/* Right: Controls */}
      <div className="flex items-center gap-3">
        {/* Status Filter */}
        <div className="flex items-center gap-1 p-1 bg-card rounded-xl border border-border">
          {(['all', 'active', 'paused'] as StatusFilter[]).map((filter) => (
            <Button
              key={filter}
              variant={statusFilter === filter ? 'secondary' : 'ghost'}
              size="sm"
              onClick={() => onStatusFilterChange(filter)}
              aria-label={filter}
              className={`
                px-4 py-1.5 text-sm font-medium rounded-lg capitalize
                ${statusFilter === filter
                  ? 'bg-secondary text-foreground shadow-sm'
                  : 'text-muted-foreground hover:text-foreground'
                }
              `}
            >
              {filter}
            </Button>
          ))}
        </div>

        {/* View Mode Selector */}
        <div className="flex items-center gap-1 p-1 bg-card rounded-xl border border-border">
          {(['month', 'week', 'day'] as ViewMode[]).map((mode) => (
            <Button
              key={mode}
              variant={viewMode === mode ? 'default' : 'ghost'}
              size="sm"
              onClick={() => onViewModeChange(mode)}
              aria-label={mode}
              className={`
                px-4 py-1.5 text-sm font-medium rounded-lg capitalize
                ${viewMode === mode
                  ? 'bg-primary text-primary-foreground shadow-sm'
                  : 'text-muted-foreground hover:text-foreground'
                }
              `}
            >
              {mode}
            </Button>
          ))}
        </div>
      </div>
    </div>
  );
}

export default CalendarToolbar;
