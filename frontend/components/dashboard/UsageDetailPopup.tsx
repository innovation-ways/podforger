"use client";

import Link from "next/link";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { DualUsageCircles } from "./DualUsageCircles";
import { Clock, Package, AlertCircle, ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";
import type { UserTierResponse, AlacartePackage } from "@/lib/types/api/tiers.generated";

interface UsageDetailPopupProps {
  isOpen: boolean;
  onClose: () => void;
  tierData: UserTierResponse;
}

/**
 * Format a date string into a human-readable format
 */
function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

/**
 * Get expiry status styling based on days remaining
 */
function getExpiryStyle(daysUntilExpiry: number | null): {
  textClass: string;
  bgClass: string;
  label: string;
} {
  if (daysUntilExpiry === null) {
    return {
      textClass: "text-gray-400",
      bgClass: "bg-gray-700/30",
      label: "Never expires",
    };
  }
  if (daysUntilExpiry <= 7) {
    return {
      textClass: "text-red-400",
      bgClass: "bg-red-500/20",
      label: `${daysUntilExpiry} day${daysUntilExpiry !== 1 ? "s" : ""} left`,
    };
  }
  if (daysUntilExpiry <= 30) {
    return {
      textClass: "text-amber-400",
      bgClass: "bg-amber-500/20",
      label: `${daysUntilExpiry} days left`,
    };
  }
  return {
    textClass: "text-green-400",
    bgClass: "bg-green-500/20",
    label: `${daysUntilExpiry} days left`,
  };
}

/**
 * PackageRow - Individual a la carte package display with purchase/expiry info
 */
function PackageRow({ pkg }: { pkg: AlacartePackage }) {
  const expiryStyle = getExpiryStyle(pkg.daysUntilExpiry);

  // Simplify the description (remove "Package purchase: " prefix)
  const displayDescription = pkg.description?.replace(/^Package purchase:\s*/i, "") || "Bonus Minutes";

  return (
    <div className="p-3 rounded-lg bg-gray-800/30 border border-gray-700/50">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-md bg-emerald-500/20">
            <Package className="w-4 h-4 text-emerald-400" />
          </div>
          <div>
            <p className="text-sm font-medium text-gray-200">
              {displayDescription}
            </p>
            <p className="text-xs text-emerald-400 font-medium">
              {pkg.remainingMinutes} minutes remaining
            </p>
          </div>
        </div>
      </div>

      {/* Date info row */}
      <div className="mt-2 pt-2 border-t border-gray-700/30 flex items-center justify-between text-[10px]">
        <div className="flex flex-col gap-0.5">
          <span className="text-gray-500">Purchased: {formatDate(pkg.purchasedAt)}</span>
          {pkg.expiresAt && (
            <span className="text-gray-500">Expires: {formatDate(pkg.expiresAt)}</span>
          )}
        </div>
        <div className={cn("flex items-center gap-1 px-2 py-0.5 rounded text-xs", expiryStyle.bgClass, expiryStyle.textClass)}>
          <Clock className="w-3 h-3" />
          {expiryStyle.label}
        </div>
      </div>
    </div>
  );
}

/**
 * UsageDetailPopup - Modal dialog showing detailed usage breakdown
 *
 * Displays:
 * - Dual usage circles (Monthly Plan + A La Carte)
 * - List of individual a la carte packages with expiry info
 * - Billing period information
 *
 * Dismisses on click outside (default radix-ui dialog behavior)
 */
export function UsageDetailPopup({
  isOpen,
  onClose,
  tierData,
}: UsageDetailPopupProps) {
  const { monthlyMinutes, alacarteBreakdown, alacarteMinutes, billingPeriod } = tierData;

  // Calculate days until monthly reset
  const daysUntilReset = Math.ceil(
    (new Date(billingPeriod.end).getTime() - Date.now()) / (1000 * 60 * 60 * 24)
  );

  const packages = alacarteBreakdown?.packages || [];
  const hasPackages = packages.length > 0;

  return (
    <Dialog open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="sm:max-w-md bg-gray-900 border-gray-700">
        <DialogHeader>
          <DialogTitle className="text-gray-100">Usage Details</DialogTitle>
          <DialogDescription className="text-gray-400">
            Your audio generation minutes breakdown
          </DialogDescription>
        </DialogHeader>

        {/* Dual Circles */}
        <div className="py-4">
          <DualUsageCircles
            monthlyMinutes={monthlyMinutes}
            alacarteBreakdown={alacarteBreakdown}
            alacarteMinutes={alacarteMinutes}
            size="md"
          />
        </div>

        {/* Monthly Reset Info */}
        <div className="text-center text-xs text-gray-500 border-t border-gray-700/50 pt-4">
          Monthly quota resets in {daysUntilReset} {daysUntilReset === 1 ? "day" : "days"}
          <span className="text-gray-600"> ({formatDate(billingPeriod.end)})</span>
        </div>

        {/* A La Carte Packages Section */}
        <div className="mt-4">
          <h3 className="text-sm font-medium text-gray-300 mb-3 flex items-center gap-2">
            <Package className="w-4 h-4 text-emerald-400" />
            Bonus Minute Packages
          </h3>

          {hasPackages ? (
            <div className="space-y-2 max-h-48 overflow-y-auto">
              {packages.map((pkg) => (
                <PackageRow key={pkg.usageRecordId} pkg={pkg} />
              ))}
            </div>
          ) : (
            <div className="flex items-center gap-3 p-4 rounded-lg bg-gray-800/20 border border-dashed border-gray-700">
              <AlertCircle className="w-5 h-5 text-gray-500" />
              <div>
                <p className="text-sm text-gray-400">No bonus packages</p>
                <p className="text-xs text-gray-500">
                  Purchase additional minutes to extend your quota
                </p>
              </div>
            </div>
          )}
        </div>

        {/* View Full History Link - F094 */}
        <div className="mt-4 pt-4 border-t border-gray-700/50">
          <Link
            href="/dashboard/settings/usage"
            className="flex items-center justify-center gap-2 w-full py-2 text-sm text-primary hover:text-primary/80 transition-colors"
            onClick={onClose}
            data-testid="view-history-link"
          >
            View full history
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </DialogContent>
    </Dialog>
  );
}
