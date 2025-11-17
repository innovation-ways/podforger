/**
 * ISO 8601 DayOfWeek Conversion Utilities
 *
 * Converts between JavaScript Date.getDay() convention (0=Sunday, 6=Saturday)
 * and ISO 8601 standard (1=Monday, 7=Sunday) used by backend API.
 */

/**
 * Day of week using ISO 8601 standard (1 = Monday, 7 = Sunday)
 * Matches backend Python convention for consistent scheduling
 */
export type DayOfWeek = 1 | 2 | 3 | 4 | 5 | 6 | 7;

/**
 * Convert JavaScript Date.getDay() (0=Sunday, 6=Saturday) to ISO 8601 (1=Monday, 7=Sunday)
 *
 * @param jsDay - JavaScript day number (0-6)
 * @returns ISO 8601 day number (1-7)
 * @throws Error if jsDay is not a valid JavaScript weekday (0-6)
 *
 * @example
 * ```ts
 * const date = new Date('2025-11-10'); // Monday
 * const jsDay = date.getDay(); // 1
 * const isoDay = jsWeekdayToIso(jsDay); // 1
 * ```
 */
export function jsWeekdayToIso(jsDay: number): DayOfWeek {
  // Validate input is an integer
  if (!Number.isInteger(jsDay)) {
    throw new Error(`Invalid JavaScript weekday: ${jsDay} (must be 0-6)`);
  }

  // Validate range
  if (jsDay < 0 || jsDay > 6) {
    throw new Error(`Invalid JavaScript weekday: ${jsDay} (must be 0-6)`);
  }

  // Convert: Sunday (0) becomes 7, Monday-Saturday (1-6) stay the same
  return (jsDay === 0 ? 7 : jsDay) as DayOfWeek;
}

/**
 * Convert ISO 8601 day (1=Monday, 7=Sunday) to JavaScript Date.getDay() (0=Sunday, 6=Saturday)
 *
 * @param isoDay - ISO 8601 day number (1-7)
 * @returns JavaScript day number (0-6)
 * @throws Error if isoDay is not a valid ISO weekday (1-7)
 *
 * @example
 * ```ts
 * const isoDay = 7; // Sunday in ISO 8601
 * const jsDay = isoWeekdayToJs(isoDay); // 0 (Sunday in JavaScript)
 * ```
 */
export function isoWeekdayToJs(isoDay: DayOfWeek): number {
  // Validate range
  if (isoDay < 1 || isoDay > 7) {
    throw new Error(`Invalid ISO weekday: ${isoDay} (must be 1-7)`);
  }

  // Convert: Sunday (7) becomes 0, Monday-Saturday (1-6) stay the same
  return isoDay === 7 ? 0 : isoDay;
}

/**
 * Get human-readable day name from ISO 8601 day number
 *
 * @param isoDay - ISO 8601 day number (1-7)
 * @returns Full day name in English
 * @throws Error if isoDay is not a valid ISO weekday (1-7)
 *
 * @example
 * ```ts
 * getDayName(1); // "Monday"
 * getDayName(7); // "Sunday"
 * ```
 */
export function getDayName(isoDay: DayOfWeek): string {
  // Validate range
  if (isoDay < 1 || isoDay > 7) {
    throw new Error(`Invalid ISO weekday: ${isoDay} (must be 1-7)`);
  }

  const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
  return days[isoDay - 1];
}

/**
 * Get short day name (3 letters) from ISO 8601 day number
 *
 * @param isoDay - ISO 8601 day number (1-7)
 * @returns Short day name (3 letters)
 * @throws Error if isoDay is not a valid ISO weekday (1-7)
 *
 * @example
 * ```ts
 * getShortDayName(1); // "Mon"
 * getShortDayName(7); // "Sun"
 * ```
 */
export function getShortDayName(isoDay: DayOfWeek): string {
  return getDayName(isoDay).slice(0, 3);
}

/**
 * Get all day names in ISO 8601 order (Monday to Sunday)
 *
 * @returns Array of day names starting with Monday
 *
 * @example
 * ```ts
 * getAllDayNames(); // ["Monday", "Tuesday", ..., "Sunday"]
 * ```
 */
export function getAllDayNames(): string[] {
  return ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
}

/**
 * Get all short day names in ISO 8601 order
 *
 * @returns Array of 3-letter day names starting with Monday
 *
 * @example
 * ```ts
 * getAllShortDayNames(); // ["Mon", "Tue", ..., "Sun"]
 * ```
 */
export function getAllShortDayNames(): string[] {
  return getAllDayNames().map(name => name.slice(0, 3));
}
