/**
 * UpgradePlanCard - Displays upgrade plan option with pricing (F089)
 *
 * Shows a tier card with features and pricing that adapts based on
 * the selected billing interval (monthly/annual).
 */
'use client';

import { Check, Loader2 } from 'lucide-react';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { formatPrice } from '@/lib/utils/pricing';
import type { EligiblePlan } from '@/src/types/api/upgrade.generated';

interface UpgradePlanCardProps {
  /** Tier configuration with pricing and features */
  tier: EligiblePlan;
  /** Currently selected billing interval */
  billingInterval: 'month' | 'year';
  /** Callback when upgrade button is clicked */
  onSelect: (planId: number) => void;
  /** Whether checkout is in progress */
  isLoading?: boolean;
}

/**
 * Card component displaying an upgrade plan option
 *
 * @example
 * <UpgradePlanCard
 *   tier={proTier}
 *   billingInterval="month"
 *   onSelect={(planId) => startCheckout(planId)}
 *   isLoading={checkoutMutation.isPending}
 * />
 */
export function UpgradePlanCard({
  tier,
  billingInterval,
  onSelect,
  isLoading = false,
}: UpgradePlanCardProps) {
  const isAnnual = billingInterval === 'year';

  // Get the correct pricing based on billing interval
  // For annual: show monthly cost (annual price / 12)
  // For monthly: show the monthly price directly
  const displayPrice = isAnnual && tier.annualPricing
    ? tier.annualPricing.monthlyCostCents ?? 0
    : tier.monthlyPricing.priceCents;

  const planId = isAnnual && tier.annualPricing
    ? tier.annualPricing.planId
    : tier.monthlyPricing.planId;

  const savingsPercent = isAnnual && tier.annualPricing
    ? tier.annualPricing.savingsPercent
    : null;

  const annualPrice = tier.annualPricing?.priceCents;

  const handleUpgrade = () => {
    if (planId) {
      onSelect(planId);
    }
  };

  // Access features from the features object
  const { features } = tier;

  return (
    <Card
      className="relative"
      data-testid={`upgrade-plan-card-${tier.tierName}`}
    >
      <CardHeader>
        <CardTitle className="text-xl">{tier.displayName}</CardTitle>
        <CardDescription>Upgrade to unlock more features</CardDescription>

        <div className="mt-4">
          <div className="flex items-baseline gap-1">
            <span className="text-3xl font-bold">
              {formatPrice(displayPrice)}
            </span>
            <span className="text-muted-foreground">/mo</span>
          </div>

          {isAnnual && tier.annualPricing && annualPrice && (
            <div className="mt-1 flex items-center gap-2 flex-wrap">
              <span className="text-sm text-muted-foreground">
                billed annually ({formatPrice(annualPrice)}/year)
              </span>
              {savingsPercent && (
                <Badge variant="secondary" className="text-xs">
                  Save {savingsPercent}%
                </Badge>
              )}
            </div>
          )}
        </div>
      </CardHeader>

      <CardContent>
        <ul className="space-y-2">
          <li className="flex items-center gap-2">
            <Check className="h-4 w-4 text-primary shrink-0" />
            <span><strong>{features.monthlyMinutesQuota} minutes</strong> per month</span>
          </li>
          <li className="flex items-center gap-2">
            <Check className="h-4 w-4 text-primary shrink-0" />
            <span>
              {features.maxPodcasts === null
                ? <strong>Unlimited podcasts</strong>
                : <><strong>{features.maxPodcasts}</strong> podcasts</>
              }
            </span>
          </li>
          <li className="flex items-center gap-2">
            <Check className="h-4 w-4 text-primary shrink-0" />
            <span>Episodes up to <strong>{features.maxEpisodeDurationMinutes} min</strong></span>
          </li>
          <li className="flex items-center gap-2">
            <Check className="h-4 w-4 text-primary shrink-0" />
            <span><strong>{features.retentionDays} days</strong> retention</span>
          </li>
          {features.canPublishPublicly && (
            <li className="flex items-center gap-2">
              <Check className="h-4 w-4 text-primary shrink-0" />
              <span>Public publishing</span>
            </li>
          )}
          {features.hasAnalytics && (
            <li className="flex items-center gap-2">
              <Check className="h-4 w-4 text-primary shrink-0" />
              <span>Advanced analytics</span>
            </li>
          )}
        </ul>
      </CardContent>

      <CardFooter>
        <Button
          className="w-full"
          onClick={handleUpgrade}
          disabled={isLoading || !planId}
        >
          {isLoading ? (
            <>
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              Processing...
            </>
          ) : (
            `Upgrade to ${tier.displayName}`
          )}
        </Button>
      </CardFooter>
    </Card>
  );
}
