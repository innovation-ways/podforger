'use client';

import { useMemo, useState } from 'react';
import { Globe, Search, Check } from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from '@/components/ui/command';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { cn } from '@/lib/utils';

// Common timezones organized by region
const TIMEZONE_GROUPS: Record<string, Array<{ value: string; label: string; offset: string }>> = {
  'Americas': [
    { value: 'America/New_York', label: 'Eastern Time (US & Canada)', offset: '-05:00' },
    { value: 'America/Chicago', label: 'Central Time (US & Canada)', offset: '-06:00' },
    { value: 'America/Denver', label: 'Mountain Time (US & Canada)', offset: '-07:00' },
    { value: 'America/Los_Angeles', label: 'Pacific Time (US & Canada)', offset: '-08:00' },
    { value: 'America/Anchorage', label: 'Alaska', offset: '-09:00' },
    { value: 'Pacific/Honolulu', label: 'Hawaii', offset: '-10:00' },
    { value: 'America/Toronto', label: 'Eastern Time (Canada)', offset: '-05:00' },
    { value: 'America/Vancouver', label: 'Pacific Time (Canada)', offset: '-08:00' },
    { value: 'America/Mexico_City', label: 'Mexico City', offset: '-06:00' },
    { value: 'America/Sao_Paulo', label: 'Brasilia', offset: '-03:00' },
    { value: 'America/Buenos_Aires', label: 'Buenos Aires', offset: '-03:00' },
    { value: 'America/Santiago', label: 'Santiago', offset: '-03:00' },
    { value: 'America/Lima', label: 'Lima', offset: '-05:00' },
    { value: 'America/Bogota', label: 'Bogota', offset: '-05:00' },
  ],
  'Europe': [
    { value: 'Europe/London', label: 'London, Dublin', offset: '+00:00' },
    { value: 'Europe/Paris', label: 'Paris, Madrid, Rome', offset: '+01:00' },
    { value: 'Europe/Berlin', label: 'Berlin, Amsterdam', offset: '+01:00' },
    { value: 'Europe/Brussels', label: 'Brussels', offset: '+01:00' },
    { value: 'Europe/Vienna', label: 'Vienna', offset: '+01:00' },
    { value: 'Europe/Stockholm', label: 'Stockholm', offset: '+01:00' },
    { value: 'Europe/Warsaw', label: 'Warsaw', offset: '+01:00' },
    { value: 'Europe/Prague', label: 'Prague', offset: '+01:00' },
    { value: 'Europe/Athens', label: 'Athens, Bucharest', offset: '+02:00' },
    { value: 'Europe/Helsinki', label: 'Helsinki', offset: '+02:00' },
    { value: 'Europe/Kiev', label: 'Kyiv', offset: '+02:00' },
    { value: 'Europe/Moscow', label: 'Moscow', offset: '+03:00' },
    { value: 'Europe/Istanbul', label: 'Istanbul', offset: '+03:00' },
  ],
  'Asia & Pacific': [
    { value: 'Asia/Dubai', label: 'Dubai', offset: '+04:00' },
    { value: 'Asia/Karachi', label: 'Karachi', offset: '+05:00' },
    { value: 'Asia/Kolkata', label: 'Mumbai, Delhi', offset: '+05:30' },
    { value: 'Asia/Dhaka', label: 'Dhaka', offset: '+06:00' },
    { value: 'Asia/Bangkok', label: 'Bangkok', offset: '+07:00' },
    { value: 'Asia/Jakarta', label: 'Jakarta', offset: '+07:00' },
    { value: 'Asia/Singapore', label: 'Singapore', offset: '+08:00' },
    { value: 'Asia/Hong_Kong', label: 'Hong Kong', offset: '+08:00' },
    { value: 'Asia/Shanghai', label: 'Beijing, Shanghai', offset: '+08:00' },
    { value: 'Asia/Taipei', label: 'Taipei', offset: '+08:00' },
    { value: 'Asia/Seoul', label: 'Seoul', offset: '+09:00' },
    { value: 'Asia/Tokyo', label: 'Tokyo', offset: '+09:00' },
    { value: 'Australia/Sydney', label: 'Sydney', offset: '+11:00' },
    { value: 'Australia/Melbourne', label: 'Melbourne', offset: '+11:00' },
    { value: 'Australia/Brisbane', label: 'Brisbane', offset: '+10:00' },
    { value: 'Australia/Perth', label: 'Perth', offset: '+08:00' },
    { value: 'Pacific/Auckland', label: 'Auckland', offset: '+13:00' },
    { value: 'Pacific/Fiji', label: 'Fiji', offset: '+12:00' },
  ],
  'Africa & Middle East': [
    { value: 'Africa/Cairo', label: 'Cairo', offset: '+02:00' },
    { value: 'Africa/Johannesburg', label: 'Johannesburg', offset: '+02:00' },
    { value: 'Africa/Lagos', label: 'Lagos', offset: '+01:00' },
    { value: 'Africa/Nairobi', label: 'Nairobi', offset: '+03:00' },
    { value: 'Asia/Jerusalem', label: 'Jerusalem', offset: '+02:00' },
    { value: 'Asia/Riyadh', label: 'Riyadh', offset: '+03:00' },
    { value: 'Asia/Tehran', label: 'Tehran', offset: '+03:30' },
  ],
  'Universal': [
    { value: 'UTC', label: 'UTC (Coordinated Universal Time)', offset: '+00:00' },
    { value: 'Etc/GMT', label: 'GMT (Greenwich Mean Time)', offset: '+00:00' },
  ],
};

