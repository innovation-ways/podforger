// Auto-generated from backend OpenAPI schema
// DO NOT EDIT MANUALLY - Regenerate when backend schemas change
// NOTE: Backend uses camelCase aliases (alias_generator=to_camel)

export interface TierFeatures {
  canPublishPublicly: boolean;
  hasAnalytics: boolean;
  hasYoutubeIntegration: boolean;
  hasRssFeeds: boolean;
}

export interface TierDetails {
  tierName: string;
  displayName: string;
  description: string | null;
  monthlyMinutesQuota: number;
  maxPodcasts: number | null;
  maxEpisodeDurationMinutes: number;
  retentionDays: number;
  features: TierFeatures;
}

export interface TierComparisonResponse {
  tiers: TierDetails[];
}

export interface PodcastQuota {
  current: number;
  max: number | null;
}

export interface MonthlyMinutesQuota {
  used: number;
  quota: number;
  remaining: number;
  percentageUsed: number;
}

export interface BillingPeriod {
  start: string;
  end: string;
}

export interface UserTierResponse {
  tier: string;
  tierDisplayName: string;
  podcasts: PodcastQuota;
  monthlyMinutes: MonthlyMinutesQuota;
  alacarteMinutes: number;
  billingPeriod: BillingPeriod;
  billingInterval: 'month' | 'year';  // F082: billing interval from subscription
  features: TierFeatures;
}

export interface AffectedPodcast {
  id: number;
  name: string;
  createdAt: string;
  isPublic: boolean;
  willBeReadonly: boolean;
  willBeUnpublished: boolean;
}

export interface DowngradePreviewResponse {
  currentTier: string;
  targetTier: string;
  affectedPodcasts: AffectedPodcast[];
  totalAffected: number;
}
