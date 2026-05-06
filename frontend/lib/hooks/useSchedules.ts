/**
 * React Query hooks for Podcast Schedule Management (DD-F060)
 *
 * Handles data fetching, mutations, and cache management for schedules.
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  podcastSchedules,
  userSchedules,
  type PodcastScheduleEnhanced,
  type PodcastScheduleCreateRequest,
  type PodcastScheduleUpdateRequest,
  type UserScheduleWithPodcast,
} from '@/lib/api/schedules';
import { scheduleHistoryApi } from '@/lib/api/notifications';
import type {
  ScheduleRunHistoryListResponse,
  ScheduleStatsResponse,
  ScheduleHistoryQueryParams,
} from '@/lib/api/notifications';

// ============================================================================
// Schedule Hooks
// ============================================================================

/**
 * Fetch all schedules for a podcast
 */
export function useSchedules(podcastId: number | undefined) {
  return useQuery({
    queryKey: ['schedules', podcastId],
    queryFn: async () => {
      if (!podcastId) return [];
      return podcastSchedules.list(podcastId);
    },
    enabled: !!podcastId,
    staleTime: 1000 * 60 * 2, // Cache for 2 minutes
  });
}

/**
 * Fetch single schedule details
 */
export function useSchedule(podcastId: number | undefined, scheduleId: number | undefined) {
  return useQuery({
    queryKey: ['schedules', podcastId, scheduleId],
    queryFn: async () => {
      if (!podcastId || !scheduleId) return null;
      return podcastSchedules.get(podcastId, scheduleId);
    },
    enabled: !!podcastId && !!scheduleId,
    staleTime: 1000 * 60 * 2,
  });
}

/**
 * Create a new schedule
 */
export function useCreateSchedule(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: PodcastScheduleCreateRequest) => {
      return podcastSchedules.create(podcastId, data);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['schedules', podcastId] });
      toast.success('Schedule created successfully');
    },
    onError: (error: Error) => {
      toast.error(`Failed to create schedule: ${error.message}`);
    },
  });
}

/**
 * Update a schedule
 */
export function useUpdateSchedule(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      scheduleId,
      data,
    }: {
      scheduleId: number;
      data: PodcastScheduleUpdateRequest;
    }) => {
      return podcastSchedules.update(podcastId, scheduleId, data);
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['schedules', podcastId] });
      queryClient.invalidateQueries({
        queryKey: ['schedules', podcastId, variables.scheduleId],
      });
      toast.success('Schedule updated successfully');
    },
    onError: (error: Error) => {
      toast.error(`Failed to update schedule: ${error.message}`);
    },
  });
}

/**
 * Delete a schedule
 */
export function useDeleteSchedule(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (scheduleId: number) => {
      return podcastSchedules.delete(podcastId, scheduleId);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['schedules', podcastId] });
      toast.success('Schedule deleted successfully');
    },
    onError: (error: Error) => {
      toast.error(`Failed to delete schedule: ${error.message}`);
    },
  });
}

/**
 * Activate a schedule
 */
export function useActivateSchedule(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (scheduleId: number) => {
      return podcastSchedules.activate(podcastId, scheduleId);
    },
    onSuccess: (_, scheduleId) => {
      queryClient.invalidateQueries({ queryKey: ['schedules', podcastId] });
      queryClient.invalidateQueries({
        queryKey: ['schedules', podcastId, scheduleId],
      });
      toast.success('Schedule activated successfully');
    },
    onError: (error: Error) => {
      toast.error(`Failed to activate schedule: ${error.message}`);
    },
  });
}

/**
 * Deactivate a schedule
 */
export function useDeactivateSchedule(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (scheduleId: number) => {
      return podcastSchedules.deactivate(podcastId, scheduleId);
    },
    onSuccess: (_, scheduleId) => {
      queryClient.invalidateQueries({ queryKey: ['schedules', podcastId] });
      queryClient.invalidateQueries({
        queryKey: ['schedules', podcastId, scheduleId],
      });
      toast.success('Schedule paused successfully');
    },
    onError: (error: Error) => {
      toast.error(`Failed to pause schedule: ${error.message}`);
    },
  });
}

