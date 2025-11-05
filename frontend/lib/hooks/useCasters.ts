/**
 * TanStack Query hook for fetching casters
 */

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { CASTER_ENDPOINTS } from '@/lib/api/endpoints';
import { Caster } from '@/lib/types/podcast';

/**
 * Fetch all available casters
 */
export function useCasters() {
  return useQuery<Caster[]>({
    queryKey: ['casters'],
    queryFn: async () => {
      return apiClient<Caster[]>(CASTER_ENDPOINTS.LIST);
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Get caster by ID
 */
export function useCaster(casterId: number) {
  return useQuery<Caster | undefined>({
    queryKey: ['casters', casterId],
    queryFn: async () => {
      return apiClient<Caster>(CASTER_ENDPOINTS.DETAIL(casterId));
    },
    enabled: !!casterId,
    staleTime: 5 * 60 * 1000,
  });
}
