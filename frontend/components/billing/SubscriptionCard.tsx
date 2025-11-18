'use client';

import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Clock, Calendar } from 'lucide-react';
import { format } from 'date-fns';
import type { Subscription } from '@/src/types/billing';

interface SubscriptionCardProps {
  subscription: Subscription;
  onManageBilling: () => void;
  onCancelSubscription: () => void;
}

export function SubscriptionCard({
  subscription,
  onManageBilling,
  onCancelSubscription,
}: SubscriptionCardProps) {
  const { plan, current_period_end, cancel_at_period_end, effective_price_cents, tier } =
    subscription;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          <span>Current Plan: {plan.display_name}</span>
          <Badge variant={tier === 'pro' ? 'default' : 'secondary'}>
            {tier.toUpperCase()}
          </Badge>
        </CardTitle>
        <CardDescription>
          ${(effective_price_cents / 100).toFixed(2)}/month
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-2">
          <div className="flex items-center gap-2">
            <Clock className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm">{plan.monthly_minutes} minutes per month</span>
          </div>
          <div className="flex items-center gap-2">
            <Calendar className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm">
              {cancel_at_period_end
                ? `Expires ${format(new Date(current_period_end), 'MMM dd, yyyy')}`
                : `Next billing: ${format(new Date(current_period_end), 'MMM dd, yyyy')}`}
            </span>
          </div>
        </div>

        {cancel_at_period_end && (
          <div className="mt-4 p-3 bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-md">
            <p className="text-sm text-yellow-800 dark:text-yellow-200">
              Your subscription will end on{' '}
              {format(new Date(current_period_end), 'MMM dd, yyyy')}. You will be
              downgraded to the Free tier.
            </p>
          </div>
        )}
      </CardContent>
      <CardFooter className="flex gap-2">
        <Button onClick={onManageBilling} variant="outline">
          Manage Billing
        </Button>
        {tier === 'pro' && !cancel_at_period_end && (
          <Button onClick={onCancelSubscription} variant="ghost">
            Cancel Subscription
          </Button>
        )}
      </CardFooter>
    </Card>
  );
}
