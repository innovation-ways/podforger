'use client';

import { useState } from 'react';
import { Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import Link from 'next/link';
import { SubscriptionCard } from '@/components/billing/SubscriptionCard';
import { UsageDashboard } from '@/components/billing/UsageDashboard';
import { InvoiceList } from '@/components/billing/InvoiceList';
import { PaymentMethodCard } from '@/components/billing/PaymentMethodCard';
import { CancelSubscriptionDialog } from '@/components/billing/CancelSubscriptionDialog';
import { MinutePurchaseModal } from '@/components/billing/MinutePurchaseModal';
import {
  useSubscription,
  useInvoices,
  useCancelSubscription,
  useCreatePortalSession,
} from '@/hooks/useBilling';
import { toast } from 'sonner';

export default function BillingPage() {
  const { data: subscription, isLoading: subscriptionLoading } = useSubscription();
  const { data: invoicesData } = useInvoices({ limit: 3 });
  const cancelSubscription = useCancelSubscription();
  const createPortalSession = useCreatePortalSession();

  const [showCancelDialog, setShowCancelDialog] = useState(false);
  const [showPurchaseModal, setShowPurchaseModal] = useState(false);

  if (subscriptionLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!subscription) {
    return (
      <div className="container mx-auto py-8">
        <div className="text-center">
          <h1 className="text-3xl font-bold mb-2">Billing</h1>
          <p className="text-muted-foreground">
            Unable to load billing information. Please try again later.
          </p>
        </div>
      </div>
    );
  }

  const handleManageBilling = () => {
    createPortalSession.mutate({
      return_url: window.location.href,
    });
  };

  const handleCancelSubscription = () => {
    setShowCancelDialog(true);
  };

  const handleConfirmCancel = async (reason?: string) => {
    try {
      await cancelSubscription.mutateAsync({ reason });
      toast.success('Subscription canceled', {
        description: `You will retain access until ${new Date(
          subscription.current_period_end
        ).toLocaleDateString()}`,
      });
      setShowCancelDialog(false);
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : 'An unknown error occurred';
      toast.error('Failed to cancel subscription', {
        description: message,
      });
    }
  };

  const handleDownloadPDF = (invoiceId: number) => {
    const invoice = invoicesData?.invoices.find((inv) => inv.invoice_id === invoiceId);
    if (invoice?.pdf_url) {
      window.open(invoice.pdf_url, '_blank');
    }
  };

  return (
    <div className="container mx-auto py-8 space-y-6 max-w-6xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Billing</h1>
          <p className="text-muted-foreground">
            Manage your subscription and billing information
          </p>
        </div>
        {subscription.tier === 'free' && (
          <Button asChild>
            <Link href="/billing/upgrade">Upgrade to Pro</Link>
          </Button>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SubscriptionCard
          subscription={subscription}
          onManageBilling={handleManageBilling}
          onCancelSubscription={handleCancelSubscription}
        />

        <PaymentMethodCard />
      </div>

      <UsageDashboard onBuyMinutes={() => setShowPurchaseModal(true)} />

      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold">Recent Invoices</h2>
          <Button variant="outline" size="sm" asChild>
            <Link href="/billing/invoices">View All</Link>
          </Button>
        </div>
        <InvoiceList
          invoices={invoicesData?.invoices}
          onDownloadPDF={handleDownloadPDF}
          limit={3}
        />
      </div>

      <CancelSubscriptionDialog
        open={showCancelDialog}
        onClose={() => setShowCancelDialog(false)}
        onConfirm={handleConfirmCancel}
        accessUntil={subscription.current_period_end}
        isLoading={cancelSubscription.isPending}
      />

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
