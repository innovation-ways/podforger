/**
 * CurrentPlanBadge - Shows user's current subscription tier (F089)
 *
 * Displays the current plan with an Active badge to clearly indicate
 * the user's current subscription status on the upgrade page.
 */
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';

interface CurrentPlanBadgeProps {
  /** Internal tier name (e.g., 'free', 'pro') */
  tierName: string;
  /** Human-readable tier name (e.g., 'Free Tier', 'Pro Tier') */
  tierDisplayName: string;
  /** Additional CSS classes */
  className?: string;
}

/**
 * Badge component showing the user's current plan
 *
 * @example
 * <CurrentPlanBadge
 *   tierName="free"
 *   tierDisplayName="Free Tier"
 *   className="mb-6"
 * />
 */
export function CurrentPlanBadge({
  // tierName is kept for future use (styling by tier)
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  tierName,
  tierDisplayName,
  className,
}: CurrentPlanBadgeProps) {
  return (
    <div
      className={cn(
        'bg-muted/50 rounded-lg p-4 flex items-center justify-between',
        className
      )}
      data-testid="current-plan-badge"
    >
      <div>
        <p className="text-sm text-muted-foreground">Current Plan</p>
        <p className="font-semibold">{tierDisplayName}</p>
      </div>
      <Badge variant="outline">Active</Badge>
    </div>
  );
}
