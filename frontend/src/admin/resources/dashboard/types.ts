/**
 * TypeScript type definitions for Admin Dashboard components.
 *
 * Defines interfaces for dashboard data structures, API responses,
 * and component props.
 *
 * Created for DD-F005 Phase 1 - Admin Dashboard implementation.
 */

export type RefreshInterval = 'off' | '10s' | '30s' | '60s';

export interface TaskQueueStats {
  pending: number;
  running: number;
  completed: number;
  failed: number;
}

export interface EpisodeStats {
  pending: number;
  generating: number;
  completed: number;
  failed: number;
}

export interface DashboardStats {
  active_podcasts: number;
  total_users: number;
  active_users: number;
  task_queue_stats: TaskQueueStats;
  episode_stats: EpisodeStats;
  recent_activity_count: number;
}

export interface ActivityEntry {
  id: number;
  user_email: string;
  user_name: string;
  action_type: string;
  resource_type?: string;
  resource_id?: number;
  details?: Record<string, unknown>;
  ip_address?: string;
  created_at: string;
}

export interface EpisodeTrendData {
  date: string;
  completed: number;
  failed: number;
  pending: number;
  [key: string]: string | number;
}

export interface TaskBreakdownData {
  status: string;
  count: number;
  [key: string]: string | number;
}

export interface UserGrowthData {
  date: string;
  new_users: number;
  total_users: number;
  [key: string]: string | number;
}
