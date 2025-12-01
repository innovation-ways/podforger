"use client";

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Check, Sparkles, Loader2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useUpgradeModalStore } from "@/lib/stores/upgradeModalStore";
import { useProTier } from "@/lib/hooks/usePricing";
import { formatPrice, formatMinutes, formatEpisodeDuration } from "@/lib/utils/pricing";

/**
 * Feature-specific benefits for contextual upgrade messaging
 */
const featureBenefits = {
  canPublishPublicly: [
    "Share podcasts with public links",
    "Embed player on your website",
    "Track public engagement metrics",
  ],
  hasAnalytics: [
    "Track listener demographics",
    "Monitor episode performance",
    "Export analytics reports",
  ],
  hasYoutubeIntegration: [
    "Auto-upload to YouTube",
    "Custom thumbnail generation",
    "Cross-platform distribution",
  ],
  hasRssFeeds: [
    "Distribute to Apple Podcasts",
    "Publish to Spotify",
    "Auto-sync new episodes",
  ],
};

/**
 * Upgrade modal with contextual messaging
 *
 * Shows feature-specific benefits and Pro plan details from the API
 * Triggered from LockedFeature components or quota warnings
 *
 * @example
 * // Place in app layout to show globally
 * <UpgradeModal />
 *
 * // Trigger from code
 * const { openUpgradeModal } = useUpgradeModal();
 * openUpgradeModal('hasAnalytics');
 */
export function UpgradeModal() {
  const router = useRouter();
  const { isOpen, feature, close } = useUpgradeModalStore();
  const { tier: proTier, isLoading } = useProTier();

  const benefits = feature ? featureBenefits[feature] : [];

  const handleUpgrade = () => {
    close();
    router.push("/settings/billing?upgrade=pro");
  };

  return (
    <Dialog open={isOpen} onOpenChange={close}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <div className="flex items-center gap-2 mb-2">
            <Sparkles className="h-6 w-6 text-primary" />
            <DialogTitle>Upgrade to Pro</DialogTitle>
          </div>
          <DialogDescription>
            Unlock this premium feature and more with Pro
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Feature Benefits */}
          {benefits.length > 0 && (
            <div>
              <p className="font-semibold mb-3">What you'll get:</p>
              <ul className="space-y-2">
                {benefits.map((benefit, index) => (
                  <li key={index} className="flex items-start gap-2">
                    <Check className="h-5 w-5 text-primary shrink-0 mt-0.5" />
                    <span>{benefit}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Pro Benefits - Dynamic from API */}
          <div className="border-t pt-4">
            <p className="font-semibold mb-3">Pro includes:</p>
            {isLoading ? (
              <div className="flex items-center justify-center py-4">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
              </div>
            ) : proTier ? (
              <ul className="space-y-2 text-sm text-muted-foreground">
                <li className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-primary" />
                  {formatMinutes(proTier.monthlyMinutesQuota)} of audio per month
                </li>
                <li className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-primary" />
                  {proTier.maxPodcasts === null ? 'Unlimited podcasts' : `${proTier.maxPodcasts} podcasts`}
                </li>
                <li className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-primary" />
                  {formatEpisodeDuration(proTier.maxEpisodeDurationMinutes)}
                </li>
                <li className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-primary" />
                  All premium features
                </li>
              </ul>
            ) : (
              // Fallback to static values if API fails
              <ul className="space-y-2 text-sm text-muted-foreground">
                <li className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-primary" />
                  240 minutes of audio per month
                </li>
                <li className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-primary" />
                  Unlimited podcasts
                </li>
                <li className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-primary" />
                  60-minute episodes
                </li>
                <li className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-primary" />
                  All premium features
                </li>
              </ul>
            )}
          </div>

          {/* Pricing - Dynamic from API */}
          <div className="bg-primary/10 rounded-lg p-4 text-center">
            <p className="text-sm text-muted-foreground mb-1">Only</p>
            {isLoading ? (
              <div className="h-9 flex items-center justify-center">
                <Loader2 className="h-5 w-5 animate-spin" />
              </div>
            ) : (
              <p className="text-3xl font-bold" data-testid="upgrade-modal-price">
                {formatPrice(proTier?.pricing?.priceCents)}
                {proTier?.pricing?.priceCents ? (
                  <span className="text-lg">/mo</span>
                ) : null}
              </p>
            )}
            <p className="text-sm text-muted-foreground mt-1">Cancel anytime</p>
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={close}>
            Maybe Later
          </Button>
          <Button onClick={handleUpgrade}>Upgrade to Pro</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
