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
import type { PricingTier } from '@/src/types/api/pricing.generated';

/**
 * Extended pricing tier with plan IDs for checkout
 * F089: Extends base PricingTier with plan_id for checkout session creation
 */
interface ExtendedPricingTier extends Omit<PricingTier, 'pricing' | 'annualPricing'> {
  pricing: (PricingTier['pricing'] & { planId?: number }) | null;
  annualPricing: (PricingTier['annualPricing'] & { planId?: number }) | null;
}

interface UpgradePlanCardProps {
  /** Tier configuration with pricing and features */
  tier: ExtendedPricingTier;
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
  const displayPrice = isAnnual && tier.annualPricing
    ? tier.annualPricing.monthlyCostCents
    : tier.pricing?.priceCents ?? 0;

  const planId = isAnnual && tier.annualPricing
    ? tier.annualPricing.planId
    : tier.pricing?.planId;

  const savingsPercent = isAnnual && tier.annualPricing
    ? tier.annualPricing.savingsPercent
    : null;

  const annualPrice = tier.annualPricing?.priceCents;

  const handleUpgrade = () => {
    if (planId) {
      onSelect(planId);
    }
  };

  return (
    <Card
      className={`relative ${tier.isHighlighted ? 'border-primary shadow-lg' : ''}`}
      data-testid={`upgrade-plan-card-${tier.tierName}`}
    >
      {tier.isHighlighted && (
        <Badge className="absolute -top-3 left-1/2 -translate-x-1/2">
          Most Popular
        </Badge>
      )}

      <CardHeader>
        <CardTitle className="text-xl">{tier.displayName}</CardTitle>
        <CardDescription>{tier.description}</CardDescription>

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
            <span><strong>{tier.monthlyMinutesQuota} minutes</strong> per month</span>
          </li>
          <li className="flex items-center gap-2">
            <Check className="h-4 w-4 text-primary shrink-0" />
            <span>
              {tier.maxPodcasts === null
                ? <strong>Unlimited podcasts</strong>
                : <><strong>{tier.maxPodcasts}</strong> podcasts</>
              }
            </span>
          </li>
          <li className="flex items-center gap-2">
            <Check className="h-4 w-4 text-primary shrink-0" />
            <span>Episodes up to <strong>{tier.maxEpisodeDurationMinutes} min</strong></span>
          </li>
          <li className="flex items-center gap-2">
            <Check className="h-4 w-4 text-primary shrink-0" />
            <span><strong>{tier.retentionDays} days</strong> retention</span>
          </li>
          {tier.features.canPublishPublicly && (
            <li className="flex items-center gap-2">
              <Check className="h-4 w-4 text-primary shrink-0" />
              <span>Public publishing</span>
            </li>
          )}
          {tier.features.hasAnalytics && (
            <li className="flex items-center gap-2">
              <Check className="h-4 w-4 text-primary shrink-0" />
              <span>Advanced analytics</span>
            </li>
          )}
          {tier.features.hasRssFeeds && (
            <li className="flex items-center gap-2">
              <Check className="h-4 w-4 text-primary shrink-0" />
              <span>RSS feed generation</span>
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
