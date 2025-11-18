'use client';

import { useState } from 'react';
import { Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import Link from 'next/link';
import { InvoiceList } from '@/components/billing/InvoiceList';
import { useInvoices } from '@/hooks/useBilling';
import type { InvoiceStatus } from '@/src/types/billing';

const LIMIT = 20;

export default function InvoicesPage() {
  const [filter, setFilter] = useState<'all' | InvoiceStatus>('all');
  const [page, setPage] = useState(0);

  const { data: invoicesData, isLoading } = useInvoices({
    status: filter === 'all' ? undefined : filter,
    limit: LIMIT,
    offset: page * LIMIT,
  });

  const totalPages = invoicesData
    ? Math.ceil(invoicesData.total / LIMIT)
    : 0;

  const handleDownloadPDF = (invoiceId: string) => {
    const invoice = invoicesData?.invoices.find((inv) => inv.invoice_id === invoiceId);
    if (invoice?.pdf_url) {
      window.open(invoice.pdf_url, '_blank');
    }
  };

  return (
    <div className="container mx-auto py-8 space-y-6 max-w-6xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Invoices</h1>
          <p className="text-muted-foreground">
            View and download your billing history
          </p>
        </div>
        <Button variant="outline" asChild>
          <Link href="/billing">Back to Billing</Link>
        </Button>
      </div>

      <Tabs value={filter} onValueChange={(value) => {
        setFilter(value as typeof filter);
        setPage(0);
      }}>
        <TabsList>
          <TabsTrigger value="all">All</TabsTrigger>
          <TabsTrigger value="paid">Paid</TabsTrigger>
          <TabsTrigger value="open">Open</TabsTrigger>
          <TabsTrigger value="void">Void</TabsTrigger>
        </TabsList>
      </Tabs>

      {isLoading ? (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-primary" />
        </div>
      ) : (
        <>
          <InvoiceList
            invoices={invoicesData?.invoices}
            onDownloadPDF={handleDownloadPDF}
          />

          {totalPages > 1 && (
            <div className="flex items-center justify-center gap-2">
              <Button
                variant="outline"
                onClick={() => setPage((p) => Math.max(0, p - 1))}
                disabled={page === 0}
              >
                ← Previous
              </Button>
              <span className="text-sm text-muted-foreground">
                Page {page + 1} of {totalPages}
              </span>
              <Button
                variant="outline"
                onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
                disabled={page >= totalPages - 1}
              >
                Next →
              </Button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
