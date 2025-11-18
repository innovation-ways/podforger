import { Metadata } from "next";
import { Suspense } from "react";
import { QuotaBalance } from "@/components/quota/QuotaBalance";
import { ConsumptionHistory } from "@/components/quota/ConsumptionHistory";
import { ExpirationWarnings } from "@/components/quota/ExpirationWarnings";

export const metadata: Metadata = {
  title: "Usage & Quota - PodForger",
  description: "View your audio generation quota, consumption history, and purchase additional minutes.",
};

export default async function UsagePage() {
  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold">Usage & Quota</h1>
        <p className="text-muted-foreground mt-1">
          Track your audio generation usage and manage your quota.
        </p>
      </div>

      {/* Quota Balance Card */}
      <Suspense fallback={<QuotaBalanceSkeleton />}>
        <QuotaBalance />
      </Suspense>

      {/* Expiration Warnings (if applicable) */}
      <Suspense fallback={null}>
        <ExpirationWarnings />
      </Suspense>

      {/* Consumption History */}
      <Suspense fallback={<ConsumptionHistorySkeleton />}>
        <ConsumptionHistory />
      </Suspense>
    </div>
  );
}

function QuotaBalanceSkeleton() {
  return (
    <div className="space-y-6">
      <div className="grid md:grid-cols-3 gap-4">
        {[1, 2, 3].map((i) => (
          <div key={i} className="border rounded-lg p-6 animate-pulse">
            <div className="h-4 bg-muted rounded w-1/2 mb-3" />
            <div className="h-8 bg-muted rounded w-3/4 mb-2" />
            <div className="h-3 bg-muted rounded w-full" />
          </div>
        ))}
      </div>
      <div className="border rounded-lg p-6 animate-pulse">
        <div className="h-6 bg-muted rounded w-1/3 mb-4" />
        <div className="flex gap-6">
          <div className="h-12 bg-muted rounded w-1/4" />
          <div className="h-12 bg-muted rounded w-1/4" />
          <div className="h-12 bg-muted rounded w-1/4" />
        </div>
      </div>
    </div>
  );
}

function ConsumptionHistorySkeleton() {
  return (
    <div className="border rounded-lg p-6 animate-pulse">
      <div className="h-6 bg-muted rounded w-1/3 mb-4" />
      <div className="space-y-2">
        {[1, 2, 3, 4, 5].map((i) => (
          <div key={i} className="h-12 bg-muted rounded" />
        ))}
      </div>
    </div>
  );
}
