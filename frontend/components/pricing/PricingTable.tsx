"use client";

import { useTiers } from "@/hooks/useTierData";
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
import type { TierFeatures } from "@/lib/types/api/tiers.generated";

interface PricingTableProps {
  /**
   * Whether user is authenticated
   */
  isAuthenticated: boolean;
}

/**
 * Pricing table component showing tier comparison
 *
 * Displays all available tiers with features, quotas, and CTAs
 *
 * @example
 * <PricingTable isAuthenticated={!!session} />
 */
export function PricingTable({ isAuthenticated }: PricingTableProps) {
  const router = useRouter();
  const { tiers, isLoading, error } = useTiers();

  const handleUpgrade = (tierName: string) => {
    if (!isAuthenticated) {
      router.push(`/signup?upgrade=${tierName}`);
    } else {
      router.push(`/settings/billing?upgrade=${tierName}`);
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

  const tiersList = tiers?.tiers || [];

  return (
    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
      {tiersList.map((tier) => {
        const isFree = tier.tier_name === "free";
        const isPro = tier.tier_name === "pro";
        const isCreator = tier.tier_name === "creator";

        return (
          <Card
            key={tier.tier_name}
            className={`relative ${
              isPro ? "border-primary shadow-lg scale-105" : ""
            }`}
          >
            {isPro && (
              <Badge className="absolute -top-3 left-1/2 -translate-x-1/2">
                Most Popular
              </Badge>
            )}

            <CardHeader>
              <CardTitle className="text-2xl">{tier.display_name}</CardTitle>
              <CardDescription>{tier.description}</CardDescription>
              <div className="mt-4">
                {isFree ? (
                  <div className="text-4xl font-bold">Free</div>
                ) : isPro ? (
                  <div>
                    <span className="text-4xl font-bold">$10</span>
                    <span className="text-muted-foreground">/month</span>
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
                    <strong>{tier.monthly_minutes_quota} minutes</strong> of
                    audio generation per month
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <span>
                    {tier.max_podcasts === null ? (
                      <strong>Unlimited podcasts</strong>
                    ) : (
                      <>
                        Up to <strong>{tier.max_podcasts} podcasts</strong>
                      </>
                    )}
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <span>
                    Episodes up to{" "}
                    <strong>{tier.max_episode_duration_minutes} minutes</strong>
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <span>
                    <strong>{tier.retention_days} days</strong> audio retention
                  </span>
                </li>
              </ul>

              {/* Feature Gates */}
              <div className="border-t pt-4 mt-4">
                <p className="font-semibold mb-3">Premium Features</p>
                <ul className="space-y-2">
                  {[
                    { key: "can_publish_publicly", label: "Public Publishing" },
                    { key: "has_analytics", label: "Advanced Analytics" },
                    {
                      key: "has_youtube_integration",
                      label: "YouTube Integration",
                    },
                    { key: "has_rss_feeds", label: "RSS Feed Generation" },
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
              ) : isPro ? (
                <Button
                  variant="default"
                  className="w-full"
                  onClick={() => handleUpgrade("pro")}
                >
                  Upgrade to Pro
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
