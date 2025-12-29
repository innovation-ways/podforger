/**
 * Calendar Utilities for F099: Schedule Calendar View
 *
 * Date range calculations, event positioning, and time formatting helpers
 * for the schedule calendar components.
 */

export type ViewMode = 'month' | 'week' | 'day';

/**
 * Get the 7 days of the week containing the given date.
 * Week starts on Sunday (day 0).
 */
export function getWeekDays(date: Date): Date[] {
  const start = new Date(date);
  start.setHours(0, 0, 0, 0);
  start.setDate(start.getDate() - start.getDay()); // Start from Sunday

  return Array.from({ length: 7 }, (_, i) => {
    const day = new Date(start);
    day.setDate(day.getDate() + i);
    return day;
  });
}

/**
 * Get all days to display in a month calendar grid.
 * Includes days from previous/next months to fill complete weeks.
 */
export function getMonthDays(date: Date): Date[] {
  const year = date.getFullYear();
  const month = date.getMonth();

  // First day of the month
  const firstDay = new Date(year, month, 1);
  // Last day of the month
  const lastDay = new Date(year, month + 1, 0);

  // Start from Sunday of the first week
  const startDate = new Date(firstDay);
  startDate.setDate(firstDay.getDate() - firstDay.getDay());

  // End on Saturday of the last week
  const endDate = new Date(lastDay);
  endDate.setDate(lastDay.getDate() + (6 - lastDay.getDay()));

  const days: Date[] = [];
  const current = new Date(startDate);

  while (current <= endDate) {
    days.push(new Date(current));
    current.setDate(current.getDate() + 1);
  }

  return days;
}

/**
 * Get array of 24 hours (0-23) for time grid rendering.
 */
export function getDayHours(): number[] {
  return Array.from({ length: 24 }, (_, i) => i);
}

/**
 * Calculate pixel position for an event based on its time.
 * Used for positioning events in the calendar grid.
 *
 * @param date - The event date/time
 * @param hourHeight - Pixels per hour (default: 64)
 * @returns Pixel offset from top of the day
 */
export function getEventPosition(date: Date, hourHeight: number = 64): number {
  const hour = date.getHours();
  const minute = date.getMinutes();
  return hour * hourHeight + (minute / 60) * hourHeight;
}

/**
 * Format a date as relative time (e.g., "in 2h", "30m ago").
 */
export function formatRelativeTime(date: Date): string {
  const now = new Date();
  const diffMs = date.getTime() - now.getTime();
  const diffMins = Math.round(diffMs / 60000);
  const diffHours = Math.round(diffMs / 3600000);
  const diffDays = Math.round(diffMs / 86400000);

  if (Math.abs(diffMins) < 1) {
    return 'just now';
  }

  if (diffMs < 0) {
    // Past
    if (diffMins > -60) return `${Math.abs(diffMins)}m ago`;
    if (diffHours > -24) return `${Math.abs(diffHours)}h ago`;
    return `${Math.abs(diffDays)}d ago`;
  } else {
    // Future
    if (diffMins < 60) return `in ${diffMins}m`;
    if (diffHours < 24) return `in ${diffHours}h`;
    return `in ${diffDays}d`;
  }
}

/**
 * Format time in 24-hour format (HH:MM).
 */
export function formatTimeDisplay(date: Date): string {
  return date.toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  });
}

/**
 * Check if a date is today.
 */
export function isToday(date: Date): boolean {
  const today = new Date();
  return isSameDay(date, today);
}

/**
 * Check if two dates are the same calendar day.
 */
export function isSameDay(date1: Date, date2: Date): boolean {
  return (
    date1.getFullYear() === date2.getFullYear() &&
    date1.getMonth() === date2.getMonth() &&
    date1.getDate() === date2.getDate()
  );
}

/**
 * Get date range for a calendar view.
 */
export function getDateRangeForView(
  date: Date,
  view: ViewMode
): { start: Date; end: Date } {
  const start = new Date(date);
  const end = new Date(date);

  start.setHours(0, 0, 0, 0);
  end.setHours(23, 59, 59, 999);

  switch (view) {
    case 'week': {
      // Start from Sunday
      start.setDate(start.getDate() - start.getDay());
      // End on Saturday
      end.setDate(start.getDate() + 6);
      break;
    }
    case 'month': {
      // First day of month
      start.setDate(1);
      // Start from Sunday of first week
      start.setDate(start.getDate() - start.getDay());
      // Last day of month
      end.setMonth(end.getMonth() + 1);
      end.setDate(0);
      // End on Saturday of last week
      end.setDate(end.getDate() + (6 - end.getDay()));
      break;
    }
    case 'day':
    default:
      // Already set to start and end of day
      break;
  }

  return { start, end };
}

/**
 * Format date label for calendar header based on view mode.
 */
