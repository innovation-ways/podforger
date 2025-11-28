/**
 * Notification API Types (DD-F060)
 *
 * Types for user notification system APIs.
 */

// ============================================================================
// Notification Types
// ============================================================================

/**
 * Notification type enum
 */
export type NotificationType =
  | 'schedule_paused'      // Schedule auto-paused after failures
  | 'quota_insufficient'   // Episode skipped due to quota
  | 'episode_completed'    // Scheduled episode ready
  | 'episode_failed';      // Episode generation failed

/**
 * User notification record
 */
export interface NotificationRead {
  notification_id: number;
  user_id: number;
  notification_type: NotificationType | string;
  title: string;
  message: string;
  related_entity_type: string | null;
  related_entity_id: number | null;
  is_read: boolean;
  action_url: string | null;
  created_date: string | null;
}

/**
 * Paginated notification list response
 */
export interface NotificationListResponse {
  notifications: NotificationRead[];
  total: number;
  unread_count: number;
  offset: number;
  limit: number;
}

/**
 * Notification count response
 */
export interface NotificationCountResponse {
  unread_count: number;
}

/**
 * Mark as read response
 */
export interface NotificationMarkReadResponse {
  success: boolean;
  message: string;
}

/**
 * Mark all as read response
 */
export interface NotificationMarkAllReadResponse {
  success: boolean;
  marked_count: number;
}

/**
 * Delete notification response
 */
export interface NotificationDeleteResponse {
  success: boolean;
  message: string;
}

/**
 * Notification query parameters
 */
export interface NotificationQueryParams {
  unread_only?: boolean;
  limit?: number;
  offset?: number;
}

// ============================================================================
// Schedule Run History Types
// ============================================================================

/**
 * Run status enum
 */
export type RunStatus =
  | 'running'
  | 'success'
  | 'failed'
  | 'skipped_quota'
  | 'skipped_paused';

/**
 * Schedule run history record
 */
export interface ScheduleRunHistoryRead {
  run_id: number;
  schedule_id: number;
  podcast_id: number | null;
  episode_id: number | null;
  run_status: RunStatus | string;
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number | null;
  error_message: string | null;
  quota_info: Record<string, unknown> | null;
  created_date: string | null;
  podcast_title?: string | null;
}

/**
 * Paginated run history list response
 */
export interface ScheduleRunHistoryListResponse {
  runs: ScheduleRunHistoryRead[];
  total: number;
  offset: number;
  limit: number;
}

/**
 * Schedule statistics response
 */
export interface ScheduleStatsResponse {
  schedule_id: number;
  period_days: number;
  total_runs: number;
  successful_runs: number;
  failed_runs: number;
  skipped_quota: number;
  skipped_paused: number;
  success_rate: number;
  avg_duration_ms: number;
  status_breakdown: Record<string, number>;
}

/**
 * Schedule run history query parameters
 */
export interface ScheduleHistoryQueryParams {
  status?: RunStatus;
  days?: number;
  limit?: number;
  offset?: number;
}
