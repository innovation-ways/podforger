/**
 * ScheduleSelector Component (F058)
 *
 * Dynamic schedule selector with fields that show/hide based on frequency:
 * - Frequency: daily, weekly, monthly, manual
 * - Day of week: shown only for weekly
 * - Time: shown for all except manual
 *
 * Design Doc: F058-Frontend-Enhanced-Podcast-View.md Section 5.5
 */

'use client';

import React from 'react';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';

export interface ScheduleValue {
  frequency: 'daily' | 'weekly' | 'monthly' | 'manual';
  dayOfWeek: number | null; // 0 = Monday, 6 = Sunday
  timeOfDay: string | null; // HH:MM format
}

interface ScheduleSelectorProps {
  value: ScheduleValue;
  onChange: (schedule: ScheduleValue) => void;
  disabled?: boolean;
}

const DAYS_OF_WEEK = [
  { value: 0, label: 'Monday' },
  { value: 1, label: 'Tuesday' },
  { value: 2, label: 'Wednesday' },
  { value: 3, label: 'Thursday' },
  { value: 4, label: 'Friday' },
  { value: 5, label: 'Saturday' },
  { value: 6, label: 'Sunday' },
];

export function ScheduleSelector({ value, onChange, disabled = false }: ScheduleSelectorProps) {
  const handleFrequencyChange = (newFrequency: ScheduleValue['frequency']) => {
    const updates: ScheduleValue = {
      frequency: newFrequency,
      dayOfWeek: value.dayOfWeek,
      timeOfDay: value.timeOfDay,
    };

    // Set defaults based on frequency
    if (newFrequency === 'weekly') {
      updates.dayOfWeek = value.dayOfWeek ?? 0; // Default to Monday
      updates.timeOfDay = value.timeOfDay ?? '09:00';
    } else if (newFrequency === 'manual') {
      updates.dayOfWeek = null;
      updates.timeOfDay = null;
    } else {
      // daily or monthly
      updates.dayOfWeek = null;
      updates.timeOfDay = value.timeOfDay ?? '09:00';
    }

    onChange(updates);
  };

  const handleDayChange = (dayValue: string) => {
    onChange({
      ...value,
      dayOfWeek: parseInt(dayValue, 10),
    });
  };

  const handleTimeChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    onChange({
      ...value,
      timeOfDay: e.target.value,
    });
  };

  // Determine which fields to show
  const showDaySelector = value.frequency === 'weekly';
  const showTimeSelector = value.frequency !== 'manual';

  return (
    <div className="space-y-4">
      {/* Frequency Dropdown */}
      <div className="space-y-2">
        <Label htmlFor="frequency">Episode Generation Frequency</Label>
        <Select value={value.frequency} onValueChange={handleFrequencyChange} disabled={disabled}>
          <SelectTrigger id="frequency" aria-label="Episode Generation Frequency">
            <SelectValue placeholder="Select frequency" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="daily">Daily</SelectItem>
            <SelectItem value="weekly">Weekly</SelectItem>
            <SelectItem value="monthly">Monthly</SelectItem>
            <SelectItem value="manual">Manual</SelectItem>
          </SelectContent>
        </Select>
        <p className="text-xs text-gray-500 dark:text-gray-400">
          {value.frequency === 'manual'
            ? 'Episodes will be generated manually'
            : 'Episodes will be generated automatically'}
        </p>
      </div>

      {/* Day of Week (shown only for weekly) */}
      {showDaySelector && (
        <div className="space-y-2">
          <Label htmlFor="dayOfWeek">Day of Week</Label>
          <Select
            value={value.dayOfWeek?.toString() ?? '0'}
            onValueChange={handleDayChange}
            disabled={disabled}
          >
            <SelectTrigger id="dayOfWeek" aria-label="Day of Week">
              <SelectValue placeholder="Select day" />
            </SelectTrigger>
            <SelectContent>
              {DAYS_OF_WEEK.map((day) => (
                <SelectItem key={day.value} value={day.value.toString()}>
                  {day.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <p className="text-xs text-gray-500 dark:text-gray-400">
            New episodes will be generated every week on this day
          </p>
        </div>
      )}

      {/* Time of Day (shown for daily/weekly/monthly) */}
      {showTimeSelector && (
        <div className="space-y-2">
          <Label htmlFor="timeOfDay">Time of Day</Label>
          <Input
            id="timeOfDay"
            type="time"
            value={value.timeOfDay ?? '09:00'}
            onChange={handleTimeChange}
            disabled={disabled}
            aria-label="Time of Day"
            className="w-full"
          />
          <p className="text-xs text-gray-500 dark:text-gray-400">
            {value.frequency === 'daily' && 'New episodes will be generated every day at this time'}
            {value.frequency === 'weekly' &&
              'New episodes will be generated every week at this time'}
            {value.frequency === 'monthly' &&
              'New episodes will be generated on the 1st of each month at this time'}
          </p>
        </div>
      )}

      {/* Schedule Summary */}
      <div className="p-4 bg-primary/5 rounded-xl border border-primary/20">
        <p className="text-sm font-semibold text-foreground flex items-center gap-2">
          <span className="inline-flex items-center justify-center w-5 h-5 rounded-full bg-primary/10">
            <span className="w-2 h-2 rounded-full bg-primary animate-pulse" />
          </span>
          Schedule Summary
        </p>
        <p className="text-sm text-muted-foreground mt-2 pl-7">
          {value.frequency === 'manual' && 'Episodes will be generated manually'}
          {value.frequency === 'daily' && `Episodes will be generated daily at ${value.timeOfDay}`}
          {value.frequency === 'weekly' &&
            value.dayOfWeek !== null &&
            `Episodes will be generated every ${DAYS_OF_WEEK[value.dayOfWeek].label} at ${value.timeOfDay}`}
          {value.frequency === 'monthly' &&
            `Episodes will be generated on the 1st of each month at ${value.timeOfDay}`}
        </p>
      </div>
    </div>
  );
}
