"use client";

import { Badge } from "@/components/ui/badge";
import { Crown, Zap } from "lucide-react";
import { useTierData } from "@/hooks/useTierData";

interface TierBadgeProps {
  /**
   * Display variant
   * - "default": Full tier name with icon
   * - "compact": Shorter display for tight spaces
   *
   * @default "default"
   */
  variant?: "default" | "compact";
}

/**
 * Tier configuration for badge display
 */
const tierConfig = {
  free: {
    icon: null,
    color: "secondary" as const,
    label: "Free",
  },
  pro: {
    icon: <Crown className="h-3 w-3" />,
    color: "default" as const,
    label: "Pro",
  },
  creator: {
    icon: <Zap className="h-3 w-3" />,
    color: "default" as const,
    label: "Creator",
  },
};

/**
 * Visual tier indicator badge
 *
 * Displays user's current tier (Free/Pro/Creator) with appropriate styling
 *
 * @example
 * // Default variant
 * <TierBadge />
 *
 * @example
 * // Compact variant for navigation
 * <TierBadge variant="compact" />
 */
export function TierBadge({ variant = "default" }: TierBadgeProps) {
  const { tierData, isLoading } = useTierData();

  // Show loading state
  if (isLoading || !tierData) {
    return (
      <Badge variant="outline" className="animate-pulse">
        ...
      </Badge>
    );
  }

  const tier = tierData.tier || "free";
  const displayName = tierData.tier_display_name || "Free";

  const config =
    tierConfig[tier as keyof typeof tierConfig] || tierConfig.free;

  // Compact variant - shorter display
  if (variant === "compact") {
    return (
      <Badge variant={config.color} className="gap-1">
        {config.icon}
        {config.label}
      </Badge>
    );
  }

  // Default variant - full display name
  return (
    <Badge variant={config.color} className="gap-1.5 px-3 py-1">
      {config.icon}
      <span>{displayName}</span>
    </Badge>
  );
}
