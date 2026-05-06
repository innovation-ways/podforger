'use client';

import { Badge } from '@/components/ui/badge';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { cn } from '@/lib/utils';
import type { PodcastScheduleEnhanced } from '@/lib/api/schedules';

interface ScheduleStatusBadgeProps {
  schedule: PodcastScheduleEnhanced;
  showTooltip?: boolean;
  className?: string;
}

/**
 * Get status display info for a schedule
 */
function getStatusInfo(schedule: PodcastScheduleEnhanced): {
  label: string;
  variant: 'default' | 'secondary' | 'destructive' | 'outline';
  className: string;
  tooltip: string;
} {
  // Has failures
  if (schedule.consecutiveFailures > 0) {
    return {
      label: `${schedule.consecutiveFailures} failure${schedule.consecutiveFailures > 1 ? 's' : ''}`,
      variant: 'destructive',
      className: '',
      tooltip: schedule.lastErrorMessage || 'Recent run failures',
    };
  }

  // Paused
  if (!schedule.isActive) {
    if (schedule.pauseReason === 'failure') {
      return {
        label: 'Auto-paused',
        variant: 'secondary',
        className: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400 hover:bg-yellow-100',
        tooltip: 'Schedule paused due to consecutive failures',
      };
    }
    if (schedule.pauseReason === 'quota_exhausted') {
      return {
        label: 'Quota Issue',
        variant: 'secondary',
        className: 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400 hover:bg-orange-100',
        tooltip: 'Schedule paused due to insufficient quota',
      };
    }
    if (schedule.pauseReason === 'manual') {
      return {
        label: 'Paused',
        variant: 'secondary',
        className: 'bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-300 hover:bg-gray-100',
        tooltip: 'Manually paused',
      };
    }
    return {
      label: 'Inactive',
      variant: 'outline',
      className: '',
      tooltip: 'Schedule is inactive',
    };
  }

  // Active
  return {
    label: 'Active',
    variant: 'default',
    className: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400 hover:bg-green-100',
    tooltip: 'Schedule is running normally',
  };
}

/**
 * Status badge for a podcast schedule
 */
export function ScheduleStatusBadge({
  schedule,
  showTooltip = true,
  className,
}: ScheduleStatusBadgeProps) {
  const { label, variant, className: statusClassName, tooltip } = getStatusInfo(schedule);

  const badge = (
    <Badge
      variant={variant}
      className={cn(statusClassName, className)}
    >
      {label}
    </Badge>
  );

  if (!showTooltip) {
    return badge;
  }

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>{badge}</TooltipTrigger>
        <TooltipContent>
          <p>{tooltip}</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
