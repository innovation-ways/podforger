/**
 * UpgradeCTA Component
 * F083: Public Library Subscriptions
 *
 * Call-to-action for Free users to upgrade to Pro tier
 * to access podcast analytics features.
 */

'use client';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Crown, Users, BarChart3, Radio } from 'lucide-react';
import Link from 'next/link';

/**
 * Upgrade call-to-action for Free users
 *
 * Shows when Free users access the My Podcasts tab.
 * Highlights Pro tier benefits:
 * - Subscriber count tracking
 * - Play statistics
 * - Public podcast publishing
 *
 * @example
 * // When user is on Free tier
 * if (error?.response?.status === 403) {
 *   return <UpgradeCTA />;
 * }
 */
export function UpgradeCTA() {
  return (
    <Card className="border-dashed">
      <CardHeader className="text-center">
        {/* Crown icon */}
        <Crown className="h-12 w-12 mx-auto text-amber-500 mb-4" />

        {/* Title */}
        <CardTitle className="text-xl">Unlock Podcast Analytics</CardTitle>
      </CardHeader>

      <CardContent className="text-center space-y-6">
        {/* Description */}
        <p className="text-muted-foreground">
          Upgrade to Pro to see subscriber counts, play statistics, and more for
          your public podcasts.
        </p>

        {/* Feature grid */}
        <div className="grid grid-cols-3 gap-4 text-sm">
          {/* Subscriber Count */}
          <div className="flex flex-col items-center gap-2 p-3 rounded-lg bg-muted/50">
            <Users className="h-6 w-6 text-muted-foreground" />
            <span className="text-center font-medium">Subscriber Count</span>
          </div>

          {/* Play Statistics */}
          <div className="flex flex-col items-center gap-2 p-3 rounded-lg bg-muted/50">
            <BarChart3 className="h-6 w-6 text-muted-foreground" />
            <span className="text-center font-medium">Play Statistics</span>
          </div>

          {/* Publish Publicly */}
          <div className="flex flex-col items-center gap-2 p-3 rounded-lg bg-muted/50">
            <Radio className="h-6 w-6 text-muted-foreground" />
            <span className="text-center font-medium">Publish Publicly</span>
          </div>
        </div>

        {/* Upgrade button */}
        <Button asChild className="w-full" size="lg">
          <Link href="/pricing">Upgrade to Pro</Link>
        </Button>
      </CardContent>
    </Card>
  );
}
