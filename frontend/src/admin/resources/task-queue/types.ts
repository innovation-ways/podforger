/**
 * TypeScript types for Task Queue Monitoring
 *
 * Types for:
 * - Task queue items
 * - Scheduled tasks
 * - API requests/responses
 */

export interface TaskQueue {
  id: number;
  task_type: string;
  status: TaskStatus;
  progress_percent: number;
  task_payload?: Record<string, any>;
  result?: Record<string, any>;
  error_message?: string;
  retry_count: number;
  max_retries: number;
  priority: number;
  scheduled_for?: string;
  started_at?: string;
  completed_at?: string;
  created_date: string;
}

export type TaskStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';

export interface TaskQueueListResponse {
  data: TaskQueue[];
  total: number;
  page: number;
  page_size: number;
}

export interface TaskCancelRequest {
  reason?: string;
}

export interface TaskRetryRequest {
  reason?: string;
}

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

// Helper types for component props
export interface TaskQueueFilterValues {
  status?: TaskStatus;
  task_type?: string;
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
