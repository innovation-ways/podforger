"use client";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { AlertTriangle, TrendingUp, ShoppingCart } from "lucide-react";
import { useQuotaData } from "@/lib/hooks/useQuotaData";
import { useRouter } from "next/navigation";
import { usePurchaseMinutesModal } from "@/lib/stores/purchaseMinutesStore";

export function QuotaWarningBanner() {
  const router = useRouter();
  const { quotaData, isLoading, error } = useQuotaData();
  const { openPurchaseModal } = usePurchaseMinutesModal();

  // Don't render during loading or error states
  if (isLoading || error || !quotaData) return null;

  const monthly_quota_used = quotaData.monthly_quota_used ?? 0;
  const monthly_quota_total = quotaData.monthly_quota_total ?? 0;
  const percentage_used = quotaData.percentage_used ?? 0;

  // Only show if 80%+ used
  if (percentage_used < 80) return null;

  const isAlmostExhausted = percentage_used >= 95;
  const isFreeUser = quotaData.tier === "free";

  return (
    <Alert
      variant={isAlmostExhausted ? "destructive" : "default"}
      className={isAlmostExhausted ? "" : "border-orange-500/50 bg-orange-500/5"}
    >
      <AlertTriangle className="h-4 w-4" />
      <AlertTitle>
        {isAlmostExhausted
          ? "Your monthly quota is almost exhausted"
          : "Approaching Your Monthly Quota Limit"}
      </AlertTitle>
      <AlertDescription>
        <div className="space-y-3 mt-2">
          {/* Usage Stats */}
          <div className="flex items-center justify-between gap-4">
            <div className="flex-1">
              <div className="flex justify-between text-sm mb-1">
                <span>
                  <strong>{monthly_quota_used}</strong> of{" "}
                  <strong>{monthly_quota_total}</strong> minutes used
                </span>
                <span className="font-semibold">{percentage_used.toFixed(0)}%</span>
              </div>
              <Progress value={percentage_used} className="h-2" />
            </div>
          </div>

          {/* CTA Buttons */}
          <div className="flex items-center gap-2">
            <Button
              size="sm"
              variant="outline"
              onClick={() => router.push("/settings/usage")}
            >
              View Usage Details
            </Button>
            <Button
              size="sm"
              onClick={() => openPurchaseModal()}
            >
              <ShoppingCart className="h-4 w-4 mr-1" />
              Purchase Minutes
            </Button>
            {isFreeUser && (
              <Button
                size="sm"
                onClick={() => router.push("/pricing")}
              >
                <TrendingUp className="h-4 w-4 mr-1" />
                Upgrade to Pro
              </Button>
            )}
          </div>
        </div>
      </AlertDescription>
    </Alert>
  );
}
