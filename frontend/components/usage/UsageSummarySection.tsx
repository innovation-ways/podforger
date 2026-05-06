/**
 * F094: UsageSummarySection Component
 *
 * Summary cards at the top of the usage history page.
 * Shows:
 * - This Month: Episodes generated, minutes used, progress bar
 * - Expiring Soon: Warning about expiring minutes (conditional)
 */

'use client';

import { BarChart3, AlertTriangle } from 'lucide-react';
import { Skeleton } from '@/components/ui/skeleton';
import { cn } from '@/lib/utils';
import type { UsageSummary } from '@/src/types/api/usage.generated';

// ============================================================================
// Types
// ============================================================================

interface UsageSummarySectionProps {
  /** Usage summary data from API */
  summary?: UsageSummary;
  /** Monthly quota for the user's tier */
  monthlyQuota: number;
  /** Loading state */
  isLoading?: boolean;
}

// ============================================================================
// Skeleton Component
// ============================================================================

function SummarySkeleton() {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4" data-testid="summary-skeleton">
      <div className="p-6 rounded-2xl bg-card/50 border border-white/[0.06]">
        <div className="flex items-start gap-4">
          <Skeleton className="w-12 h-12 rounded-xl" />
          <div className="flex-1 space-y-3">
            <Skeleton className="h-3 w-20" />
            <Skeleton className="h-5 w-40" />
            <Skeleton className="h-4 w-32" />
            <Skeleton className="h-2 w-full mt-3" />
          </div>
        </div>
      </div>
      <div className="p-6 rounded-2xl bg-card/50 border border-white/[0.06]">
        <div className="flex items-start gap-4">
          <Skeleton className="w-12 h-12 rounded-xl" />
          <div className="flex-1 space-y-3">
            <Skeleton className="h-3 w-24" />
            <Skeleton className="h-5 w-36" />
            <Skeleton className="h-4 w-28" />
          </div>
        </div>
      </div>
    </div>
  );
}

// ============================================================================
// Main Component
// ============================================================================

/**
 * UsageSummarySection - Summary cards for this month's activity
 *
 * Card 1: This Month
 * - Episodes generated count
 * - Minutes used
 * - Progress bar showing usage vs quota
 *
 * Card 2: Expiring Soon (conditional)
 * - Only shown if expiring_soon data exists
 * - Warning styling with amber border
 *
 * @param summary - Usage summary data
 * @param monthlyQuota - User's monthly minutes quota
 * @param isLoading - Whether data is loading
 */
export function UsageSummarySection({
  summary,
  monthlyQuota,
  isLoading = false,
}: UsageSummarySectionProps) {
  // Show skeleton during loading
  if (isLoading) {
    return <SummarySkeleton />;
  }

  // Don't render if no summary data
  if (!summary) {
    return null;
  }

  const { thisMonth, expiringSoon } = summary;
  const usagePercentage = Math.min(100, (thisMonth.minutesUsed / monthlyQuota) * 100);

  return (
    <div
      className="grid grid-cols-1 md:grid-cols-2 gap-4"
      data-testid="usage-summary-section"
    >
      {/* This Month Card */}
      <div
        className={cn(
          'p-6 rounded-2xl',
          'bg-gradient-to-br from-card/80 to-card/40',
          'border border-white/[0.08]',
          'shadow-lg'
        )}
        data-testid="this-month-card"
      >
        <div className="flex items-start gap-4">
          {/* Icon */}
          <div className="w-12 h-12 rounded-xl bg-emerald-500/15 flex items-center justify-center shrink-0">
            <BarChart3 className="w-6 h-6 text-emerald-400" />
          </div>

          {/* Content */}
          <div className="flex-1 min-w-0">
            <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-1">
              This Month
            </p>
            <p className="text-lg font-semibold text-foreground">
              Generated {thisMonth.episodesGenerated} episode
              {thisMonth.episodesGenerated !== 1 ? 's' : ''}
            </p>
            <p className="text-sm text-muted-foreground mt-0.5">
              Used {thisMonth.minutesUsed} of {monthlyQuota} minutes
            </p>

            {/* Progress Bar */}
            <div className="mt-4">
              <div className="h-2 bg-white/5 rounded-full overflow-hidden">
                <div
                  className={cn(
                    'h-full rounded-full transition-all duration-500',
                    usagePercentage >= 90
                      ? 'bg-red-500'
                      : usagePercentage >= 75
                      ? 'bg-amber-500'
                      : 'bg-emerald-500'
                  )}
                  style={{ width: `${usagePercentage}%` }}
                />
              </div>
              <p className="text-xs text-muted-foreground mt-1.5">
                {Math.round(usagePercentage)}% of monthly quota used
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Expiring Soon Card (conditional) */}
      {expiringSoon ? (
        <div
          className={cn(
            'p-6 rounded-2xl',
            'bg-gradient-to-br from-amber-500/5 to-transparent',
            'border border-amber-500/30',
            'shadow-lg shadow-amber-500/5'
          )}
          data-testid="expiring-soon-card"
        >
          <div className="flex items-start gap-4">
            {/* Warning Icon */}
            <div className="w-12 h-12 rounded-xl bg-amber-500/15 flex items-center justify-center shrink-0">
              <AlertTriangle className="w-6 h-6 text-amber-400" />
            </div>

            {/* Content */}
            <div className="flex-1 min-w-0">
              <p className="text-xs font-medium text-amber-400/80 uppercase tracking-wider mb-1">
                Expiring Soon
              </p>
              <p className="text-lg font-semibold text-foreground">
                {expiringSoon.minutes} min from {expiringSoon.packageName}
              </p>
              <p className="text-sm text-muted-foreground mt-0.5">
                {expiringSoon.daysUntilExpiry === 0
                  ? 'Expires today'
                  : expiringSoon.daysUntilExpiry === 1
                  ? 'Expires tomorrow'
                  : `Expires in ${expiringSoon.daysUntilExpiry} days`}
              </p>
            </div>
          </div>
        </div>
      ) : (
        /* Empty placeholder card to maintain grid layout */
        <div
          className={cn(
            'p-6 rounded-2xl',
            'bg-gradient-to-br from-card/40 to-transparent',
            'border border-white/[0.04] border-dashed'
          )}
          data-testid="no-expiring-card"
        >
          <div className="flex items-center justify-center h-full">
            <p className="text-sm text-muted-foreground/50">
              No credits expiring soon
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
