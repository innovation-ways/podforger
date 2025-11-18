import { Metadata } from "next";
import { Suspense } from "react";
import { PricingTable } from "@/components/pricing/PricingTable";
import { PricingFAQ } from "@/components/pricing/PricingFAQ";
import { PricingHero } from "@/components/pricing/PricingHero";

export const metadata: Metadata = {
  title: "Pricing - PodForger",
  description:
    "Choose the perfect plan for your podcast generation needs. Free to start, upgrade anytime.",
};

/**
 * Pricing page
 *
 * Public-facing tier comparison page with upgrade CTAs
 * Shows Free and Pro tiers with feature comparison
 */
export default function PricingPage() {
  // Check if user is authenticated by checking for token in localStorage (client-side)
  // PricingTable will handle auth state internally
  const isAuthenticated = false; // Will be determined client-side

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
