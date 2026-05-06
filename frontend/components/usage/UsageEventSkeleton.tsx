/**
 * F094: UsageEventSkeleton Component
 *
 * Loading skeleton that matches the UsageEventCard layout.
 * Used during initial load and infinite scroll.
 */

import { Skeleton } from '@/components/ui/skeleton';

interface UsageEventSkeletonProps {
  /** Number of skeleton items to render */
  count?: number;
}

/**
 * Single skeleton item matching UsageEventCard dimensions
 */
function SkeletonItem() {
  return (
    <div
      className="flex items-center gap-3 p-4 animate-pulse"
      data-testid="usage-event-skeleton"
    >
      {/* Icon placeholder */}
      <Skeleton className="w-10 h-10 rounded-lg shrink-0" />

      {/* Description and date */}
      <div className="flex-1 space-y-2 min-w-0">
        <Skeleton className="h-4 w-48 max-w-[70%]" />
        <Skeleton className="h-3 w-24" />
      </div>

      {/* Amount */}
      <Skeleton className="h-4 w-16 shrink-0" />

      {/* Balance (hidden on mobile) */}
      <Skeleton className="h-4 w-20 hidden md:block shrink-0" />
    </div>
  );
}

/**
 * UsageEventSkeleton - Loading placeholder for usage events
 *
 * @param count - Number of skeleton items to render (default: 5)
 */
export function UsageEventSkeleton({ count = 5 }: UsageEventSkeletonProps) {
  return (
    <div className="space-y-1">
      {Array.from({ length: count }, (_, i) => (
        <SkeletonItem key={i} />
      ))}
    </div>
  );
}
