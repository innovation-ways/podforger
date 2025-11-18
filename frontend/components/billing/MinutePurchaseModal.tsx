'use client';

import { useState } from 'react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { AlertCircle } from 'lucide-react';
import { usePurchaseMinutes } from '@/hooks/useBilling';

interface MinutePurchaseModalProps {
  open: boolean;
  onClose: () => void;
  onSuccess?: () => void;
}

const PRICE_PER_MINUTE = 0.5; // $0.50 per minute
const MIN_PURCHASE = 10;

export function MinutePurchaseModal({
  open,
  onClose,
  onSuccess,
}: MinutePurchaseModalProps) {
  const [minutes, setMinutes] = useState(10);
  const [error, setError] = useState<string | null>(null);

  const purchaseMinutes = usePurchaseMinutes();

  const totalPrice = minutes * PRICE_PER_MINUTE;

  const handlePurchase = async () => {
    if (minutes < MIN_PURCHASE) {
      setError(`Minimum purchase is ${MIN_PURCHASE} minutes`);
      return;
    }

    setError(null);

    try {
      await purchaseMinutes.mutateAsync({
        minutes,
        payment_method_id: 'default', // Use user's default payment method
      });

      if (onSuccess) {
        onSuccess();
      }
      onClose();
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Failed to purchase minutes. Please try again.';
      setError(message);
    }
  };

  const handleClose = () => {
    if (!purchaseMinutes.isPending) {
      setMinutes(10);
      setError(null);
      onClose();
    }
  };

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Buy More Minutes</DialogTitle>
          <DialogDescription>
            Purchase additional minutes for ${PRICE_PER_MINUTE.toFixed(2)} per minute.
            Minutes expire 12 months after purchase.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          <div>
            <Label htmlFor="minutes">Number of Minutes</Label>
            <Input
              id="minutes"
              type="number"
              min={MIN_PURCHASE}
              step={10}
              value={minutes}
              onChange={(e) => setMinutes(parseInt(e.target.value) || MIN_PURCHASE)}
              disabled={purchaseMinutes.isPending}
            />
            <p className="text-xs text-muted-foreground mt-1">
              Minimum purchase: {MIN_PURCHASE} minutes
            </p>
          </div>

          <div className="p-4 bg-muted rounded-lg">
            <div className="flex justify-between text-sm mb-2">
              <span>
                {minutes} minutes × ${PRICE_PER_MINUTE.toFixed(2)}
              </span>
              <span>${totalPrice.toFixed(2)}</span>
            </div>
            <div className="flex justify-between font-semibold">
              <span>Total</span>
              <span>${totalPrice.toFixed(2)}</span>
            </div>
          </div>

          {error && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          <p className="text-xs text-muted-foreground">
            You&apos;ll be charged using your default payment method on file.
          </p>
        </div>

        <DialogFooter>
          <Button
            variant="outline"
            onClick={handleClose}
            disabled={purchaseMinutes.isPending}
          >
            Cancel
          </Button>
          <Button onClick={handlePurchase} disabled={purchaseMinutes.isPending}>
            {purchaseMinutes.isPending
              ? 'Processing...'
              : `Purchase for $${totalPrice.toFixed(2)}`}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
