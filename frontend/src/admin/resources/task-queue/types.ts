/**
 * TypeScript types for Task Queue Monitoring
 *
 * Re-exports generated types from the Admin API contract.
 */

import { components } from '@/src/types/api/admin.generated';

// Re-export generated types from Admin API contract
export type TaskQueue = components['schemas']['TaskQueueResponse'];
export type TaskQueueListResponse = components['schemas']['TaskQueueListResponse'];
export type TaskCancelRequest = components['schemas']['TaskQueueCancelRequest'];
export type TaskRetryRequest = components['schemas']['TaskQueueRetryRequest'];
export type ScheduledTask = components['schemas']['ScheduledTaskResponse'];
export type ScheduledTaskListResponse = components['schemas']['ScheduledTaskListResponse'];
export type ScheduledTaskCreateRequest = components['schemas']['ScheduledTaskCreateRequest'];
export type ScheduledTaskUpdateRequest = components['schemas']['ScheduledTaskUpdateRequest'];
export type ScheduledTaskTestExecuteResponse = components['schemas']['ScheduledTaskTestExecuteResponse'];

// Extract task status type from the generated schema
export type TaskStatus = components['schemas']['TaskQueueResponse']['status'];

// Helper types for component props
export interface TaskQueueFilterValues {
  status?: TaskStatus;
  taskType?: string;
}

export interface ScheduledTaskFilterValues {
  isActive?: boolean;
}

// Status badge color mapping
export const TASK_STATUS_COLORS: Record<TaskStatus, string> = {
  pending: 'default',
  running: 'primary',
  completed: 'success',
  failed: 'error',
  cancelled: 'warning',
};

// Common task types
export const TASK_TYPES = [
  'episode_generation',
  'rss_fetch',
  'rss_fetch_all',
  'rss_fetch_single',
  'classification',
  'topic_generation',
  'audio_generation',
  'script_generation',
  'segment_generation',
] as const;

export type TaskType = typeof TASK_TYPES[number];
