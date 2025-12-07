/**
 * BillingIntervalToggle Component - F082 Annual Subscriptions
 *
 * Toggle switch for monthly/annual billing with savings badge display.
 * Used in pricing sections to let users select billing interval.
 */
'use client';

import { useState } from 'react';
import { Switch } from '@/components/ui/switch';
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
 * Toggle component for switching between monthly and annual billing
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
      <span
        className={cn(
          'text-sm font-medium transition-colors',
          !isAnnual ? 'text-foreground' : 'text-muted-foreground'
        )}
        data-testid="billing-toggle-monthly-label"
      >
        Monthly
      </span>

      <Switch
        checked={isAnnual}
        onCheckedChange={handleChange}
        aria-label="Toggle between monthly and annual billing"
        data-testid="billing-interval-switch"
      />

      <span
        className={cn(
          'text-sm font-medium transition-colors',
          isAnnual ? 'text-foreground' : 'text-muted-foreground'
        )}
        data-testid="billing-toggle-annual-label"
      >
        Annual
      </span>

      {savingsPercent > 0 && (
        <Badge
          variant="secondary"
          className="bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-100"
          data-testid="billing-savings-badge"
        >
          Save {savingsPercent}%
        </Badge>
      )}
    </div>
  );
}
