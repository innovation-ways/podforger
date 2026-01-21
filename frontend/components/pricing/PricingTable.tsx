"use client";

import { usePricing } from "@/lib/hooks/usePricing";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Check, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { useRouter } from "next/navigation";
import { Skeleton } from "@/components/ui/skeleton";
import { formatPrice } from "@/lib/utils/pricing";
import type { TierFeatures } from "@/src/types/api/pricing.generated";

interface PricingTableProps {
  /**
   * Whether user is authenticated
   */
  isAuthenticated: boolean;
  /**
   * F089: Billing interval for price display
   */
  billingInterval?: 'month' | 'year';
}

/**
 * Pricing table component showing tier comparison
 *
 * Displays all available tiers with features, quotas, and CTAs
 *
 * @example
 * <PricingTable isAuthenticated={!!session} />
 */
export function PricingTable({ isAuthenticated, billingInterval = 'month' }: PricingTableProps) {
  const router = useRouter();
  const { data: pricing, isLoading, error } = usePricing();

  const handleUpgrade = (tierName: string) => {
    if (!isAuthenticated) {
      // F089: Redirect to signup with redirect param to upgrade page
      router.push('/signup?redirect=/dashboard/upgrade');
    } else {
      // F089: All authenticated upgrade CTAs go to unified upgrade page
      router.push('/dashboard/upgrade');
    }
  };

  if (isLoading) {
    return <PricingTableSkeleton />;
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <p className="text-destructive">
          Failed to load pricing information. Please try again later.
        </p>
      </div>
    );
  }

  const tiersList = pricing?.tiers || [];

  return (
    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
      {tiersList.map((tier) => {
        const isFree = tier.tierName === "free";
        const isPro = tier.tierName === "pro";
        const isCreator = tier.tierName === "creator";

        return (
          <Card
            key={tier.tierName}
            className={`relative ${
              tier.isHighlighted ? "border-primary shadow-lg scale-105" : ""
            }`}
            data-testid={`pricing-table-card-${tier.tierName}`}
          >
            {tier.isHighlighted && (
              <Badge className="absolute -top-3 left-1/2 -translate-x-1/2">
                Most Popular
              </Badge>
            )}

            <CardHeader>
              <CardTitle className="text-2xl">{tier.displayName}</CardTitle>
              <CardDescription>{tier.description}</CardDescription>
              <div className="mt-4">
                {isFree ? (
                  <div className="text-4xl font-bold">Free</div>
                ) : tier.pricing ? (
                  <div>
                    {/* F089: Show monthly equivalent for annual, or monthly price */}
                    {billingInterval === 'year' && tier.annualPricing ? (
                      <>
                        <span className="text-4xl font-bold">
                          {formatPrice(tier.annualPricing.monthlyCostCents)}
                        </span>
                        <span className="text-muted-foreground">/mo</span>
                        <div className="text-sm text-muted-foreground mt-1">
                          billed annually ({formatPrice(tier.annualPricing.priceCents)}/year)
                        </div>
                        {tier.annualPricing.savingsPercent && (
                          <Badge variant="secondary" className="mt-2 bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-100">
                            Save {tier.annualPricing.savingsPercent}%
                          </Badge>
                        )}
                      </>
                    ) : (
                      <>
                        <span className="text-4xl font-bold">
                          {formatPrice(tier.pricing.priceCents)}
                        </span>
                        <span className="text-muted-foreground">
                          /{tier.pricing.billingInterval === 'year' ? 'year' : 'month'}
                        </span>
                      </>
                    )}
                  </div>
                ) : (
                  <div className="text-muted-foreground">Coming Soon</div>
                )}
              </div>
            </CardHeader>

            <CardContent className="space-y-4">
              {/* Quota Features */}
              <ul className="space-y-3">
                <li className="flex items-start gap-2">
                  <Check className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <span>
                    <strong>{tier.monthlyMinutesQuota} minutes</strong> of
                    audio generation per month
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <span>
                    {tier.maxPodcasts === null ? (
                      <strong>Unlimited podcasts</strong>
                    ) : (
                      <>
                        Up to <strong>{tier.maxPodcasts} podcasts</strong>
                      </>
                    )}
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <span>
                    Episodes up to{" "}
                    <strong>{tier.maxEpisodeDurationMinutes} minutes</strong>
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <span>
                    <strong>{tier.retentionDays} days</strong> audio retention
                  </span>
                </li>
              </ul>

              {/* Feature Gates */}
              <div className="border-t pt-4 mt-4">
                <p className="font-semibold mb-3">Premium Features</p>
                <ul className="space-y-2">
                  {[
                    { key: "canPublishPublicly", label: "Public Publishing" },
                    // Note: The following features are hidden as they are not yet implemented:
                    // { key: "hasAnalytics", label: "Advanced Analytics" },
                    // { key: "hasYoutubeIntegration", label: "YouTube Integration" },
                    // { key: "hasRssFeeds", label: "RSS Feed Generation" },
                  ].map((feature) => {
                    const hasFeature =
                      tier.features[feature.key as keyof TierFeatures];
                    return (
                      <li
                        key={feature.key}
                        className="flex items-center gap-2"
                      >
                        {hasFeature ? (
                          <Check className="h-4 w-4 text-primary" />
                        ) : (
                          <X className="h-4 w-4 text-muted-foreground" />
                        )}
                        <span
                          className={
                            hasFeature ? "" : "text-muted-foreground"
                          }
                        >
                          {feature.label}
                        </span>
                      </li>
                    );
                  })}
                </ul>
              </div>
            </CardContent>

            <CardFooter>
              {isFree ? (
                <Button
                  variant="outline"
                  className="w-full"
                  onClick={() =>
                    router.push(isAuthenticated ? "/dashboard" : "/signup")
                  }
                >
                  {isAuthenticated ? "Current Plan" : "Get Started Free"}
                </Button>
              ) : tier.pricing ? (
                <Button
                  variant="default"
                  className="w-full"
                  onClick={() => handleUpgrade(tier.tierName)}
                >
                  {tier.ctaText}
                </Button>
              ) : (
                <Button variant="outline" className="w-full" disabled>
                  Coming Soon
                </Button>
              )}
            </CardFooter>
          </Card>
        );
      })}
    </div>
  );
}

/**
 * Loading skeleton for pricing table
 */
function PricingTableSkeleton() {
  return (
    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
      {[1, 2, 3].map((i) => (
        <Card key={i} className="animate-pulse">
          <CardHeader>
            <Skeleton className="h-6 w-1/2 mb-2" />
            <Skeleton className="h-4 w-3/4" />
            <Skeleton className="h-10 w-1/3 mt-4" />
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {[1, 2, 3, 4].map((j) => (
                <Skeleton key={j} className="h-4 w-full" />
              ))}
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
