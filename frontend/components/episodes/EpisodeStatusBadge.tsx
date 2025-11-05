/**
 * EpisodeStatusBadge Component
 * Displays a color-coded badge for episode status
 */

import { Badge } from '@/components/ui/badge';
import type { EpisodeStatus } from '@/lib/types/episode';
import { formatEpisodeStatus, getEpisodeStatusColor } from '@/lib/types/episode';

interface EpisodeStatusBadgeProps {
  status: EpisodeStatus;
  className?: string;
}

export function EpisodeStatusBadge({ status, className }: EpisodeStatusBadgeProps) {
  const colorMap = {
    gray: 'bg-gray-500 hover:bg-gray-600',
    blue: 'bg-blue-500 hover:bg-blue-600',
    green: 'bg-green-600 hover:bg-green-700',
    red: 'bg-red-600 hover:bg-red-700',
  };

  const color = getEpisodeStatusColor(status);
  const bgClass = colorMap[color as keyof typeof colorMap] || colorMap.gray;

  return (
    <Badge
      data-testid="episode-status-badge"
      className={`${bgClass} text-white text-xs ${className || ''}`}
      variant="default"
    >
      {formatEpisodeStatus(status)}
    </Badge>
  );
}
