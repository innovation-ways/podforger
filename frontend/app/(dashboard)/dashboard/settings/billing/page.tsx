'use client';

/**
 * Billing Page - Sonic Noir Design
 *
 * Streamlined billing management with Stripe Portal integration.
 * Spotify-inspired dark aesthetic with green accents.
 */

import { useState, useEffect } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';
import { useAuth } from '@/lib/hooks/useAuth';
import { useTierData, tierKeys } from '@/hooks/useTierData';
import { usePricing, useUpgradeTier, pricingKeys } from '@/lib/hooks/usePricing';
import { formatPrice, formatMinutes, formatCurrency } from '@/lib/utils/pricing';
import {
  Loader2,
  CreditCard,
  Receipt,
  ExternalLink,
  Sparkles,
  Clock,
  ArrowRight,
  Zap,
  Package
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { PackageSelector } from '@/components/billing/PackageSelector';
import { billingApi } from '@/lib/api/billing';
import { toast } from 'sonner';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { cn } from '@/lib/utils';

/**
 * F082: Switch interval API response type
 */
interface SwitchIntervalResponse {
  success: boolean;
  message: string;
  effective_date: string | null;
  amount_due_cents?: number | null;
  new_price_cents: number;
  new_interval: 'month' | 'year';
  stripe_status?: string | null;
  payment_status?: string | null;
  invoice_id?: string | null;
  database_updated: boolean;
  webhook_pending: boolean;
}

/**
 * CircularProgress - Usage visualization
 */
function CircularProgress({
  percentage,
  size = 140,
  strokeWidth = 10,
}: {
  percentage: number;
  size?: number;
  strokeWidth?: number;
}) {
  const radius = (size - strokeWidth) / 2;
  const circumference = radius * 2 * Math.PI;
  const remainingPercentage = Math.max(0, Math.min(100, 100 - percentage));
  const strokeDashoffset = circumference - (remainingPercentage / 100) * circumference;

  const getProgressColor = () => {
    if (remainingPercentage > 50) return { stroke: '#1DB954', glow: 'rgba(29, 185, 84, 0.4)' };
    if (remainingPercentage > 20) return { stroke: '#eab308', glow: 'rgba(234, 179, 8, 0.4)' };
    return { stroke: '#ef4444', glow: 'rgba(239, 68, 68, 0.4)' };
  };

  const colors = getProgressColor();

  return (
    <div className="relative" style={{ width: size, height: size }}>
      <div
        className="absolute inset-0 rounded-full blur-2xl opacity-20 transition-opacity duration-500"
        style={{ backgroundColor: colors.glow }}
      />
      <svg width={size} height={size} className="transform -rotate-90 relative z-10">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="currentColor"
          strokeWidth={strokeWidth}
          className="text-white/5"
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={colors.stroke}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          className="transition-all duration-700 ease-out"
          style={{ filter: `drop-shadow(0 0 8px ${colors.glow})` }}
        />
      </svg>
    </div>
  );
}

/**
 * QuickActionButton - Streamlined action buttons
 */
function QuickActionButton({
  icon: Icon,
  label,
  onClick,
  isLoading,
}: {
  icon: React.ElementType;
  label: string;
  onClick: () => void;
  isLoading?: boolean;
}) {
  return (
    <button
      onClick={onClick}
      disabled={isLoading}
      className={cn(
        "flex items-center gap-3 w-full p-4 rounded-xl",
        "bg-white/[0.02] border border-white/[0.06]",
        "hover:bg-white/[0.04] hover:border-primary/30",
        "transition-all duration-200 group",
        "disabled:opacity-50 disabled:cursor-not-allowed"
      )}
    >
      <div className="p-2 rounded-lg bg-primary/10 text-primary group-hover:bg-primary/20 transition-colors">
        {isLoading ? (
          <Loader2 className="w-4 h-4 animate-spin" />
        ) : (
          <Icon className="w-4 h-4" />
        )}
      </div>
      <span className="text-sm font-medium text-foreground/80 group-hover:text-foreground transition-colors">
        {label}
      </span>
      <ExternalLink className="w-3.5 h-3.5 ml-auto text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
    </button>
  );
}

export default function BillingPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const queryClient = useQueryClient();
  const { user, isLoading: authLoading } = useAuth();
  const { tierData, isLoading: tierLoading } = useTierData();
  const { data: pricing, isLoading: pricingLoading } = usePricing();
  const [isSwitching, setIsSwitching] = useState(false);

  // Get current tier name - needed for hook call (hooks must be called unconditionally)
  const currentTierName = tierData?.tier ?? 'free';
  const { tier: upgradeTier } = useUpgradeTier(currentTierName);

  // Handle Stripe redirect params
  useEffect(() => {
    if (searchParams.get('success') === 'true') {
      toast.success('Purchase successful!', {
        description: 'Your minutes have been added to your account.',
      });
      router.replace('/dashboard/settings/billing');
    }
    if (searchParams.get('cancelled') === 'true') {
      toast.info('Purchase cancelled', {
        description: 'No charges were made.',
      });
      router.replace('/dashboard/settings/billing');
    }
  }, [searchParams, router]);

  // Portal session mutation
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

  // Switch interval mutation
  const switchIntervalMutation = useMutation<SwitchIntervalResponse, Error, 'month' | 'year'>({
    mutationFn: async (targetInterval) => {
      return apiClient<SwitchIntervalResponse>('/billing/subscriptions/switch-interval', {
        method: 'POST',
        body: JSON.stringify({ target_interval: targetInterval }),
      });
    },
    onSuccess: (data) => {
      const intervalLabel = data.new_interval === 'year' ? 'annual' : 'monthly';
      toast.success('Billing interval updated!', {
        description: data.message || `Switched to ${intervalLabel} billing.`,
      });
      queryClient.invalidateQueries({ queryKey: pricingKeys.all });
      queryClient.invalidateQueries({ queryKey: tierKeys.all });
    },
    onError: (error) => {
      toast.error('Failed to switch billing interval', {
        description: error.message || 'Please try again or contact support.',
      });
    },
  });

  const handleSwitchInterval = async (targetInterval: 'month' | 'year') => {
    const message = targetInterval === 'year'
      ? 'Switch to annual billing? You will receive a prorated credit.'
      : 'Switch to monthly? Change takes effect at period end.';

    if (!confirm(message)) return;

    setIsSwitching(true);
    try {
      await switchIntervalMutation.mutateAsync(targetInterval);
    } finally {
      setIsSwitching(false);
    }
  };

  const isLoading = authLoading || tierLoading || pricingLoading;

  if (isLoading) {
    return <BillingPageSkeleton />;
  }

  // Derived state
  const currentTier = pricing?.tiers.find(t => t.tierName === currentTierName);
  const currentBillingInterval = tierData?.billingInterval ?? 'month';
  const isAnnual = currentBillingInterval === 'year';
  const hasAnnualOption = currentTier?.annualPricing !== null;
  const hasPlanGroupId = currentTier?.pricing?.planGroupId !== null;
  const canSwitchToAnnual = !isAnnual && hasAnnualOption && hasPlanGroupId;
  const canSwitchToMonthly = isAnnual && hasPlanGroupId;

  // Usage calculations
  const monthlyMinutes = tierData?.monthlyMinutes ?? { used: 0, remaining: 0, quota: 30 };
  const alacarteMinutes = tierData?.alacarteMinutes ?? 0;
  const totalAvailable = monthlyMinutes.remaining + alacarteMinutes;
  const totalPool = monthlyMinutes.quota + alacarteMinutes;
  const percentageUsed = totalPool > 0 ? (monthlyMinutes.used / totalPool) * 100 : 0;

  // Days until reset
  const billingPeriodEnd = tierData?.billingPeriod?.end;
  const daysUntilReset = billingPeriodEnd
    ? Math.max(0, Math.ceil((new Date(billingPeriodEnd).getTime() - Date.now()) / (1000 * 60 * 60 * 24)))
    : 0;

  return (
    <div className="p-6 md:p-8 max-w-5xl mx-auto space-y-8" data-testid="billing-page">
      {/* Hero Section: Plan + Usage */}
      <section className="relative overflow-hidden rounded-2xl border border-white/[0.06] bg-gradient-to-br from-white/[0.02] to-transparent">
        {/* Ambient glow */}
        <div className="absolute top-0 right-0 w-96 h-96 bg-primary/5 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2" />

        <div className="relative p-6 md:p-8">
          <div className="flex flex-col lg:flex-row lg:items-center gap-8">
            {/* Plan Info */}
            <div className="flex-1 space-y-4">
              <div className="flex items-center gap-3">
                <h1 className="text-display-sm text-foreground">
                  {currentTier?.displayName ?? 'Free Plan'}
                </h1>
                <Badge
                  variant="outline"
                  className={cn(
                    "text-xs font-medium",
                    isAnnual
                      ? "border-primary/50 text-primary bg-primary/10"
                      : "border-white/20 text-muted-foreground"
                  )}
                >
                  {isAnnual ? 'Annual' : 'Monthly'}
                </Badge>
              </div>

              <div className="flex items-baseline gap-2">
                <span className="text-4xl md:text-5xl font-bold tracking-tight">
                  {formatPrice(currentTier?.pricing?.priceCents ?? 0)}
                </span>
                {currentTier?.pricing?.priceCents ? (
                  <span className="text-muted-foreground text-lg">
                    /{currentTier.pricing.billingInterval}
                  </span>
                ) : null}
              </div>

              {/* Plan features - compact */}
              <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm text-muted-foreground">
                <span className="flex items-center gap-1.5">
                  <Clock className="w-3.5 h-3.5 text-primary" />
                  {formatMinutes(currentTier?.monthlyMinutesQuota ?? 30)}/mo
                </span>
                <span className="flex items-center gap-1.5">
                  <Zap className="w-3.5 h-3.5 text-primary" />
                  {currentTier?.maxEpisodeDurationMinutes ?? 10} min episodes
                </span>
                <span className="flex items-center gap-1.5">
                  <Package className="w-3.5 h-3.5 text-primary" />
                  {currentTier?.retentionDays ?? 7} day retention
                </span>
              </div>

              {/* Upgrade prompt for free users */}
              {upgradeTier && (
                <Button
                  onClick={() => router.push('/dashboard/upgrade')}
                  className="mt-2 bg-primary hover:bg-primary/90 text-primary-foreground font-semibold"
                >
                  <Sparkles className="w-4 h-4 mr-2" />
                  Upgrade to {upgradeTier.displayName}
                </Button>
              )}
            </div>

            {/* Usage Ring */}
            <div className="flex flex-col items-center lg:items-end">
              <div className="relative">
                <CircularProgress percentage={percentageUsed} size={140} strokeWidth={10} />
                <div className="absolute inset-0 flex flex-col items-center justify-center">
                  <span className="text-3xl font-bold tracking-tight">{totalAvailable}</span>
                  <span className="text-xs text-muted-foreground uppercase tracking-wider">
                    min left
                  </span>
                </div>
              </div>
              <div className="mt-3 text-center lg:text-right">
                <p className="text-xs text-muted-foreground">
                  {monthlyMinutes.used} of {totalPool} used
                </p>
                {alacarteMinutes > 0 && (
                  <p className="text-xs text-primary/70">
                    +{alacarteMinutes} bonus minutes
                  </p>
                )}
                {daysUntilReset > 0 && (
                  <p className="text-xs text-muted-foreground mt-1">
                    Resets in {daysUntilReset} {daysUntilReset === 1 ? 'day' : 'days'}
                  </p>
                )}
              </div>
            </div>
          </div>

          {/* Annual Switch - Subtle */}
          {canSwitchToAnnual && currentTier?.annualPricing && (
            <div className="mt-6 pt-6 border-t border-white/[0.06]">
              <div className="flex items-center justify-between gap-4 flex-wrap">
                <div className="flex items-center gap-3">
                  <div className="p-1.5 rounded-md bg-emerald-500/10">
                    <ArrowRight className="w-3.5 h-3.5 text-emerald-500" />
                  </div>
                  <div>
                    <p className="text-sm font-medium">
                      Save {currentTier.annualPricing.savingsPercent}% with annual billing
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {formatCurrency(currentTier.annualPricing.monthlyCostCents)}/mo billed yearly
                    </p>
                  </div>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleSwitchInterval('year')}
                  disabled={isSwitching}
                  className="border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/10 hover:border-emerald-500/50"
                >
                  {isSwitching ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 mr-2 animate-spin" />
                      Switching...
                    </>
                  ) : (
                    'Switch to Annual'
                  )}
                </Button>
              </div>
            </div>
          )}

          {/* Monthly Switch - Very subtle */}
          {canSwitchToMonthly && (
            <div className="mt-6 pt-6 border-t border-white/[0.06]">
              <div className="flex items-center justify-between gap-4">
                <p className="text-sm text-muted-foreground">
                  Want to switch to monthly? Change takes effect at period end.
                </p>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => handleSwitchInterval('month')}
                  disabled={isSwitching}
                  className="text-muted-foreground hover:text-foreground"
                >
                  {isSwitching ? 'Scheduling...' : 'Switch to Monthly'}
                </Button>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* Two Column Layout: Quick Actions + Packages */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Quick Actions */}
        <section className="lg:col-span-1 space-y-3">
          <h2 className="text-sm font-medium text-muted-foreground uppercase tracking-wider mb-4">
            Manage Billing
          </h2>

          <QuickActionButton
            icon={CreditCard}
            label="Payment Methods"
            onClick={() => portalMutation.mutate()}
            isLoading={portalMutation.isPending}
          />

          <QuickActionButton
            icon={Receipt}
            label="Invoices & Receipts"
            onClick={() => portalMutation.mutate()}
            isLoading={portalMutation.isPending}
          />

          {/* Email info - minimal */}
          <div className="mt-6 p-4 rounded-xl bg-white/[0.02] border border-white/[0.06]">
            <p className="text-xs text-muted-foreground">Receipts sent to</p>
            <p className="text-sm font-medium truncate">{user?.email}</p>
          </div>
        </section>

        {/* Minute Packages */}
        <section className="lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-medium text-muted-foreground uppercase tracking-wider">
              Buy More Minutes
            </h2>
            <span className="text-xs text-muted-foreground">
              Valid for 12 months
            </span>
          </div>

          <PackageSelector />
        </section>
      </div>

      {/* Footer */}
      <footer className="text-center pt-4">
        <p className="text-xs text-muted-foreground">
          Questions? Contact{' '}
          <a href="mailto:support@podforger.com" className="text-primary hover:underline">
            support@podforger.com
          </a>
        </p>
      </footer>
    </div>
  );
}

