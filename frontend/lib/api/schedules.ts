/**
 * Schedules API Client
 *
 * Provides type-safe API functions for podcast and admin schedule management.
 *
 * Contract: api-contracts/v1/schedules-api.yaml
 * Generated Types: @/types/api/schedules.generated
 */

import { apiClient } from './client';
import { PODCAST_SCHEDULE_ENDPOINTS, ADMIN_SCHEDULE_ENDPOINTS } from './endpoints';
import type { components } from '../../src/types/api/schedules.generated';

// Export types for easy access
export type PodcastScheduleCreateRequest = components['schemas']['PodcastScheduleCreateRequest'];
export type PodcastScheduleUpdateRequest = components['schemas']['PodcastScheduleUpdateRequest'];
export type PodcastScheduleResponse = components['schemas']['PodcastScheduleResponse'];
export type AdminScheduleCreateRequest = components['schemas']['AdminScheduleCreateRequest'];
export type AdminScheduleUpdateRequest = components['schemas']['AdminScheduleUpdateRequest'];
export type AdminScheduleResponse = components['schemas']['AdminScheduleResponse'];
export type ErrorResponse = components['schemas']['ErrorResponse'];

// ============================================================================
// Podcast Schedule Functions (User-level)
// ============================================================================

/**
 * Podcast-level episode scheduling API
 *
 * Allows users to schedule automatic episode generation for their podcasts.
 */
export const podcastSchedules = {
  /**
   * List all schedules for a podcast
   *
   * @param podcastId - Podcast ID
   * @returns Array of podcast schedules
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't own the podcast
   * @throws 404 if podcast not found
   */
  list: async (podcastId: number): Promise<PodcastScheduleResponse[]> => {
    return apiClient<PodcastScheduleResponse[]>(
      PODCAST_SCHEDULE_ENDPOINTS.LIST(podcastId),
      { method: 'GET' }
    );
  },

  /**
   * Create a new podcast schedule
   *
   * @param podcastId - Podcast ID
   * @param data - Schedule creation data
   * @returns Created schedule
   * @throws 400 if cron expression is invalid
   * @throws 401 if not authenticated
   * @throws 403 if user doesn't own the podcast
   * @throws 404 if podcast not found
   */
  create: async (
    podcastId: number,
    data: PodcastScheduleCreateRequest
  ): Promise<PodcastScheduleResponse> => {
    return apiClient<PodcastScheduleResponse>(
      PODCAST_SCHEDULE_ENDPOINTS.CREATE(podcastId),
      {
        method: 'POST',
        body: JSON.stringify(data),
      }
    );
  },

  /**
   * Get schedule details
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @returns Schedule details
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   */
  get: async (
    podcastId: number,
    scheduleId: number
  ): Promise<PodcastScheduleResponse> => {
    return apiClient<PodcastScheduleResponse>(
      PODCAST_SCHEDULE_ENDPOINTS.DETAIL(podcastId, scheduleId),
      { method: 'GET' }
    );
  },

  /**
   * Update a podcast schedule
   *
   * @param podcastId - Podcast ID
   * @param scheduleId - Schedule ID
   * @param data - Schedule update data
   * @returns Updated schedule
   * @throws 400 if cron expression is invalid
   * @throws 401 if not authenticated
   * @throws 403 if schedule doesn't belong to podcast or user doesn't own podcast
   * @throws 404 if schedule or podcast not found
   */
  update: async (
    podcastId: number,
    scheduleId: number,
    data: PodcastScheduleUpdateRequest
  ): Promise<PodcastScheduleResponse> => {
    return apiClient<PodcastScheduleResponse>(
      PODCAST_SCHEDULE_ENDPOINTS.UPDATE(podcastId, scheduleId),
      {
        method: 'PATCH',
        body: JSON.stringify(data),
      }
    );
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
  ): Promise<PodcastScheduleResponse> => {
    return apiClient<PodcastScheduleResponse>(
      PODCAST_SCHEDULE_ENDPOINTS.ACTIVATE(podcastId, scheduleId),
      { method: 'POST' }
    );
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
  ): Promise<PodcastScheduleResponse> => {
    return apiClient<PodcastScheduleResponse>(
      PODCAST_SCHEDULE_ENDPOINTS.DEACTIVATE(podcastId, scheduleId),
      { method: 'POST' }
    );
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
