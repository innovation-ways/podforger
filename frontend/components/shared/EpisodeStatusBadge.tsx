import { cn } from "@/lib/utils";

interface EpisodeStatusBadgeProps {
  status: string;
  color?: string | null;
}

/**
 * Get Tailwind CSS classes for a given status color (hex format).
 * Maps F056 status colors to appropriate Tailwind background and text color classes.
 */
function getColorClasses(color?: string | null): string {
  if (!color) {
    // Default gray for unknown statuses
    return "bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-400";
  }

  // Map F056 hex colors to Tailwind classes
  const colorMap: Record<string, string> = {
    "#6B7280": "bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-400", // Pending
    "#F59E0B": "bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400", // In-progress
    "#10B981": "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400", // Completed
    "#EF4444": "bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400", // Failed
    "#3B82F6": "bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400", // Fetching
    "#8B5CF6": "bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-400", // Discovery
  };

  return colorMap[color.toUpperCase()] || "bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-400";
}

export function EpisodeStatusBadge({ status, color }: EpisodeStatusBadgeProps) {
  const colorClasses = getColorClasses(color);

  return (
    <span
      className={cn("px-3 py-1 rounded-full text-xs font-semibold", colorClasses)}
      data-testid="episode-status-badge"
    >
      {status}
    </span>
  );
}
