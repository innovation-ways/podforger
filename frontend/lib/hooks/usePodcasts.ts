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
 * Fetch all podcasts with optional filtering
 */
export function usePodcasts(filters?: { status?: 'active' | 'archived' }) {
  return useQuery({
    queryKey: ['podcasts', filters],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (filters?.status) {
        // Backend expects is_active=true/false, not status=active/archived
        const isActive = filters.status === 'active' ? 'true' : 'false';
        params.append('is_active', isActive);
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
      return apiClient<Podcast>(PODCAST_ENDPOINTS.CREATE, {
        method: 'POST',
        body: JSON.stringify(data),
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
      return apiClient<Podcast>(PODCAST_ENDPOINTS.UPDATE(podcastId), {
        method: 'PUT',
        body: JSON.stringify(data),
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
      return apiClient<Podcast>(PODCAST_ENDPOINTS.STATUS(podcastId), {
        method: 'PATCH',
        body: JSON.stringify(data),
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
      router.push('/dashboard/podcasts');
    },
    onError: (error: Error) => {
      toast.error(`Failed to delete podcast: ${error.message}`);
    },
  });
}

/**
 * Helper function to get NextAuth session and access token
 * Duplicated from apiClient since we need it for FormData uploads
 */
async function getNextAuthSession(): Promise<{ accessToken?: string } | null> {
  try {
    const response = await fetch('/api/auth/session');
    if (response.ok) {
      const session = await response.json();
      if (session && session.user) {
        return session;
      }
    }
    return null;
  } catch {
    return null;
  }
}

/**
 * Upload podcast cover image (generic endpoint - returns URL)
 * @deprecated Use useUploadPodcastCover instead for direct database storage
 */
export function useUploadCoverImage() {
  return useMutation({
    mutationFn: async (file: File): Promise<CoverImageUploadResponse> => {
      const formData = new FormData();
      formData.append('file', file);

      // Note: apiClient doesn't work with FormData, so we use fetch directly
      const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

      // Get the access token from NextAuth session for FastAPI authentication
      const headers: Record<string, string> = {};
      const session = await getNextAuthSession();
      if (session?.accessToken) {
        headers['Authorization'] = `Bearer ${session.accessToken}`;
      }

      const response = await fetch(`${API_BASE_URL}${PODCAST_ENDPOINTS.UPLOAD_COVER}`, {
        method: 'POST',
        headers,
        body: formData,
        credentials: 'include',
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

/**
 * Upload podcast cover image directly to database (F058 endpoint)
 * This stores the image as binary in the podcasts.cover_image column
 */
export function useUploadPodcastCover(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (file: File): Promise<{ message: string }> => {
      const formData = new FormData();
      formData.append('file', file);

      // Use the F058 endpoint that saves directly to database
      const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

      // Get the access token from NextAuth session for FastAPI authentication
      // This is needed because apiClient doesn't support FormData uploads
      const headers: Record<string, string> = {};
      const session = await getNextAuthSession();
      if (session?.accessToken) {
        headers['Authorization'] = `Bearer ${session.accessToken}`;
      }

      const response = await fetch(`${API_BASE_URL}/podcasts/${podcastId}/cover`, {
        method: 'POST',
        headers,
        body: formData,
        credentials: 'include',
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Failed to upload cover image');
      }

      return response.json();
    },
    onSuccess: () => {
      // Invalidate podcast query to refresh cover image
      queryClient.invalidateQueries({ queryKey: ['podcasts', podcastId] });
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });
      toast.success('Cover image uploaded successfully!');
    },
    onError: (error: Error) => {
      toast.error(`Failed to upload cover image: ${error.message}`);
    },
  });
}
