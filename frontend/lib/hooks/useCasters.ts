/**
 * TanStack Query hooks for caster management
 *
 * ✅ UPDATED: Using camelCase types from OpenAPI contract
 * Contract: api-contracts/v1/casters-api.yaml
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { CASTER_ENDPOINTS } from '@/lib/api/endpoints';
import {
  CasterResponse,
  CasterList,
  CasterCreateRequest,
  CasterUpdateRequest,
  CasterFilters,
  casterCreateRequestToFormData,
  casterUpdateRequestToFormData,
} from '@/lib/types/caster';

/**
 * Caster Reference type as returned by the /podcasts/casters/references endpoint.
 * This matches the backend CasterReferenceResponse schema.
 */
export interface CasterReference {
  casterRefId: number;
  contentAreaSlug: string;
  casterName: string;
  casterBio: string;
  personalityTraits: string | null;
  expertiseAreas: string[] | null;
  voiceFilename: string;
  languageCode: string;
  isActive: boolean;
  hasAvatar: boolean;
  hasVoiceSample: boolean;
  avatarUrl: string | null;
  voiceSampleUrl: string | null;
  profilePic: string | null;
}

/**
 * Fetch all available caster references.
 *
 * Note: The endpoint /podcasts/casters/references returns a plain array of CasterReference,
 * NOT a paginated CasterList object.
 */
export function useCasters(filters?: CasterFilters) {
  return useQuery<CasterReference[]>({
    queryKey: ['casters', filters],
    queryFn: async () => {
      const params = new URLSearchParams();

      if (filters?.isActive !== undefined) {
        params.append('isActive', String(filters.isActive));
      }
      if (filters?.role) {
        params.append('role', filters.role);
      }
      if (filters?.languageCode) {
        params.append('languageCode', filters.languageCode);
      }
      if (filters?.podcastId !== undefined) {
        params.append('podcastId', String(filters.podcastId));
      }

      const endpoint = params.toString()
        ? `${CASTER_ENDPOINTS.LIST}?${params}`
        : CASTER_ENDPOINTS.LIST;

      return apiClient<CasterReference[]>(endpoint);
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Get caster by ID
 */
export function useCaster(casterId: number) {
  return useQuery<CasterResponse | undefined>({
    queryKey: ['casters', casterId],
    queryFn: async () => {
      return apiClient<CasterResponse>(CASTER_ENDPOINTS.DETAIL(casterId));
    },
    enabled: !!casterId,
    staleTime: 5 * 60 * 1000,
  });
}

/**
 * Create a new caster with voice file upload
 */
export function useCreateCaster() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: CasterCreateRequest & { voiceFile?: File }) => {
      const formData = casterCreateRequestToFormData(data);

      return apiClient<CasterResponse>(CASTER_ENDPOINTS.LIST, {
        method: 'POST',
        body: formData,
        // Don't set Content-Type - browser will set it with boundary for multipart/form-data
      });
    },
    onSuccess: () => {
      // Invalidate casters list to refetch
      queryClient.invalidateQueries({ queryKey: ['casters'] });
    },
  });
}

/**
 * Update an existing caster
 */
export function useUpdateCaster(casterId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: CasterUpdateRequest & { voiceFile?: File }) => {
      const formData = casterUpdateRequestToFormData(data);

      return apiClient<CasterResponse>(CASTER_ENDPOINTS.DETAIL(casterId), {
        method: 'PUT',
        body: formData,
      });
    },
    onSuccess: () => {
      // Invalidate both the list and the specific caster
      queryClient.invalidateQueries({ queryKey: ['casters'] });
      queryClient.invalidateQueries({ queryKey: ['casters', casterId] });
    },
  });
}

/**
 * Delete a caster (soft delete - sets isActive to false)
 */
export function useDeleteCaster() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (casterId: number) => {
      return apiClient(CASTER_ENDPOINTS.DETAIL(casterId), {
        method: 'DELETE',
      });
    },
    onSuccess: () => {
      // Invalidate casters list to refetch
      queryClient.invalidateQueries({ queryKey: ['casters'] });
    },
  });
}
