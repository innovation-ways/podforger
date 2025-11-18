'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import Link from 'next/link';
import { UsageDashboard } from '@/components/billing/UsageDashboard';
import { MinutePurchaseModal } from '@/components/billing/MinutePurchaseModal';
import { toast } from 'sonner';

export default function UsagePage() {
  const [showPurchaseModal, setShowPurchaseModal] = useState(false);

  return (
    <div className="container mx-auto py-8 space-y-6 max-w-4xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Usage Dashboard</h1>
          <p className="text-muted-foreground">
            Track your podcast generation minutes
          </p>
        </div>
        <Button variant="outline" asChild>
          <Link href="/billing">Back to Billing</Link>
        </Button>
      </div>

      <UsageDashboard onBuyMinutes={() => setShowPurchaseModal(true)} />

      <div className="bg-muted/50 rounded-lg p-6">
        <h2 className="text-lg font-semibold mb-2">How Usage Works</h2>
        <ul className="space-y-2 text-sm text-muted-foreground">
          <li className="flex items-start gap-2">
            <span className="text-primary mt-0.5">•</span>
            <span>
              Monthly quota resets at the start of each billing period
            </span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-primary mt-0.5">•</span>
            <span>
              A la carte minutes are used after your monthly quota is depleted
            </span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-primary mt-0.5">•</span>
            <span>
              Purchased minutes expire 12 months after purchase
            </span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-primary mt-0.5">•</span>
            <span>
              Episode generation time is calculated based on audio length
            </span>
          </li>
        </ul>
      </div>

      <MinutePurchaseModal
        open={showPurchaseModal}
        onClose={() => setShowPurchaseModal(false)}
        onSuccess={() => {
          toast.success('Minutes purchased successfully!');
        }}
      />
    </div>
  );
}
