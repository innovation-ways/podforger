'use client';

import { useState } from 'react';
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { Check, Sparkles, ArrowRight, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { usePricing } from "@/lib/hooks/usePricing";
import {
  formatPrice,
  formatMinutes,
  formatPodcastLimit,
  formatEpisodeDuration,
} from "@/lib/utils/pricing";
import type { PricingTier } from "@/src/types/api/pricing.generated";
import { Skeleton } from "@/components/ui/skeleton";

interface PricingSectionProps {
  className?: string;
}

/**
 * Pricing section for the landing page
 *
 * Displays dynamically loaded pricing tiers from the API
 * with support for monthly/yearly billing toggle
 */
export function PricingSection({ className }: PricingSectionProps) {
  const [billingPeriod, setBillingPeriod] = useState<'monthly' | 'yearly'>('monthly');
  const { data: pricing, isLoading, error } = usePricing();

  return (
    <section
      className={cn("section-padding relative overflow-hidden", className)}
      id="pricing"
      data-testid="pricing-section"
    >
      {/* Background */}
      <div className="absolute inset-0 bg-gradient-to-b from-transparent via-primary/5 to-transparent" />

      <div className="container-sonic relative">
        {/* Section Header */}
        <div className="text-center mb-16">
          <span className="text-label text-primary mb-4 block">Pricing</span>
          <h2 className="text-display-md mb-6" style={{ fontFamily: 'var(--font-clash)' }}>
            Simple, Transparent Pricing
          </h2>
          <p className="text-body-lg text-muted-foreground max-w-2xl mx-auto mb-8">
            Choose the plan that fits your needs. No hidden fees.
          </p>

          {/* Billing Toggle */}
          <div className="inline-flex items-center gap-4 p-1.5 rounded-full glass">
            <button
              onClick={() => setBillingPeriod('monthly')}
              className={cn(
                "px-5 py-2 rounded-full text-sm font-medium transition-all duration-300",
                billingPeriod === 'monthly'
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              Monthly
            </button>
            <button
              onClick={() => setBillingPeriod('yearly')}
              className={cn(
                "px-5 py-2 rounded-full text-sm font-medium transition-all duration-300 relative",
                billingPeriod === 'yearly'
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              Yearly
              <span className="absolute -top-3 -right-3 px-2 py-0.5 text-[10px] font-bold bg-primary text-primary-foreground rounded-full">
                -20%
              </span>
            </button>
          </div>
        </div>

        {/* Loading State */}
        {isLoading && <PricingSkeleton />}

        {/* Error State */}
        {error && !isLoading && (
          <div className="text-center py-12">
            <p className="text-destructive mb-4">
              Failed to load pricing. Please try again later.
            </p>
            <Button variant="outline" onClick={() => window.location.reload()}>
              Retry
            </Button>
          </div>
        )}

        {/* Pricing Grid */}
        {pricing && !isLoading && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 lg:gap-8">
            {pricing.tiers.map((tier, index) => (
              <PricingCard
                key={tier.tierName}
                tier={tier}
                index={index}
                billingPeriod={billingPeriod}
              />
            ))}
            {/* Enterprise card - static since not in API */}
            <EnterpriseCard index={pricing.tiers.length} />
          </div>
        )}

        {/* Trust Badges */}
        <div className="mt-16 text-center">
          <p className="text-sm text-muted-foreground mb-4">Trusted by creators worldwide</p>
          <div className="flex justify-center items-center gap-8 opacity-50">
            <div className="text-2xl font-bold">TechCrunch</div>
            <div className="text-2xl font-bold">Product Hunt</div>
            <div className="text-2xl font-bold">Forbes</div>
          </div>
        </div>
      </div>
    </section>
  );
}

interface PricingCardProps {
  tier: PricingTier;
  index: number;
  billingPeriod: 'monthly' | 'yearly';
}

/**
 * Individual pricing card component
 * Displays tier information with dynamic pricing from API
 */
function PricingCard({ tier, index, billingPeriod }: PricingCardProps) {
  const priceCents = tier.pricing?.priceCents ?? 0;

  // Calculate yearly price with 20% discount
  const yearlyPriceCents = billingPeriod === 'yearly' && priceCents > 0
    ? Math.round(priceCents * 0.8)
    : priceCents;

  const displayPrice = billingPeriod === 'yearly' ? yearlyPriceCents : priceCents;
  const isFree = priceCents === 0;

  // Generate feature list from tier data
  const features = generateFeatureList(tier);

  // Determine CTA href based on tier
  const ctaHref = tier.tierName === 'free'
    ? '/register'
    : `/register?plan=${tier.tierName}`;

  return (
    <div
      data-testid={`pricing-card-${tier.tierName}`}
      data-pricing-card="true"
      data-highlighted={tier.isHighlighted ? "true" : "false"}
      className={cn(
        "pricing-card",
        "relative p-8 rounded-2xl transition-all duration-500",
        "border flex flex-col",
        tier.isHighlighted
          ? "bg-card border-primary/50 shadow-xl shadow-primary/10 scale-[1.02] z-10"
          : "bg-card/50 border-border/50 hover:border-primary/30",
        "hover:-translate-y-1"
      )}
      style={{
        animationDelay: `${index * 100}ms`,
      }}
    >
      {/* Popular Badge */}
      {tier.isHighlighted && (
        <div className="absolute -top-4 left-1/2 -translate-x-1/2 px-4 py-1.5 rounded-full bg-primary text-primary-foreground text-sm font-semibold flex items-center gap-1.5">
          <Sparkles className="w-4 h-4" />
          Most Popular
        </div>
      )}

      {/* Glow Effect for highlighted */}
      {tier.isHighlighted && (
        <div className="absolute inset-0 rounded-2xl bg-gradient-to-b from-primary/10 via-transparent to-transparent pointer-events-none" />
      )}

      {/* Content */}
      <div className="relative flex-1">
        {/* Tier Name */}
        <h3
          className="text-lg font-medium text-muted-foreground mb-4"
          style={{ fontFamily: 'var(--font-clash)' }}
        >
          {tier.displayName}
        </h3>

        {/* Price - Dynamic from API */}
        <div className="mb-4">
          <span
            className="text-5xl font-bold"
            style={{ fontFamily: 'var(--font-clash)' }}
            data-testid={`pricing-amount-${tier.tierName}`}
          >
            {formatPrice(displayPrice)}
          </span>
          {!isFree && (
            <span className="text-muted-foreground ml-1">
              {billingPeriod === 'yearly' ? '/year' : '/month'}
            </span>
          )}
        </div>

        {/* Description */}
        <p className="text-muted-foreground text-sm mb-8">
          {tier.description || `Perfect for ${tier.tierName} users`}
        </p>

        {/* Features - Dynamic from API */}
        <ul className="space-y-4 mb-8">
          {features.map((feature, i) => (
            <li key={i} className="flex items-start gap-3">
              <div className={cn(
                "w-5 h-5 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5",
                tier.isHighlighted ? "bg-primary text-primary-foreground" : "bg-primary/10 text-primary"
              )}>
                <Check className="w-3 h-3" />
              </div>
              <span className="text-sm">{feature}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* CTA */}
      <Button
        asChild
        size="lg"
        className={cn(
          "w-full rounded-full h-12 group transition-all duration-300",
          tier.isHighlighted
            ? "bg-primary text-primary-foreground hover:bg-primary/90 hover:glow-green"
            : "bg-secondary text-secondary-foreground hover:bg-primary hover:text-primary-foreground"
        )}
      >
        <Link href={ctaHref} className="flex items-center justify-center gap-2">
          {tier.ctaText}
          <ArrowRight className="w-4 h-4 transition-transform group-hover:translate-x-1" />
        </Link>
      </Button>
    </div>
  );
}

/**
 * Generate feature list from tier data
 */
function generateFeatureList(tier: PricingTier): string[] {
  const features: string[] = [];

  // Quota features
  features.push(formatMinutes(tier.monthlyMinutesQuota));
  features.push(formatPodcastLimit(tier.maxPodcasts));
  features.push(formatEpisodeDuration(tier.maxEpisodeDurationMinutes));
  features.push(`${tier.retentionDays} days audio retention`);

  // Premium features
  if (tier.features.canPublishPublicly) {
    features.push('Public podcast publishing');
  }
  if (tier.features.hasAnalytics) {
    features.push('Advanced analytics');
  }
  if (tier.features.hasYoutubeIntegration) {
    features.push('YouTube integration');
  }
  if (tier.features.hasRssFeeds) {
    features.push('Custom RSS feeds');
  }

  return features;
}

/**
 * Enterprise card - static since not in API pricing response
 */
function EnterpriseCard({ index }: { index: number }) {
  return (
    <div
      data-testid="pricing-card-enterprise"
      data-pricing-card="true"
      className={cn(
        "pricing-card",
        "relative p-8 rounded-2xl transition-all duration-500",
        "border flex flex-col",
        "bg-card/50 border-border/50 hover:border-primary/30",
        "hover:-translate-y-1"
      )}
      style={{
        animationDelay: `${index * 100}ms`,
      }}
    >
      <div className="relative flex-1">
        <h3
          className="text-lg font-medium text-muted-foreground mb-4"
          style={{ fontFamily: 'var(--font-clash)' }}
        >
          Enterprise
        </h3>

        <div className="mb-4">
          <span className="text-5xl font-bold" style={{ fontFamily: 'var(--font-clash)' }}>
            Custom
          </span>
          <span className="text-muted-foreground ml-1">pricing</span>
        </div>

        <p className="text-muted-foreground text-sm mb-8">
          For teams and organizations
        </p>

        <ul className="space-y-4 mb-8">
          {[
            'Everything in Pro',
            'Unlimited episodes',
            'Unlimited AI casters',
            'Custom voice cloning',
            'White-label options',
            'Dedicated support',
            'SLA guarantee',
            'API access',
          ].map((feature, i) => (
            <li key={i} className="flex items-start gap-3">
              <div className="w-5 h-5 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5 bg-primary/10 text-primary">
                <Check className="w-3 h-3" />
              </div>
              <span className="text-sm">{feature}</span>
            </li>
          ))}
        </ul>
      </div>

      <Button
        asChild
        size="lg"
        className="w-full rounded-full h-12 group transition-all duration-300 bg-secondary text-secondary-foreground hover:bg-primary hover:text-primary-foreground"
      >
        <Link href="/contact" className="flex items-center justify-center gap-2">
          Contact Sales
          <ArrowRight className="w-4 h-4 transition-transform group-hover:translate-x-1" />
        </Link>
      </Button>
    </div>
  );
}

/**
 * Loading skeleton for pricing cards
 */
function PricingSkeleton() {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 lg:gap-8">
      {[1, 2, 3].map((i) => (
        <div
          key={i}
          className="relative p-8 rounded-2xl border bg-card/50 border-border/50"
        >
          <Skeleton className="h-6 w-24 mb-4" />
          <Skeleton className="h-12 w-32 mb-4" />
          <Skeleton className="h-4 w-full mb-8" />
          <div className="space-y-4 mb-8">
            {[1, 2, 3, 4, 5].map((j) => (
              <div key={j} className="flex items-center gap-3">
                <Skeleton className="h-5 w-5 rounded-full" />
                <Skeleton className="h-4 w-full" />
              </div>
            ))}
          </div>
          <Skeleton className="h-12 w-full rounded-full" />
        </div>
      ))}
    </div>
  );
}
