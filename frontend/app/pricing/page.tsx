"use client";

import { useState, Suspense } from "react";
import { useSession } from "next-auth/react";
import { PricingTable } from "@/components/pricing/PricingTable";
import { PricingFAQ } from "@/components/pricing/PricingFAQ";
import { PricingHero } from "@/components/pricing/PricingHero";
import { BillingIntervalToggle } from "@/components/pricing/BillingIntervalToggle";

/**
 * Pricing page
 *
 * Public-facing tier comparison page with upgrade CTAs
 * Shows Free and Pro tiers with feature comparison
 *
 * F089: Fixed to use useSession directly for correct auth state detection
 * Previously used useAuth hook which had hydration timing issues
 */
export default function PricingPage() {
  // F089: Use useSession directly instead of useAuth to fix auth state issue
  const { data: session, status } = useSession();
  const [billingInterval, setBillingInterval] = useState<'month' | 'year'>('month');

  // Use session status directly to determine auth state
  const isAuthenticated = status === 'authenticated' && !!session?.user;

  return (
    <div className="min-h-screen bg-gradient-to-b from-background to-muted/20">
      {/* Hero Section */}
      <PricingHero />

      {/* Pricing Table */}
      <section className="py-16 px-4">
        <div className="max-w-7xl mx-auto">
          {/* F089: Billing interval toggle */}
          <div className="flex justify-center mb-8">
            <BillingIntervalToggle
              onIntervalChange={setBillingInterval}
              savingsPercent={17}
              defaultInterval="month"
            />
          </div>

          <Suspense
            fallback={
              <div className="text-center py-12">Loading pricing...</div>
            }
          >
            <PricingTable
              isAuthenticated={isAuthenticated}
              billingInterval={billingInterval}
            />
          </Suspense>
        </div>
      </section>

      {/* FAQ Section */}
      <section className="py-16 px-4 bg-muted/30">
        <div className="max-w-4xl mx-auto">
          <PricingFAQ />
        </div>
      </section>
    </div>
  );
}
