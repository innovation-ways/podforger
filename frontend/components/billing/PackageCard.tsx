'use client';

/**
 * PackageCard Component - Sonic Noir Design
 *
 * Displays a single minute package for purchase with
 * dark premium aesthetic matching the billing page.
 *
 * Card structure ensures horizontal alignment across all cards:
 * - Badges positioned absolutely at top-right (outside content flow)
 * - Fixed height header section (title + description only)
 * - Consistent price positioning
 * - Features section with flex-grow
 * - Button pinned to bottom
 *
 * Updated: 2024-12-15 - Fixed card alignment
 */

import { Check, Sparkles, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';

interface PackageCardProps {
  packageId: number;
  name: string;
  displayName: string;
  description?: string | null;
  minutes: number;
  priceCents: number;
  priceDisplay: string;
  savingsPercent?: number | null;
  isPopular: boolean;
  expiresMonths: number;
  onPurchase: (packageId: number) => void;
  isLoading: boolean;
}

export function PackageCard({
  packageId,
  displayName,
  description,
  minutes,
  priceDisplay,
  savingsPercent,
  isPopular,
  expiresMonths,
  onPurchase,
  isLoading,
}: PackageCardProps) {
  // Calculate price per minute
  const priceValue = parseFloat(priceDisplay.replace('$', ''));
  const pricePerMinuteCents = Math.round((priceValue / minutes) * 100);

  return (
    <div
      className={cn(
        "relative rounded-xl overflow-hidden transition-all duration-300 h-full",
        "bg-white/[0.02] border",
        isPopular
          ? "border-primary/50 shadow-lg shadow-primary/10"
          : "border-primary/20 hover:border-primary/40",
        "hover:shadow-lg hover:shadow-primary/5",
        "group"
      )}
    >
      {/* Popular badge - top edge gradient */}
      {isPopular && (
        <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-primary via-primary to-emerald-400" />
      )}

      {/* Badges - positioned absolutely for consistent card alignment */}
      {(isPopular || (savingsPercent && savingsPercent > 0)) && (
        <div className="absolute top-3 right-3 flex items-center gap-1.5 z-10">
          {isPopular && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-primary/20 text-primary">
              <Sparkles className="w-2.5 h-2.5" />
              Popular
            </span>
          )}
          {savingsPercent && savingsPercent > 0 && (
            <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-medium bg-emerald-500/20 text-emerald-400">
              Save {savingsPercent}%
            </span>
          )}
        </div>
      )}

      {/* Content - flex column for consistent alignment */}
      <div className="p-5 pt-6 flex flex-col h-full min-h-[320px]">
        {/* Header - fixed height section for consistent alignment */}
        <div className="h-[56px] mb-4">
          <h3 className="text-lg font-semibold tracking-tight">{displayName}</h3>
          {/* Description - always reserve space */}
          <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
            {description || '\u00A0'}
          </p>
        </div>

        {/* Price - consistent positioning */}
        <div className="mb-5">
          <div className="flex items-baseline gap-1">
            <span className="text-3xl font-bold tracking-tight">{priceDisplay}</span>
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            {pricePerMinuteCents}¢ per minute
          </p>
        </div>

        {/* Features - flex-grow to fill space */}
        <ul className="space-y-2.5 flex-grow">
          <li className="flex items-center gap-2.5 text-sm text-foreground/80">
            <div className="p-0.5 rounded-full bg-primary/20">
              <Check className="w-3 h-3 text-primary" />
            </div>
            <span>{minutes} minutes of audio</span>
          </li>
          <li className="flex items-center gap-2.5 text-sm text-foreground/80">
            <div className="p-0.5 rounded-full bg-primary/20">
              <Check className="w-3 h-3 text-primary" />
            </div>
            <span>Valid for {expiresMonths} months</span>
          </li>
          <li className="flex items-center gap-2.5 text-sm text-foreground/80">
            <div className="p-0.5 rounded-full bg-primary/20">
              <Check className="w-3 h-3 text-primary" />
            </div>
            <span>Use anytime</span>
          </li>
        </ul>

        {/* CTA Button - always at bottom */}
        <Button
          className={cn(
            "w-full font-medium transition-all mt-5",
            isPopular
              ? "bg-primary hover:bg-primary/90 text-primary-foreground"
              : "bg-primary/10 hover:bg-primary/20 text-primary border border-primary/30 hover:border-primary/50"
          )}
          onClick={() => onPurchase(packageId)}
          disabled={isLoading}
        >
          {isLoading ? (
            <>
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              Processing...
            </>
          ) : (
            'Buy Now'
          )}
        </Button>
      </div>
    </div>
  );
}
