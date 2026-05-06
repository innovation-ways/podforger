/**
 * BillingIntervalToggle Component - F082 Annual Subscriptions
 *
 * Modern toggle switch for monthly/annual billing with savings badge display.
 * Designed with PodForger's green accent theme and optimized for dark mode visibility.
 */
'use client';

import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';

export interface BillingIntervalToggleProps {
  /** Callback when interval changes */
  onIntervalChange: (interval: 'month' | 'year') => void;
  /** Percentage saved with annual billing (for badge display) */
  savingsPercent?: number;
  /** Initial interval selection */
  defaultInterval?: 'month' | 'year';
  /** Additional CSS classes */
  className?: string;
}

/**
 * Modern toggle component for switching between monthly and annual billing
 * Features:
 * - Custom-styled toggle with PodForger green accent (#1db954)
 * - High contrast for dark mode visibility
 * - Smooth animations and transitions
 * - Accessible keyboard navigation
 *
 * @example
 * <BillingIntervalToggle
 *   onIntervalChange={(interval) => setBillingInterval(interval)}
 *   savingsPercent={17}
 *   defaultInterval="month"
 * />
 */
export function BillingIntervalToggle({
  onIntervalChange,
  savingsPercent = 17,
  defaultInterval = 'month',
  className,
}: BillingIntervalToggleProps) {
  const [isAnnual, setIsAnnual] = useState(defaultInterval === 'year');

  const handleChange = (checked: boolean) => {
    setIsAnnual(checked);
    onIntervalChange(checked ? 'year' : 'month');
  };

  return (
    <div
      className={cn('flex items-center justify-center gap-4 py-6', className)}
      data-testid="billing-interval-toggle"
    >
      {/* Monthly Label */}
      <button
        onClick={() => handleChange(false)}
        className={cn(
          'text-sm font-medium transition-all duration-300 cursor-pointer select-none',
          !isAnnual
            ? 'text-primary font-semibold scale-105'
            : 'text-muted-foreground hover:text-foreground'
        )}
        data-testid="billing-toggle-monthly-label"
        aria-label="Select monthly billing"
      >
        Monthly
      </button>

      {/* Custom Toggle Switch */}
      <button
        role="switch"
        aria-checked={isAnnual}
        onClick={() => handleChange(!isAnnual)}
        aria-label="Toggle between monthly and annual billing"
        data-testid="billing-interval-switch"
        className={cn(
          "relative inline-flex h-7 w-14 shrink-0 cursor-pointer rounded-full transition-all duration-300 ease-in-out",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background",
          "shadow-lg hover:shadow-xl",
          // Background gradient based on state
          isAnnual
            ? "bg-gradient-to-r from-primary to-green-500"
            : "bg-gradient-to-r from-gray-300 to-gray-400 dark:from-gray-600 dark:to-gray-700"
        )}
      >
        {/* Toggle Thumb */}
        <span
          className={cn(
            "pointer-events-none inline-block h-6 w-6 transform rounded-full shadow-xl transition-all duration-300 ease-in-out",
            "bg-white dark:bg-gray-100",
            "ring-2 ring-white dark:ring-gray-100",
            // Position based on state
            isAnnual ? "translate-x-[1.875rem]" : "translate-x-0.5",
            // Scale effect on toggle
            "scale-100 hover:scale-110"
          )}
          aria-hidden="true"
        >
          {/* Inner glow effect */}
          <span className={cn(
            "absolute inset-0 rounded-full transition-all duration-300",
            isAnnual
              ? "bg-gradient-to-br from-green-400/20 to-primary/20"
              : "bg-gradient-to-br from-gray-200/30 to-gray-300/30"
          )} />
        </span>

        {/* Animated background pulse when active */}
        {isAnnual && (
          <span className="absolute inset-0 rounded-full bg-primary/20 animate-pulse" aria-hidden="true" />
        )}
      </button>

      {/* Annual Label */}
      <button
        onClick={() => handleChange(true)}
        className={cn(
          'text-sm font-medium transition-all duration-300 cursor-pointer select-none',
          isAnnual
            ? 'text-primary font-semibold scale-105'
            : 'text-muted-foreground hover:text-foreground'
        )}
        data-testid="billing-toggle-annual-label"
        aria-label="Select annual billing"
      >
        Annual
      </button>

      {/* Savings Badge */}
      {savingsPercent > 0 && (
        <Badge
          variant="secondary"
          className={cn(
            "relative overflow-hidden transition-all duration-300",
            "bg-gradient-to-r from-green-500/10 to-primary/10",
            "border border-primary/30",
            "text-primary dark:text-green-400",
            "font-semibold",
            "shadow-md hover:shadow-lg",
            "animate-in fade-in slide-in-from-right-2 duration-500"
          )}
          data-testid="billing-savings-badge"
        >
          {/* Background shimmer effect */}
          <span className="absolute inset-0 bg-gradient-to-r from-transparent via-primary/10 to-transparent animate-shimmer" aria-hidden="true" />
          <span className="relative">Save {savingsPercent}%</span>
        </Badge>
      )}
    </div>
  );
}
