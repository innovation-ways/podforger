/**
 * F094: UsageEmptyState Component
 *
 * Empty state display for when there are no usage events to show.
 * Two variants:
 * - No history yet (first-time users)
 * - No matching events (filters applied but no results)
 */

'use client';

import { BarChart3, X } from 'lucide-react';
import { Button } from '@/components/ui/button';

interface UsageEmptyStateProps {
  /** Whether filters are currently applied */
  hasFilters: boolean;
  /** Callback to clear all filters */
  onClearFilters?: () => void;
}

/**
 * UsageEmptyState - Displays contextual empty state
 *
 * @param hasFilters - Determines which variant to show
 * @param onClearFilters - Handler to clear filters (only shown when hasFilters is true)
 */
export function UsageEmptyState({
  hasFilters,
  onClearFilters,
}: UsageEmptyStateProps) {
  return (
    <div
      className="flex flex-col items-center justify-center py-16 px-4 text-center"
      data-testid="usage-empty-state"
    >
      {/* Icon */}
      <div className="w-16 h-16 rounded-full bg-white/5 flex items-center justify-center mb-4">
        <BarChart3 className="w-8 h-8 text-muted-foreground" />
      </div>

      {/* Title */}
      <h3 className="text-lg font-semibold text-foreground mb-2">
        {hasFilters ? 'No matching events' : 'No usage history yet'}
      </h3>

      {/* Subtitle */}
      <p className="text-sm text-muted-foreground max-w-md mb-6">
        {hasFilters
          ? 'Try adjusting your filters or date range to see more events.'
          : 'Your usage history will appear here once you start generating episodes or purchase minute packages.'}
      </p>

      {/* Clear filters button (only shown when filters are active) */}
      {hasFilters && onClearFilters && (
        <Button
          variant="outline"
          onClick={onClearFilters}
          className="rounded-full"
          data-testid="clear-filters-button"
        >
          <X className="w-4 h-4 mr-2" />
          Clear Filters
        </Button>
      )}
    </div>
  );
}
