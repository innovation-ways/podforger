/**
 * Schedules API Client
 *
 * Provides type-safe API functions for podcast and admin schedule management.
 *
 * Contract: api-contracts/v1/schedules-api.yaml
 * Generated Types: @/types/api/schedules.generated
 *
 * DD-F060: Enhanced with pause tracking, failure info, and timezone.
 */

import { apiClient } from './client';
import { PODCAST_SCHEDULE_ENDPOINTS, ADMIN_SCHEDULE_ENDPOINTS, USER_SCHEDULE_ENDPOINTS } from './endpoints';
import type { components } from '../../src/types/api/schedules.generated';
import type {
  PodcastScheduleEnhanced,
  AdminScheduleEnhanced,
  PauseReason,
} from '../../src/types/api/schedules-enhanced';

// Export base types for easy access
export type PodcastScheduleCreateRequest = components['schemas']['PodcastScheduleCreateRequest'];
export type PodcastScheduleUpdateRequest = components['schemas']['PodcastScheduleUpdateRequest'];
export type PodcastScheduleResponse = components['schemas']['PodcastScheduleResponse'];
export type AdminScheduleCreateRequest = components['schemas']['AdminScheduleCreateRequest'];
export type AdminScheduleUpdateRequest = components['schemas']['AdminScheduleUpdateRequest'];
export type AdminScheduleResponse = components['schemas']['AdminScheduleResponse'];
export type ErrorResponse = components['schemas']['ErrorResponse'];

// Re-export enhanced types
export type { PodcastScheduleEnhanced, AdminScheduleEnhanced, PauseReason };

/**
 * Transform snake_case API response to camelCase PodcastScheduleEnhanced
 */
function transformPodcastSchedule(data: Record<string, unknown>): PodcastScheduleEnhanced {
  return {
    scheduleId: data.schedule_id as number,
    podcastId: data.podcast_id as number,
    taskType: data.task_type as 'episode_generation',
    cronExpression: data.cron_expression as string,
    description: data.description as string | null,
    isActive: data.is_active as boolean,
    nextRun: data.next_run as string | null,
    lastRun: data.last_run as string | null,
    runCount: data.run_count as number,
    createdAt: (data.created_at || data.created_date) as string,
    pauseReason: data.pause_reason as PauseReason | null,
    lastErrorMessage: data.last_error_message as string | null,
    consecutiveFailures: (data.consecutive_failures as number) || 0,
    userTimezone: data.user_timezone as string | null,
  };
}

/**
 * Transform snake_case API response to camelCase AdminScheduleEnhanced
 */
function transformAdminSchedule(data: Record<string, unknown>): AdminScheduleEnhanced {
  return {
    scheduleId: data.schedule_id as number,
    taskType: data.task_type as AdminScheduleEnhanced['taskType'],
    payloadTemplate: data.payload_template as Record<string, unknown>,
    cronExpression: data.cron_expression as string,
    description: data.description as string | null,
    isActive: data.is_active as boolean,
    nextRun: data.next_run as string | null,
    lastRun: data.last_run as string | null,
    runCount: data.run_count as number,
    lastTaskId: data.last_task_id as number | null,
    createdAt: (data.created_at || data.created_date) as string,
    pauseReason: data.pause_reason as PauseReason | null,
    lastErrorMessage: data.last_error_message as string | null,
    consecutiveFailures: (data.consecutive_failures as number) || 0,
    userTimezone: data.user_timezone as string | null,
  };
}

// ============================================================================
// Podcast Schedule Functions (User-level)
// ============================================================================

/**
 * Podcast-level episode scheduling API
 *
 * Allows users to schedule automatic episode generation for their podcasts.
 * DD-F060: Returns enhanced types with pause tracking and failure info.
 */
