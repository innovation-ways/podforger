"use client";

import { Button } from "@/components/ui/button";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { Timer } from "lucide-react";
import { useQuotaData } from "@/lib/hooks/useQuotaData";
import { useRouter } from "next/navigation";

export function QuotaDisplay() {
  const router = useRouter();
  const { quotaData, isLoading } = useQuotaData();

  if (isLoading) {
    return <div className="animate-pulse h-8 w-20 bg-muted rounded" />;
  }

  if (!quotaData) return null;

  const { monthly_quota_remaining, alacarte_balance, total_available } = quotaData;

  // Determine status color
  const getStatusColor = () => {
    if (total_available === 0) return "text-destructive";
    if (total_available < 10) return "text-orange-500";
    if (monthly_quota_remaining < 10 && alacarte_balance > 0) return "text-blue-500";
    return "text-muted-foreground";
  };

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            variant="ghost"
            size="sm"
            className="gap-2"
            onClick={() => router.push("/settings/usage")}
          >
            <Timer className={`h-4 w-4 ${getStatusColor()}`} />
            <span className={`font-medium ${getStatusColor()}`}>
              {total_available} min
            </span>
          </Button>
        </TooltipTrigger>
        <TooltipContent className="max-w-xs">
          <div className="space-y-2 text-sm">
            <div className="flex justify-between gap-4">
              <span className="text-muted-foreground">Monthly:</span>
              <span className="font-medium">{monthly_quota_remaining} min</span>
            </div>
            {alacarte_balance > 0 && (
              <div className="flex justify-between gap-4">
                <span className="text-muted-foreground">A la carte:</span>
                <span className="font-medium">{alacarte_balance} min</span>
              </div>
            )}
            <div className="border-t pt-2 flex justify-between gap-4">
              <span className="font-semibold">Total Available:</span>
              <span className="font-semibold">{total_available} min</span>
            </div>
            <p className="text-xs text-muted-foreground mt-2">
              Click to view usage details
            </p>
          </div>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
