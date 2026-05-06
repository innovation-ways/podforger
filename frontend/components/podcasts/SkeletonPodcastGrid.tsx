/**
 * SkeletonPodcastGrid Component (DD-F004)
 * Loading skeleton for podcast grid
 */

import { Card, CardHeader, CardFooter } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';

interface SkeletonPodcastGridProps {
  count?: number;
}

export function SkeletonPodcastGrid({ count = 6 }: SkeletonPodcastGridProps) {
  return (
    <div
      className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6"
      data-testid="skeleton-podcast-grid"
    >
      {Array.from({ length: count }).map((_, index) => (
        <Card key={index} className="overflow-hidden" data-testid="skeleton-podcast-card">
          {/* Image skeleton */}
          <Skeleton className="aspect-square w-full" />

          {/* Content skeleton */}
          <CardHeader className="p-4">
            <Skeleton className="h-5 w-3/4 mb-2" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-5/6" />
          </CardHeader>

          {/* Footer skeleton */}
          <CardFooter className="p-4 pt-0">
            <Skeleton className="h-3 w-24" />
          </CardFooter>
        </Card>
      ))}
    </div>
  );
}
