"use client";

import { Lock } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useUpgradeModal } from "@/lib/stores/upgradeModalStore";

interface LockedFeatureProps {
  feature:
    | "can_publish_publicly"
    | "has_analytics"
    | "has_youtube_integration"
    | "has_rss_feeds";
}

/**
 * Feature details for each gated feature
 * Used to display contextual information in the locked state
 */
const featureDetails = {
  can_publish_publicly: {
    title: "Public Publishing",
    description:
      "Share your podcasts publicly with a shareable link and player embed.",
    benefit: "Reach a wider audience and grow your listener base.",
  },
  has_analytics: {
    title: "Advanced Analytics",
    description:
      "Track listens, engagement, and audience demographics over time.",
    benefit: "Understand what content resonates with your audience.",
  },
  has_youtube_integration: {
    title: "YouTube Integration",
    description:
      "Automatically upload your episodes to YouTube with custom thumbnails.",
    benefit: "Expand your reach to the world's largest video platform.",
  },
  has_rss_feeds: {
    title: "RSS Feed Generation",
    description:
      "Generate podcast RSS feeds for distribution to Apple Podcasts, Spotify, and more.",
    benefit: "Get discovered on major podcast platforms.",
  },
};

/**
 * Visual indicator for locked Pro features with upgrade CTA
 *
 * Displays feature information and encourages upgrade to unlock
 *
 * @example
 * <LockedFeature feature="has_analytics" />
 */
export function LockedFeature({ feature }: LockedFeatureProps) {
  const { openUpgradeModal } = useUpgradeModal();
  const details = featureDetails[feature];

  return (
    <Card className="border-2 border-dashed">
      <CardHeader>
        <div className="flex items-center gap-2">
          <Lock className="h-5 w-5 text-muted-foreground" />
          <CardTitle className="text-lg">{details.title}</CardTitle>
        </div>
        <CardDescription>{details.description}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-sm text-muted-foreground">
          <strong>Pro Feature:</strong> {details.benefit}
        </p>
        <Button onClick={() => openUpgradeModal(feature)} className="w-full">
          Upgrade to Pro to Unlock
        </Button>
      </CardContent>
    </Card>
  );
}
