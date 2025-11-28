'use client';

import { useState, useEffect } from 'react';
import { Clock, HelpCircle } from 'lucide-react';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { cn } from '@/lib/utils';

interface CronPreset {
  label: string;
  value: string;
  description: string;
}

const CRON_PRESETS: CronPreset[] = [
  { label: 'Daily at 9:00 AM', value: '0 9 * * *', description: 'Every day at 9:00 AM UTC' },
  { label: 'Daily at 6:00 PM', value: '0 18 * * *', description: 'Every day at 6:00 PM UTC' },
  { label: 'Every 6 hours', value: '0 */6 * * *', description: 'At minute 0 every 6 hours' },
  { label: 'Every 12 hours', value: '0 */12 * * *', description: 'At minute 0 every 12 hours' },
  { label: 'Weekly - Monday 9 AM', value: '0 9 * * 1', description: 'Every Monday at 9:00 AM UTC' },
  { label: 'Weekly - Friday 5 PM', value: '0 17 * * 5', description: 'Every Friday at 5:00 PM UTC' },
  { label: 'Twice Daily (9 AM & 6 PM)', value: '0 9,18 * * *', description: 'At 9:00 AM and 6:00 PM UTC' },
  { label: 'Custom', value: 'custom', description: 'Enter your own cron expression' },
];

interface CronPresetSelectProps {
  value: string;
  onChange: (value: string) => void;
  error?: string;
  className?: string;
  /** IANA timezone identifier for display (e.g., 'America/New_York'). Defaults to UTC. */
  timezone?: string;
}

/**
 * Format time in a specific timezone
 */
function formatTimeInTimezone(hour: number, minute: number, timezone: string): string {
  try {
    // Create a date with the UTC time
    const date = new Date();
    date.setUTCHours(hour, minute, 0, 0);

    const formatter = new Intl.DateTimeFormat('en-US', {
      timeZone: timezone,
      hour: '2-digit',
      minute: '2-digit',
      hour12: true,
    });
    return formatter.format(date);
  } catch {
    return `${hour.toString().padStart(2, '0')}:${minute.toString().padStart(2, '0')}`;
  }
}

/**
 * Get timezone abbreviation (e.g., EST, PST)
 */
function getTimezoneAbbr(timezone: string): string {
  try {
    const formatter = new Intl.DateTimeFormat('en-US', {
      timeZone: timezone,
      timeZoneName: 'short',
    });
    const parts = formatter.formatToParts(new Date());
    const tzPart = parts.find((p) => p.type === 'timeZoneName');
    return tzPart?.value || timezone;
  } catch {
    return timezone;
  }
}

/**
 * Convert a cron expression to human-readable format
 */
function cronToHuman(cron: string, timezone: string = 'UTC'): string {
  const parts = cron.split(' ');
  if (parts.length !== 5) return cron;

  const [minute, hour, dayOfMonth, month, dayOfWeek] = parts;
  const tzAbbr = getTimezoneAbbr(timezone);

  // Simple parsing for common patterns
  if (dayOfMonth === '*' && month === '*') {
    if (dayOfWeek === '*') {
      if (hour.includes('*/')) {
        return `Every ${hour.replace('*/', '')} hours at minute ${minute}`;
      }
      if (hour.includes(',')) {
        const hours = hour.split(',').map((h) => {
          return formatTimeInTimezone(parseInt(h), parseInt(minute), timezone);
        }).join(' and ');
        return `Daily at ${hours} ${tzAbbr}`;
      }
      const hourNum = parseInt(hour);
      const minuteNum = parseInt(minute);
      if (!isNaN(hourNum) && !isNaN(minuteNum)) {
        const formattedTime = formatTimeInTimezone(hourNum, minuteNum, timezone);
        return `Daily at ${formattedTime} ${tzAbbr}`;
      }
      return `Daily at ${hour.padStart(2, '0')}:${minute.padStart(2, '0')} ${tzAbbr}`;
    }
    const days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
    const dayName = days[parseInt(dayOfWeek)] || dayOfWeek;
    const hourNum = parseInt(hour);
    const minuteNum = parseInt(minute);
    if (!isNaN(hourNum) && !isNaN(minuteNum)) {
      const formattedTime = formatTimeInTimezone(hourNum, minuteNum, timezone);
      return `Every ${dayName} at ${formattedTime} ${tzAbbr}`;
    }
    return `Every ${dayName} at ${hour.padStart(2, '0')}:${minute.padStart(2, '0')} ${tzAbbr}`;
  }

  return cron;
}

/**
 * Cron expression selector with presets and custom input
 */
export function CronPresetSelect({
  value,
  onChange,
  error,
  className,
  timezone = 'UTC',
}: CronPresetSelectProps) {
  const [selectedPreset, setSelectedPreset] = useState<string>('custom');
  const [customValue, setCustomValue] = useState(value);

  // Determine if current value matches a preset
  useEffect(() => {
    const matchingPreset = CRON_PRESETS.find((p) => p.value === value && p.value !== 'custom');
    if (matchingPreset) {
      setSelectedPreset(matchingPreset.value);
    } else if (value) {
      setSelectedPreset('custom');
      setCustomValue(value);
    }
  }, [value]);

  const handlePresetChange = (presetValue: string) => {
    setSelectedPreset(presetValue);
    if (presetValue !== 'custom') {
      onChange(presetValue);
    }
  };

  const handleCustomChange = (newValue: string) => {
    setCustomValue(newValue);
    onChange(newValue);
  };

  const humanReadable = value ? cronToHuman(value, timezone) : '';

  return (
    <div className={cn('space-y-3', className)}>
      <div className="flex items-center gap-2">
        <Label className="flex items-center gap-1">
          <Clock className="w-4 h-4" />
          Schedule Frequency
        </Label>
        <TooltipProvider>
          <Tooltip>
            <TooltipTrigger asChild>
              <HelpCircle className="w-4 h-4 text-gray-400 cursor-help" />
            </TooltipTrigger>
            <TooltipContent className="max-w-xs">
              <p>Choose when episodes should be automatically generated. Times shown in your selected timezone.</p>
            </TooltipContent>
          </Tooltip>
        </TooltipProvider>
      </div>

      <Select value={selectedPreset} onValueChange={handlePresetChange}>
        <SelectTrigger className={error ? 'border-red-500' : ''}>
          <SelectValue placeholder="Select a schedule" />
        </SelectTrigger>
        <SelectContent>
          {CRON_PRESETS.map((preset) => (
            <SelectItem key={preset.value} value={preset.value}>
              <div className="flex flex-col">
                <span>{preset.label}</span>
                {preset.value !== 'custom' && (
                  <span className="text-xs text-gray-500">{preset.description}</span>
                )}
              </div>
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      {selectedPreset === 'custom' && (
        <div className="space-y-2">
          <Input
            value={customValue}
            onChange={(e) => handleCustomChange(e.target.value)}
            placeholder="* * * * * (min hour day month weekday)"
            className={error ? 'border-red-500' : ''}
          />
          <p className="text-xs text-gray-500">
            Format: minute hour day-of-month month day-of-week (e.g., &quot;0 9 * * *&quot; for daily at 9 AM)
          </p>
        </div>
      )}

      {humanReadable && !error && (
        <p className="text-sm text-green-600 dark:text-green-400 flex items-center gap-1">
          <Clock className="w-3 h-3" />
          {humanReadable}
        </p>
      )}

      {error && <p className="text-sm text-red-500">{error}</p>}
    </div>
  );
}

export { CRON_PRESETS, cronToHuman };
