'use client';

/**
 * PackageCard Component
 *
 * Displays a single minute package for purchase
 * Part of F084: A La Carte Minute Packages
 */

import { Check, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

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
  // Calculate price per minute in cents
  const priceValue = parseFloat(priceDisplay.replace('$', ''));
  const pricePerMinuteCents = Math.round((priceValue / minutes) * 100);

  return (
    <div
      className={`relative bg-white dark:bg-gray-800 rounded-lg border-2 p-6 transition-all ${
        isPopular
          ? 'border-primary shadow-lg scale-105'
          : 'border-gray-200 dark:border-gray-700 hover:border-primary/50'
      }`}
    >
      {/* Popular badge */}
      {isPopular && (
        <div className="absolute -top-3 left-1/2 -translate-x-1/2">
          <Badge className="bg-primary text-primary-foreground flex items-center gap-1">
            <Sparkles className="w-3 h-3" />
            Most Popular
          </Badge>
        </div>
      )}

      {/* Savings badge */}
      {savingsPercent && (
        <div className="absolute -top-3 right-4">
          <Badge
            variant="secondary"
            className="bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300"
          >
            Save {savingsPercent}%
          </Badge>
        </div>
      )}

      <div className="text-center mb-4 pt-2">
        <h3 className="text-xl font-bold">{displayName}</h3>
        {description && (
          <p className="text-sm text-muted-foreground mt-1">{description}</p>
        )}
      </div>

      <div className="text-center mb-4">
        <span className="text-4xl font-bold">{priceDisplay}</span>
        <p className="text-sm text-muted-foreground mt-1">
          {pricePerMinuteCents}¢ per minute
        </p>
      </div>

      <ul className="space-y-2 mb-6">
        <li className="flex items-center gap-2 text-sm">
          <Check className="w-4 h-4 text-green-500 flex-shrink-0" />
          <span>{minutes} minutes of audio</span>
        </li>
        <li className="flex items-center gap-2 text-sm">
          <Check className="w-4 h-4 text-green-500 flex-shrink-0" />
          <span>Valid for {expiresMonths} months</span>
        </li>
        <li className="flex items-center gap-2 text-sm">
          <Check className="w-4 h-4 text-green-500 flex-shrink-0" />
          <span>Use anytime</span>
        </li>
      </ul>

      <Button
        className="w-full"
        variant={isPopular ? 'default' : 'outline'}
        onClick={() => onPurchase(packageId)}
        disabled={isLoading}
      >
        {isLoading ? 'Processing...' : 'Buy Now'}
      </Button>
    </div>
  );
}
