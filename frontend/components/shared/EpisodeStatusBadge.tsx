import { cn } from "@/lib/utils";

interface EpisodeStatusBadgeProps {
  status: "published" | "draft" | "generating" | "processing";
}

const STATUS_CONFIG = {
  published: {
    label: "Published",
    className: "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400",
  },
  draft: {
    label: "Draft",
    className: "bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400",
  },
  generating: {
    label: "Generating",
    className: "bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400",
  },
  processing: {
    label: "Processing",
    className: "bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400",
  },
};

export function EpisodeStatusBadge({ status }: EpisodeStatusBadgeProps) {
  const config = STATUS_CONFIG[status];

  return (
    <span
      className={cn("px-3 py-1 rounded-full text-xs font-semibold", config.className)}
      data-testid="episode-status-badge"
    >
      {config.label}
    </span>
  );
}
