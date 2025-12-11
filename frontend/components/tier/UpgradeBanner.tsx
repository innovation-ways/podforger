"use client";

import { useState, useEffect } from "react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { AlertTriangle, TrendingUp, X } from "lucide-react";
import { useTierData } from "@/hooks/useTierData";
import { useProTier } from "@/lib/hooks/usePricing";
import { useRouter } from "next/navigation";
import { cn } from "@/lib/utils";

const DISMISS_KEY = "podforger_upgrade_banner_dismissed";

/**
 * Persistent banner for quota warnings
 *
 * Shows when Free tier users approach their limits (80%+ minutes used or at podcast limit)
 * Encourages upgrade to Pro for increased quota
 * Can be dismissed for the current session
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
  const { tier: proTier } = useProTier();
  const [isDismissed, setIsDismissed] = useState(true); // Start hidden to prevent flash
  const [isAnimatingOut, setIsAnimatingOut] = useState(false);

  // Check session storage on mount
  useEffect(() => {
    const dismissed = sessionStorage.getItem(DISMISS_KEY) === "true";
    setIsDismissed(dismissed);
  }, []);

  const handleDismiss = () => {
    setIsAnimatingOut(true);
    // Wait for animation to complete before hiding
    setTimeout(() => {
      sessionStorage.setItem(DISMISS_KEY, "true");
      setIsDismissed(true);
    }, 300);
  };

  // Don't render during loading or error states
  if (isLoading || error || !tierData) return null;

  const tier = tierData.tier;
  const monthlyMinutes = tierData.monthlyMinutes;
  const podcasts = tierData.podcasts;

  // Only show for Free tier users
  if (tier !== "free") return null;

  // Guard against missing data - safely return null if data structure is incomplete
  if (!monthlyMinutes || !podcasts) return null;

  // Safely extract values with defaults
  const minutesPercentage = monthlyMinutes.percentageUsed ?? 0;
  const minutesUsed = monthlyMinutes.used ?? 0;
  const minutesQuota = monthlyMinutes.quota ?? 0;
  const podcastsCurrent = podcasts.current ?? 0;
  const podcastsMax = podcasts.max ?? null;

  const podcastsAtLimit = podcastsMax !== null && podcastsCurrent >= podcastsMax;

  // Show if 80%+ minutes used OR at podcast limit
  const shouldShow = minutesPercentage >= 80 || podcastsAtLimit;

  if (!shouldShow || isDismissed) return null;

  return (
    <Alert
      variant="default"
      className={cn(
        "relative border-primary/50 bg-primary/5 mb-4 pr-10",
        "transition-all duration-300 ease-out",
        isAnimatingOut && "opacity-0 -translate-y-2 scale-[0.98]"
      )}
    >
      {/* Dismiss button - positioned top-right */}
      <button
        onClick={handleDismiss}
        className={cn(
          "absolute top-2 right-2 p-1.5 rounded-full z-10",
          "text-foreground/70 hover:text-foreground",
          "bg-foreground/10 hover:bg-foreground/20 active:bg-foreground/25",
          "transition-all duration-200 ease-out",
          "focus:outline-none focus-visible:ring-2 focus-visible:ring-primary/50",
          "group"
        )}
        aria-label="Dismiss banner"
      >
        <X className={cn(
          "h-3.5 w-3.5",
          "transition-transform duration-200",
          "group-hover:scale-110 group-active:scale-95"
        )} />
      </button>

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
            Upgrade to Pro for {proTier?.monthlyMinutesQuota ?? 240} minutes/month and unlimited podcasts.
          </p>
        </div>
        <Button
          size="sm"
          onClick={() => router.push("/dashboard/upgrade")}
          className="shrink-0"
          data-testid="upgrade-banner-button"
        >
          <TrendingUp className="h-4 w-4 mr-1" />
          Upgrade
        </Button>
      </AlertDescription>
    </Alert>
  );
}
