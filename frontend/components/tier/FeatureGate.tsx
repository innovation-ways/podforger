"use client";

import { ReactNode } from "react";
import { useTierData } from "@/hooks/useTierData";
import { LockedFeature } from "./LockedFeature";
import { Skeleton } from "@/components/ui/skeleton";

interface FeatureGateProps {
  /**
   * Feature to check access for
   */
  feature:
    | "can_publish_publicly"
    | "has_analytics"
    | "has_youtube_integration"
    | "has_rss_feeds";

  /**
   * Content to render when user has access
   */
  children: ReactNode;

  /**
   * Optional custom fallback when user doesn't have access
   * If not provided, shows LockedFeature component by default
   */
  fallback?: ReactNode;

  /**
   * Whether to show upgrade prompt in fallback
   * @default true
   */
  showUpgrade?: boolean;
}

/**
 * Feature gate component that conditionally renders children based on user's tier access
 *
 * @example
 * // Simple usage - shows LockedFeature by default
 * <FeatureGate feature="has_analytics">
 *   <AnalyticsDashboard />
 * </FeatureGate>
 *
 * @example
 * // With custom fallback
 * <FeatureGate
 *   feature="can_publish_publicly"
 *   fallback={<div>Upgrade to publish publicly</div>}
 *   showUpgrade={false}
 * >
 *   <PublishButton />
 * </FeatureGate>
 */
export function FeatureGate({
  feature,
  children,
  fallback,
  showUpgrade = true,
}: FeatureGateProps) {
  const { tierData, isLoading } = useTierData();

  // Show loading skeleton while fetching tier data
  if (isLoading || !tierData) {
    return (
      <div className="space-y-3">
        <Skeleton className="h-20 w-full" />
        <Skeleton className="h-20 w-full" />
      </div>
    );
  }

  // Check if user has access to the feature
  const hasAccess = tierData.features?.[feature] || false;

  // User has access - render children
  if (hasAccess) {
    return <>{children}</>;
  }

  // User doesn't have access

  // Return custom fallback if provided
  if (fallback) {
    return <>{fallback}</>;
  }

  // Return LockedFeature component if showUpgrade is true
  if (showUpgrade) {
    return <LockedFeature feature={feature} />;
  }

  // Don't render anything if showUpgrade is false and no fallback
  return null;
}
