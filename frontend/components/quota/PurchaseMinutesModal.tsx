"use client";

import { useState, useEffect } from "react";
import { useMutation } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { ShoppingCart, Sparkles } from "lucide-react";
import { usePurchaseMinutesStore } from "@/lib/stores/purchaseMinutesStore";

const PURCHASE_OPTIONS = [
  { minutes: 10, price: 5.0, label: "10 minutes", description: "$0.50/min" },
  { minutes: 20, price: 10.0, label: "20 minutes", description: "$0.50/min (Save time)" },
  { minutes: 30, price: 15.0, label: "30 minutes", description: "$0.50/min (Best value)" },
  { minutes: 60, price: 30.0, label: "60 minutes", description: "$0.50/min (2 hours of content)" },
];

export function PurchaseMinutesModal() {
  const { isOpen, suggestedMinutes, close } = usePurchaseMinutesStore();
  const [selectedMinutes, setSelectedMinutes] = useState(suggestedMinutes || 10);

  // Reset selection when modal opens with new suggestion
  useEffect(() => {
    if (suggestedMinutes) {
      setSelectedMinutes(suggestedMinutes);
    }
  }, [suggestedMinutes]);

  // Create Stripe Checkout Session
  const createCheckoutMutation = useMutation({
    mutationFn: async (minutes: number) => {
      const response = await apiClient<{ checkout_url: string }>("/billing/purchase-minutes", {
        method: 'POST',
        body: JSON.stringify({ minutes }),
      });
      return response;
    },
    onSuccess: (data) => {
      // Redirect to Stripe Checkout
      window.location.href = data.checkout_url;
    },
  });

  const handlePurchase = () => {
    createCheckoutMutation.mutate(selectedMinutes);
  };

  const selectedOption = PURCHASE_OPTIONS.find((opt) => opt.minutes === selectedMinutes);
  const price = selectedOption?.price || 0;

  return (
    <Dialog open={isOpen} onOpenChange={close}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <div className="flex items-center gap-2 mb-2">
            <ShoppingCart className="h-6 w-6 text-primary" />
            <DialogTitle>Purchase Additional Minutes</DialogTitle>
          </div>
          <DialogDescription>
            Add extra audio generation minutes to your account. Minutes expire after 12 months.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Purchase Options */}
          <RadioGroup
            value={selectedMinutes.toString()}
            onValueChange={(value) => setSelectedMinutes(parseInt(value))}
          >
            <div className="space-y-3">
              {PURCHASE_OPTIONS.map((option) => (
                <div key={option.minutes} className="flex items-center space-x-3">
                  <RadioGroupItem value={option.minutes.toString()} id={`option-${option.minutes}`} />
                  <Label
                    htmlFor={`option-${option.minutes}`}
                    className="flex-1 flex items-center justify-between cursor-pointer"
                  >
                    <div>
                      <p className="font-medium">{option.label}</p>
                      <p className="text-sm text-muted-foreground">{option.description}</p>
                    </div>
                    <p className="font-bold text-lg">${option.price.toFixed(2)}</p>
                  </Label>
                </div>
              ))}
            </div>
          </RadioGroup>

          {/* Summary */}
          <div className="border-t pt-4">
            <div className="bg-primary/5 rounded-lg p-4">
              <div className="flex justify-between items-center mb-2">
                <span className="text-sm text-muted-foreground">Total</span>
                <span className="text-2xl font-bold">${price.toFixed(2)}</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-muted-foreground">Minutes</span>
                <span className="font-medium">{selectedMinutes} min</span>
              </div>
              <div className="flex justify-between items-center text-sm">
                <span className="text-muted-foreground">Expiration</span>
                <span className="font-medium">12 months</span>
              </div>
            </div>
          </div>

          {/* Benefits */}
          <div className="text-sm text-muted-foreground">
            <p className="flex items-center gap-2 mb-1">
              <Sparkles className="h-4 w-4 text-primary" />
              Minutes can exceed your tier&apos;s max episode duration
            </p>
            <p className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-primary" />
              Rolls over between billing periods
            </p>
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={close} disabled={createCheckoutMutation.isPending}>
            Cancel
          </Button>
          <Button onClick={handlePurchase} disabled={createCheckoutMutation.isPending}>
            {createCheckoutMutation.isPending ? "Processing..." : `Purchase for $${price.toFixed(2)}`}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
