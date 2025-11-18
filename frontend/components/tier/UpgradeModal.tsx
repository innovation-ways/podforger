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
import { Check, Sparkles } from "lucide-react";
import { useRouter } from "next/navigation";
import { useUpgradeModalStore } from "@/lib/stores/upgradeModalStore";

/**
 * Feature-specific benefits for contextual upgrade messaging
 */
const featureBenefits = {
  can_publish_publicly: [
    "Share podcasts with public links",
    "Embed player on your website",
    "Track public engagement metrics",
  ],
  has_analytics: [
    "Track listener demographics",
    "Monitor episode performance",
    "Export analytics reports",
  ],
  has_youtube_integration: [
    "Auto-upload to YouTube",
    "Custom thumbnail generation",
    "Cross-platform distribution",
  ],
  has_rss_feeds: [
    "Distribute to Apple Podcasts",
    "Publish to Spotify",
    "Auto-sync new episodes",
  ],
};

/**
 * Upgrade modal with contextual messaging
 *
 * Shows feature-specific benefits and Pro plan details
 * Triggered from LockedFeature components or quota warnings
 *
 * @example
 * // Place in app layout to show globally
 * <UpgradeModal />
 *
 * // Trigger from code
 * const { openUpgradeModal } = useUpgradeModal();
 * openUpgradeModal('has_analytics');
 */
export function UpgradeModal() {
  const router = useRouter();
  const { isOpen, feature, close } = useUpgradeModalStore();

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

          {/* Pro Benefits */}
          <div className="border-t pt-4">
            <p className="font-semibold mb-3">Pro includes:</p>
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
                60-minute episode duration
              </li>
              <li className="flex items-center gap-2">
                <Check className="h-4 w-4 text-primary" />
                All premium features
              </li>
            </ul>
          </div>

          {/* Pricing */}
          <div className="bg-primary/10 rounded-lg p-4 text-center">
            <p className="text-sm text-muted-foreground mb-1">Only</p>
            <p className="text-3xl font-bold">
              $10<span className="text-lg">/mo</span>
            </p>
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
