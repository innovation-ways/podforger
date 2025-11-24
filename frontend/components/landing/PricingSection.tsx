'use client';

import { useState } from 'react';
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { Check, Sparkles, ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";

interface PricingTier {
  id: string;
  name: string;
  price: string;
  period: string;
  description: string;
  features: string[];
  cta_text: string;
  cta_href: string;
  highlighted?: boolean;
}

const PRICING_TIERS: PricingTier[] = [
  {
    id: "free",
    name: "Starter",
    price: "$0",
    period: "forever",
    description: "Perfect for trying out PodForger",
    features: [
      "1 podcast",
      "5 episodes per month",
      "2 AI casters",
      "Basic voice options",
      "Community support",
    ],
    cta_text: "Start Free",
    cta_href: "/register",
  },
  {
    id: "pro",
    name: "Pro",
    price: "$19",
    period: "/month",
    description: "For serious podcast creators",
    features: [
      "Unlimited podcasts",
      "100 episodes per month",
      "10 AI casters",
      "Premium voice options",
      "Custom RSS feeds",
      "Priority support",
      "Advanced analytics",
    ],
    cta_text: "Start Pro Trial",
    cta_href: "/register?plan=pro",
    highlighted: true,
  },
  {
    id: "enterprise",
    name: "Enterprise",
    price: "Custom",
    period: "pricing",
    description: "For teams and organizations",
    features: [
      "Everything in Pro",
      "Unlimited episodes",
      "Unlimited AI casters",
      "Custom voice cloning",
      "White-label options",
      "Dedicated support",
      "SLA guarantee",
      "API access",
    ],
    cta_text: "Contact Sales",
    cta_href: "/contact",
  },
];

interface PricingSectionProps {
  className?: string;
}

export function PricingSection({ className }: PricingSectionProps) {
  const [billingPeriod, setBillingPeriod] = useState<'monthly' | 'yearly'>('monthly');

  return (
    <section className={cn("section-padding relative overflow-hidden", className)} id="pricing">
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

        {/* Pricing Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 lg:gap-8">
          {PRICING_TIERS.map((tier, index) => (
            <PricingCard
              key={tier.id}
              tier={tier}
              index={index}
              billingPeriod={billingPeriod}
            />
          ))}
        </div>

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

function PricingCard({ tier, index, billingPeriod }: PricingCardProps) {
  const yearlyPrice = tier.price !== 'Custom' && tier.price !== '$0'
    ? `$${Math.round(parseInt(tier.price.replace('$', '')) * 0.8)}`
    : tier.price;

  const displayPrice = billingPeriod === 'yearly' && tier.price !== '$0' && tier.price !== 'Custom'
    ? yearlyPrice
    : tier.price;

  return (
    <div
      data-testid="pricing-card"
      data-highlighted={tier.highlighted ? "true" : "false"}
      className={cn(
        "relative p-8 rounded-2xl transition-all duration-500",
        "border flex flex-col",
        tier.highlighted
          ? "bg-card border-primary/50 shadow-xl shadow-primary/10 scale-[1.02] z-10"
          : "bg-card/50 border-border/50 hover:border-primary/30",
        "hover:-translate-y-1"
      )}
      style={{
        animationDelay: `${index * 100}ms`,
      }}
    >
      {/* Popular Badge */}
      {tier.highlighted && (
        <div className="absolute -top-4 left-1/2 -translate-x-1/2 px-4 py-1.5 rounded-full bg-primary text-primary-foreground text-sm font-semibold flex items-center gap-1.5">
          <Sparkles className="w-4 h-4" />
          Most Popular
        </div>
      )}

      {/* Glow Effect for highlighted */}
      {tier.highlighted && (
        <div className="absolute inset-0 rounded-2xl bg-gradient-to-b from-primary/10 via-transparent to-transparent pointer-events-none" />
      )}

      {/* Content */}
      <div className="relative flex-1">
        {/* Tier Name */}
        <h3
          className="text-lg font-medium text-muted-foreground mb-4"
          style={{ fontFamily: 'var(--font-clash)' }}
        >
          {tier.name}
        </h3>

        {/* Price */}
        <div className="mb-4">
          <span className="text-5xl font-bold" style={{ fontFamily: 'var(--font-clash)' }}>
            {displayPrice}
          </span>
          {tier.price !== 'Custom' && (
            <span className="text-muted-foreground ml-1">
              {tier.period === 'forever' ? '' : billingPeriod === 'yearly' ? '/year' : '/month'}
            </span>
          )}
        </div>

        {/* Description */}
        <p className="text-muted-foreground text-sm mb-8">
          {tier.description}
        </p>

        {/* Features */}
        <ul className="space-y-4 mb-8">
          {tier.features.map((feature, i) => (
            <li key={i} className="flex items-start gap-3">
              <div className={cn(
                "w-5 h-5 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5",
                tier.highlighted ? "bg-primary text-primary-foreground" : "bg-primary/10 text-primary"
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
          tier.highlighted
            ? "bg-primary text-primary-foreground hover:bg-primary/90 hover:glow-green"
            : "bg-secondary text-secondary-foreground hover:bg-primary hover:text-primary-foreground"
        )}
      >
        <Link href={tier.cta_href} className="flex items-center justify-center gap-2">
          {tier.cta_text}
          <ArrowRight className="w-4 h-4 transition-transform group-hover:translate-x-1" />
        </Link>
      </Button>
    </div>
  );
}
