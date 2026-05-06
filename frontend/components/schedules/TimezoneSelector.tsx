'use client';

import { useMemo, useState } from 'react';
import { Globe, Search } from 'lucide-react';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { cn } from '@/lib/utils';

// IANA timezone list per DD-F060 Appendix A
interface TimezoneOption {
  value: string;
  label: string;
  offset: string;
  region: string;
}

const COMMON_TIMEZONES: TimezoneOption[] = [
  // Americas
  { value: 'America/New_York', label: 'Eastern Time (US)', offset: 'UTC-05:00', region: 'Americas' },
  { value: 'America/Chicago', label: 'Central Time (US)', offset: 'UTC-06:00', region: 'Americas' },
  { value: 'America/Denver', label: 'Mountain Time (US)', offset: 'UTC-07:00', region: 'Americas' },
  { value: 'America/Los_Angeles', label: 'Pacific Time (US)', offset: 'UTC-08:00', region: 'Americas' },
  { value: 'America/Anchorage', label: 'Alaska Time', offset: 'UTC-09:00', region: 'Americas' },
  { value: 'America/Sao_Paulo', label: 'Brasilia Time', offset: 'UTC-03:00', region: 'Americas' },
  { value: 'America/Toronto', label: 'Eastern Time (Canada)', offset: 'UTC-05:00', region: 'Americas' },
  { value: 'America/Vancouver', label: 'Pacific Time (Canada)', offset: 'UTC-08:00', region: 'Americas' },
  { value: 'America/Mexico_City', label: 'Central Time (Mexico)', offset: 'UTC-06:00', region: 'Americas' },

  // Europe
  { value: 'UTC', label: 'UTC (Coordinated Universal Time)', offset: 'UTC+00:00', region: 'UTC' },
  { value: 'Europe/London', label: 'British Time', offset: 'UTC+00:00', region: 'Europe' },
  { value: 'Europe/Paris', label: 'Central European Time', offset: 'UTC+01:00', region: 'Europe' },
  { value: 'Europe/Berlin', label: 'Central European Time (DE)', offset: 'UTC+01:00', region: 'Europe' },
  { value: 'Europe/Amsterdam', label: 'Amsterdam Time', offset: 'UTC+01:00', region: 'Europe' },
  { value: 'Europe/Madrid', label: 'Madrid Time', offset: 'UTC+01:00', region: 'Europe' },
  { value: 'Europe/Rome', label: 'Rome Time', offset: 'UTC+01:00', region: 'Europe' },
  { value: 'Europe/Moscow', label: 'Moscow Time', offset: 'UTC+03:00', region: 'Europe' },
  { value: 'Europe/Istanbul', label: 'Turkey Time', offset: 'UTC+03:00', region: 'Europe' },

  // Asia
  { value: 'Asia/Dubai', label: 'Gulf Standard Time', offset: 'UTC+04:00', region: 'Asia' },
  { value: 'Asia/Kolkata', label: 'India Standard Time', offset: 'UTC+05:30', region: 'Asia' },
  { value: 'Asia/Bangkok', label: 'Indochina Time', offset: 'UTC+07:00', region: 'Asia' },
  { value: 'Asia/Singapore', label: 'Singapore Time', offset: 'UTC+08:00', region: 'Asia' },
  { value: 'Asia/Shanghai', label: 'China Standard Time', offset: 'UTC+08:00', region: 'Asia' },
  { value: 'Asia/Hong_Kong', label: 'Hong Kong Time', offset: 'UTC+08:00', region: 'Asia' },
  { value: 'Asia/Tokyo', label: 'Japan Standard Time', offset: 'UTC+09:00', region: 'Asia' },
  { value: 'Asia/Seoul', label: 'Korea Standard Time', offset: 'UTC+09:00', region: 'Asia' },

  // Pacific & Oceania
  { value: 'Australia/Sydney', label: 'Australian Eastern Time', offset: 'UTC+11:00', region: 'Pacific' },
  { value: 'Australia/Melbourne', label: 'Melbourne Time', offset: 'UTC+11:00', region: 'Pacific' },
  { value: 'Australia/Perth', label: 'Australian Western Time', offset: 'UTC+08:00', region: 'Pacific' },
  { value: 'Pacific/Auckland', label: 'New Zealand Time', offset: 'UTC+13:00', region: 'Pacific' },
  { value: 'Pacific/Honolulu', label: 'Hawaii Time', offset: 'UTC-10:00', region: 'Pacific' },
];

interface TimezoneSelectorProps {
  value: string;
  onChange: (timezone: string) => void;
  className?: string;
  showLabel?: boolean;
  disabled?: boolean;
}

/**
 * Get current UTC offset for a timezone (accounts for DST)
 */
