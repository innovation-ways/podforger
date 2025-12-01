"use client";

import { useState } from "react";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { AlertTriangle } from "lucide-react";
import { useRouter } from "next/navigation";
import { useDowngradePreview } from "@/hooks/useTierData";
import { apiClient } from "@/lib/api/client";
import { Skeleton } from "@/components/ui/skeleton";
import { useProTier, useFreeTier } from "@/lib/hooks/usePricing";
import { formatMinutes } from "@/lib/utils/pricing";

interface DowngradeDialogProps {
  /**
   * Whether dialog is open
   */
  isOpen: boolean;

  /**
   * Callback when dialog closes
   */
  onClose: () => void;
}

/**
 * Confirmation dialog showing downgrade consequences
 *
 * Previews affected podcasts and feature loss before canceling subscription
 * Shows read-only and unpublish impacts
 *
 * @example
 * const [isOpen, setIsOpen] = useState(false);
 *
 * <Button onClick={() => setIsOpen(true)}>
 *   Cancel Subscription
 * </Button>
 *
 * <DowngradeDialog
 *   isOpen={isOpen}
 *   onClose={() => setIsOpen(false)}
 * />
 */
export function DowngradeDialog({ isOpen, onClose }: DowngradeDialogProps) {
  const router = useRouter();
  const [isConfirming, setIsConfirming] = useState(false);
  const { tier: proTier } = useProTier();
  const { tier: freeTier } = useFreeTier();

  // Fetch downgrade preview when dialog opens
  const { preview, isLoading } = useDowngradePreview("free", isOpen);

  const handleConfirm = async () => {
    setIsConfirming(true);

    try {
      // Cancel subscription via billing API
      await apiClient("/billing/cancel-subscription", {
        method: "POST",
      });

      onClose();
      router.push("/settings/billing?canceled=true");
    } catch (error) {
      console.error("Failed to cancel subscription:", error);
      alert("Failed to cancel subscription. Please try again.");
    } finally {
      setIsConfirming(false);
    }
  };

  const affectedCount = preview?.totalAffected || 0;
  const affectedPodcasts = preview?.affectedPodcasts || [];
  const unpublishCount = affectedPodcasts.filter(
    (p) => p.willBeUnpublished
  ).length;

  return (
    <AlertDialog open={isOpen} onOpenChange={onClose}>
      <AlertDialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
        <AlertDialogHeader>
          <AlertDialogTitle>Confirm Downgrade to Free Tier</AlertDialogTitle>
          <AlertDialogDescription>
            Are you sure you want to cancel your Pro subscription? This will
            have the following effects:
          </AlertDialogDescription>
        </AlertDialogHeader>

        <div className="space-y-4">
          {/* Warning Alert */}
          {affectedCount > 0 && (
            <Alert variant="destructive">
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>
                <strong>
                  {affectedCount} podcast{affectedCount > 1 ? "s" : ""}
                </strong>{" "}
                will be affected:
                <ul className="mt-2 space-y-1 text-sm">
                  <li>
                    • Marked as <strong>read-only</strong> (you can't edit or
                    add episodes)
                  </li>
                  {unpublishCount > 0 && (
                    <li>
                      • <strong>{unpublishCount} public podcast{unpublishCount > 1 ? "s" : ""}</strong> will be unpublished
                    </li>
                  )}
                  <li>• Episodes remain playable</li>
                </ul>
              </AlertDescription>
            </Alert>
          )}

          {/* Affected Podcasts List */}
          {isLoading ? (
            <div className="animate-pulse space-y-2">
              {[1, 2].map((i) => (
                <Skeleton key={i} className="h-12 w-full" />
              ))}
            </div>
          ) : affectedCount > 0 ? (
            <div className="border rounded-lg p-4 max-h-60 overflow-y-auto">
              <p className="font-semibold mb-3">Affected Podcasts:</p>
              <ul className="space-y-2">
                {affectedPodcasts.map((podcast) => (
                  <li
                    key={podcast.id}
                    className="flex items-center justify-between py-2 border-b last:border-0"
                  >
                    <span className="font-medium">{podcast.name}</span>
                    <div className="flex gap-2">
                      <Badge variant="outline">Read-Only</Badge>
                      {podcast.willBeUnpublished && (
                        <Badge variant="destructive">Will Unpublish</Badge>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          ) : (
            <Alert>
              <AlertDescription>
                You have 3 or fewer podcasts, so no podcasts will be affected
                by the downgrade.
              </AlertDescription>
            </Alert>
          )}

          {/* Feature Loss */}
          <div className="border rounded-lg p-4">
            <p className="font-semibold mb-2">You will lose access to:</p>
            <ul className="space-y-1 text-sm text-muted-foreground">
              <li>• Public Publishing</li>
              <li>• Advanced Analytics</li>
              <li>• YouTube Integration</li>
              <li>• RSS Feed Generation</li>
              <li>• {proTier ? formatMinutes(proTier.monthlyMinutesQuota) : '240 minutes'}/month quota (reduced to {freeTier ? formatMinutes(freeTier.monthlyMinutesQuota) : '30 minutes'})</li>
              <li>• Unlimited podcasts (reduced to 3 max)</li>
            </ul>
          </div>
        </div>

        <AlertDialogFooter>
          <AlertDialogCancel disabled={isConfirming}>
            Keep Pro
          </AlertDialogCancel>
          <AlertDialogAction
            onClick={handleConfirm}
            disabled={isConfirming}
            className="bg-destructive hover:bg-destructive/90"
          >
            {isConfirming ? "Canceling..." : "Confirm Downgrade"}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
