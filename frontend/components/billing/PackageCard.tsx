'use client';

/**
 * PackageCard Component - Sonic Noir Design
 *
 * Displays a single minute package for purchase with
 * dark premium aesthetic matching the billing page.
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
        "relative rounded-xl overflow-hidden transition-all duration-300",
        "bg-white/[0.02] border",
        isPopular
          ? "border-primary/50 shadow-lg shadow-primary/10"
          : "border-white/[0.08] hover:border-primary/30",
        "hover:shadow-lg hover:shadow-primary/5",
        "group"
      )}
    >
      {/* Popular badge - top edge */}
      {isPopular && (
        <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-primary via-primary to-emerald-400" />
      )}

      {/* Content */}
      <div className="p-5 pt-6">
        {/* Header */}
        <div className="flex items-start justify-between mb-4">
          <div>
            <h3 className="text-lg font-semibold tracking-tight">{displayName}</h3>
            {description && (
              <p className="text-xs text-muted-foreground mt-0.5">{description}</p>
            )}
          </div>

          {/* Badges */}
          <div className="flex flex-col items-end gap-1">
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
        </div>

        {/* Price */}
        <div className="mb-5">
          <div className="flex items-baseline gap-1">
            <span className="text-3xl font-bold tracking-tight">{priceDisplay}</span>
          </div>
          <p className="text-xs text-muted-foreground mt-1">
            {pricePerMinuteCents}¢ per minute
          </p>
        </div>

        {/* Features */}
        <ul className="space-y-2.5 mb-5">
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

        {/* CTA Button */}
        <Button
          className={cn(
            "w-full font-medium transition-all",
            isPopular
              ? "bg-primary hover:bg-primary/90 text-primary-foreground"
              : "bg-white/[0.05] hover:bg-white/[0.08] border border-white/[0.1] hover:border-primary/30"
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
