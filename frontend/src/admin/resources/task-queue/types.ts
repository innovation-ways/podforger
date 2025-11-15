/**
 * TypeScript types for Task Queue Monitoring
 *
 * Re-exports generated types from the Admin API contract.
 */

import { components } from '@/types/api/admin.generated';

export interface ScheduledTask {
  scheduleId: number;
  taskType: string;
  cronExpression: string;
  payloadTemplate: Record<string, any>;
  isActive: boolean;
  description?: string;
  nextRun?: string;
  lastRun?: string;
  runCount: number;
  lastTaskId?: number;
  createdAt: string;
}

export interface ScheduledTaskListResponse {
  data: ScheduledTask[];
  total: number;
  page: number;
  pageSize: number;
}

export interface ScheduledTaskCreateRequest {
  taskType: string;
  payloadTemplate: Record<string, any>;
  cronExpression: string;
  description?: string;
  isActive?: boolean;
}

export interface ScheduledTaskUpdateRequest {
  cronExpression?: string;
  description?: string;
  payloadTemplate?: Record<string, any>;
  // Note: taskType and isActive removed - use activate/deactivate endpoints
}

export interface ScheduledTaskTestExecuteResponse {
  success: boolean;
  queuedTaskId: number;
  message: string;
  taskType: string;
  payload: Record<string, any>;
}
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
  'classification',
  'topic_generation',
  'audio_generation',
] as const;

export type TaskType = typeof TASK_TYPES[number];
