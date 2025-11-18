// Auto-generated from backend OpenAPI schema
// DO NOT EDIT MANUALLY - Regenerate when backend schemas change

export interface TierFeatures {
  can_publish_publicly: boolean;
  has_analytics: boolean;
  has_youtube_integration: boolean;
  has_rss_feeds: boolean;
}

export interface TierDetails {
  tier_name: string;
  display_name: string;
  description: string | null;
  monthly_minutes_quota: number;
  max_podcasts: number | null;
  max_episode_duration_minutes: number;
  retention_days: number;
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
  percentage_used: number;
}

export interface BillingPeriod {
  start: string;
  end: string;
}

export interface UserTierResponse {
  tier: string;
  tier_display_name: string;
  podcasts: PodcastQuota;
  monthly_minutes: MonthlyMinutesQuota;
  alacarte_minutes: number;
  billing_period: BillingPeriod;
  features: TierFeatures;
}

export interface AffectedPodcast {
  id: number;
  name: string;
  created_at: string;
  is_public: boolean;
  will_be_readonly: boolean;
  will_be_unpublished: boolean;
}

export interface DowngradePreviewResponse {
  current_tier: string;
  target_tier: string;
  affected_podcasts: AffectedPodcast[];
  total_affected: number;
}
