"use client";

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { AlertCircle, TrendingUp, ShoppingCart } from "lucide-react";
import { useRouter } from "next/navigation";
import { useQuotaExhaustedStore } from "@/lib/stores/quotaExhaustedStore";
import { usePurchaseMinutesModal } from "@/lib/stores/purchaseMinutesStore";
import { useQuotaData } from "@/lib/hooks/useQuotaData";
import { useProTier } from "@/lib/hooks/usePricing";
import { formatPrice, formatMinutes } from "@/lib/utils/pricing";

export function QuotaExhaustedModal() {
  const router = useRouter();
  const { isOpen, close, context } = useQuotaExhaustedStore();
  const { openPurchaseModal } = usePurchaseMinutesModal();
  const { quotaData } = useQuotaData();
  const { tier: proTier } = useProTier();

  const isFreeUser = quotaData?.tier === "free";
  const estimatedDuration = context?.estimated_duration || 0;

  const handleUpgrade = () => {
    close();
    router.push("/pricing");
  };

  const handlePurchase = () => {
    close();
    openPurchaseModal(estimatedDuration);
  };

  const handleViewUsage = () => {
    close();
    router.push("/settings/usage");
  };

  return (
    <Dialog open={isOpen} onOpenChange={close}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <div className="flex items-center gap-2 mb-2">
            <AlertCircle className="h-6 w-6 text-destructive" />
            <DialogTitle>No Minutes Remaining</DialogTitle>
          </div>
          <DialogDescription>
            You don&apos;t have enough minutes to generate this episode.
            {estimatedDuration > 0 && (
              <> This episode will require approximately <strong>{estimatedDuration} minutes</strong>.</>
            )}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Current Balance */}
          <div className="bg-muted rounded-lg p-4">
            <p className="text-sm text-muted-foreground mb-1">Your Balance</p>
            <p className="text-2xl font-bold">0 minutes</p>
            {quotaData?.monthly_quota_total && (
              <p className="text-xs text-muted-foreground mt-1">
                Monthly quota: {quotaData.monthly_quota_used}/{quotaData.monthly_quota_total} used
              </p>
            )}
          </div>

          {/* Options */}
          <div className="space-y-2">
            <p className="font-semibold text-sm">Options to continue:</p>

            {isFreeUser && (
              <div className="border rounded-lg p-3 bg-primary/5">
                <div className="flex items-start gap-3">
                  <TrendingUp className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                  <div className="flex-1">
                    <p className="font-semibold">Upgrade to Pro</p>
                    <p className="text-sm text-muted-foreground">
                      Get {proTier ? formatMinutes(proTier.monthlyMinutesQuota) : '240 minutes'}/month for {proTier?.pricing ? formatPrice(proTier.pricing.priceCents) : '$10'}/mo
                    </p>
                  </div>
                </div>
              </div>
            )}

            <div className="border rounded-lg p-3">
              <div className="flex items-start gap-3">
                <ShoppingCart className="h-5 w-5 shrink-0 mt-0.5" />
                <div className="flex-1">
                  <p className="font-semibold">Purchase Minutes</p>
                  <p className="text-sm text-muted-foreground">
                    $0.50/min • 10 min minimum • 12-month expiration
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>

        <DialogFooter className="flex-col sm:flex-row gap-2">
          <Button
            variant="outline"
            onClick={handleViewUsage}
            className="w-full sm:w-auto"
          >
            View Usage Details
          </Button>
          <div className="flex gap-2 w-full sm:w-auto">
            {isFreeUser && (
              <Button onClick={handleUpgrade} className="flex-1 sm:flex-none">
                <TrendingUp className="h-4 w-4 mr-1" />
                Upgrade
              </Button>
            )}
            <Button onClick={handlePurchase} className="flex-1 sm:flex-none">
              <ShoppingCart className="h-4 w-4 mr-1" />
              Purchase
            </Button>
          </div>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
