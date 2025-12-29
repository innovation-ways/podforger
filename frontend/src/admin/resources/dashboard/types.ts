/**
 * TypeScript type definitions for Admin Dashboard components.
 *
 * Re-exports generated types from the Admin API contract.
 *
 * Created for DD-F005 Phase 1 - Admin Dashboard implementation.
 * Updated to use generated types from api-contracts/v1/admin-api.yaml
 */

import { components } from '@/src/types/api/admin.generated';

// Re-export generated types from Admin API contract
export type DashboardStats = components['schemas']['DashboardStatsResponse'];
export type TaskQueueStats = components['schemas']['TaskQueueStats'];
export type EpisodeStats = components['schemas']['EpisodeStats'];
export type FeedbackStats = components['schemas']['FeedbackStats'];
export type ActivityEntry = components['schemas']['ActivityEntry'];
export type EpisodeTrendData = components['schemas']['EpisodeTrendData'];
export type TaskBreakdownData = components['schemas']['TaskBreakdownData'];
export type UserGrowthData = components['schemas']['UserGrowthData'];

// Local UI-specific types
export type RefreshInterval = 'off' | '10s' | '30s' | '60s';
