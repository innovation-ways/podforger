/**
 * usePodcastWizardData Hook
 *
 * Fetches and manages content areas and casters data for the wizard
 */

'use client';

import { useState, useEffect, useCallback } from 'react';
import { contentAreasApi, castersApi } from '@/lib/api/wizard-api';
import type { ContentAreaResponse, CasterReference } from '@/lib/types/wizard';

export interface UsePodcastWizardDataOptions {
  /** Language code to filter casters */
  languageCode?: string;
  /** Content area slugs to filter casters */
  contentAreaSlugs?: string[];
  /** Auto-fetch on mount */
  autoFetch?: boolean;
}

export interface UsePodcastWizardDataReturn {
  // Content Areas
  contentAreas: ContentAreaResponse[];
  contentAreasLoading: boolean;
  contentAreasError: Error | null;
  refetchContentAreas: () => Promise<void>;

  // Casters
  casters: CasterReference[];
  castersLoading: boolean;
  castersError: Error | null;
  refetchCasters: (params?: { contentAreaSlugs?: string[]; languageCode?: string }) => Promise<void>;

  // Combined state
  isLoading: boolean;
  hasError: boolean;
}

export function usePodcastWizardData(
  options: UsePodcastWizardDataOptions = {}
): UsePodcastWizardDataReturn {
  const { languageCode, contentAreaSlugs, autoFetch = true } = options;

  // Content Areas state
  const [contentAreas, setContentAreas] = useState<ContentAreaResponse[]>([]);
  const [contentAreasLoading, setContentAreasLoading] = useState(false);
  const [contentAreasError, setContentAreasError] = useState<Error | null>(null);

  // Casters state
  const [casters, setCasters] = useState<CasterReference[]>([]);
  const [castersLoading, setCastersLoading] = useState(false);
  const [castersError, setCastersError] = useState<Error | null>(null);

  // Fetch content areas
  const fetchContentAreas = useCallback(async () => {
    setContentAreasLoading(true);
    setContentAreasError(null);

    try {
      const response = await contentAreasApi.list();
      setContentAreas(response.contentAreas);
    } catch (error) {
      setContentAreasError(error as Error);
      console.error('Failed to fetch content areas:', error);
    } finally {
      setContentAreasLoading(false);
    }
  }, []);

  // Fetch casters
  const fetchCasters = useCallback(async (params?: {
    contentAreaSlugs?: string[];
    languageCode?: string;
  }) => {
    setCastersLoading(true);
    setCastersError(null);

    try {
      const response = await castersApi.listReferences({
        contentAreaSlugs: params?.contentAreaSlugs || contentAreaSlugs,
        languageCode: params?.languageCode || languageCode,
      });
      setCasters(response.casters);
    } catch (error) {
      setCastersError(error as Error);
      console.error('Failed to fetch casters:', error);
    } finally {
      setCastersLoading(false);
    }
  }, [contentAreaSlugs, languageCode]);

  // Auto-fetch on mount
  useEffect(() => {
    if (autoFetch) {
      fetchContentAreas();
    }
  }, [autoFetch, fetchContentAreas]);

  // Auto-fetch casters when content areas or language changes
  useEffect(() => {
    if (autoFetch && (contentAreaSlugs || languageCode)) {
      fetchCasters();
    }
  }, [autoFetch, contentAreaSlugs, languageCode, fetchCasters]);

  const isLoading = contentAreasLoading || castersLoading;
  const hasError = contentAreasError !== null || castersError !== null;

  return {
    // Content Areas
    contentAreas,
    contentAreasLoading,
    contentAreasError,
    refetchContentAreas: fetchContentAreas,

    // Casters
    casters,
    castersLoading,
    castersError,
    refetchCasters: fetchCasters,

    // Combined state
    isLoading,
    hasError,
  };
}
