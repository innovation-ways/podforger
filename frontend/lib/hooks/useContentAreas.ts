/**
 * TanStack Query hook for fetching content areas
 */

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { CONTENT_AREA_ENDPOINTS } from '@/lib/api/endpoints';
import { ContentArea } from '@/lib/types/wizard';

/**
 * Fetch all active content areas
 * Backend returns them sorted by display_order already
 */
export function useContentAreas() {
  return useQuery<ContentArea[]>({
    queryKey: ['contentAreas'],
    queryFn: async () => {
      return apiClient<ContentArea[]>(CONTENT_AREA_ENDPOINTS.LIST);
    },
    staleTime: 10 * 60 * 1000, // 10 minutes (content areas change infrequently)
  });
}

/**
 * Get content area by ID
 */
export function useContentArea(contentAreaId: number) {
  return useQuery<ContentArea | undefined>({
    queryKey: ['contentAreas', contentAreaId],
    queryFn: async () => {
      return apiClient<ContentArea>(CONTENT_AREA_ENDPOINTS.DETAIL(contentAreaId));
    },
    enabled: !!contentAreaId,
    staleTime: 10 * 60 * 1000,
  });
}