function getCurrentOffset(timezone: string): string {
  try {
    const now = new Date();
    const formatter = new Intl.DateTimeFormat('en-US', {
      timeZone: timezone,
      timeZoneName: 'shortOffset',
    });
    const parts = formatter.formatToParts(now);
    const offsetPart = parts.find((p) => p.type === 'timeZoneName');
    return offsetPart?.value || '';
  } catch {
    return '';
  }
}

/**
 * Timezone selector with searchable dropdown
 */
export function TimezoneSelector({
  value,
  onChange,
  className,
  showLabel = true,
  disabled = false,
}: TimezoneSelectorProps) {
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState('');

  // Filter timezones based on search
  const filteredTimezones = useMemo(() => {
    if (!search) return COMMON_TIMEZONES;
    const searchLower = search.toLowerCase();
    return COMMON_TIMEZONES.filter(
      (tz) =>
        tz.label.toLowerCase().includes(searchLower) ||
        tz.value.toLowerCase().includes(searchLower) ||
        tz.offset.toLowerCase().includes(searchLower) ||
        tz.region.toLowerCase().includes(searchLower)
    );
  }, [search]);

  // Group by region
  const groupedTimezones = useMemo(() => {
    const groups: Record<string, TimezoneOption[]> = {};
    for (const tz of filteredTimezones) {
      if (!groups[tz.region]) {
        groups[tz.region] = [];
      }
      groups[tz.region].push(tz);
    }
    return groups;
  }, [filteredTimezones]);

  const selectedTimezone = COMMON_TIMEZONES.find((tz) => tz.value === value);
  const currentOffset = value ? getCurrentOffset(value) : '';

  return (
    <div className={cn('space-y-2', className)}>
      {showLabel && (
        <Label className="flex items-center gap-1">
          <Globe className="w-4 h-4" />
          Timezone
        </Label>
      )}

      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger asChild>
          <Button
            variant="outline"
            role="combobox"
            aria-expanded={open}
            className="w-full justify-between"
            disabled={disabled}
          >
            <span className="flex items-center gap-2 truncate">
              {selectedTimezone ? (
                <>
                  <span>{selectedTimezone.label}</span>
                  <span className="text-xs text-gray-500">({currentOffset})</span>
                </>
              ) : (
                'Select timezone...'
              )}
            </span>
            <Globe className="ml-2 h-4 w-4 shrink-0 opacity-50" />
          </Button>
        </PopoverTrigger>
        <PopoverContent className="w-80 p-0" align="start">
          <div className="p-2 border-b">
            <div className="relative">
              <Search className="absolute left-2 top-2.5 h-4 w-4 text-gray-400" />
              <Input
                placeholder="Search timezones..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-8"
              />
            </div>
          </div>
          <div className="max-h-64 overflow-y-auto p-1">
            {Object.entries(groupedTimezones).map(([region, timezones]) => (
              <div key={region}>
                <div className="px-2 py-1.5 text-xs font-semibold text-gray-500">
                  {region}
                </div>
                {timezones.map((tz) => (
                  <button
                    key={tz.value}
                    className={cn(
                      'w-full flex items-center justify-between px-2 py-1.5 text-sm rounded hover:bg-gray-100 dark:hover:bg-gray-800',
                      value === tz.value && 'bg-blue-50 dark:bg-blue-900/20'
                    )}
                    onClick={() => {
                      onChange(tz.value);
                      setOpen(false);
                      setSearch('');
                    }}
                  >
                    <span>{tz.label}</span>
                    <span className="text-xs text-gray-500">{tz.offset}</span>
                  </button>
                ))}
              </div>
            ))}
            {filteredTimezones.length === 0 && (
              <div className="px-2 py-4 text-sm text-gray-500 text-center">
                No timezones found
              </div>
            )}
          </div>
        </PopoverContent>
      </Popover>

      <p className="text-xs text-gray-500">
        Times will be displayed in this timezone
      </p>
    </div>
  );
}

/**
 * Simple timezone select (without search)
 */
export function TimezoneSelect({
  value,
  onChange,
  className,
  disabled = false,
}: Omit<TimezoneSelectorProps, 'showLabel'>) {
  return (
    <Select value={value} onValueChange={onChange} disabled={disabled}>
      <SelectTrigger className={className}>
        <SelectValue placeholder="Select timezone">
          {COMMON_TIMEZONES.find((tz) => tz.value === value)?.label || value}
        </SelectValue>
      </SelectTrigger>
      <SelectContent>
        {COMMON_TIMEZONES.map((tz) => (
          <SelectItem key={tz.value} value={tz.value}>
            <div className="flex items-center justify-between gap-2">
              <span>{tz.label}</span>
              <span className="text-xs text-gray-500">{tz.offset}</span>
            </div>
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

// Export timezone list for use in CronPresetSelect
export { COMMON_TIMEZONES };
export type { TimezoneOption };
