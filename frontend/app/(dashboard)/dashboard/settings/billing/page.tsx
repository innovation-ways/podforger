'use client';

import { useState, useEffect } from 'react';
import { useSearchParams } from 'next/navigation';
import { useAuth } from '@/lib/hooks/useAuth';
import { useTierData } from '@/hooks/useTierData';
import { usePricing, useUpgradeTier } from '@/lib/hooks/usePricing';
import { formatPrice, formatMinutes, formatPodcastLimit, formatCurrency } from '@/lib/utils/pricing';
import { Loader2, CreditCard, Mail, Calendar, Check, Sparkles, ArrowRight, Clock, Coins, ExternalLink } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { useRouter } from 'next/navigation';
import { PackageSelector } from '@/components/billing/PackageSelector';
import { billingApi } from '@/lib/api/billing';
import { toast } from 'sonner';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';

/**
 * F082: Switch interval API response type
 */
interface SwitchIntervalResponse {
  success: boolean;
  message: string;
  effectiveDate: string;
  proratedAmountCents?: number;
  newPriceCents: number;
  newInterval: 'month' | 'year';
}

export default function BillingPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const queryClient = useQueryClient();
  const { user, isLoading: authLoading } = useAuth();
  const { tierData, isLoading: tierLoading } = useTierData();
  const { data: pricing, isLoading: pricingLoading } = usePricing();
  const [isSwitching, setIsSwitching] = useState(false);

  // F084: Handle Stripe redirect params
  useEffect(() => {
    if (searchParams.get('success') === 'true') {
      toast.success('Purchase successful!', {
        description: 'Your minutes have been added to your account.',
      });
      // Clean up URL params
      router.replace('/dashboard/settings/billing');
    }
    if (searchParams.get('cancelled') === 'true') {
      toast.info('Purchase cancelled', {
        description: 'No charges were made.',
      });
      // Clean up URL params
      router.replace('/dashboard/settings/billing');
    }
  }, [searchParams, router]);

  // F084: Portal session mutation
  const portalMutation = useMutation({
    mutationFn: () =>
      billingApi.createPortalSession({
        return_url: window.location.href,
      }),
    onSuccess: (data) => {
      window.location.href = data.url;
    },
    onError: () => {
      toast.error('Failed to open billing portal');
    },
  });

  const isLoading = authLoading || tierLoading || pricingLoading;

  // Get current tier info from pricing data
  const currentTierName = tierData?.tier ?? 'free';
  const currentTier = pricing?.tiers.find(t => t.tierName === currentTierName);
  const { tier: upgradeTier } = useUpgradeTier(currentTierName);

  // F082: Determine current billing interval and switch options
  const currentBillingInterval = currentTier?.pricing?.billingInterval ?? 'month';
  const isAnnual = currentBillingInterval === 'year';
  const hasAnnualOption = currentTier?.annualPricing !== null;
  const hasPlanGroupId = currentTier?.pricing?.planGroupId !== null;
  const canSwitchToAnnual = !isAnnual && hasAnnualOption && hasPlanGroupId;
  const canSwitchToMonthly = isAnnual && hasPlanGroupId;
  const isFree = currentTierName === 'free';

  // F082: Mutation for switching billing interval
  const switchIntervalMutation = useMutation<SwitchIntervalResponse, Error, 'month' | 'year'>({
    mutationFn: async (targetInterval) => {
      return apiClient<SwitchIntervalResponse>('/subscriptions/switch-interval', {
        method: 'POST',
        body: JSON.stringify({ targetInterval }),
      });
    },
    onSuccess: () => {
      // Invalidate related queries to refresh data
      queryClient.invalidateQueries({ queryKey: ['pricing'] });
      queryClient.invalidateQueries({ queryKey: ['tierData'] });
    },
  });

  const handleSwitchInterval = async (targetInterval: 'month' | 'year') => {
    const message = targetInterval === 'year'
      ? 'Switch to annual billing? You will receive a prorated credit for your remaining monthly period.'
      : 'Schedule switch to monthly billing? The change will take effect at the end of your current annual period.';

    if (!confirm(message)) return;

    setIsSwitching(true);
    try {
      await switchIntervalMutation.mutateAsync(targetInterval);
    } finally {
      setIsSwitching(false);
    }
  };

  if (isLoading) {
    return <BillingPageSkeleton />;
  }

  return (
    <div className="px-6 py-8 space-y-6" data-testid="billing-page">
      {/* Current Plan Section */}
      <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6 mb-6">
        <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
          <CreditCard className="w-5 h-5" />
          Current Plan
        </h2>

        <div className="bg-gradient-to-r from-purple-50 to-blue-50 dark:from-purple-900/20 dark:to-blue-900/20 rounded-lg p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-2xl font-bold text-purple-600 dark:text-purple-400">
                  {currentTier?.displayName ?? 'Free Plan'}
                </h3>
                {/* F082: Billing interval badge */}
                {currentTier?.pricing && (
                  <Badge variant={isAnnual ? 'default' : 'outline'}>
                    {isAnnual ? 'Annual' : 'Monthly'}
                  </Badge>
                )}
              </div>
              <p className="text-gray-600 dark:text-gray-400 mt-1">
                Currently active
              </p>
            </div>
            <div className="text-right">
              <p className="text-3xl font-bold">
                {formatPrice(currentTier?.pricing?.priceCents ?? 0)}
              </p>
              {currentTier?.pricing?.priceCents ? (
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  per {currentTier.pricing.billingInterval}
                </p>
              ) : null}
            </div>
          </div>

          {currentTier && (
            <div className="border-t border-gray-200 dark:border-gray-700 pt-4 mt-4">
              <h4 className="font-semibold mb-2">Plan includes:</h4>
              <ul className="space-y-2 text-sm text-gray-600 dark:text-gray-400">
                <li className="flex items-start gap-2">
                  <Check className="w-4 h-4 text-green-600 dark:text-green-400 mt-0.5 shrink-0" />
                  <span>{formatMinutes(currentTier.monthlyMinutesQuota)} of audio per month</span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="w-4 h-4 text-green-600 dark:text-green-400 mt-0.5 shrink-0" />
                  <span>{formatPodcastLimit(currentTier.maxPodcasts)}</span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="w-4 h-4 text-green-600 dark:text-green-400 mt-0.5 shrink-0" />
                  <span>{currentTier.maxEpisodeDurationMinutes}-minute max episode duration</span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="w-4 h-4 text-green-600 dark:text-green-400 mt-0.5 shrink-0" />
                  <span>{currentTier.retentionDays} days audio retention</span>
                </li>
                {currentTier.features.canPublishPublicly && (
                  <li className="flex items-start gap-2">
                    <Check className="w-4 h-4 text-green-600 dark:text-green-400 mt-0.5 shrink-0" />
                    <span>Public podcast publishing</span>
                  </li>
                )}
                {currentTier.features.hasAnalytics && (
                  <li className="flex items-start gap-2">
                    <Check className="w-4 h-4 text-green-600 dark:text-green-400 mt-0.5 shrink-0" />
                    <span>Advanced analytics</span>
                  </li>
                )}
              </ul>
            </div>
          )}
        </div>

        {/* Upgrade Section - Show if upgrade tier available */}
        {upgradeTier && (
          <div className="bg-primary/5 rounded-lg p-4 border border-primary/20">
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <Sparkles className="w-5 h-5 text-primary" />
                  <h4 className="font-semibold">Upgrade to {upgradeTier.displayName}</h4>
                </div>
                <p className="text-sm text-muted-foreground">
                  Get {formatMinutes(upgradeTier.monthlyMinutesQuota)}/month, {formatPodcastLimit(upgradeTier.maxPodcasts)}, and more
                </p>
              </div>
              <div className="text-right">
                <p className="text-2xl font-bold">
                  {formatPrice(upgradeTier.pricing?.priceCents)}
                  <span className="text-sm font-normal text-muted-foreground">/mo</span>
                </p>
                <Button
                  className="mt-2"
                  onClick={() => router.push(`/pricing?upgrade=${upgradeTier.tierName}`)}
                >
                  Upgrade Now
                </Button>
              </div>
            </div>
          </div>
        )}

        {/* F082: Switch to Annual Billing */}
        {canSwitchToAnnual && currentTier?.annualPricing && (
          <div className="bg-green-50 dark:bg-green-900/20 rounded-lg p-4 border border-green-200 dark:border-green-800">
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <ArrowRight className="w-5 h-5 text-green-600 dark:text-green-400" />
                  <h4 className="font-semibold">Switch to Annual Billing</h4>
                  <Badge variant="secondary" className="bg-green-100 text-green-800 dark:bg-green-800 dark:text-green-100">
                    Save {currentTier.annualPricing.savingsPercent}%
                  </Badge>
                </div>
                <p className="text-sm text-muted-foreground">
                  Pay {formatCurrency(currentTier.annualPricing.priceCents)}/year instead of {formatCurrency((currentTier.pricing?.priceCents ?? 0) * 12)}/year
                </p>
                <p className="text-sm text-green-600 dark:text-green-400 mt-1">
                  Save {formatCurrency(currentTier.annualPricing.savingsCents)} per year
                </p>
              </div>
              <div className="text-right">
                <p className="text-2xl font-bold text-green-600 dark:text-green-400">
                  {formatCurrency(currentTier.annualPricing.monthlyCostCents)}
                  <span className="text-sm font-normal">/mo</span>
                </p>
                <p className="text-xs text-muted-foreground mb-2">billed annually</p>
                <Button
                  onClick={() => handleSwitchInterval('year')}
                  disabled={isSwitching}
                  className="bg-green-600 hover:bg-green-700 text-white"
                >
                  {isSwitching ? (
                    <>
                      <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                      Switching...
                    </>
                  ) : (
                    'Switch to Annual'
                  )}
                </Button>
              </div>
            </div>
          </div>
        )}

        {/* F082: Switch to Monthly Billing (scheduled) */}
        {canSwitchToMonthly && currentTier?.pricing && (
          <div className="bg-gray-50 dark:bg-gray-900 rounded-lg p-4 border border-gray-200 dark:border-gray-700">
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <Clock className="w-5 h-5 text-muted-foreground" />
                  <h4 className="font-semibold">Switch to Monthly Billing</h4>
                </div>
                <p className="text-sm text-muted-foreground">
                  Change will take effect at the end of your current annual period.
                </p>
                <p className="text-sm text-muted-foreground mt-1">
                  Monthly rate: {formatCurrency(currentTier.pricing.priceCents)}/mo
                </p>
              </div>
              <div className="text-right">
                <Button
                  variant="outline"
                  onClick={() => handleSwitchInterval('month')}
                  disabled={isSwitching}
                >
                  {isSwitching ? (
                    <>
                      <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                      Scheduling...
                    </>
                  ) : (
                    'Schedule Switch'
                  )}
                </Button>
              </div>
            </div>
          </div>
        )}

        {/* Notification for free tier users without upgrade available */}
        {!upgradeTier && currentTierName === 'free' && (
          <div className="text-center">
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
              Want more features? Premium plans coming soon!
            </p>
            <div className="inline-block bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg px-4 py-2">
              <p className="text-sm text-blue-700 dark:text-blue-300">
                📧 We&apos;ll notify you at{' '}
                <span className="font-semibold">{user?.email}</span> when
                premium plans are available
              </p>
            </div>
          </div>
        )}
      </div>

      {/* F084: Buy Additional Minutes Section */}
      <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6 mb-6">
        <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
          <Coins className="w-5 h-5" />
          Buy Additional Minutes
        </h2>
        <p className="text-muted-foreground mb-6">
          Need more audio minutes? Purchase a package below. Minutes are valid
          for 12 months and never expire as long as your account is active.
        </p>

        <PackageSelector />
      </div>

      {/* Billing Management */}
      <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6 mb-6">
        <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
          <CreditCard className="w-5 h-5" />
          Billing Management
        </h2>
        <p className="text-muted-foreground mb-4">
          Manage your payment methods, view invoices, and update billing
          information through our secure billing portal.
        </p>

        <Button
          variant="outline"
          onClick={() => portalMutation.mutate()}
          disabled={portalMutation.isPending}
          className="flex items-center gap-2"
        >
          {portalMutation.isPending ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <ExternalLink className="w-4 h-4" />
          )}
          Manage Billing
        </Button>
      </div>

      {/* Billing Information */}
      <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6 mb-6">
        <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
          <Mail className="w-5 h-5" />
          Billing Information
        </h2>

        <div className="space-y-4">
          <div className="flex items-center justify-between py-3 border-b border-gray-200 dark:border-gray-700">
            <div>
              <p className="font-medium">Email for receipts</p>
              <p className="text-sm text-gray-600 dark:text-gray-400">
                {user?.email}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Billing History */}
      <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
        <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
          <Calendar className="w-5 h-5" />
          Billing History
        </h2>

        <div className="bg-gray-50 dark:bg-gray-900 rounded-lg p-8 text-center">
          <Calendar className="w-12 h-12 mx-auto mb-3 text-gray-400" />
          <p className="text-gray-600 dark:text-gray-400 mb-1">
            No billing history yet
          </p>
          <p className="text-sm text-gray-500 dark:text-gray-500">
            Your invoices and payment history will appear here
          </p>
        </div>
      </div>

      {/* Footer Note */}
      <div className="text-center">
        <p className="text-sm text-muted-foreground">
          Questions about billing? Contact us at support@podforger.com
        </p>
      </div>
    </div>
  );
}

/**
 * Loading skeleton for billing page
 */
function BillingPageSkeleton() {
  return (
    <div className="px-6 py-8 space-y-6">
      <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-6">
        <div className="flex items-center gap-2 mb-4">
          <Skeleton className="h-5 w-5" />
          <Skeleton className="h-6 w-32" />
        </div>
        <div className="bg-gradient-to-r from-purple-50 to-blue-50 dark:from-purple-900/20 dark:to-blue-900/20 rounded-lg p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <Skeleton className="h-8 w-32 mb-2" />
              <Skeleton className="h-4 w-24" />
            </div>
            <div className="text-right">
              <Skeleton className="h-10 w-16 mb-1" />
              <Skeleton className="h-4 w-20" />
            </div>
          </div>
          <Skeleton className="h-px w-full mb-4" />
          <Skeleton className="h-4 w-24 mb-2" />
          <div className="space-y-2">
            {[1, 2, 3, 4].map(i => (
              <Skeleton key={i} className="h-4 w-full max-w-xs" />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