// Flatten for search
const ALL_TIMEZONES = Object.values(TIMEZONE_GROUPS).flat();

interface TimezoneSelectorProps {
  value: string;
  onChange: (timezone: string) => void;
  disabled?: boolean;
  className?: string;
}

/**
 * Timezone selector with search functionality
 * Uses IANA timezone database identifiers
 */
export function TimezoneSelector({
  value,
  onChange,
  disabled = false,
  className,
}: TimezoneSelectorProps) {
  const [open, setOpen] = useState(false);

  // Find the selected timezone info
  const selectedTimezone = useMemo(() => {
    return ALL_TIMEZONES.find((tz) => tz.value === value) || {
      value: value,
      label: value,
      offset: '',
    };
  }, [value]);

  // Get current time in the selected timezone for preview
  const currentTime = useMemo(() => {
    try {
      return new Intl.DateTimeFormat('en-US', {
        timeZone: value,
        hour: 'numeric',
        minute: '2-digit',
        hour12: true,
      }).format(new Date());
    } catch {
      return '';
    }
  }, [value]);

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          variant="outline"
          role="combobox"
          aria-expanded={open}
          disabled={disabled}
          className={cn('w-full justify-between', className)}
        >
          <div className="flex items-center gap-2 truncate">
            <Globe className="w-4 h-4 flex-shrink-0 text-gray-500" />
            <span className="truncate">{selectedTimezone.label}</span>
            {selectedTimezone.offset && (
              <span className="text-gray-500 text-xs flex-shrink-0">
                (UTC{selectedTimezone.offset})
              </span>
            )}
          </div>
          {currentTime && (
            <span className="text-gray-500 text-xs ml-2">{currentTime}</span>
          )}
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-[400px] p-0" align="start">
        <Command>
          <CommandInput placeholder="Search timezones..." />
          <CommandList className="max-h-[300px]">
            <CommandEmpty>No timezone found.</CommandEmpty>
            {Object.entries(TIMEZONE_GROUPS).map(([region, timezones]) => (
              <CommandGroup key={region} heading={region}>
                {timezones.map((tz) => (
                  <CommandItem
                    key={tz.value}
                    value={`${tz.label} ${tz.value}`}
                    onSelect={() => {
                      onChange(tz.value);
                      setOpen(false);
                    }}
                  >
                    <Check
                      className={cn(
                        'mr-2 h-4 w-4',
                        value === tz.value ? 'opacity-100' : 'opacity-0'
                      )}
                    />
                    <div className="flex-1 flex items-center justify-between">
                      <span>{tz.label}</span>
                      <span className="text-gray-500 text-xs">
                        UTC{tz.offset}
                      </span>
                    </div>
                  </CommandItem>
                ))}
              </CommandGroup>
            ))}
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
}

/**
 * Get current browser timezone
 */
export function getBrowserTimezone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone;
  } catch {
    return 'UTC';
  }
}

/**
 * Format time in a specific timezone
 */
export function formatTimeInTimezone(
  date: Date,
  timezone: string,
  options?: Intl.DateTimeFormatOptions
): string {
  try {
    return new Intl.DateTimeFormat('en-US', {
      timeZone: timezone,
      ...options,
    }).format(date);
  } catch {
    return date.toLocaleString();
  }
}

/**
 * Get UTC offset for a timezone
 */
export function getTimezoneOffset(timezone: string): string {
  const found = ALL_TIMEZONES.find((tz) => tz.value === timezone);
  return found?.offset || '';
}

// Export timezone data for use elsewhere
export { TIMEZONE_GROUPS, ALL_TIMEZONES };