export function formatDateLabel(date: Date, view: ViewMode): string {
  const formatter = new Intl.DateTimeFormat('en-US', {
    month: 'long',
    year: 'numeric',
    ...(view === 'day' && { day: 'numeric' }),
  });
  return formatter.format(date);
}

/**
 * Navigate to a new date based on direction and view mode.
 */
export function navigateDate(
  date: Date,
  direction: 'prev' | 'next' | 'today',
  view: ViewMode
): Date {
  if (direction === 'today') {
    return new Date();
  }

  const newDate = new Date(date);
  const offset = direction === 'prev' ? -1 : 1;

  switch (view) {
    case 'month':
      newDate.setMonth(newDate.getMonth() + offset);
      break;
    case 'week':
      newDate.setDate(newDate.getDate() + offset * 7);
      break;
    case 'day':
      newDate.setDate(newDate.getDate() + offset);
      break;
  }

  return newDate;
}

/**
 * Day names for CRON parsing
 */
const DAY_NAMES = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const DAY_NAMES_SHORT = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

/**
 * Format a CRON expression into human-readable text.
 *
 * CRON format: minute hour dayOfMonth month dayOfWeek
 * Examples:
 *   "0 9 * * *" → "Daily at 09:00"
 *   "45 8 * * 1" → "Weekly on Monday at 08:45"
 *   "0 9 * * 1-5" → "Weekdays at 09:00"
 *   "0 9 * * 0,6" → "Weekends at 09:00"
 *   "0 9 1 * *" → "Monthly on the 1st at 09:00"
 */
export function formatCronExpression(cron: string): string {
  if (!cron || cron.trim() === '') {
    return 'Not scheduled';
  }

  const parts = cron.trim().split(/\s+/);
  if (parts.length < 5) {
    return cron; // Return raw if invalid format
  }

  const [minute, hour, dayOfMonth, month, dayOfWeek] = parts;

  // Format time
  const hourNum = parseInt(hour, 10);
  const minuteNum = parseInt(minute, 10);
  const timeStr = `${hourNum.toString().padStart(2, '0')}:${minuteNum.toString().padStart(2, '0')}`;

  // Determine frequency pattern
  const isDayOfMonthWildcard = dayOfMonth === '*';
  const isMonthWildcard = month === '*';
  const isDayOfWeekWildcard = dayOfWeek === '*';

  // Daily schedule: * * * * * or specific time with all wildcards
  if (isDayOfMonthWildcard && isMonthWildcard && isDayOfWeekWildcard) {
    return `Daily at ${timeStr}`;
  }

  // Specific day(s) of week
  if (isDayOfMonthWildcard && isMonthWildcard && !isDayOfWeekWildcard) {
    const dayPattern = parseDayOfWeek(dayOfWeek);
    if (dayPattern) {
      return `${dayPattern} at ${timeStr}`;
    }
  }

  // Specific day of month (monthly)
  if (!isDayOfMonthWildcard && isMonthWildcard && isDayOfWeekWildcard) {
    const dayNum = parseInt(dayOfMonth, 10);
    const ordinal = getOrdinalSuffix(dayNum);
    return `Monthly on the ${dayNum}${ordinal} at ${timeStr}`;
  }

  // Fallback: return a simplified version
  return `Scheduled at ${timeStr}`;
}

/**
 * Parse day of week field and return human-readable string.
 */
function parseDayOfWeek(dayOfWeek: string): string | null {
  // Single day: 0-6
  if (/^[0-6]$/.test(dayOfWeek)) {
    const dayNum = parseInt(dayOfWeek, 10);
    return `Weekly on ${DAY_NAMES[dayNum]}`;
  }

  // Range: 1-5 (Monday to Friday)
  if (dayOfWeek === '1-5') {
    return 'Weekdays';
  }

  // Weekend: 0,6 or 6,0
  if (dayOfWeek === '0,6' || dayOfWeek === '6,0') {
    return 'Weekends';
  }

  // Multiple specific days: 1,3,5
  if (/^[0-6](,[0-6])+$/.test(dayOfWeek)) {
    const days = dayOfWeek.split(',').map(d => DAY_NAMES_SHORT[parseInt(d, 10)]);
    if (days.length === 2) {
      return `${days[0]} and ${days[1]}`;
    }
    return days.slice(0, -1).join(', ') + ' and ' + days[days.length - 1];
  }

  // Generic range: X-Y
  const rangeMatch = dayOfWeek.match(/^([0-6])-([0-6])$/);
  if (rangeMatch) {
    const start = parseInt(rangeMatch[1], 10);
    const end = parseInt(rangeMatch[2], 10);
    return `${DAY_NAMES_SHORT[start]} to ${DAY_NAMES_SHORT[end]}`;
  }

  return null;
}

/**
 * Get ordinal suffix for a number (1st, 2nd, 3rd, etc.)
 */
function getOrdinalSuffix(n: number): string {
  const s = ['th', 'st', 'nd', 'rd'];
  const v = n % 100;
  return s[(v - 20) % 10] || s[v] || s[0];
}