/**
 * Loading skeleton
 */
function BillingPageSkeleton() {
  return (
    <div className="p-6 md:p-8 max-w-5xl mx-auto space-y-8">
      {/* Hero skeleton */}
      <div className="rounded-2xl border border-white/[0.06] bg-white/[0.02] p-6 md:p-8">
        <div className="flex flex-col lg:flex-row lg:items-center gap-8">
          <div className="flex-1 space-y-4">
            <Skeleton className="h-10 w-48" />
            <Skeleton className="h-14 w-32" />
            <div className="flex gap-4">
              <Skeleton className="h-5 w-24" />
              <Skeleton className="h-5 w-24" />
              <Skeleton className="h-5 w-24" />
            </div>
          </div>
          <Skeleton className="w-[140px] h-[140px] rounded-full" />
        </div>
      </div>

      {/* Two column skeleton */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="space-y-3">
          <Skeleton className="h-4 w-32 mb-4" />
          <Skeleton className="h-16 w-full rounded-xl" />
          <Skeleton className="h-16 w-full rounded-xl" />
        </div>
        <div className="lg:col-span-2">
          <Skeleton className="h-4 w-32 mb-4" />
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Skeleton className="h-64 rounded-xl" />
            <Skeleton className="h-64 rounded-xl" />
            <Skeleton className="h-64 rounded-xl" />
          </div>
        </div>
      </div>
    </div>
  );
}
