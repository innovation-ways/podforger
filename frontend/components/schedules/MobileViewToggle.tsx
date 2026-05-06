/**
 * MobileViewToggle Component for F099: Schedule Calendar View
 *
 * Toggle between calendar and agenda views on mobile devices.
 * Hidden on desktop (md: breakpoint and above).
 */
'use client';

import { LayoutGrid, List } from 'lucide-react';

export type MobileViewType = 'calendar' | 'agenda';

export interface MobileViewToggleProps {
  view: MobileViewType;
  onViewChange: (view: MobileViewType) => void;
}

export function MobileViewToggle({ view, onViewChange }: MobileViewToggleProps) {
  return (
    <div
      className="md:hidden flex items-center justify-center p-4 bg-secondary/80 border-b border-border"
      data-testid="mobile-view-toggle"
    >
      <div className="flex items-center gap-1 p-1 bg-background rounded-xl border border-border">
        <button
          onClick={() => onViewChange('calendar')}
          className={`
            flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium
            transition-all duration-200
            ${
              view === 'calendar'
                ? 'bg-primary text-primary-foreground shadow-sm'
                : 'text-muted-foreground hover:text-foreground'
            }
          `}
          aria-pressed={view === 'calendar'}
          aria-label="Calendar view"
          data-testid="calendar-toggle-btn"
        >
          <LayoutGrid className="w-4 h-4" />
          Calendar
        </button>
        <button
          onClick={() => onViewChange('agenda')}
          className={`
            flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium
            transition-all duration-200
            ${
              view === 'agenda'
                ? 'bg-primary text-primary-foreground shadow-sm'
                : 'text-muted-foreground hover:text-foreground'
            }
          `}
          aria-pressed={view === 'agenda'}
          aria-label="Agenda view"
          data-testid="agenda-toggle-btn"
        >
          <List className="w-4 h-4" />
          Agenda
        </button>
      </div>
    </div>
  );
}

export default MobileViewToggle;
