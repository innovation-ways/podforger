'use client';

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { FileText } from 'lucide-react';
import { format } from 'date-fns';
import type { Invoice } from '@/src/types/billing';

interface InvoiceListProps {
  invoices?: Invoice[];
  onDownloadPDF?: (invoiceId: number) => void;
  limit?: number;
}

export function InvoiceList({ invoices = [], onDownloadPDF, limit }: InvoiceListProps) {
  const displayInvoices = limit ? invoices.slice(0, limit) : invoices;

  if (invoices.length === 0) {
    return (
      <div className="bg-muted/50 rounded-lg p-8 text-center">
        <FileText className="w-12 h-12 mx-auto mb-3 text-muted-foreground" />
        <p className="text-muted-foreground mb-1">No invoices yet</p>
        <p className="text-sm text-muted-foreground">
          Your invoices and payment history will appear here
        </p>
      </div>
    );
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Date</TableHead>
          <TableHead>Description</TableHead>
          <TableHead className="text-right">Amount</TableHead>
          <TableHead>Status</TableHead>
          <TableHead className="text-right">Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {displayInvoices.map((invoice) => (
          <InvoiceRow
            key={invoice.invoice_id}
            invoice={invoice}
            onDownloadPDF={onDownloadPDF}
          />
        ))}
      </TableBody>
    </Table>
  );
}

interface InvoiceRowProps {
  invoice: Invoice;
  onDownloadPDF?: (invoiceId: number) => void;
}

function InvoiceRow({ invoice, onDownloadPDF }: InvoiceRowProps) {
  const handleDownload = () => {
    if (onDownloadPDF) {
      onDownloadPDF(invoice.invoice_id);
    } else if (invoice.pdf_url) {
      window.open(invoice.pdf_url, '_blank');
    }
  };

  return (
    <TableRow>
      <TableCell>{format(new Date(invoice.created_at), 'MMM dd, yyyy')}</TableCell>
      <TableCell>
        {invoice.invoice_type === 'subscription'
          ? 'Pro Subscription'
          : `${invoice.minutes} Minutes`}
        {invoice.description && (
          <div className="text-xs text-muted-foreground">{invoice.description}</div>
        )}
      </TableCell>
      <TableCell className="text-right">
        ${(invoice.amount_total_cents / 100).toFixed(2)} {invoice.currency.toUpperCase()}
      </TableCell>
      <TableCell>
        <Badge
          variant={
            invoice.status === 'paid'
              ? 'default'
              : invoice.status === 'open'
              ? 'secondary'
              : 'outline'
          }
        >
          {invoice.status}
        </Badge>
      </TableCell>
      <TableCell className="text-right">
        <Button
          variant="ghost"
          size="sm"
          onClick={handleDownload}
          disabled={!invoice.pdf_url}
          aria-label="Download invoice as PDF"
        >
          <FileText className="h-4 w-4" />
        </Button>
      </TableCell>
    </TableRow>
  );
}
