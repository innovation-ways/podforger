"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Calendar, ShoppingCart, TrendingUp } from "lucide-react";
import { useQuotaData } from "@/lib/hooks/useQuotaData";
import { usePurchaseMinutesModal } from "@/lib/stores/purchaseMinutesStore";
import { useRouter } from "next/navigation";
import { formatDate } from "@/lib/utils/date";

export function QuotaBalance() {
  const router = useRouter();
  const { quotaData, isLoading } = useQuotaData();
  const { openPurchaseModal } = usePurchaseMinutesModal();

  if (isLoading || !quotaData) {
    return <div>Loading...</div>;
  }

  const monthly_quota_used = quotaData.monthly_quota_used ?? 0;
  const monthly_quota_total = quotaData.monthly_quota_total ?? 0;
  const monthly_quota_remaining = quotaData.monthly_quota_remaining ?? 0;
  const alacarte_balance = quotaData.alacarte_balance ?? 0;
  const total_available = quotaData.total_available ?? 0;
  const percentage_used = quotaData.percentage_used ?? 0;
  const billing_period_start = quotaData.billing_period_start ?? new Date().toISOString();
  const billing_period_end = quotaData.billing_period_end ?? new Date().toISOString();
  const tier = quotaData.tier ?? 'free';

  const isFreeUser = tier === "free";
  const monthlyQuotaExhausted = monthly_quota_remaining === 0;

  return (
    <div className="space-y-6">
      {/* Summary Cards */}
      <div className="grid md:grid-cols-3 gap-4">
        {/* Monthly Quota */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Monthly Quota
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <p className="text-3xl font-bold">
                {monthly_quota_remaining}
                <span className="text-lg text-muted-foreground"> / {monthly_quota_total} min</span>
              </p>
              <Progress value={percentage_used} className="h-2" />
              <p className="text-xs text-muted-foreground">
                {percentage_used.toFixed(0)}% used this billing period
              </p>
            </div>
          </CardContent>
        </Card>

        {/* A La Carte Balance */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              A La Carte Balance
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <p className="text-3xl font-bold">{alacarte_balance} min</p>
              <p className="text-xs text-muted-foreground">
                {alacarte_balance > 0
                  ? "Purchased minutes (expires in 12 months)"
                  : "No purchased minutes"}
              </p>
              <Button
                size="sm"
                variant="outline"
                className="w-full mt-2"
                onClick={() => openPurchaseModal()}
              >
                <ShoppingCart className="h-3 w-3 mr-1" />
                Purchase Minutes
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Total Available */}
        <Card className="border-primary">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total Available
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <p className="text-3xl font-bold text-primary">{total_available} min</p>
              <p className="text-xs text-muted-foreground">
                {monthlyQuotaExhausted && alacarte_balance > 0
                  ? "Using a la carte minutes"
                  : "Monthly + a la carte combined"}
              </p>
              {isFreeUser && (
                <Button
                  size="sm"
                  className="w-full mt-2"
                  onClick={() => router.push("/pricing")}
                >
                  <TrendingUp className="h-3 w-3 mr-1" />
                  Upgrade to Pro
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Billing Period Info */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <Calendar className="h-4 w-4" />
            Current Billing Period
          </CardTitle>
          <CardDescription>
            Your monthly quota resets at the end of this period.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-6">
            <div>
              <p className="text-sm text-muted-foreground">Period Start</p>
              <p className="font-medium">{formatDate(billing_period_start)}</p>
            </div>
            <div className="text-muted-foreground">→</div>
            <div>
              <p className="text-sm text-muted-foreground">Period End</p>
              <p className="font-medium">{formatDate(billing_period_end)}</p>
            </div>
            <div className="ml-auto">
              <p className="text-sm text-muted-foreground">Days Remaining</p>
              <p className="font-medium">
                {Math.ceil(
                  (new Date(billing_period_end).getTime() - new Date().getTime()) /
                    (1000 * 60 * 60 * 24)
                )}{" "}
                days
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
