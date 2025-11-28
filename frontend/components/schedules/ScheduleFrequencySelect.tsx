'use client';

import { useState, useEffect } from 'react';
import { Calendar, Clock, HelpCircle } from 'lucide-react';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Label } from '@/components/ui/label';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { cn } from '@/lib/utils';

type FrequencyType = 'daily' | 'weekly' | 'monthly';

const DAYS_OF_WEEK = [
  { value: '1', label: 'Monday' },
  { value: '2', label: 'Tuesday' },
  { value: '3', label: 'Wednesday' },
  { value: '4', label: 'Thursday' },
  { value: '5', label: 'Friday' },
  { value: '6', label: 'Saturday' },
  { value: '0', label: 'Sunday' },
];

const DAYS_OF_MONTH = Array.from({ length: 28 }, (_, i) => ({
  value: String(i + 1),
  label: `${i + 1}${getOrdinalSuffix(i + 1)}`,
}));

const HOURS = Array.from({ length: 24 }, (_, i) => ({
  value: String(i),
  label: formatHour(i),
}));

function getOrdinalSuffix(n: number): string {
  const s = ['th', 'st', 'nd', 'rd'];
  const v = n % 100;
  return s[(v - 20) % 10] || s[v] || s[0];
}

function formatHour(hour: number): string {
  const period = hour >= 12 ? 'PM' : 'AM';
  const displayHour = hour === 0 ? 12 : hour > 12 ? hour - 12 : hour;
  return `${displayHour}:00 ${period}`;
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
 * Parse a cron expression to extract frequency settings
 */
function parseCron(cron: string): {
  frequency: FrequencyType;
  hour: string;
  dayOfWeek: string;
  dayOfMonth: string;
} {
  const parts = cron.split(' ');
  if (parts.length !== 5) {
    return { frequency: 'daily', hour: '9', dayOfWeek: '1', dayOfMonth: '1' };
  }

  const [, hour, dayOfMonth, , dayOfWeek] = parts;

  // Check if it's monthly (specific day of month)
  if (dayOfMonth !== '*' && !dayOfMonth.includes('/')) {
    return {
      frequency: 'monthly',
      hour: hour === '*' ? '9' : hour,
      dayOfWeek: '1',
      dayOfMonth,
    };
  }

  // Check if it's weekly (specific day of week)
  if (dayOfWeek !== '*' && !dayOfWeek.includes('/')) {
    return {
      frequency: 'weekly',
      hour: hour === '*' ? '9' : hour,
      dayOfWeek,
      dayOfMonth: '1',
    };
  }

  // Default to daily
  return {
    frequency: 'daily',
    hour: hour === '*' || hour.includes('/') ? '9' : hour,
    dayOfWeek: '1',
    dayOfMonth: '1',
  };
}

/**
 * Build a cron expression from frequency settings
 */
function buildCron(
  frequency: FrequencyType,
  hour: string,
  dayOfWeek: string,
  dayOfMonth: string
): string {
  switch (frequency) {
    case 'daily':
      return `0 ${hour} * * *`;
    case 'weekly':
      return `0 ${hour} * * ${dayOfWeek}`;
    case 'monthly':
      return `0 ${hour} ${dayOfMonth} * *`;
    default:
      return `0 ${hour} * * *`;
  }
}

/**
 * Generate human-readable description
 */
function getHumanReadable(
  frequency: FrequencyType,
  hour: string,
  dayOfWeek: string,
  dayOfMonth: string,
  timezone: string
): string {
  const tzAbbr = getTimezoneAbbr(timezone);
  const time = formatHour(parseInt(hour));

  switch (frequency) {
    case 'daily':
      return `Every day at ${time} ${tzAbbr}`;
    case 'weekly': {
      const dayName = DAYS_OF_WEEK.find((d) => d.value === dayOfWeek)?.label || 'Monday';
      return `Every ${dayName} at ${time} ${tzAbbr}`;
    }
    case 'monthly': {
      const dayNum = parseInt(dayOfMonth);
      return `${dayNum}${getOrdinalSuffix(dayNum)} of every month at ${time} ${tzAbbr}`;
    }
    default:
      return `Every day at ${time} ${tzAbbr}`;
  }
}

interface ScheduleFrequencySelectProps {
  value: string;
  onChange: (value: string) => void;
  timezone: string;
  className?: string;
}

/**
 * User-friendly schedule frequency selector with Daily/Weekly/Monthly options
 */
export function ScheduleFrequencySelect({
  value,
  onChange,
  timezone,
  className,
}: ScheduleFrequencySelectProps) {
  const parsed = parseCron(value);
  const [frequency, setFrequency] = useState<FrequencyType>(parsed.frequency);
  const [hour, setHour] = useState(parsed.hour);
  const [dayOfWeek, setDayOfWeek] = useState(parsed.dayOfWeek);
  const [dayOfMonth, setDayOfMonth] = useState(parsed.dayOfMonth);

  // Update cron when any value changes
  useEffect(() => {
    const newCron = buildCron(frequency, hour, dayOfWeek, dayOfMonth);
    if (newCron !== value) {
      onChange(newCron);
    }
  }, [frequency, hour, dayOfWeek, dayOfMonth, onChange, value]);

  // Parse incoming value changes
  useEffect(() => {
    const newParsed = parseCron(value);
    setFrequency(newParsed.frequency);
    setHour(newParsed.hour);
    setDayOfWeek(newParsed.dayOfWeek);
    setDayOfMonth(newParsed.dayOfMonth);
  }, [value]);

  const humanReadable = getHumanReadable(frequency, hour, dayOfWeek, dayOfMonth, timezone);

  return (
    <div className={cn('space-y-4', className)}>
      <div className="flex items-center gap-2">
        <Label className="flex items-center gap-1.5 text-sm font-medium">
          <Calendar className="w-4 h-4 text-primary" />
          Schedule Frequency
        </Label>
        <TooltipProvider>
          <Tooltip>
            <TooltipTrigger asChild>
              <HelpCircle className="w-4 h-4 text-muted-foreground cursor-help" />
            </TooltipTrigger>
            <TooltipContent className="max-w-xs">
              <p>Choose how often episodes should be automatically generated.</p>
            </TooltipContent>
          </Tooltip>
        </TooltipProvider>
      </div>

      {/* Frequency Type Selection */}
      <div className="grid grid-cols-3 gap-2">
        {(['daily', 'weekly', 'monthly'] as FrequencyType[]).map((freq) => (
          <button
            key={freq}
            type="button"
            onClick={() => setFrequency(freq)}
            className={cn(
              'px-4 py-2.5 rounded-lg border text-sm font-medium transition-all duration-200',
              frequency === freq
                ? 'bg-primary text-primary-foreground border-primary shadow-sm'
                : 'bg-card border-border hover:border-primary/50 hover:bg-primary/5'
            )}
          >
            {freq.charAt(0).toUpperCase() + freq.slice(1)}
          </button>
        ))}
      </div>

      {/* Conditional Day Selection */}
      <div className="grid gap-4 sm:grid-cols-2">
        {frequency === 'weekly' && (
          <div className="space-y-2">
            <Label htmlFor="day-of-week" className="text-sm text-muted-foreground">
              Day of Week
            </Label>
            <Select value={dayOfWeek} onValueChange={setDayOfWeek}>
              <SelectTrigger id="day-of-week">
                <SelectValue placeholder="Select day" />
              </SelectTrigger>
              <SelectContent>
                {DAYS_OF_WEEK.map((day) => (
                  <SelectItem key={day.value} value={day.value}>
                    {day.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        )}

        {frequency === 'monthly' && (
          <div className="space-y-2">
            <Label htmlFor="day-of-month" className="text-sm text-muted-foreground">
              Day of Month
            </Label>
            <Select value={dayOfMonth} onValueChange={setDayOfMonth}>
              <SelectTrigger id="day-of-month">
                <SelectValue placeholder="Select day" />
              </SelectTrigger>
              <SelectContent>
                {DAYS_OF_MONTH.map((day) => (
                  <SelectItem key={day.value} value={day.value}>
                    {day.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        )}

        {/* Time Selection - Always Shown */}
        <div className={cn('space-y-2', frequency === 'daily' && 'col-span-2 sm:col-span-1')}>
          <Label htmlFor="hour" className="text-sm text-muted-foreground">
            Time
          </Label>
          <Select value={hour} onValueChange={setHour}>
            <SelectTrigger id="hour">
              <SelectValue placeholder="Select time" />
            </SelectTrigger>
            <SelectContent>
              {HOURS.map((h) => (
                <SelectItem key={h.value} value={h.value}>
                  {h.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      {/* Human-readable summary */}
      <div className="flex items-center gap-2 p-3 rounded-lg bg-primary/5 border border-primary/10">
        <Clock className="w-4 h-4 text-primary flex-shrink-0" />
        <p className="text-sm text-foreground">
          {humanReadable}
        </p>
      </div>
    </div>
  );
}

export { buildCron, parseCron, getHumanReadable };
