/**
 * Format scheduled time with relative labels (Today, Tomorrow) and absolute dates
 * @param isoDatetime ISO 8601 datetime string
 * @returns Formatted string like "Today at 3:00 PM", "Tomorrow at 10:30 AM", "Jan 15 at 2:00 PM"
 */
export function formatScheduledTime(isoDatetime: string): string {
  const date = new Date(isoDatetime);
  const now = new Date();
  const tomorrow = new Date(now);
  tomorrow.setDate(tomorrow.getDate() + 1);

  const timeStr = date.toLocaleTimeString("en-US", {
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  });

  // Check if today
  if (date.toDateString() === now.toDateString()) {
    return `Today at ${timeStr}`;
  }

  // Check if tomorrow
  if (date.toDateString() === tomorrow.toDateString()) {
    return `Tomorrow at ${timeStr}`;
  }

  // Otherwise show date
  const dateStr = date.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
  });
  return `${dateStr} at ${timeStr}`;
}
