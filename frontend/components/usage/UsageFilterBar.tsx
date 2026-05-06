/**
 * F094: UsageFilterBar Component
 *
 * Filter controls for usage history:
 * - Type filter chips (All, Purchases, Consumption, Grants)
 * - Date preset dropdown with custom range option
 */

'use client';

import { useState } from 'react';
import { Calendar as CalendarIcon, ChevronDown, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { DateRangePicker, type DateRange } from '@/components/ui/date-range-picker';
import { cn } from '@/lib/utils';
import { format } from 'date-fns';
import type { UsageEventType } from '@/src/types/api/usage.generated';

// ============================================================================
// Types
// ============================================================================

export type DatePreset = 'month' | '3months' | '6months' | 'custom';

interface UsageFilterBarProps {
  /** Currently selected event types */
  selectedTypes: UsageEventType[];
  /** Handler for type filter changes */
  onTypesChange: (types: UsageEventType[]) => void;
  /** Current date preset */
  datePreset: DatePreset;
  /** Handler for date preset changes */
  onDatePresetChange: (preset: DatePreset) => void;
  /** Custom date range (when preset is 'custom') */
  customDateRange?: DateRange;
  /** Handler for custom date changes */
  onCustomDateChange: (range: DateRange | undefined) => void;
}

// ============================================================================
// Constants
// ============================================================================

const TYPE_FILTERS: { value: UsageEventType[] | null; label: string }[] = [
  { value: null, label: 'All' },
  { value: ['purchase', 'monthly_quota', 'manual_grant'], label: 'Credits' },
  { value: ['consumption'], label: 'Usage' },
  { value: ['expired'], label: 'Expired' },
];

const DATE_PRESETS: { value: DatePreset; label: string }[] = [
  { value: 'month', label: 'Last month' },
  { value: '3months', label: 'Last 3 months' },
  { value: '6months', label: 'Last 6 months' },
  { value: 'custom', label: 'Custom range' },
];

// ============================================================================
// Helper Functions
// ============================================================================

/**
 * Check if types array matches a filter value
 */
function typesMatchFilter(
  selected: UsageEventType[],
  filterValue: UsageEventType[] | null
): boolean {
  if (filterValue === null) {
    return selected.length === 0;
  }
  if (selected.length !== filterValue.length) {
    return false;
  }
  return filterValue.every((t) => selected.includes(t));
}

/**
 * Get label for current date filter selection
 */
function getDateFilterLabel(
  preset: DatePreset,
  customRange?: DateRange
): string {
  if (preset === 'custom' && customRange?.from) {
    if (customRange.to) {
      return `${format(customRange.from, 'MMM d')} - ${format(customRange.to, 'MMM d')}`;
    }
    return `From ${format(customRange.from, 'MMM d')}`;
  }
  return DATE_PRESETS.find((p) => p.value === preset)?.label || 'Last month';
}

// ============================================================================
// Component
// ============================================================================

/**
 * UsageFilterBar - Filter controls for usage history
 *
 * Layout:
 * - Type chips in horizontal row (scrollable on mobile)
 * - Date dropdown on the right
 *
 * @param selectedTypes - Currently selected event types
 * @param onTypesChange - Handler for type changes
 * @param datePreset - Current date preset
 * @param onDatePresetChange - Handler for preset changes
 * @param customDateRange - Custom date range when preset is 'custom'
 * @param onCustomDateChange - Handler for custom range changes
 */
export function UsageFilterBar({
  selectedTypes,
  onTypesChange,
  datePreset,
  onDatePresetChange,
  customDateRange,
  onCustomDateChange,
}: UsageFilterBarProps) {
  const [isCalendarOpen, setIsCalendarOpen] = useState(false);

  const handleTypeClick = (filterValue: UsageEventType[] | null) => {
    if (filterValue === null) {
      onTypesChange([]);
    } else {
      onTypesChange(filterValue);
    }
  };

  const handleDatePresetChange = (preset: DatePreset) => {
    onDatePresetChange(preset);
    if (preset !== 'custom') {
      onCustomDateChange(undefined);
      setIsCalendarOpen(false);
    } else {
      setIsCalendarOpen(true);
    }
  };

  const handleCustomDateSelect = (range: DateRange | undefined) => {
    onCustomDateChange(range);
    if (range?.from && range?.to) {
      setIsCalendarOpen(false);
    }
  };

  const hasActiveFilters = selectedTypes.length > 0 || datePreset !== 'month';

  return (
    <div
      className="flex flex-wrap items-center gap-2"
      data-testid="usage-filter-bar"
    >
      {/* Type Filter Chips */}
      <div className="flex gap-2 overflow-x-auto pb-1 -mb-1 scrollbar-hide">
        {TYPE_FILTERS.map((filter) => {
          const isActive = typesMatchFilter(selectedTypes, filter.value);
          return (
            <button
              key={filter.label}
              type="button"
              onClick={() => handleTypeClick(filter.value)}
              className={cn(
                'px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition-all duration-200',
                isActive
                  ? 'bg-primary text-primary-foreground shadow-sm'
                  : 'bg-white/5 text-muted-foreground hover:bg-white/10 hover:text-foreground'
              )}
              data-testid={`type-filter-${filter.label.toLowerCase()}`}
            >
              {filter.label}
            </button>
          );
        })}
      </div>

      {/* Spacer */}
      <div className="flex-1" />

      {/* Date Filter */}
      {datePreset === 'custom' ? (
        <Popover open={isCalendarOpen} onOpenChange={setIsCalendarOpen}>
          <PopoverTrigger asChild>
            <Button
              variant="outline"
              size="sm"
              className={cn(
                'h-9 px-3 rounded-full border-white/20 bg-white/5 hover:bg-white/10 hover:border-white/30 transition-all',
                'bg-primary/20 border-primary/50 text-primary'
              )}
              data-testid="date-filter-button"
            >
              <CalendarIcon className="w-4 h-4 mr-2" />
              <span className="truncate max-w-[140px]">
                {getDateFilterLabel(datePreset, customDateRange)}
              </span>
              <ChevronDown className="w-4 h-4 ml-2 opacity-60" />
            </Button>
          </PopoverTrigger>
          <PopoverContent
            className="w-auto p-0 border-0 bg-transparent shadow-none"
            align="end"
          >
            <DateRangePicker
              value={customDateRange}
              onChange={handleCustomDateSelect}
              onClose={() => {
                if (!customDateRange?.from) {
                  onDatePresetChange('month');
                }
                setIsCalendarOpen(false);
              }}
              maxDate={new Date()}
            />
          </PopoverContent>
        </Popover>
      ) : (
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button
              variant="outline"
              size="sm"
              className={cn(
                'h-9 px-3 rounded-full border-white/20 bg-white/5 hover:bg-white/10 hover:border-white/30 transition-all',
                datePreset !== 'month' &&
                  'bg-primary/20 border-primary/50 text-primary'
              )}
              data-testid="date-filter-button"
            >
              <CalendarIcon className="w-4 h-4 mr-2" />
              <span className="truncate max-w-[140px]">
                {getDateFilterLabel(datePreset, customDateRange)}
              </span>
              <ChevronDown className="w-4 h-4 ml-2 opacity-60" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            {DATE_PRESETS.map((preset) => (
              <DropdownMenuItem
                key={preset.value}
                onClick={() => handleDatePresetChange(preset.value)}
                className={cn(datePreset === preset.value && 'bg-primary/10')}
              >
                <CalendarIcon className="w-4 h-4 mr-2 opacity-60" />
                {preset.label}
              </DropdownMenuItem>
            ))}
          </DropdownMenuContent>
        </DropdownMenu>
      )}

      {/* Clear Filters (shown when filters active) */}
      {hasActiveFilters && (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => {
            onTypesChange([]);
            onDatePresetChange('month');
            onCustomDateChange(undefined);
          }}
          className="h-9 px-2 rounded-full hover:bg-white/10 text-muted-foreground hover:text-foreground"
          data-testid="clear-all-filters"
        >
          <X className="w-4 h-4 mr-1" />
          Clear
        </Button>
      )}
    </div>
  );
}
