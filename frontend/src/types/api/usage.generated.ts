/**
 * F094: Usage History API Types
 * Generated from backend Pydantic schemas
 */

// ============================================================================
// Event Types
// ============================================================================

/**
 * Metadata associated with usage events
 * Contains contextual information based on event type
 */
export interface UsageEventMetadata {
  episode_id?: number;
  episode_title?: string;
  package_name?: string;
  invoice_id?: number;
  tier?: string;
}

/**
 * Type of usage event
 */
export type UsageEventType =
  | 'monthly_quota'
  | 'purchase'
  | 'consumption'
  | 'expired'
  | 'manual_grant';

/**
 * Single usage history event
 * Note: API returns camelCase (Pydantic to_camel alias generator)
 */
export interface UsageHistoryEvent {
  id: number;
  type: UsageEventType;
  minutes: number;
  balanceAfter: number;
  description: string;
  createdAt: string;
  metadata?: UsageEventMetadata;
}

// ============================================================================
// Summary Types
// ============================================================================

/**
 * Summary of this month's usage activity
 * Note: API returns camelCase (Pydantic to_camel alias generator)
 */
export interface ThisMonthSummary {
  episodesGenerated: number;
  minutesUsed: number;
}

/**
 * Info about soonest expiring minutes
 * Note: API returns camelCase (Pydantic to_camel alias generator)
 */
export interface ExpiringSoonSummary {
  minutes: number;
  packageName: string;
  daysUntilExpiry: number;
  expiresAt: string;
}

/**
 * Usage summary section data
 * Note: API returns camelCase (Pydantic to_camel alias generator)
 */
export interface UsageSummary {
  thisMonth: ThisMonthSummary;
  expiringSoon?: ExpiringSoonSummary;
}

// ============================================================================
// Response Types
// ============================================================================

/**
 * Pagination info for infinite scroll
 * Note: API returns camelCase (Pydantic to_camel alias generator)
 */
export interface UsagePagination {
  hasMore: boolean;
  nextCursor?: string;
}

/**
 * Response for GET /api/v1/usage/history
 */
export interface UsageHistoryResponse {
  events: UsageHistoryEvent[];
  summary: UsageSummary;
  pagination: UsagePagination;
}

// ============================================================================
// Request Types
// ============================================================================

/**
 * Query parameters for usage history endpoint
 */
export interface UsageHistoryParams {
  types?: UsageEventType[];
  from_date?: string;
  to_date?: string;
  cursor?: string;
  limit?: number;
}
