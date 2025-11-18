"use client";

import { Suspense } from "react";
import { PricingTable } from "@/components/pricing/PricingTable";
import { PricingFAQ } from "@/components/pricing/PricingFAQ";
import { PricingHero } from "@/components/pricing/PricingHero";
import { useAuth } from "@/lib/hooks/useAuth";

/**
 * Pricing page
 *
 * Public-facing tier comparison page with upgrade CTAs
 * Shows Free and Pro tiers with feature comparison
 *
 * Client component to detect authentication state
 */
export default function PricingPage() {
  const { isAuthenticated } = useAuth();

  return (
    <div className="min-h-screen bg-gradient-to-b from-background to-muted/20">
      {/* Hero Section */}
      <PricingHero />

      {/* Pricing Table */}
      <section className="py-16 px-4">
        <div className="max-w-7xl mx-auto">
          <Suspense
            fallback={
              <div className="text-center py-12">Loading pricing...</div>
            }
          >
            <PricingTable isAuthenticated={isAuthenticated} />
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
