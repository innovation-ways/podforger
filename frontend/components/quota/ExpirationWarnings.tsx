"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { AlertTriangle, ShoppingCart } from "lucide-react";
import { usePurchaseMinutesModal } from "@/lib/stores/purchaseMinutesStore";

interface ExpiringMinutes {
  minutes: number;
  expires_at: string;
  days_until_expiration: number;
}

interface ExpirationWarningsResponse {
  expiring_minutes: ExpiringMinutes[];
  total_expiring: number;
}

// Helper function to format date
function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export function ExpirationWarnings() {
  const { openPurchaseModal } = usePurchaseMinutesModal();

  const { data } = useQuery<ExpirationWarningsResponse>({
    queryKey: ["expiration-warnings"],
    queryFn: async () => {
      const response = await apiClient.get("/api/v1/users/me/quota/expiring");
      return response.data;
    },
    // Only fetch if user might have a la carte minutes
    staleTime: 1000 * 60 * 60, // 1 hour
  });

  if (!data || data.total_expiring === 0) return null;

  const { expiring_minutes, total_expiring } = data;

  return (
    <Alert variant="default" className="border-orange-500/50 bg-orange-500/5">
      <AlertTriangle className="h-4 w-4" />
      <AlertTitle>Minutes Expiring Soon</AlertTitle>
      <AlertDescription>
        <div className="space-y-3 mt-2">
          <p>
            You have <strong>{total_expiring} minutes</strong> that will expire soon:
          </p>
          <ul className="space-y-1 text-sm">
            {expiring_minutes.map((item, index) => (
              <li key={index}>
                • <strong>{item.minutes} min</strong> expires on{" "}
                <strong>{formatDate(item.expires_at)}</strong> ({item.days_until_expiration} days)
              </li>
            ))}
          </ul>
          <Button size="sm" onClick={() => openPurchaseModal()}>
            <ShoppingCart className="h-4 w-4 mr-1" />
            Purchase More Minutes
          </Button>
        </div>
      </AlertDescription>
    </Alert>
  );
}
