'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Elements } from '@stripe/react-stripe-js';
import { loadStripe } from '@stripe/stripe-js';
import { Loader2, CheckCircle2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '@/components/ui/card';
import Link from 'next/link';
import { PlanSelector } from '@/components/billing/PlanSelector';
import { StripePaymentForm } from '@/components/billing/StripePaymentForm';
import { usePlans, useSubscription } from '@/hooks/useBilling';
import type { SubscriptionPlan } from '@/src/types/billing';

// Initialize Stripe
const stripePromise = loadStripe(process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY!);

type Step = 'plan' | 'payment' | 'confirmation';

export default function UpgradePage() {
  const router = useRouter();
  const { data: plans, isLoading: plansLoading } = usePlans();
  const { data: subscription, isLoading: subscriptionLoading } = useSubscription();

  const [step, setStep] = useState<Step>('plan');
  const [selectedPlan, setSelectedPlan] = useState<SubscriptionPlan | null>(null);

  // Redirect if already on Pro
  useEffect(() => {
    if (subscription && subscription.tier === 'pro') {
      router.push('/billing');
    }
  }, [subscription, router]);

  if (plansLoading || subscriptionLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!plans || !subscription) {
    return (
      <div className="container mx-auto py-8">
        <div className="text-center">
          <h1 className="text-3xl font-bold mb-2">Upgrade</h1>
          <p className="text-muted-foreground">
            Unable to load plans. Please try again later.
          </p>
        </div>
      </div>
    );
  }

  const handleSelectPlan = (plan: SubscriptionPlan) => {
    setSelectedPlan(plan);
    setStep('payment');
  };

  const handlePaymentSuccess = () => {
    setStep('confirmation');
  };

  const handleBackToPlan = () => {
    setStep('plan');
    setSelectedPlan(null);
  };

  return (
    <div className="container mx-auto py-8 max-w-4xl">
      {step === 'plan' && (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold">Choose Your Plan</h1>
            <p className="text-muted-foreground">
              Upgrade to Pro for more features and minutes
            </p>
          </div>

          <PlanSelector
            plans={plans.plans}
            currentTier={subscription.tier}
            onSelectPlan={handleSelectPlan}
          />

          <div className="text-center">
            <Button variant="outline" asChild>
              <Link href="/billing">Back to Billing</Link>
            </Button>
          </div>
        </div>
      )}

      {step === 'payment' && selectedPlan && (
        <div className="space-y-6">
          <div>
            <h1 className="text-3xl font-bold">Add Payment Method</h1>
            <p className="text-muted-foreground">
              Complete your upgrade to {selectedPlan.display_name}
            </p>
          </div>

          <Elements
            stripe={stripePromise}
            options={{
              mode: 'subscription',
              amount: selectedPlan.price_cents,
              currency: selectedPlan.currency,
              appearance: {
                theme: 'stripe',
              },
            }}
          >
            <StripePaymentForm
              plan={selectedPlan}
              onSuccess={handlePaymentSuccess}
              onBack={handleBackToPlan}
            />
          </Elements>
        </div>
      )}

      {step === 'confirmation' && selectedPlan && (() => {
        // Calculate next billing date (30 days from now)
        const nextBillingDate = new Date();
        nextBillingDate.setDate(nextBillingDate.getDate() + 30);

        return (
        <div className="space-y-6">
          <Card className="border-green-200 bg-green-50 dark:bg-green-900/20 dark:border-green-800">
            <CardHeader className="text-center">
              <div className="flex justify-center mb-4">
                <CheckCircle2 className="h-16 w-16 text-green-600 dark:text-green-400" />
              </div>
              <CardTitle className="text-2xl">Subscription Activated!</CardTitle>
              <CardDescription>
                Welcome to {selectedPlan.display_name}! Your subscription is now active.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <ul className="space-y-2">
                <li className="flex items-start gap-2">
                  <span className="text-green-600 dark:text-green-400 mt-0.5">✓</span>
                  <span>{selectedPlan.monthly_minutes} minutes per month</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-600 dark:text-green-400 mt-0.5">✓</span>
                  <span>Next billing: {nextBillingDate.toLocaleDateString()}</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-600 dark:text-green-400 mt-0.5">✓</span>
                  <span>Receipt sent to your email</span>
                </li>
              </ul>

              <div className="flex gap-2 pt-4">
                <Button asChild className="flex-1">
                  <Link href="/billing">Go to Billing</Link>
                </Button>
                <Button variant="outline" asChild className="flex-1">
                  <Link href="/billing/invoices">View Invoice</Link>
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
        );
      })()}
    </div>
  );
}
