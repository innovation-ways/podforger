/**
 * usePodcastCreation Hook
 *
 * Handles podcast creation API calls and state management
 */

'use client';

import { useState, useCallback } from 'react';
import { podcastsApi } from '@/lib/api/wizard-api';
import type { PodcastCreateRequest, PodcastResponse } from '@/lib/types/wizard';
import { validatePodcastCreateRequest } from '@/lib/validation/wizard-validation';

export interface UsePodcastCreationReturn {
  // Creation state
  isCreating: boolean;
  error: Error | null;
  createdPodcast: PodcastResponse | null;

  // Actions
  createPodcast: (data: PodcastCreateRequest) => Promise<PodcastResponse>;
  reset: () => void;

  // Validation
  validateBeforeCreate: (data: PodcastCreateRequest) => { valid: boolean; errors: string[] };
}

export function usePodcastCreation(): UsePodcastCreationReturn {
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [createdPodcast, setCreatedPodcast] = useState<PodcastResponse | null>(null);

  const createPodcast = useCallback(async (data: PodcastCreateRequest): Promise<PodcastResponse> => {
    setIsCreating(true);
    setError(null);

    try {
      // Validate before sending
      const validation = validatePodcastCreateRequest(data);
      if (!validation.isValid) {
        const validationError = new Error(validation.errors.join(', '));
        validationError.name = 'ValidationError';
        throw validationError;
      }

      const response = await podcastsApi.create(data);
      setCreatedPodcast(response);
      return response;
    } catch (err) {
      const error = err as Error;
      setError(error);
      throw error;
    } finally {
      setIsCreating(false);
    }
  }, []);

  const reset = useCallback(() => {
    setIsCreating(false);
    setError(null);
    setCreatedPodcast(null);
  }, []);

  const validateBeforeCreate = useCallback((data: PodcastCreateRequest) => {
    const result = validatePodcastCreateRequest(data);
    return {
      valid: result.isValid,
      errors: result.errors,
    };
  }, []);

  return {
    isCreating,
    error,
    createdPodcast,
    createPodcast,
    reset,
    validateBeforeCreate,
  };
}
