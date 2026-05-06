/**
 * F094: Usage History API Client
 *
 * API functions for fetching usage history data.
 */

import { apiClient } from './client';
import type {
  UsageHistoryResponse,
  UsageHistoryParams,
} from '@/src/types/api/usage.generated';

/**
 * Fetch usage history for the current user
 *
 * @param params - Query parameters for filtering and pagination
 * @returns Promise<UsageHistoryResponse> - Usage events with summary and pagination
 *
 * @example
 * // Fetch all events from last month
 * const response = await getUsageHistory({
 *   from_date: '2025-11-01T00:00:00Z',
 *   to_date: '2025-12-01T00:00:00Z',
 *   limit: 50,
 * });
 *
 * @example
 * // Fetch only consumption events
 * const response = await getUsageHistory({
 *   types: ['consumption'],
 * });
 */
export async function getUsageHistory(
  params: UsageHistoryParams = {}
): Promise<UsageHistoryResponse> {
  const searchParams = new URLSearchParams();

  // Add type filters (multiple values supported)
  if (params.types?.length) {
    params.types.forEach((t) => searchParams.append('types', t));
  }

  // Add date filters
  if (params.from_date) {
    searchParams.set('from_date', params.from_date);
  }
  if (params.to_date) {
    searchParams.set('to_date', params.to_date);
  }

  // Add pagination params
  if (params.cursor) {
    searchParams.set('cursor', params.cursor);
  }
  if (params.limit) {
    searchParams.set('limit', params.limit.toString());
  }

  const query = searchParams.toString();
  const url = `/usage/history${query ? `?${query}` : ''}`;

  return apiClient<UsageHistoryResponse>(url);
}
