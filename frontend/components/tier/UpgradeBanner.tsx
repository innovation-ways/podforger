"use client";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { AlertTriangle, TrendingUp } from "lucide-react";
import { useTierData } from "@/hooks/useTierData";
import { useRouter } from "next/navigation";

/**
 * Persistent banner for quota warnings
 *
 * Shows when Free tier users approach their limits (80%+ minutes used or at podcast limit)
 * Encourages upgrade to Pro for increased quota
 *
 * @example
 * // Add to dashboard layout
 * <DashboardLayout>
 *   <UpgradeBanner />
 *   {children}
 * </DashboardLayout>
 */
export function UpgradeBanner() {
  const router = useRouter();
  const { tierData, isLoading, error } = useTierData();

  // Don't render during loading or error states
  if (isLoading || error || !tierData) return null;

  const tier = tierData.tier;
  const monthly_minutes = tierData.monthly_minutes;
  const podcasts = tierData.podcasts;

  // Only show for Free tier users
  if (tier !== "free") return null;

  // Guard against missing data - safely return null if data structure is incomplete
  if (!monthly_minutes || !podcasts) return null;

  // Safely extract values with defaults
  const minutesPercentage = monthly_minutes.percentage_used ?? 0;
  const minutesUsed = monthly_minutes.used ?? 0;
  const minutesQuota = monthly_minutes.quota ?? 0;
  const podcastsCurrent = podcasts.current ?? 0;
  const podcastsMax = podcasts.max ?? null;

  const podcastsAtLimit = podcastsMax !== null && podcastsCurrent >= podcastsMax;

  // Show if 80%+ minutes used OR at podcast limit
  const shouldShow = minutesPercentage >= 80 || podcastsAtLimit;

  if (!shouldShow) return null;

  return (
    <Alert variant="default" className="border-primary/50 bg-primary/5 mb-4">
      <AlertTriangle className="h-4 w-4" />
      <AlertTitle>Approaching Your Free Tier Limits</AlertTitle>
      <AlertDescription className="flex items-start justify-between gap-4">
        <div className="space-y-1">
          {minutesPercentage >= 80 && (
            <p className="text-sm">
              You've used <strong>{minutesPercentage.toFixed(0)}%</strong> of
              your monthly minutes ({minutesUsed}/{minutesQuota} min).
            </p>
          )}
          {podcastsAtLimit && (
            <p className="text-sm">
              You've reached the maximum of <strong>{podcastsMax} podcasts</strong>.
            </p>
          )}
          <p className="text-sm text-muted-foreground">
            Upgrade to Pro for 240 minutes/month and unlimited podcasts.
          </p>
        </div>
        <Button
          size="sm"
          onClick={() => router.push("/pricing")}
          className="shrink-0"
        >
          <TrendingUp className="h-4 w-4 mr-1" />
          Upgrade
        </Button>
      </AlertDescription>
    </Alert>
  );
}
