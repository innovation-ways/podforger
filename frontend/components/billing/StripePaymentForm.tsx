'use client';

import { useState } from 'react';
import { PaymentElement, useStripe, useElements } from '@stripe/react-stripe-js';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Alert, AlertTitle, AlertDescription } from '@/components/ui/alert';
import { AlertCircle } from 'lucide-react';
import { useCreateSubscription } from '@/hooks/useBilling';
import type { SubscriptionPlan } from '@/src/types/billing';

interface StripePaymentFormProps {
  plan: SubscriptionPlan;
  onSuccess: () => void;
  onBack: () => void;
}

export function StripePaymentForm({ plan, onSuccess, onBack }: StripePaymentFormProps) {
  const stripe = useStripe();
  const elements = useElements();
  const createSubscription = useCreateSubscription();

  const [isProcessing, setIsProcessing] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!stripe || !elements) {
      return;
    }

    setIsProcessing(true);
    setErrorMessage(null);

    try {
      // 1. Create payment method from Stripe Elements
      const { error: submitError, paymentMethod } = await stripe.createPaymentMethod({
        elements,
      });

      if (submitError) {
        setErrorMessage(submitError.message || 'An error occurred');
        setIsProcessing(false);
        return;
      }

      if (!paymentMethod) {
        setErrorMessage('Failed to create payment method');
        setIsProcessing(false);
        return;
      }

      // 2. Create subscription via backend API
      const response = await createSubscription.mutateAsync({
        plan_id: plan.plan_id,
        payment_method_id: paymentMethod.id,
      });

      // 3. Handle 3D Secure authentication if needed
      if (response.subscription.status === 'incomplete' && response.client_secret) {
        const { error: confirmError } = await stripe.confirmCardPayment(
          response.client_secret
        );

        if (confirmError) {
          setErrorMessage(confirmError.message || 'Payment failed');
          setIsProcessing(false);
          return;
        }
      }

      // Success!
      onSuccess();
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : 'An unexpected error occurred';
      setErrorMessage(message);
      setIsProcessing(false);
    }
  };

  return (
    <form onSubmit={handleSubmit}>
      <Card>
        <CardHeader>
          <CardTitle>Add Payment Method</CardTitle>
          <CardDescription>
            Upgrading to: {plan.display_name} (${(plan.price_cents / 100).toFixed(2)}
            /month)
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <PaymentElement />

          {errorMessage && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertTitle>Payment Failed</AlertTitle>
              <AlertDescription>{errorMessage}</AlertDescription>
            </Alert>
          )}

          <p className="text-xs text-muted-foreground">
            By continuing, you agree to our Terms of Service and Privacy Policy. Your
            subscription will renew automatically each month.
          </p>
        </CardContent>
        <CardFooter className="flex gap-2">
          <Button type="button" variant="outline" onClick={onBack} disabled={isProcessing}>
            Back
          </Button>
          <Button type="submit" disabled={!stripe || isProcessing} className="flex-1">
            {isProcessing ? 'Processing...' : 'Confirm & Subscribe'}
          </Button>
        </CardFooter>
      </Card>
    </form>
  );
}
