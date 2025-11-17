/**
 * Articles API Client
 *
 * Provides type-safe access to article-related endpoints.
 * Auto-generated types from: api-contracts/v1/articles-api.yaml
 */

import { apiClient } from './client';
import type {
  paths,
  components
} from '@/src/types/api/articles.generated';

// Extract types from generated schema
type UnclassifiedCountResponse = components['schemas']['UnclassifiedCountResponse'];
type GetUnclassifiedCountParams = paths['/api/v1/articles/unclassified/count']['get']['parameters']['query'];
type ErrorResponse = components['schemas']['ErrorResponse'];

export interface ArticlesApi {
  /**
   * Get count of unclassified articles for a podcast
   *
   * @param params - Query parameters with podcastId
   * @returns Promise with unclassified article count
   * @throws Error with ErrorResponse structure on failure
   *
   * @example
   * ```typescript
   * const result = await articlesApi.getUnclassifiedCount({ podcastId: 123 });
   * console.log(result.count); // 42
   * ```
   */
  getUnclassifiedCount: (params: GetUnclassifiedCountParams) => Promise<UnclassifiedCountResponse>;
}

/**
 * Articles API implementation
 */
export const articlesApi: ArticlesApi = {
  getUnclassifiedCount: async (params: GetUnclassifiedCountParams): Promise<UnclassifiedCountResponse> => {
    // Build query parameters using camelCase (matching contract)
    const queryParams = new URLSearchParams();
    queryParams.append('podcastId', params.podcastId.toString()); // ✅ camelCase

    const path = `/articles/unclassified/count?${queryParams.toString()}`;

    try {
      return await apiClient<UnclassifiedCountResponse>(path);
    } catch (error: any) {
      // Re-throw with proper error structure
      if (error.message) {
        throw new Error(error.message);
      }
      throw new Error('Failed to get unclassified count');
    }
  },
};

// Export types for use in components
export type {
  UnclassifiedCountResponse,
  GetUnclassifiedCountParams,
  ErrorResponse
};
