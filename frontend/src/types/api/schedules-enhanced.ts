/**
 * Enhanced Schedule Types (DD-F060)
 *
 * Extended schedule types with pause tracking, failure info, and timezone.
 * These extend the base generated types with DD-F060 features.
 */

import type { components } from './schedules.generated';

// Re-export base types for convenience
export type PodcastScheduleCreateRequest = components['schemas']['PodcastScheduleCreateRequest'];
export type PodcastScheduleUpdateRequest = components['schemas']['PodcastScheduleUpdateRequest'];
export type AdminScheduleCreateRequest = components['schemas']['AdminScheduleCreateRequest'];
export type AdminScheduleUpdateRequest = components['schemas']['AdminScheduleUpdateRequest'];

/**
 * Pause reason types
 */
export type PauseReason = 'manual' | 'failure' | 'quota_exhausted';

/**
 * Schedule status for UI display
 */
export type ScheduleStatus =
  | 'active'
  | 'inactive'
  | 'paused_manual'
  | 'paused_failure'
  | 'paused_quota_exhausted';

/**
 * Enhanced podcast schedule response with DD-F060 fields
 */
export interface PodcastScheduleEnhanced {
  scheduleId: number;
  podcastId: number;
  taskType: 'episode_generation';
  cronExpression: string;
  description: string | null;
  isActive: boolean;
  nextRun: string | null;
  lastRun: string | null;
  runCount: number;
  createdAt: string;

  // DD-F060: Failure tracking and pause state
  pauseReason: PauseReason | null;
  lastErrorMessage: string | null;
  consecutiveFailures: number;
  userTimezone: string | null;
}

/**
 * Enhanced admin schedule response with DD-F060 fields
 */
export interface AdminScheduleEnhanced {
  scheduleId: number;
  taskType: 'episode_generation' | 'rss_fetch_single' | 'rss_fetch_all' | 'classify_articles';
  payloadTemplate: Record<string, unknown>;
  cronExpression: string;
  description: string | null;
  isActive: boolean;
  nextRun: string | null;
  lastRun: string | null;
  runCount: number;
  lastTaskId: number | null;
  createdAt: string;

  // DD-F060: Failure tracking and pause state
  pauseReason: PauseReason | null;
  lastErrorMessage: string | null;
  consecutiveFailures: number;
  userTimezone: string | null;
}

/**
 * Transform snake_case API response to camelCase
 */
export function transformScheduleResponse(data: Record<string, unknown>): PodcastScheduleEnhanced {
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
 * Helper to get schedule status from schedule data
 */
export function getScheduleStatus(schedule: PodcastScheduleEnhanced): ScheduleStatus {
  if (!schedule.isActive) {
    if (schedule.pauseReason) {
      return `paused_${schedule.pauseReason}` as ScheduleStatus;
    }
    return 'inactive';
  }
  return 'active';
}

/**
 * Helper to check if schedule has issues
 */
export function scheduleHasIssues(schedule: PodcastScheduleEnhanced): boolean {
  return schedule.consecutiveFailures > 0 || schedule.pauseReason !== null;
}
