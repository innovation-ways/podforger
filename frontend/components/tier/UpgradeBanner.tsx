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
  const { tierData } = useTierData();

  if (!tierData) return null;

  const { tier, monthly_minutes, podcasts } = tierData;

  // Only show for Free tier users
  if (tier !== "free") return null;

  const minutesPercentage = monthly_minutes.percentage_used;
  const podcastsAtLimit = podcasts.max && podcasts.current >= podcasts.max;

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
              your monthly minutes ({monthly_minutes.used}/
              {monthly_minutes.quota} min).
            </p>
          )}
          {podcastsAtLimit && (
            <p className="text-sm">
              You've reached the maximum of <strong>{podcasts.max} podcasts</strong>.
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
