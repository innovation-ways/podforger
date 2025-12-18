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

// F091: Individual a la carte package details with remaining balance
export interface AlacartePackage {
  usageRecordId: number;
  originalMinutes: number;      // Amount purchased
  remainingMinutes: number;     // After consumption (0 if fully used)
  expiresAt: string | null;
  daysUntilExpiry: number | null;  // NULL if no expiration
  description: string | null;
  purchasedAt: string;
}

// F091: Detailed breakdown of a la carte minutes with per-package tracking
export interface AlacarteBreakdown {
  totalPurchased: number;       // Sum of valid packages with remaining minutes
  totalRemaining: number;       // Sum of remaining across all packages
  packages: AlacartePackage[];  // Individual package details
}

export interface UserTierResponse {
  tier: string;
  tierDisplayName: string;
  podcasts: PodcastQuota;
  monthlyMinutes: MonthlyMinutesQuota;
  alacarteMinutes: number;          // Legacy aggregate balance (kept for backward compatibility)
  alacarteBreakdown: AlacarteBreakdown | null;  // F091: Detailed per-package breakdown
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