export const podcastSchedules = {
  /**
   * List all schedules for a podcast
   *
   * @param podcastId - Podcast ID
   * @returns Array of podcast schedules with DD-F060 enhancements
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't own the podcast
   * @throws 404 if podcast not found
   */
  list: async (podcastId: number): Promise<PodcastScheduleEnhanced[]> => {
    const response = await apiClient<Record<string, unknown>[]>(
      PODCAST_SCHEDULE_ENDPOINTS.LIST(podcastId),
      { method: 'GET' }
    );
    return response.map(transformPodcastSchedule);
  },

  /**
   * Create a new podcast schedule
   *
   * @param podcastId - Podcast ID
   * @param data - Schedule creation data
   * @returns Created schedule with DD-F060 enhancements
   * @throws 400 if cron expression is invalid
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't own the podcast
   * @throws 404 if podcast not found
   */
  create: async (
    podcastId: number,
    data: PodcastScheduleCreateRequest
  ): Promise<PodcastScheduleEnhanced> => {
    // Convert camelCase to snake_case for backend compatibility
    const snakeCaseData: Record<string, unknown> = {
      cron_expression: data.cronExpression,
      is_active: data.isActive,
    };
    if (data.description !== undefined) {
      snakeCaseData.description = data.description;
    }

    const bodyStr = JSON.stringify(snakeCaseData);
    console.error('[schedules.create] Input data:', JSON.stringify(data));
    console.error('[schedules.create] Snake case data:', bodyStr);

    const response = await apiClient<Record<string, unknown>>(
      PODCAST_SCHEDULE_ENDPOINTS.CREATE(podcastId),
      {
        method: 'POST',
        body: bodyStr,
      }
    );
    return transformPodcastSchedule(response);
  },

  /**
   * Get schedule details
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @returns Schedule details with DD-F060 enhancements
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   */
  get: async (
    podcastId: number,
    scheduleId: number
  ): Promise<PodcastScheduleEnhanced> => {
    const response = await apiClient<Record<string, unknown>>(
      PODCAST_SCHEDULE_ENDPOINTS.DETAIL(podcastId, scheduleId),
      { method: 'GET' }
    );
    return transformPodcastSchedule(response);
  },

  /**
   * Update a podcast schedule
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @param data - Schedule update data
   * @returns Updated schedule with DD-F060 enhancements
   * @throws 400 if cron expression is invalid
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   */
  update: async (
    podcastId: number,
    scheduleId: number,
    data: PodcastScheduleUpdateRequest
  ): Promise<PodcastScheduleEnhanced> => {
    // Convert camelCase to snake_case for backend compatibility
    const snakeCaseData: Record<string, unknown> = {};
    if (data.cronExpression !== undefined) {
      snakeCaseData.cron_expression = data.cronExpression;
    }
    if (data.description !== undefined) {
      snakeCaseData.description = data.description;
    }

    const response = await apiClient<Record<string, unknown>>(
      PODCAST_SCHEDULE_ENDPOINTS.UPDATE(podcastId, scheduleId),
      {
        method: 'PATCH',
        body: JSON.stringify(snakeCaseData),
      }
    );
    return transformPodcastSchedule(response);
  },

  /**
   * Delete a podcast schedule
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   */
  delete: async (podcastId: number, scheduleId: number): Promise<void> => {
    return apiClient<void>(
      PODCAST_SCHEDULE_ENDPOINTS.DELETE(podcastId, scheduleId),
      { method: 'DELETE' }
    );
  },

  /**
   * Activate a podcast schedule
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @returns Updated schedule with isActive=true
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   */
  activate: async (
    podcastId: number,
    scheduleId: number
  ): Promise<PodcastScheduleEnhanced> => {
    const response = await apiClient<Record<string, unknown>>(
      PODCAST_SCHEDULE_ENDPOINTS.ACTIVATE(podcastId, scheduleId),
      { method: 'POST' }
    );
    return transformPodcastSchedule(response);
  },

  /**
   * Deactivate a podcast schedule
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @returns Updated schedule with isActive=false
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   */
  deactivate: async (
    podcastId: number,
    scheduleId: number
  ): Promise<PodcastScheduleEnhanced> => {
    const response = await apiClient<Record<string, unknown>>(
      PODCAST_SCHEDULE_ENDPOINTS.DEACTIVATE(podcastId, scheduleId),
      { method: 'POST' }
    );
    return transformPodcastSchedule(response);
  },

  /**
   * Trigger a schedule to run immediately (Generate Now)
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @returns Success response with task ID
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   * @throws 429 if triggered too recently (rate limit: 1 per minute)
   */
  trigger: async (
    podcastId: number,
    scheduleId: number
  ): Promise<{ success: boolean; message: string; task_id: number }> => {
    return apiClient<{ success: boolean; message: string; task_id: number }>(
      PODCAST_SCHEDULE_ENDPOINTS.TRIGGER(podcastId, scheduleId),
      { method: 'POST' }
    );
  },

  /**
   * Resume a paused schedule with full state reset (DD-F060)
   *
   * Unlike activate, this endpoint also clears:
   * - pause_reason
   * - last_error_message
   * - consecutive_failures (reset to 0)
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @returns Updated schedule with cleared pause state
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   */
  resume: async (
    podcastId: number,
    scheduleId: number
  ): Promise<PodcastScheduleEnhanced> => {
    const response = await apiClient<Record<string, unknown>>(
      PODCAST_SCHEDULE_ENDPOINTS.RESUME(podcastId, scheduleId),
      { method: 'POST' }
    );
    return transformPodcastSchedule(response);
  },
};

