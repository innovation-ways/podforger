/**
 * UnclassifiedBadge Component
 *
 * Displays a badge showing the count of unclassified articles for a podcast.
 * Updates automatically every 30 seconds.
 */

'use client';

import React from 'react';
import { useUnclassifiedCount } from '@/lib/hooks/useUnclassifiedCount';
import { Badge } from '@/components/ui/badge';
import { Loader2, AlertCircle, FileText } from 'lucide-react';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

export interface UnclassifiedBadgeProps {
  /**
   * Podcast ID to check unclassified articles for
   */
  podcastId: number;

  /**
   * Whether to show the badge when count is 0
   * @default false
   */
  showWhenZero?: boolean;

  /**
   * Custom class name for styling
   */
  className?: string;

  /**
   * Variant style for the badge
   * @default "default"
   */
  variant?: 'default' | 'secondary' | 'destructive' | 'outline';
}

/**
 * Badge component showing unclassified article count
 *
 * @example
 * ```typescript
 * // Show badge in podcast list
 * <UnclassifiedBadge podcastId={123} />
 *
 * // Show even when count is 0
 * <UnclassifiedBadge podcastId={123} showWhenZero />
 *
 * // Custom styling
 * <UnclassifiedBadge
 *   podcastId={123}
 *   variant="destructive"
 *   className="ml-2"
 * />
 * ```
 */
export function UnclassifiedBadge({
  podcastId,
  showWhenZero = false,
  className,
  variant = 'default',
}: UnclassifiedBadgeProps) {
  const { count, isLoading, error } = useUnclassifiedCount({
    podcastId,
    refetchInterval: 30000, // Refetch every 30 seconds
  });

  // Loading state
  if (isLoading) {
    return (
      <Badge variant="outline" className={className}>
        <Loader2 className="mr-1 h-3 w-3 animate-spin" />
        <span className="text-xs">Loading...</span>
      </Badge>
    );
  }

  // Error state
  if (error) {
    return (
      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            <Badge variant="destructive" className={className}>
              <AlertCircle className="mr-1 h-3 w-3" />
              <span className="text-xs">Error</span>
            </Badge>
          </TooltipTrigger>
          <TooltipContent>
            <p className="text-xs">{error.message}</p>
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>
    );
  }

  // Don't show if count is 0 and showWhenZero is false
  if (!showWhenZero && count === 0) {
    return null;
  }

  // Determine badge variant based on count
  const badgeVariant = count === 0 ? 'secondary' : variant;

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <Badge variant={badgeVariant} className={className}>
            <FileText className="mr-1 h-3 w-3" />
            <span className="text-xs font-semibold">{count ?? 0}</span>
          </Badge>
        </TooltipTrigger>
        <TooltipContent>
          <p className="text-xs">
            {count === 0
              ? 'All articles classified'
              : count === 1
              ? '1 unclassified article'
              : `${count} unclassified articles`}
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            Articles need classification before episode generation
          </p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}

/**
 * Compact version of UnclassifiedBadge (number only, no icon)
 */
export function UnclassifiedCount({
  podcastId,
  className,
}: Pick<UnclassifiedBadgeProps, 'podcastId' | 'className'>) {
  const { count, isLoading } = useUnclassifiedCount({ podcastId });

  if (isLoading) {
    return <span className={className}>...</span>;
  }

  return (
    <span className={className}>
      {count ?? 0}
    </span>
  );
}
