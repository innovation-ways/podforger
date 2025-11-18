'use client';

import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Button } from '@/components/ui/button';
import { Clock, Calendar } from 'lucide-react';
import { format } from 'date-fns';
import { useUsage } from '@/hooks/useBilling';

interface UsageDashboardProps {
  onBuyMinutes?: () => void;
}

export function UsageDashboard({ onBuyMinutes }: UsageDashboardProps) {
  const { data: usage, isLoading } = useUsage();

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Usage This Month</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="animate-pulse space-y-3">
            <div className="h-4 bg-muted rounded w-3/4"></div>
            <div className="h-2 bg-muted rounded"></div>
            <div className="h-4 bg-muted rounded w-1/2"></div>
          </div>
        </CardContent>
      </Card>
    );
  }

  if (!usage) {
    return null;
  }

  const percentageUsed =
    usage.subscription_minutes_total > 0
      ? (usage.subscription_minutes_used / usage.subscription_minutes_total) * 100
      : 0;

  const isNearingLimit = percentageUsed >= 75;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          <span>Usage This Month</span>
          {onBuyMinutes && (
            <Button onClick={onBuyMinutes} size="sm" variant="outline">
              Buy More Minutes
            </Button>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Current Period */}
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Calendar className="h-4 w-4" />
          <span>
            {format(new Date(usage.current_period_start), 'MMM dd')} -{' '}
            {format(new Date(usage.current_period_end), 'MMM dd, yyyy')}
          </span>
        </div>

        {/* Monthly Quota Progress */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium">Monthly Quota</span>
            <span className="text-sm text-muted-foreground">
              {usage.subscription_minutes_used} / {usage.subscription_minutes_total}{' '}
              minutes ({Math.round(percentageUsed)}%)
            </span>
          </div>
          <Progress value={percentageUsed} className="h-2" />
          {isNearingLimit && (
            <p className="text-xs text-yellow-600 dark:text-yellow-400 mt-2">
              ⚠️ You&apos;ve used {Math.round(percentageUsed)}% of your monthly quota
            </p>
          )}
        </div>

        {/* A La Carte Minutes */}
        {usage.alacarte_minutes_available > 0 && (
          <div className="pt-4 border-t">
            <div className="flex items-center justify-between mb-3">
              <span className="text-sm font-medium">A La Carte Minutes</span>
              <span className="text-sm font-semibold text-primary">
                {usage.alacarte_minutes_available} minutes available
              </span>
            </div>
            {usage.alacarte_records.length > 0 && (
              <div className="space-y-1">
                {usage.alacarte_records.map((record) => (
                  <div
                    key={record.usage_id}
                    className="flex items-center justify-between text-xs text-muted-foreground"
                  >
                    <span className="flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      {record.minutes_consumed} minutes
                    </span>
                    {record.expires_at && (
                      <span>
                        Expires {format(new Date(record.expires_at), 'MMM dd, yyyy')}
                      </span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Total Available */}
        <div className="pt-4 border-t">
          <div className="flex items-center justify-between">
            <span className="font-semibold">Total Available</span>
            <span className="text-lg font-bold text-primary">
              {usage.total_minutes_available} minutes
            </span>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
