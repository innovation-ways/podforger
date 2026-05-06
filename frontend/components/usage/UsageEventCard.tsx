/**
 * F094: UsageEventCard Component
 *
 * Displays a single usage event in the timeline.
 * Color-coded by event type with icon, description, amount, and balance.
 */

'use client';

import { format } from 'date-fns';
import {
  CalendarCheck,
  ShoppingBag,
  Podcast,
  Clock,
  Gift,
  type LucideIcon,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import type { UsageHistoryEvent, UsageEventType } from '@/src/types/api/usage.generated';

// ============================================================================
// Event Type Configuration
// ============================================================================

interface EventConfig {
  icon: LucideIcon;
  colorClass: string;
  bgClass: string;
  label: string;
}

const EVENT_CONFIG: Record<UsageEventType, EventConfig> = {
  monthly_quota: {
    icon: CalendarCheck,
    colorClass: 'text-emerald-400',
    bgClass: 'bg-emerald-500/15',
    label: 'Monthly Quota',
  },
  purchase: {
    icon: ShoppingBag,
    colorClass: 'text-emerald-400',
    bgClass: 'bg-emerald-500/15',
    label: 'Purchase',
  },
  consumption: {
    icon: Podcast,
    colorClass: 'text-red-400',
    bgClass: 'bg-red-500/15',
    label: 'Consumption',
  },
  expired: {
    icon: Clock,
    colorClass: 'text-amber-400',
    bgClass: 'bg-amber-500/15',
    label: 'Expired',
  },
  manual_grant: {
    icon: Gift,
    colorClass: 'text-emerald-400',
    bgClass: 'bg-emerald-500/15',
    label: 'Credit',
  },
};

// ============================================================================
// Component Props
// ============================================================================

interface UsageEventCardProps {
  /** The usage event to display */
  event: UsageHistoryEvent;
  /** Maximum balance for calculating relative bar width */
  maxBalance?: number;
}

// ============================================================================
// Helper Functions
// ============================================================================

/**
 * Format the event date for display
 */
function formatEventDate(dateString: string): string {
  const date = new Date(dateString);
  return format(date, 'MMM d');
}

/**
 * Format minutes with sign and proper formatting
 */
function formatMinutes(minutes: number): string {
  const sign = minutes >= 0 ? '+' : '';
  return `${sign}${minutes}`;
}

// ============================================================================
// Component
// ============================================================================

/**
 * UsageEventCard - Individual event row in the usage timeline
 *
 * Layout: [Icon] [Description + Date] [Amount] [Balance Bar]
 * Mobile: [Icon] [Description + Date + Amount] (no balance bar)
 *
 * @param event - The usage event to render
 * @param maxBalance - Maximum balance for relative bar width calculation
 */
export function UsageEventCard({ event, maxBalance = 1000 }: UsageEventCardProps) {
  const config = EVENT_CONFIG[event.type];
  const Icon = config.icon;
  const isPositive = event.minutes >= 0;

  // Calculate balance bar width as percentage of max
  const balancePercentage = Math.min(100, (event.balanceAfter / maxBalance) * 100);

  return (
    <div
      className="flex items-center gap-3 p-4 rounded-lg hover:bg-white/[0.02] transition-colors"
      data-testid={`usage-event-${event.id}`}
      data-event-type={event.type}
    >
      {/* Icon */}
      <div
        className={cn(
          'w-10 h-10 rounded-lg flex items-center justify-center shrink-0',
          config.bgClass
        )}
      >
        <Icon className={cn('w-5 h-5', config.colorClass)} />
      </div>

      {/* Description and Date */}
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-foreground truncate">
          {event.description}
        </p>
        <p className="text-xs text-muted-foreground mt-0.5">
          {formatEventDate(event.createdAt)}
        </p>
      </div>

      {/* Amount */}
      <div
        className={cn(
          'text-sm font-mono font-semibold shrink-0 w-16 text-right',
          isPositive ? 'text-emerald-400' : 'text-red-400'
        )}
      >
        {formatMinutes(event.minutes)}
      </div>

      {/* Balance Bar (hidden on mobile) */}
      <div className="hidden md:flex items-center gap-2 shrink-0 w-24">
        {/* Mini progress bar */}
        <div className="flex-1 h-2 bg-white/5 rounded-full overflow-hidden">
          <div
            className="h-full bg-primary/40 rounded-full transition-all duration-300"
            style={{ width: `${balancePercentage}%` }}
          />
        </div>
        {/* Balance number */}
        <span className="text-xs text-muted-foreground font-mono w-12 text-right">
          {event.balanceAfter.toLocaleString()}
        </span>
      </div>

      {/* Mobile: Show amount below on small screens */}
      <div className="flex md:hidden items-center">
        <span className="text-xs text-muted-foreground font-mono">
          bal: {event.balanceAfter}
        </span>
      </div>
    </div>
  );
}