/**
 * Resume a paused schedule with full state reset (DD-F060)
 *
 * Unlike activate, this clears pause_reason, last_error_message,
 * and consecutive_failures for a clean slate.
 */
export function useResumeSchedule(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (scheduleId: number) => {
      return podcastSchedules.resume(podcastId, scheduleId);
    },
    onSuccess: (_, scheduleId) => {
      queryClient.invalidateQueries({ queryKey: ['schedules', podcastId] });
      queryClient.invalidateQueries({
        queryKey: ['schedules', podcastId, scheduleId],
      });
      queryClient.invalidateQueries({ queryKey: ['all-user-schedules'] });
      toast.success('Schedule resumed successfully');
    },
    onError: (error: Error) => {
      toast.error(`Failed to resume schedule: ${error.message}`);
    },
  });
}

/**
 * Trigger a schedule to run immediately (Generate Now)
 */
export function useTriggerSchedule(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (scheduleId: number) => {
      return podcastSchedules.trigger(podcastId, scheduleId);
    },
    onSuccess: (_, scheduleId) => {
      queryClient.invalidateQueries({ queryKey: ['schedules', podcastId] });
      queryClient.invalidateQueries({
        queryKey: ['schedules', podcastId, scheduleId],
      });
      queryClient.invalidateQueries({ queryKey: ['schedule-history', scheduleId] });
      toast.success('Episode generation started! Check the episode list for progress.');
    },
    onError: (error: Error) => {
      if (error.message.includes('429') || error.message.includes('wait')) {
        toast.error('Please wait at least 1 minute between manual triggers');
      } else {
        toast.error(`Failed to trigger schedule: ${error.message}`);
      }
    },
  });
}

// ============================================================================
// Schedule History Hooks
// ============================================================================

/**
 * Fetch run history for a schedule
 */
export function useScheduleHistory(
  scheduleId: number | undefined,
  params?: ScheduleHistoryQueryParams
) {
  return useQuery({
    queryKey: ['schedule-history', scheduleId, params],
    queryFn: async (): Promise<ScheduleRunHistoryListResponse> => {
      if (!scheduleId) {
        return { runs: [], total: 0, offset: 0, limit: 20 };
      }
      return scheduleHistoryApi.list(scheduleId, params);
    },
    enabled: !!scheduleId,
    staleTime: 1000 * 30, // Cache for 30 seconds
  });
}

/**
 * Fetch schedule statistics
 */
export function useScheduleStats(scheduleId: number | undefined, days?: number) {
  return useQuery({
    queryKey: ['schedule-stats', scheduleId, days],
    queryFn: async (): Promise<ScheduleStatsResponse | null> => {
      if (!scheduleId) return null;
      return scheduleHistoryApi.getStats(scheduleId, days);
    },
    enabled: !!scheduleId,
    staleTime: 1000 * 60 * 5, // Cache for 5 minutes
  });
}

// ============================================================================
// User-Level Schedule Hooks (All Schedules Across Podcasts)
// ============================================================================

// Re-export the UserScheduleWithPodcast type from the API module
export type { UserScheduleWithPodcast };

/**
 * Fetch all schedules across all user's podcasts (DD-F060)
 *
 * Uses the new centralized endpoint to eliminate N+1 query pattern.
 * Single API call returns all schedules with podcast info.
 */
export function useAllUserSchedules() {
  return useQuery({
    queryKey: ['all-user-schedules'],
    queryFn: async (): Promise<UserScheduleWithPodcast[]> => {
      const response = await userSchedules.list();
      return response.schedules;
    },
    staleTime: 1000 * 60 * 2, // Cache for 2 minutes
  });
}
