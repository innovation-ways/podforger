'use client';

import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { CreditCard } from 'lucide-react';
import { useCreatePortalSession } from '@/hooks/useBilling';

interface PaymentMethodCardProps {
  paymentMethod?: {
    brand: string;
    last4: string;
    exp_month: number;
    exp_year: number;
  };
}

export function PaymentMethodCard({ paymentMethod }: PaymentMethodCardProps) {
  const createPortalSession = useCreatePortalSession();

  const handleUpdatePaymentMethod = () => {
    createPortalSession.mutate({
      return_url: window.location.href,
    });
  };

  if (!paymentMethod) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <CreditCard className="h-5 w-5" />
            Payment Method
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="bg-muted/50 rounded-lg p-4">
            <p className="text-sm text-muted-foreground">
              No payment method on file. Add one when upgrading to Pro.
            </p>
          </div>
        </CardContent>
      </Card>
    );
  }

  const brandIcon = paymentMethod.brand.toUpperCase();

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <CreditCard className="h-5 w-5" />
          Payment Method
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center h-10 w-14 bg-primary/10 rounded border border-primary/20">
            <span className="text-xs font-bold text-primary">{brandIcon}</span>
          </div>
          <div className="flex-1">
            <p className="font-medium">•••• {paymentMethod.last4}</p>
            <p className="text-sm text-muted-foreground">
              Expires {paymentMethod.exp_month}/{paymentMethod.exp_year}
            </p>
          </div>
        </div>
      </CardContent>
      <CardFooter>
        <Button
          variant="outline"
          onClick={handleUpdatePaymentMethod}
          disabled={createPortalSession.isPending}
        >
          {createPortalSession.isPending
            ? 'Loading...'
            : 'Update Payment Method'}
        </Button>
      </CardFooter>
    </Card>
  );
}
