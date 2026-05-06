/**
 * F094: MonthGroup Component
 *
 * Collapsible month section in the usage timeline.
 * Shows month name, net change badge, and list of events.
 */

'use client';

import { useMemo } from 'react';
import { ChevronDown } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { cn } from '@/lib/utils';
import { UsageEventCard } from './UsageEventCard';
import type { UsageHistoryEvent } from '@/src/types/api/usage.generated';

// ============================================================================
// Component Props
// ============================================================================

interface MonthGroupProps {
  /** Month label (e.g., "December 2025") */
  month: string;
  /** Events for this month */
  events: UsageHistoryEvent[];
  /** Net change in minutes for the month */
  netChange: number;
  /** Whether this month's events are visible */
  isExpanded: boolean;
  /** Toggle expand/collapse */
  onToggle: () => void;
}

// ============================================================================
// Helper Functions
// ============================================================================

/**
 * Format net change with sign
 */
function formatNetChange(value: number): string {
  const sign = value >= 0 ? '+' : '';
  return `${sign}${value} min`;
}

// ============================================================================
// Animation Variants
// ============================================================================

const contentVariants = {
  collapsed: {
    height: 0,
    opacity: 0,
    transition: {
      height: { duration: 0.3, ease: 'easeInOut' as const },
      opacity: { duration: 0.2 },
    },
  },
  expanded: {
    height: 'auto',
    opacity: 1,
    transition: {
      height: { duration: 0.3, ease: 'easeInOut' as const },
      opacity: { duration: 0.2, delay: 0.1 },
    },
  },
};

// ============================================================================
// Component
// ============================================================================

/**
 * MonthGroup - Collapsible section for events grouped by month
 *
 * Header: [Chevron] [Month Name] [Net Change Badge]
 * Content: List of UsageEventCard components (animated)
 *
 * @param month - Month label to display
 * @param events - Array of events for this month
 * @param netChange - Sum of all minutes changes for the month
 * @param isExpanded - Whether content is visible
 * @param onToggle - Handler for expand/collapse
 */
export function MonthGroup({
  month,
  events,
  netChange,
  isExpanded,
  onToggle,
}: MonthGroupProps) {
  // Calculate max balance for relative bar widths
  const maxBalance = useMemo(() => {
    return Math.max(...events.map((e) => e.balanceAfter), 1);
  }, [events]);

  const isPositive = netChange >= 0;

  return (
    <div
      className="border border-white/[0.06] rounded-xl overflow-hidden bg-card/30"
      data-testid={`month-group-${month.replace(/\s+/g, '-')}`}
    >
      {/* Header - Clickable */}
      <button
        type="button"
        onClick={onToggle}
        className="w-full flex items-center justify-between p-4 hover:bg-white/[0.02] transition-colors text-left"
        aria-expanded={isExpanded}
        aria-controls={`month-content-${month.replace(/\s+/g, '-')}`}
      >
        <div className="flex items-center gap-3">
          {/* Chevron */}
          <motion.div
            animate={{ rotate: isExpanded ? 0 : -90 }}
            transition={{ duration: 0.2 }}
          >
            <ChevronDown className="w-5 h-5 text-muted-foreground" />
          </motion.div>

          {/* Month Name */}
          <span
            className="text-base font-semibold text-foreground"
            style={{ fontFamily: 'var(--font-clash)' }}
          >
            {month}
          </span>

          {/* Event count */}
          <span className="text-xs text-muted-foreground">
            ({events.length} event{events.length !== 1 ? 's' : ''})
          </span>
        </div>

        {/* Net Change Badge */}
        <div
          className={cn(
            'px-3 py-1 rounded-full text-sm font-medium',
            isPositive
              ? 'bg-emerald-500/10 text-emerald-400'
              : 'bg-red-500/10 text-red-400'
          )}
        >
          {formatNetChange(netChange)}
        </div>
      </button>

      {/* Content - Animated */}
      <AnimatePresence initial={false}>
        {isExpanded && (
          <motion.div
            id={`month-content-${month.replace(/\s+/g, '-')}`}
            initial="collapsed"
            animate="expanded"
            exit="collapsed"
            variants={contentVariants}
            className="overflow-hidden"
          >
            <div className="border-t border-white/[0.06] divide-y divide-white/[0.04]">
              {events.map((event) => (
                <UsageEventCard
                  key={event.id}
                  event={event}
                  maxBalance={maxBalance}
                />
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
