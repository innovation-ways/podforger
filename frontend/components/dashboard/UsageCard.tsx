"use client";

import { useState } from "react";
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { useRouter } from "next/navigation";
import { cn } from "@/lib/utils";
import { useTierData } from "@/hooks/useTierData";
import { Sparkles, Zap, Clock, ArrowUpRight } from "lucide-react";
import { UsageDetailPopup } from "./UsageDetailPopup";

interface UsageCardProps {
  className?: string;
}

/**
 * CircularProgress - SVG-based arc progress indicator
 * Shows remaining quota as a glowing arc with ambient effects
 */
function CircularProgress({
  percentage,
  size = 120,
  strokeWidth = 8
}: {
  percentage: number;
  size?: number;
  strokeWidth?: number;
}) {
  const radius = (size - strokeWidth) / 2;
  const circumference = radius * 2 * Math.PI;
  // Show remaining percentage (inverted from used)
  const remainingPercentage = 100 - percentage;
  const strokeDashoffset = circumference - (remainingPercentage / 100) * circumference;

  // Color based on remaining: green > 50%, yellow 20-50%, red < 20%
  const getProgressColor = () => {
    if (remainingPercentage > 50) return { stroke: "#22c55e", glow: "rgba(34, 197, 94, 0.4)" };
    if (remainingPercentage > 20) return { stroke: "#eab308", glow: "rgba(234, 179, 8, 0.4)" };
    return { stroke: "#ef4444", glow: "rgba(239, 68, 68, 0.4)" };
  };

  const colors = getProgressColor();

  return (
    <div className="relative" style={{ width: size, height: size }}>
      {/* Ambient glow effect */}
      <div
        className="absolute inset-0 rounded-full blur-xl opacity-30 transition-opacity duration-500"
        style={{ backgroundColor: colors.glow }}
      />

      <svg
        width={size}
        height={size}
        className="transform -rotate-90 relative z-10"
      >
        {/* Background track */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="currentColor"
          strokeWidth={strokeWidth}
          className="text-gray-800/50"
        />

        {/* Progress arc with glow */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={colors.stroke}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          className="transition-all duration-700 ease-out"
          style={{
            filter: `drop-shadow(0 0 6px ${colors.glow})`,
          }}
        />
      </svg>
    </div>
  );
}

/**
 * TierBadge - Elegant pill showing current subscription tier
 */
function TierBadge({ tier, displayName }: { tier: string; displayName: string }) {
  const tierStyles: Record<string, string> = {
    free: "bg-gray-500/20 text-gray-300 border-gray-500/30",
    pro: "bg-purple-500/20 text-purple-300 border-purple-500/30",
    creator: "bg-amber-500/20 text-amber-300 border-amber-500/30",
  };

  const tierIcons: Record<string, React.ReactNode> = {
    free: <Clock className="w-3 h-3" />,
    pro: <Zap className="w-3 h-3" />,
    creator: <Sparkles className="w-3 h-3" />,
  };

  return (
    <span className={cn(
      "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border",
      "transition-all duration-200 hover:scale-105",
      tierStyles[tier] || tierStyles.free
    )}>
      {tierIcons[tier] || tierIcons.free}
      {displayName}
    </span>
  );
}

/**
 * Format minutes into human-readable time
 */
function formatTime(minutes: number): { value: string; unit: string } {
  if (minutes >= 60) {
    const hours = Math.floor(minutes / 60);
    const mins = minutes % 60;
    if (mins === 0) {
      return { value: hours.toString(), unit: hours === 1 ? "hour" : "hours" };
    }
    return { value: `${hours}h ${mins}m`, unit: "" };
  }
  return { value: minutes.toString(), unit: minutes === 1 ? "minute" : "minutes" };
}

/**
 * Enhanced UsageCard Component
 *
 * Displays:
 * - Current subscription tier
 * - Remaining quota with circular progress
 * - A-la-carte minutes if any
 * - Subtle upgrade options
 *
 * Note: This card is non-clickable - navigation removed per design update
 */
export function UsageCard({ className }: UsageCardProps) {
  const { tierData, isLoading, error } = useTierData();
  const router = useRouter();
  const [showDetailPopup, setShowDetailPopup] = useState(false);

  const handleUpgradeClick = () => {
    router.push("/dashboard/settings/billing");
  };

  // Loading state with skeleton
  if (isLoading) {
    return (
      <Card className={cn("animate-pulse", className)} data-testid="usage-card-loading">
        <CardHeader>
          <div className="h-5 w-16 bg-gray-700/50 rounded" />
        </CardHeader>
        <CardContent className="flex items-center justify-center py-6">
          <div className="w-[120px] h-[120px] rounded-full bg-gray-700/50" />
        </CardContent>
        <CardFooter>
          <div className="h-8 w-full bg-gray-700/50 rounded" />
        </CardFooter>
      </Card>
    );
  }

  // Error state or missing required data
  const hasValidData = tierData &&
    tierData.monthlyMinutes &&
    typeof tierData.monthlyMinutes.remaining === 'number' &&
    tierData.billingPeriod &&
    tierData.billingPeriod.end;

  if (error || !hasValidData) {
    return (
      <Card className={cn("border-red-500/30", className)} data-testid="usage-card-error">
        <CardHeader>
          <CardTitle className="text-red-400">Usage</CardTitle>
        </CardHeader>
        <CardContent className="text-center py-6">
          <p className="text-sm text-gray-400">Unable to load usage data</p>
          <Button
            variant="ghost"
            size="sm"
            className="mt-2 text-primary hover:text-primary/80"
            onClick={() => window.location.reload()}
          >
            Retry
          </Button>
        </CardContent>
      </Card>
    );
  }

  const { monthlyMinutes, tier, tierDisplayName, alacarteMinutes, alacarteBreakdown, billingPeriod } = tierData;

  // F091: Use per-package breakdown if available (correct calculation), fallback to legacy aggregate
  const effectiveAlacarteMinutes = alacarteBreakdown?.totalRemaining ?? alacarteMinutes;

  // Total Available = Monthly Remaining + A La Carte Balance
  const totalAvailable = monthlyMinutes.remaining + effectiveAlacarteMinutes;
  const timeRemaining = formatTime(totalAvailable);
  const isFree = tier === "free";

  // Calculate percentage used based on total available pool
  const totalPool = monthlyMinutes.quota + effectiveAlacarteMinutes;
  const totalUsed = monthlyMinutes.used;
  const totalPercentageUsed = totalPool > 0 ? (totalUsed / totalPool) * 100 : 0;

  // Calculate days until reset
  const daysUntilReset = Math.ceil(
    (new Date(billingPeriod.end).getTime() - Date.now()) / (1000 * 60 * 60 * 24)
  );

  return (
    <Card
      className={cn("group dashboard-card-elevated", className)}
      data-testid="usage-card"
    >
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-base font-medium text-gray-300">Usage</CardTitle>
        <TierBadge tier={tier} displayName={tierDisplayName} />
      </CardHeader>

      <CardContent className="flex flex-col items-center pt-2 pb-4">
        {/* Circular Progress with centered text - clickable for details popup */}
        <button
          onClick={() => setShowDetailPopup(true)}
          className="relative cursor-pointer transition-transform duration-200 hover:scale-105 focus:outline-none focus:ring-2 focus:ring-primary/50 focus:ring-offset-2 focus:ring-offset-gray-900 rounded-full"
          aria-label="View usage details"
          data-testid="usage-circle-button"
        >
          <CircularProgress
            percentage={totalPercentageUsed}
            size={120}
            strokeWidth={8}
          />

          {/* Centered time display */}
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-2xl font-bold text-white tracking-tight">
              {timeRemaining.value}
            </span>
            {timeRemaining.unit && (
              <span className="text-xs text-gray-400 uppercase tracking-wider">
                {timeRemaining.unit}
              </span>
            )}
            <span className="text-[10px] text-gray-500 mt-0.5">remaining</span>
          </div>
        </button>

        {/* Usage details */}
        <div className="mt-4 text-center space-y-1">
          <p className="text-xs text-gray-500">
            {totalUsed} of {totalPool} min used
          </p>

          {/* Breakdown: monthly + bonus */}
          <p className="text-[10px] text-gray-600">
            ({monthlyMinutes.remaining} monthly{effectiveAlacarteMinutes > 0 && (
              <span className="text-purple-400"> + {effectiveAlacarteMinutes} bonus</span>
            )})
          </p>

          {/* Reset countdown */}
          <p className="text-[10px] text-gray-600">
            Monthly quota resets in {daysUntilReset} {daysUntilReset === 1 ? "day" : "days"}
          </p>
        </div>
      </CardContent>

      <CardFooter className="pt-0 flex gap-2">
        {/* Manage Plan button - only for paid tiers (free tier uses the upgrade banner) */}
        {!isFree && (
          <Button
            variant="ghost"
            size="sm"
            className={cn(
              "flex-1 text-gray-400 hover:text-primary",
              "hover:bg-primary/10",
              "transition-all duration-200"
            )}
            onClick={handleUpgradeClick}
          >
            <ArrowUpRight className="w-3.5 h-3.5" />
            Manage Plan
          </Button>
        )}

        {/* Buy minutes button - subtle link style */}
        <Button
          variant="ghost"
          size="sm"
          className={cn(
            isFree ? "flex-1" : "",
            "text-gray-500 hover:text-primary",
            "hover:bg-primary/10",
            "transition-all duration-200",
            "text-xs"
          )}
          onClick={handleUpgradeClick}
        >
          Buy Minutes
        </Button>
      </CardFooter>

      {/* F091: Usage Detail Popup - shows dual circles and package breakdown */}
      <UsageDetailPopup
        isOpen={showDetailPopup}
        onClose={() => setShowDetailPopup(false)}
        tierData={tierData}
      />
    </Card>
  );
}
