'use client';

/**
 * PackageSelector Component
 *
 * Displays a grid of minute packages with checkout functionality
 * Part of F084: A La Carte Minute Packages
 */

import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { PackageCard } from './PackageCard';
import { billingApi } from '@/lib/api/billing';
import { Skeleton } from '@/components/ui/skeleton';
import { toast } from 'sonner';

export function PackageSelector() {
  const [loadingPackageId, setLoadingPackageId] = useState<number | null>(null);

  const { data, isLoading, error } = useQuery({
    queryKey: ['packages'],
    queryFn: () => billingApi.getPackages(),
  });

  const checkoutMutation = useMutation({
    mutationFn: (packageId: number) =>
      billingApi.createPackageCheckout(packageId, {
        success_url: `${window.location.origin}/dashboard/settings/billing?success=true`,
        cancel_url: `${window.location.origin}/dashboard/settings/billing?cancelled=true`,
      }),
    onSuccess: (data) => {
      // Redirect to Stripe Checkout
      window.location.href = data.checkout_url;
    },
    onError: (error: Error) => {
      toast.error('Failed to start checkout', {
        description: error.message,
      });
      setLoadingPackageId(null);
    },
  });

  const handlePurchase = (packageId: number) => {
    setLoadingPackageId(packageId);
    checkoutMutation.mutate(packageId);
  };

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {[1, 2, 3].map((i) => (
          <Skeleton key={i} className="h-80 rounded-lg" data-testid="skeleton" />
        ))}
      </div>
    );
  }

  if (error || !data?.packages) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        Failed to load packages. Please try again.
      </div>
    );
  }

  if (data.packages.length === 0) {
    return null;
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-stretch">
      {data.packages.map((pkg) => (
        <PackageCard
          key={pkg.package_id}
          packageId={pkg.package_id}
          name={pkg.name}
          displayName={pkg.display_name}
          description={pkg.description}
          minutes={pkg.minutes}
          priceCents={pkg.price_cents}
          priceDisplay={pkg.price_display}
          savingsPercent={pkg.savings_percent}
          isPopular={pkg.is_popular}
          expiresMonths={pkg.expires_months}
          onPurchase={handlePurchase}
          isLoading={loadingPackageId === pkg.package_id}
        />
      ))}
    </div>
  );
}
