/**
 * Unified Upgrade Page (F089)
 *
 * Single destination for all upgrade flows.
 * Shows current plan and available upgrades filtered by sort_order.
 */
'use client';

import { useState, useEffect } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { ArrowLeft, Loader2 } from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { BillingIntervalToggle } from '@/components/pricing/BillingIntervalToggle';
import { CurrentPlanBadge, UpgradePlanCard } from '@/components/upgrade';
import { useUpgradeOptions, useSubscriptionCheckout } from '@/lib/hooks/useUpgrade';
import { useTierData } from '@/hooks/useTierData';

export default function UpgradePage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [billingInterval, setBillingInterval] = useState<'month' | 'year'>('month');

  const { data: upgradeOptions, isLoading, error } = useUpgradeOptions();
  const { tierData } = useTierData();
  const checkoutMutation = useSubscriptionCheckout();

  // Handle success/cancel from Stripe return
  useEffect(() => {
    const success = searchParams.get('success');
    const cancelled = searchParams.get('cancelled');

    if (success === 'true') {
      toast.success('Subscription updated successfully!');
      router.replace('/dashboard/upgrade'); // Clean URL
    } else if (cancelled === 'true') {
      toast.info('Checkout cancelled');
      router.replace('/dashboard/upgrade'); // Clean URL
    }
  }, [searchParams, router]);

  const handleSelectPlan = (planId: number) => {
    checkoutMutation.mutate({
      planId,
      billingInterval,
      successUrl: `${window.location.origin}/dashboard/settings/billing?success=true`,
      cancelUrl: `${window.location.origin}/dashboard/upgrade?cancelled=true`,
    });
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="container mx-auto py-8 max-w-4xl text-center">
        <p className="text-destructive">Failed to load upgrade options. Please try again.</p>
        <Button variant="outline" onClick={() => router.back()} className="mt-4">
          Go Back
        </Button>
      </div>
    );
  }

  const eligiblePlans = upgradeOptions?.eligible_plans ?? [];
  const currentTier = upgradeOptions?.current_tier ?? 'free';
  const currentTierDisplayName = tierData?.tierDisplayName ?? 'Free Tier';

  return (
    <div className="container mx-auto py-8 max-w-4xl">
      {/* Header */}
      <div className="mb-8">
        <Button
          variant="ghost"
          onClick={() => router.back()}
          className="mb-4"
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back
        </Button>
        <h1 className="text-3xl font-bold">Upgrade Your Plan</h1>
        <p className="text-muted-foreground mt-2">
          Choose the plan that fits your podcasting needs
        </p>
      </div>

      {/* Current Plan */}
      <CurrentPlanBadge
        tierName={currentTier}
        tierDisplayName={currentTierDisplayName}
        className="mb-6"
      />

      {/* Billing Toggle */}
      {eligiblePlans.length > 0 && (
        <div className="flex justify-center mb-8">
          <BillingIntervalToggle
            onIntervalChange={setBillingInterval}
            savingsPercent={17}
            defaultInterval="month"
          />
        </div>
      )}

      {/* Plan Cards */}
      {eligiblePlans.length > 0 ? (
        <div className="grid md:grid-cols-2 gap-6">
          {eligiblePlans.map((plan) => (
            <UpgradePlanCard
              key={plan.tierName}
              tier={plan}
              billingInterval={billingInterval}
              onSelect={handleSelectPlan}
              isLoading={checkoutMutation.isPending}
            />
          ))}
        </div>
      ) : (
        <div className="text-center py-12 bg-muted/30 rounded-lg">
          <p className="text-lg font-medium">You&apos;re on our highest tier!</p>
          <p className="text-muted-foreground mt-2">
            No upgrades available. Manage your subscription in billing settings.
          </p>
          <Button
            variant="outline"
            onClick={() => router.push('/dashboard/settings/billing')}
            className="mt-4"
          >
            Manage Subscription
          </Button>
        </div>
      )}
    </div>
  );
}
