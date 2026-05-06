/**
 * Notifications API Client (DD-F060)
 *
 * Provides type-safe API functions for user notification management.
 */

import { apiClient } from './client';
import { NOTIFICATION_ENDPOINTS, SCHEDULE_HISTORY_ENDPOINTS } from './endpoints';
import type {
  NotificationListResponse,
  NotificationCountResponse,
  NotificationMarkReadResponse,
  NotificationMarkAllReadResponse,
  NotificationDeleteResponse,
  NotificationQueryParams,
  ScheduleRunHistoryListResponse,
  ScheduleStatsResponse,
  ScheduleHistoryQueryParams,
} from '../../src/types/api/notifications.generated';

// Re-export types for convenience
export type {
  NotificationRead,
  NotificationListResponse,
  NotificationCountResponse,
  NotificationMarkReadResponse,
  NotificationMarkAllReadResponse,
  NotificationDeleteResponse,
  NotificationQueryParams,
  ScheduleRunHistoryRead,
  ScheduleRunHistoryListResponse,
  ScheduleStatsResponse,
  ScheduleHistoryQueryParams,
  RunStatus,
  NotificationType,
} from '../../src/types/api/notifications.generated';

// ============================================================================
// Notification API Functions
// ============================================================================

/**
 * User notification API
 */
export const notificationsApi = {
  /**
   * List notifications for current user
   *
   * @param params - Query parameters
   * @returns Paginated notification list
   */
  list: async (params?: NotificationQueryParams): Promise<NotificationListResponse> => {
    const searchParams = new URLSearchParams();
    if (params?.unread_only) {
      searchParams.append('unread_only', 'true');
    }
    if (params?.limit !== undefined) {
      searchParams.append('limit', params.limit.toString());
    }
    if (params?.offset !== undefined) {
      searchParams.append('offset', params.offset.toString());
    }
    const queryString = searchParams.toString();
    const endpoint = queryString
      ? `${NOTIFICATION_ENDPOINTS.LIST}?${queryString}`
      : NOTIFICATION_ENDPOINTS.LIST;

    return apiClient<NotificationListResponse>(endpoint, { method: 'GET' });
  },

  /**
   * Get unread notification count
   *
   * @returns Unread count
   */
  getUnreadCount: async (): Promise<NotificationCountResponse> => {
    return apiClient<NotificationCountResponse>(NOTIFICATION_ENDPOINTS.UNREAD_COUNT, {
      method: 'GET',
    });
  },

  /**
   * Mark a notification as read
   *
   * @param notificationId - Notification ID
   * @returns Success response
   */
  markAsRead: async (notificationId: number): Promise<NotificationMarkReadResponse> => {
    return apiClient<NotificationMarkReadResponse>(
      NOTIFICATION_ENDPOINTS.MARK_READ(notificationId),
      { method: 'PATCH' }
    );
  },

  /**
   * Mark all notifications as read
   *
   * @returns Count of marked notifications
   */
  markAllAsRead: async (): Promise<NotificationMarkAllReadResponse> => {
    return apiClient<NotificationMarkAllReadResponse>(NOTIFICATION_ENDPOINTS.MARK_ALL_READ, {
      method: 'POST',
    });
  },

  /**
   * Delete a notification
   *
   * @param notificationId - Notification ID
   * @returns Success response
   */
  delete: async (notificationId: number): Promise<NotificationDeleteResponse> => {
    return apiClient<NotificationDeleteResponse>(
      NOTIFICATION_ENDPOINTS.DELETE(notificationId),
      { method: 'DELETE' }
    );
  },
};

// ============================================================================
// Schedule Run History API Functions
// ============================================================================

/**
 * Schedule run history API
 */
export const scheduleHistoryApi = {
  /**
   * List run history for a schedule
   *
   * @param scheduleId - Schedule ID
   * @param params - Query parameters
   * @returns Paginated run history list
   */
  list: async (
    scheduleId: number,
    params?: ScheduleHistoryQueryParams
  ): Promise<ScheduleRunHistoryListResponse> => {
    const searchParams = new URLSearchParams();
    if (params?.status) {
      searchParams.append('status', params.status);
    }
    if (params?.days !== undefined) {
      searchParams.append('days', params.days.toString());
    }
    if (params?.limit !== undefined) {
      searchParams.append('limit', params.limit.toString());
    }
    if (params?.offset !== undefined) {
      searchParams.append('offset', params.offset.toString());
    }
    const queryString = searchParams.toString();
    const endpoint = queryString
      ? `${SCHEDULE_HISTORY_ENDPOINTS.LIST(scheduleId)}?${queryString}`
      : SCHEDULE_HISTORY_ENDPOINTS.LIST(scheduleId);

    return apiClient<ScheduleRunHistoryListResponse>(endpoint, { method: 'GET' });
  },

  /**
   * Get run statistics for a schedule
   *
   * @param scheduleId - Schedule ID
   * @param days - Number of days to analyze (default 30)
   * @returns Schedule statistics
   */
  getStats: async (scheduleId: number, days?: number): Promise<ScheduleStatsResponse> => {
    const searchParams = new URLSearchParams();
    if (days !== undefined) {
      searchParams.append('days', days.toString());
    }
    const queryString = searchParams.toString();
    const endpoint = queryString
      ? `${SCHEDULE_HISTORY_ENDPOINTS.STATS(scheduleId)}?${queryString}`
      : SCHEDULE_HISTORY_ENDPOINTS.STATS(scheduleId);

    return apiClient<ScheduleStatsResponse>(endpoint, { method: 'GET' });
  },
};
