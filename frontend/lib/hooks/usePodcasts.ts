/**
 * React Query hooks for Podcast Management (DD-F004)
 * Handles data fetching, mutations, and cache management
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { toast } from 'sonner';
import { apiClient } from '@/lib/api/client';
import { PODCAST_ENDPOINTS } from '@/lib/api/endpoints';
import {
  Podcast,
  PodcastCreateRequest,
  PodcastUpdateRequest,
  PodcastStatusUpdate,
  CoverImageUploadResponse,
} from '@/lib/types/wizard';

/**
 * Transform camelCase object to snake_case for API
 */
function toSnakeCase(obj: any): any {
  if (obj === null || obj === undefined) return obj;
  if (Array.isArray(obj)) return obj.map(toSnakeCase);
  if (typeof obj !== 'object') return obj;

  const snakeObj: any = {};
  for (const key in obj) {
    if (obj.hasOwnProperty(key)) {
      const snakeKey = key.replace(/[A-Z]/g, letter => `_${letter.toLowerCase()}`);
      snakeObj[snakeKey] = toSnakeCase(obj[key]);
    }
  }
  return snakeObj;
}

/**
 * Fetch all podcasts with optional filtering
 */
export function usePodcasts(filters?: { status?: 'active' | 'archived' }) {
  return useQuery({
    queryKey: ['podcasts', filters],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (filters?.status) {
        params.append('status', filters.status);
      }

      const endpoint = params.toString()
        ? `${PODCAST_ENDPOINTS.LIST}?${params}`
        : PODCAST_ENDPOINTS.LIST;

      const response = await apiClient<{items: Podcast[]}>(endpoint);
      
      // Return just the items array for backwards compatibility
      return response.items;
    },
    staleTime: 1000 * 60 * 5, // Cache for 5 minutes
  });
}

/**
 * Fetch single podcast by ID
 */
export function usePodcast(podcastId: number | undefined) {
  return useQuery({
    queryKey: ['podcasts', podcastId],
    queryFn: async () => {
      if (!podcastId) return null;

      return apiClient<Podcast>(PODCAST_ENDPOINTS.DETAIL(podcastId));
    },
    enabled: !!podcastId,
    staleTime: 1000 * 60 * 5,
  });
}

/**
 * Create new podcast
 */
export function useCreatePodcast() {
  const queryClient = useQueryClient();
  const router = useRouter();

  return useMutation({
    mutationFn: async (data: PodcastCreateRequest) => {
      // Transform camelCase to snake_case for backend
      const snakeCaseData = toSnakeCase(data);

      return apiClient<Podcast>(PODCAST_ENDPOINTS.CREATE, {
        method: 'POST',
        body: JSON.stringify(snakeCaseData),
      });
    },
    onSuccess: (newPodcast) => {
      // Invalidate podcasts list to refetch
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });

      toast.success('Podcast created successfully!');

      // Navigate to the new podcast details page
      setTimeout(() => {
        router.push(`/podcasts/${newPodcast.podcastId}`);
      }, 0);
    },
    onError: (error: Error) => {
      toast.error(`Failed to create podcast: ${error.message}`);
    },
  });
}

/**
 * Update existing podcast
 */
export function useUpdatePodcast(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: PodcastUpdateRequest) => {
      // Transform camelCase to snake_case for backend
      const snakeCaseData = toSnakeCase(data);

      return apiClient<Podcast>(PODCAST_ENDPOINTS.UPDATE(podcastId), {
        method: 'PATCH',
        body: JSON.stringify(snakeCaseData),
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });
      queryClient.invalidateQueries({ queryKey: ['podcasts', podcastId] });

      toast.success('Podcast updated successfully!');
    },
    onError: (error: Error) => {
      toast.error(`Failed to update podcast: ${error.message}`);
    },
  });
}

/**
 * Toggle podcast status (active/archived)
 */
export function useTogglePodcastStatus(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: PodcastStatusUpdate) => {
      // Transform camelCase to snake_case for backend
      const snakeCaseData = toSnakeCase(data);

      return apiClient<Podcast>(PODCAST_ENDPOINTS.STATUS(podcastId), {
        method: 'PATCH',
        body: JSON.stringify(snakeCaseData),
      });
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });
      queryClient.invalidateQueries({ queryKey: ['podcasts', podcastId] });

      const message = variables.status === 'archived'
        ? 'Podcast archived successfully'
        : 'Podcast reactivated successfully';

      toast.success(message);
    },
    onError: (error: Error) => {
      toast.error(`Failed to update podcast status: ${error.message}`);
    },
  });
}

/**
 * Delete podcast
 */
export function useDeletePodcast() {
  const queryClient = useQueryClient();
  const router = useRouter();

  return useMutation({
    mutationFn: async (podcastId: number) => {
      return apiClient<void>(PODCAST_ENDPOINTS.DELETE(podcastId), {
        method: 'DELETE',
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });

      toast.success('Podcast deleted successfully');

      // Navigate back to podcasts list
      router.push('/podcasts');
    },
    onError: (error: Error) => {
      toast.error(`Failed to delete podcast: ${error.message}`);
    },
  });
}
/**
 * Upload podcast cover image
 */
export function useUploadCoverImage() {
  return useMutation({
    mutationFn: async (file: File): Promise<CoverImageUploadResponse> => {
      const formData = new FormData();
      formData.append('file', file);

      // Note: apiClient doesn't work with FormData, so we use fetch directly
      const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
      const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
      
      const headers: Record<string, string> = {};
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }
      
      const response = await fetch(`${API_BASE_URL}${PODCAST_ENDPOINTS.UPLOAD_COVER}`, {
        method: 'POST',
        headers,
        body: formData,
        credentials: 'include', // Send authentication cookies
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Failed to upload image');
      }

      return response.json();
    },
    onError: (error: Error) => {
      toast.error(`Failed to upload image: ${error.message}`);
    },
  });
}
