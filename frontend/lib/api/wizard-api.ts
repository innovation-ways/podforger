/**
 * Podcast Creation Wizard API Functions
 *
 * Provides type-safe API functions for all wizard-related operations:
 * - Podcast creation and management
 * - Content area selection
 * - Caster selection and preview
 * - Cover image upload
 */

import { apiClient } from './client';
import type {
  PodcastCreateRequest,
  PodcastResponse,
  ContentAreaResponse,
  CasterReference,
} from '@/lib/types/wizard';

/**
 * Podcast API functions
 */
export const podcastsApi = {
  /**
   * Create new podcast
   * POST /api/v1/podcasts
   */
  create: async (data: PodcastCreateRequest): Promise<PodcastResponse> => {
    return apiClient<PodcastResponse>('/podcasts', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  /**
   * Get podcast by ID
   * GET /api/v1/podcasts/{id}
   */
  getById: async (id: number): Promise<PodcastResponse> => {
    return apiClient<PodcastResponse>(`/podcasts/${id}`);
  },

  /**
   * List user's podcasts
   * GET /api/v1/podcasts
   */
  list: async (params?: {
    page?: number;
    pageSize?: number;
    includeArchived?: boolean;
  }): Promise<{ podcasts: PodcastResponse[]; total: number }> => {
    const queryParams = new URLSearchParams();
    if (params?.page) queryParams.append('page', params.page.toString());
    if (params?.pageSize) queryParams.append('pageSize', params.pageSize.toString());
    if (params?.includeArchived) queryParams.append('includeArchived', 'true');

    const path = `/podcasts${queryParams.toString() ? '?' + queryParams.toString() : ''}`;
    return apiClient(path);
  },

  /**
   * Update podcast
   * PATCH /api/v1/podcasts/{id}
   */
  update: async (id: number, data: Partial<PodcastCreateRequest>): Promise<PodcastResponse> => {
    return apiClient<PodcastResponse>(`/podcasts/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  },

  /**
   * Archive podcast (soft delete)
   * DELETE /api/v1/podcasts/{id}
   */
  archive: async (id: number): Promise<{ message: string }> => {
    return apiClient(`/podcasts/${id}`, {
      method: 'DELETE',
    });
  },

  /**
   * Upload cover image
   * POST /api/v1/podcasts/upload-cover
   */
  uploadCoverImage: async (file: File): Promise<{ imageId: string; message: string }> => {
    // Validate file size (4MB max)
    const MAX_SIZE = 4 * 1024 * 1024;
    if (file.size > MAX_SIZE) {
      throw new Error('Image size must be less than 4MB');
    }

    // Validate file type
    const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
    if (!ALLOWED_TYPES.includes(file.type)) {
      throw new Error('Image must be JPEG, PNG, or WebP');
    }

    const formData = new FormData();
    formData.append('file', file);

    return apiClient('/podcasts/upload-cover', {
      method: 'POST',
      body: formData,
      headers: {}, // Let browser set Content-Type with boundary
    });
  },

  /**
   * Get cover image URL using Next.js proxy route for authentication
   */
  getCoverImageUrl: (podcastId: number): string => {
    return `/api/podcasts/${podcastId}/cover`;
  },
};

/**
 * Content Areas API functions
 */
export const contentAreasApi = {
  /**
   * List all active content areas
   * GET /api/v1/podcasts/content-areas
   */
  list: async (params?: {
    includeInactive?: boolean;
  }): Promise<{ contentAreas: ContentAreaResponse[]; total: number }> => {
    const queryParams = new URLSearchParams();
    if (params?.includeInactive) {
      queryParams.append('includeInactive', 'true');
    }

    const path = `/podcasts/content-areas${queryParams.toString() ? '?' + queryParams.toString() : ''}`;
    const contentAreas = await apiClient<ContentAreaResponse[]>(path);

    // Backend returns array directly, wrap in expected format
    return { contentAreas, total: contentAreas.length };
  },

  /**
   * Get content area by ID
   * GET /api/v1/podcasts/content-areas/{id}
   */
  getById: async (id: number): Promise<ContentAreaResponse> => {
    return apiClient<ContentAreaResponse>(`/podcasts/content-areas/${id}`);
  },
};

/**
 * Casters API functions
 */
export const castersApi = {
  /**
   * List caster references filtered by content areas
   * GET /api/v1/podcasts/casters/references
   */
  listReferences: async (params?: {
    contentAreaSlugs?: string[];
    languageCode?: string;
    includeInactive?: boolean;
  }): Promise<{ casters: CasterReference[]; total: number }> => {
    const queryParams = new URLSearchParams();

    if (params?.contentAreaSlugs && params.contentAreaSlugs.length > 0) {
      params.contentAreaSlugs.forEach(slug => {
        queryParams.append('contentAreaSlugs', slug);
      });
    }

    if (params?.languageCode) {
      queryParams.append('languageCode', params.languageCode);
    }

    if (params?.includeInactive) {
      queryParams.append('includeInactive', 'true');
    }

    const path = `/podcasts/casters/references${queryParams.toString() ? '?' + queryParams.toString() : ''}`;
    const casters = await apiClient<CasterReference[]>(path);

    // Backend returns array directly, wrap in expected format
    return { casters, total: casters.length };
  },

  /**
   * Get caster reference by ID
   * GET /api/v1/podcasts/casters/references/{id}
   */
  getReferenceById: async (id: number): Promise<CasterReference> => {
    return apiClient<CasterReference>(`/podcasts/casters/references/${id}`);
  },

  /**
   * Get avatar image URL
   */
  getAvatarUrl: (casterRefId: number): string => {
    const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
    return `${baseUrl}/podcasts/casters/references/${casterRefId}/avatar`;
  },

  /**
   * Get voice sample URL
   * Uses Next.js API route proxy to avoid CORS issues with audio elements
   */
  getVoiceSampleUrl: (casterRefId: number): string => {
    // Use relative URL to hit Next.js API route proxy at /api/casters/[id]/voice-sample
    return `/api/casters/${casterRefId}/voice-sample`;
  },
};

/**
 * Utility functions for file handling
 */

/**
 * Convert File to base64 string
 */
export async function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = reader.result as string;
      // Remove data URL prefix (e.g., "data:image/png;base64,")
      const base64 = result.split(',')[1];
      resolve(base64);
    };
    reader.onerror = () => reject(new Error('Failed to read file'));
    reader.readAsDataURL(file);
  });
}

/**
 * Convert base64 string to Blob
 */
export function base64ToBlob(base64: string, contentType: string): Blob {
  const byteCharacters = atob(base64);
  const byteNumbers = new Array(byteCharacters.length);

  for (let i = 0; i < byteCharacters.length; i++) {
    byteNumbers[i] = byteCharacters.charCodeAt(i);
  }

  const byteArray = new Uint8Array(byteNumbers);
  return new Blob([byteArray], { type: contentType });
}

/**
 * Create object URL from base64 string
 */
export function base64ToObjectUrl(base64: string, contentType: string): string {
  const blob = base64ToBlob(base64, contentType);
  return URL.createObjectURL(blob);
}

/**
 * Validate image file
 */
export function validateImageFile(
  file: File
): { valid: boolean; error?: string } {
  const MAX_SIZE = 4 * 1024 * 1024; // 4MB
  const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp'];

  if (file.size > MAX_SIZE) {
    return { valid: false, error: 'Image must be less than 4MB' };
  }

  if (!ALLOWED_TYPES.includes(file.type)) {
    return { valid: false, error: 'Image must be JPEG, PNG, or WebP' };
  }

  return { valid: true };
}

/**
 * Format file size for display
 */
export function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 Bytes';

  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));

  return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
}
