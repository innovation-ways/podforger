'use client';

import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Check } from 'lucide-react';
import { cn } from '@/lib/utils';
import type { SubscriptionPlan, SubscriptionTier } from '@/src/types/billing';

interface PlanSelectorProps {
  plans: SubscriptionPlan[];
  currentTier: SubscriptionTier;
  onSelectPlan: (plan: SubscriptionPlan) => void;
}

export function PlanSelector({ plans, currentTier, onSelectPlan }: PlanSelectorProps) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
      {plans.map((plan) => (
        <Card
          key={plan.plan_id}
          className={cn(
            'relative',
            plan.name === 'pro' && 'border-primary shadow-lg'
          )}
        >
          {plan.name === 'pro' && (
            <div className="absolute -top-3 left-1/2 -translate-x-1/2">
              <Badge className="bg-primary">Recommended</Badge>
            </div>
          )}
          <CardHeader>
            <CardTitle>{plan.display_name}</CardTitle>
            <CardDescription>
              <span className="text-3xl font-bold">
                ${(plan.price_cents / 100).toFixed(0)}
              </span>
              <span className="text-muted-foreground">/month</span>
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2">
              <li className="flex items-center gap-2">
                <Check className="h-4 w-4 text-primary" />
                <span>{plan.monthly_minutes} minutes/month</span>
              </li>
              {plan.name === 'pro' && (
                <>
                  <li className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-primary" />
                    <span>Priority support</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-primary" />
                    <span>Advanced features</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-primary" />
                    <span>No watermark</span>
                  </li>
                </>
              )}
              {plan.name === 'free' && (
                <>
                  <li className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-primary" />
                    <span>Basic features</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-primary" />
                    <span>Community support</span>
                  </li>
                </>
              )}
            </ul>
          </CardContent>
          <CardFooter>
            {currentTier === plan.name ? (
              <Button disabled className="w-full">
                Current Plan
              </Button>
            ) : (
              <Button
                onClick={() => onSelectPlan(plan)}
                className="w-full"
                variant={plan.name === 'pro' ? 'default' : 'outline'}
              >
                {plan.name === 'pro' ? 'Upgrade Now' : 'Downgrade'}
              </Button>
            )}
          </CardFooter>
        </Card>
      ))}
    </div>
  );
}