// ============================================================================
// Admin Schedule Functions (System-level)
// ============================================================================

/**
 * Admin-level system scheduling API
 *
 * Allows admins to schedule system tasks like RSS fetching, article classification,
 * and episode generation.
 */
export const adminSchedules = {
  /**
   * List all system schedules
   *
   * @param params - Optional query parameters
   * @param params.taskType - Filter by task type
   * @param params.activeOnly - Show only active schedules
   * @returns Array of admin schedules
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   */
  list: async (params?: {
    taskType?: 'episode_generation' | 'rss_fetch_single' | 'rss_fetch_all' | 'classify_articles';
    activeOnly?: boolean;
  }): Promise<AdminScheduleResponse[]> => {
    const searchParams = new URLSearchParams();
    if (params?.taskType) {
      searchParams.append('taskType', params.taskType);
    }
    if (params?.activeOnly !== undefined) {
      searchParams.append('activeOnly', params.activeOnly.toString());
    }
    const queryString = searchParams.toString();
    const endpoint = queryString
      ? `${ADMIN_SCHEDULE_ENDPOINTS.LIST}?${queryString}`
      : ADMIN_SCHEDULE_ENDPOINTS.LIST;

    return apiClient<AdminScheduleResponse[]>(endpoint, { method: 'GET' });
  },

  /**
   * Create a new system schedule
   *
   * @param data - Schedule creation data with task type and payload template
   * @returns Created schedule
   * @throws 400 if task type or cron expression is invalid
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   */
  create: async (data: AdminScheduleCreateRequest): Promise<AdminScheduleResponse> => {
    return apiClient<AdminScheduleResponse>(ADMIN_SCHEDULE_ENDPOINTS.CREATE, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  /**
   * Get system schedule details
   *
   * @param scheduleId - Schedule ID
   * @returns Schedule details
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   * @throws 404 if schedule not found
   */
  get: async (scheduleId: number): Promise<AdminScheduleResponse> => {
    return apiClient<AdminScheduleResponse>(
      ADMIN_SCHEDULE_ENDPOINTS.DETAIL(scheduleId),
      { method: 'GET' }
    );
  },

  /**
   * Update a system schedule
   *
   * @param scheduleId - Schedule ID
   * @param data - Schedule update data
   * @returns Updated schedule
   * @throws 400 if cron expression is invalid
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   * @throws 404 if schedule not found
   */
  update: async (
    scheduleId: number,
    data: AdminScheduleUpdateRequest
  ): Promise<AdminScheduleResponse> => {
    return apiClient<AdminScheduleResponse>(
      ADMIN_SCHEDULE_ENDPOINTS.UPDATE(scheduleId),
      {
        method: 'PATCH',
        body: JSON.stringify(data),
      }
    );
  },

  /**
   * Delete a system schedule
   *
   * @param scheduleId - Schedule ID
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   * @throws 404 if schedule not found
   */
  delete: async (scheduleId: number): Promise<void> => {
    return apiClient<void>(ADMIN_SCHEDULE_ENDPOINTS.DELETE(scheduleId), {
      method: 'DELETE',
    });
  },

  /**
   * Activate a system schedule
   *
   * @param scheduleId - Schedule ID
   * @returns Updated schedule with isActive=true
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   * @throws 404 if schedule not found
   */
  activate: async (scheduleId: number): Promise<AdminScheduleResponse> => {
    return apiClient<AdminScheduleResponse>(
      ADMIN_SCHEDULE_ENDPOINTS.ACTIVATE(scheduleId),
      { method: 'POST' }
    );
  },

  /**
   * Deactivate a system schedule
   *
   * @param scheduleId - Schedule ID
   * @returns Updated schedule with isActive=false
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't have admin role
   * @throws 404 if schedule not found
   */
  deactivate: async (scheduleId: number): Promise<AdminScheduleResponse> => {
    return apiClient<AdminScheduleResponse>(
      ADMIN_SCHEDULE_ENDPOINTS.DEACTIVATE(scheduleId),
      { method: 'POST' }
    );
  },
};

// ============================================================================
// User Schedule Functions (Centralized DD-F060)
// ============================================================================

/**
 * User schedule with associated podcast info (DD-F060)
 */
export interface UserScheduleWithPodcast {
  scheduleId: number;
  taskType: 'episode_generation';
  cronExpression: string;
  description: string | null;
  isActive: boolean;
  nextRun: string | null;
  lastRun: string | null;
  runCount: number;
  createdAt: string;
  pauseReason: PauseReason | null;
  lastErrorMessage: string | null;
  consecutiveFailures: number;
  userTimezone: string | null;
  podcastId: number;
  podcastTitle: string;
  podcastCoverUrl: string | null;
}

/**
 * Transform snake_case API response to camelCase UserScheduleWithPodcast
 */
function transformUserSchedule(data: Record<string, unknown>): UserScheduleWithPodcast {
  return {
    scheduleId: data.schedule_id as number,
    taskType: data.task_type as 'episode_generation',
    cronExpression: data.cron_expression as string,
    description: data.description as string | null,
    isActive: data.is_active as boolean,
    nextRun: data.next_run as string | null,
    lastRun: data.last_run as string | null,
    runCount: data.run_count as number,
    createdAt: (data.created_at || data.created_date) as string,
    pauseReason: data.pause_reason as PauseReason | null,
    lastErrorMessage: data.last_error_message as string | null,
    consecutiveFailures: (data.consecutive_failures as number) || 0,
    userTimezone: data.user_timezone as string | null,
    podcastId: data.podcast_id as number,
    podcastTitle: data.podcast_title as string,
    podcastCoverUrl: data.podcast_cover_url as string | null,
  };
}

/**
 * Centralized user schedule API (DD-F060)
 *
 * Provides a single endpoint to fetch all schedules across all user's podcasts,
 * eliminating the N+1 query pattern.
 */
export const userSchedules = {
  /**
   * List all schedules across all user's podcasts in a single API call
   *
   * This eliminates N+1 query pattern where frontend would need to:
   * 1. Fetch all podcasts
   * 2. For each podcast, fetch schedules
   *
   * Instead, this returns all schedules with their associated podcast info
   * in one efficient query.
   *
   * @returns All user's schedules with associated podcast info
   * @throws 401 if not authenticated
   */
  list: async (): Promise<{ schedules: UserScheduleWithPodcast[]; total: number }> => {
    const response = await apiClient<{
      schedules: Record<string, unknown>[];
      total: number;
    }>(USER_SCHEDULE_ENDPOINTS.LIST, { method: 'GET' });

    return {
      schedules: response.schedules.map(transformUserSchedule),
      total: response.total,
    };
  },
};
