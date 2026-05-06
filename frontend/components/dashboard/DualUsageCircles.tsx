"use client";

import { cn } from "@/lib/utils";
import type { MonthlyMinutesQuota, AlacarteBreakdown } from "@/lib/types/api/tiers.generated";

interface CircularProgressProps {
  percentage: number;
  size?: number;
  strokeWidth?: number;
  label: string;
  sublabel?: string;
  value: string;
  unit?: string;
  colorScheme?: "dynamic" | "bonus";
}

/**
 * CircularProgress - SVG-based arc progress indicator
 * Shows remaining quota as a glowing arc with ambient effects
 */
function CircularProgress({
  percentage,
  size = 100,
  strokeWidth = 6,
  label,
  sublabel,
  value,
  unit,
  colorScheme = "dynamic"
}: CircularProgressProps) {
  const radius = (size - strokeWidth) / 2;
  const circumference = radius * 2 * Math.PI;
  // Show remaining percentage (inverted from used)
  const remainingPercentage = Math.max(0, Math.min(100, 100 - percentage));
  const strokeDashoffset = circumference - (remainingPercentage / 100) * circumference;

  // Color based on scheme - uses site's primary green (#1DB954 Spotify green)
  const getProgressColor = () => {
    if (colorScheme === "bonus") {
      // Bonus minutes use emerald green (#10b981) to differentiate while staying in green family
      return { stroke: "#10b981", glow: "rgba(16, 185, 129, 0.4)" };
    }
    // Dynamic scheme based on remaining: green > 50%, yellow 20-50%, red < 20%
    if (remainingPercentage > 50) return { stroke: "#1DB954", glow: "rgba(29, 185, 84, 0.4)" };
    if (remainingPercentage > 20) return { stroke: "#eab308", glow: "rgba(234, 179, 8, 0.4)" };
    return { stroke: "#ef4444", glow: "rgba(239, 68, 68, 0.4)" };
  };

  const colors = getProgressColor();

  return (
    <div className="flex flex-col items-center">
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

        {/* Centered value display */}
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-lg font-bold text-white tracking-tight">
            {value}
          </span>
          {unit && (
            <span className="text-[10px] text-gray-400 uppercase tracking-wider">
              {unit}
            </span>
          )}
        </div>
      </div>

      {/* Label below circle */}
      <span className="mt-2 text-xs font-medium text-gray-300">{label}</span>
      {sublabel && (
        <span className="text-[10px] text-gray-500">{sublabel}</span>
      )}
    </div>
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
  return { value: minutes.toString(), unit: minutes === 1 ? "min" : "mins" };
}

interface DualUsageCirclesProps {
  monthlyMinutes: MonthlyMinutesQuota;
  alacarteBreakdown: AlacarteBreakdown | null;
  /** Legacy fallback when breakdown is not available */
  alacarteMinutes?: number;
  size?: "sm" | "md" | "lg";
  className?: string;
}

/**
 * DualUsageCircles - Shows two side-by-side circular progress indicators
 *
 * - Monthly Plan Circle: Shows quota vs remaining from subscription
 * - A La Carte Circle: Shows purchased vs remaining bonus minutes
 *
 * Used in:
 * - UsageDetailPopup (dashboard click popup)
 * - Billing page (always visible)
 */
export function DualUsageCircles({
  monthlyMinutes,
  alacarteBreakdown,
  alacarteMinutes = 0,
  size = "md",
  className
}: DualUsageCirclesProps) {
  // Size configurations
  const sizeConfig = {
    sm: { circleSize: 80, strokeWidth: 5 },
    md: { circleSize: 100, strokeWidth: 6 },
    lg: { circleSize: 120, strokeWidth: 8 },
  };
  const { circleSize, strokeWidth } = sizeConfig[size];

  // Monthly quota calculations
  const monthlyRemaining = monthlyMinutes.remaining;
  const monthlyPercentageUsed = monthlyMinutes.percentageUsed;
  const monthlyTime = formatTime(monthlyRemaining);

  // A la carte calculations - use breakdown if available, fallback to legacy
  const alacarteTotal = alacarteBreakdown?.totalRemaining ?? alacarteMinutes;
  const alacartePurchased = alacarteBreakdown?.totalPurchased ?? alacarteMinutes;
  const alacartePercentageUsed = alacartePurchased > 0
    ? ((alacartePurchased - alacarteTotal) / alacartePurchased) * 100
    : 0;
  const alacarteTime = formatTime(alacarteTotal);

  const hasAlacarte = alacarteTotal > 0 || alacartePurchased > 0;

  return (
    <div className={cn("flex gap-8 justify-center", className)}>
      {/* Monthly Plan Circle */}
      <CircularProgress
        percentage={monthlyPercentageUsed}
        size={circleSize}
        strokeWidth={strokeWidth}
        label="Monthly Plan"
        sublabel={`${monthlyMinutes.remaining} minutes remaining`}
        value={monthlyTime.value}
        unit={monthlyTime.unit}
        colorScheme="dynamic"
      />

      {/* Bonus Minutes Circle - uses emerald green to differentiate from monthly */}
      <CircularProgress
        percentage={alacartePercentageUsed}
        size={circleSize}
        strokeWidth={strokeWidth}
        label="Bonus Minutes"
        sublabel={hasAlacarte ? `${alacarteTotal} minutes remaining` : "No packages"}
        value={alacarteTime.value}
        unit={hasAlacarte ? alacarteTime.unit : ""}
        colorScheme="bonus"
      />
    </div>
  );
}
