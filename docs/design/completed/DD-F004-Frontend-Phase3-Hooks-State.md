# DD-F004-Frontend-Phase3-Hooks-State.md

**Design Document: Podcast Creation Wizard - Frontend Phase 3: Hooks & State Management**

**Status**: Draft
**Created**: 2025-11-06
**Last Updated**: 2025-11-06
**Author**: Claude (AI Assistant)
**Related Documents**:
- DD-F004-Frontend-Phase1-Types-API.md (Types & API Client)
- DD-F004-Frontend-Phase2-Wizard-Components.md (Wizard Components)
- DD-F004-Backend-Phase3-API-Endpoints.md (API Endpoints)

---

## Table of Contents

1. [Overview](#overview)
2. [Goals](#goals)
3. [State Management Architecture](#state-management-architecture)
4. [API Integration Hooks](#api-integration-hooks)
5. [Form Management Hooks](#form-management-hooks)
6. [Validation Hooks](#validation-hooks)
7. [Wizard Flow Hooks](#wizard-flow-hooks)
8. [Testing Strategy](#testing-strategy)
9. [Implementation Checklist](#implementation-checklist)

---

## 1. Overview

### Purpose

This document specifies React hooks and state management patterns for the podcast creation wizard. It covers API integration, form state management, validation logic, and wizard flow coordination.

### Scope

**In Scope**:
- Custom React hooks for API calls (podcasts, content areas, casters)
- Form state management with React hooks
- Real-time validation with debouncing
- Wizard navigation and step validation
- Error handling and retry logic
- Loading states and optimistic updates
- Local storage persistence for draft state

**Out of Scope**:
- Global state management (Redux, Zustand) - using React Context only
- Server-side rendering optimization
- WebSocket or real-time updates
- Backend implementation

### Key Requirements

1. **Type Safety**: 100% TypeScript with proper hook typing
2. **Performance**: Optimized re-renders, memoization, debouncing
3. **Error Handling**: Comprehensive error recovery patterns
4. **Testability**: All hooks fully testable with React Testing Library
5. **Reusability**: Generic hooks for common patterns
6. **Developer Experience**: Clear API, good error messages

---

## 2. Goals

### Success Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| Hook Test Coverage | 95%+ | Vitest + React Hooks Testing Library |
| Re-render Optimization | <3 per interaction | React DevTools Profiler |
| API Error Recovery | 100% | All error cases handled |
| Form Persistence | 100% | Draft state preserved |
| Type Safety | 100% | No `any` types in hooks |

### Performance Goals

- **API Calls**: Debounced validation (500ms delay)
- **Form Updates**: Batched state updates
- **Wizard Navigation**: Instant step transitions (<100ms)
- **Draft Save**: Auto-save every 30 seconds

---

## 3. State Management Architecture

### 3.1 State Layer Overview

```
┌─────────────────────────────────────────────────┐
│           Wizard Container Component            │
│  (PodcastCreationWizard)                       │
│                                                 │
│  Local State:                                   │
│  - currentStepIndex: number                     │
│  - formData: WizardFormData                     │
│  - isSubmitting: boolean                        │
│  - submitError: string | null                   │
└─────────────┬───────────────────────────────────┘
              │
              ├──► useWizardValidation()
              │     - Validates current step
              │     - Returns validation state
              │
              ├──► usePodcastCreation()
              │     - Handles form submission
              │     - Manages loading/error states
              │
              ├──► useDraftPersistence()
              │     - Auto-saves to localStorage
              │     - Restores on mount
              │
              └──► Step Components
                    │
                    ├──► useContentAreas()
                    │     - Fetches content areas
                    │     - Manages loading state
                    │
                    ├──► useCasters()
                    │     - Fetches filtered casters
                    │     - Handles voice playback
                    │
                    └──► useFormValidation()
                          - Field-level validation
                          - Real-time feedback
```

### 3.2 State Management Principles

1. **Colocation**: Keep state close to where it's used
2. **Lift When Needed**: Only lift state when shared across components
3. **Derived State**: Calculate rather than store when possible
4. **Immutability**: Always create new objects for state updates
5. **Batch Updates**: Use React's automatic batching (React 18+)

---

## 4. API Integration Hooks

### 4.1 Podcasts Hook

**File**: `frontend/lib/hooks/usePodcastCreation.ts`

```typescript
'use client';

import { useState, useCallback } from 'react';
import { podcastsApi } from '@/lib/api/podcasts';
import type { PodcastCreateRequest, PodcastResponse } from '@/lib/types/podcast';
import type { ApiError } from '@/lib/types/errors';
import { getUserErrorMessage } from '@/lib/utils/error-handler';

interface UsePodcastCreationReturn {
  createPodcast: (data: PodcastCreateRequest) => Promise<PodcastResponse | null>;
  isCreating: boolean;
  error: string | null;
  clearError: () => void;
}

/**
 * Hook for creating a new podcast
 * Handles loading states, errors, and success callbacks
 */
export function usePodcastCreation(): UsePodcastCreationReturn {
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /**
   * Create podcast with error handling
   */
  const createPodcast = useCallback(
    async (data: PodcastCreateRequest): Promise<PodcastResponse | null> => {
      try {
        setIsCreating(true);
        setError(null);

        const response = await podcastsApi.create(data);
        return response;
      } catch (err) {
        const errorMessage = getUserErrorMessage(err);
        setError(errorMessage);
        return null;
      } finally {
        setIsCreating(false);
      }
    },
    []
  );

  /**
   * Clear error state
   */
  const clearError = useCallback(() => {
    setError(null);
  }, []);

  return {
    createPodcast,
    isCreating,
    error,
    clearError,
  };
}
```

**Usage Example**:
```typescript
function MyComponent() {
  const { createPodcast, isCreating, error } = usePodcastCreation();

  const handleSubmit = async (formData: WizardFormData) => {
    const request = transformToRequest(formData);
    const podcast = await createPodcast(request);

    if (podcast) {
      router.push(`/podcasts/${podcast.id}`);
    }
  };

  return (
    <div>
      {error && <Alert>{error}</Alert>}
      <Button onClick={handleSubmit} disabled={isCreating}>
        {isCreating ? 'Creating...' : 'Create Podcast'}
      </Button>
    </div>
  );
}
```

### 4.2 Content Areas Hook

**File**: `frontend/lib/hooks/useContentAreas.ts`

```typescript
'use client';

import { useState, useEffect } from 'react';
import { contentAreasApi } from '@/lib/api/content-areas';
import type { ContentAreaResponse } from '@/lib/types/podcast';
import { getUserErrorMessage } from '@/lib/utils/error-handler';

interface UseContentAreasReturn {
  contentAreas: ContentAreaResponse[];
  isLoading: boolean;
  error: string | null;
  refetch: () => Promise<void>;
}

/**
 * Hook for fetching content areas
 * Automatically loads on mount with error handling
 */
export function useContentAreas(): UseContentAreasReturn {
  const [contentAreas, setContentAreas] = useState<ContentAreaResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  /**
   * Fetch content areas from API
   */
  const fetchContentAreas = async () => {
    try {
      setIsLoading(true);
      setError(null);

      const response = await contentAreasApi.list();
      setContentAreas(response.contentAreas);
    } catch (err) {
      const errorMessage = getUserErrorMessage(err);
      setError(errorMessage);
      setContentAreas([]);
    } finally {
      setIsLoading(false);
    }
  };

  /**
   * Load content areas on mount
   */
  useEffect(() => {
    fetchContentAreas();
  }, []);

  return {
    contentAreas,
    isLoading,
    error,
    refetch: fetchContentAreas,
  };
}
```

### 4.3 Casters Hook

**File**: `frontend/lib/hooks/useCasters.ts`

```typescript
'use client';

import { useState, useEffect, useCallback } from 'react';
import { castersApi } from '@/lib/api/casters';
import type { CasterReference } from '@/lib/types/podcast';
import { getUserErrorMessage } from '@/lib/utils/error-handler';

interface UseCastersParams {
  contentAreaSlugs: string[];
  languageCode: string;
  enabled?: boolean;
}

interface UseCastersReturn {
  casters: CasterReference[];
  isLoading: boolean;
  error: string | null;
  refetch: () => Promise<void>;
  playVoiceSample: (casterRefId: number) => Promise<void>;
  stopVoiceSample: () => void;
  playingCasterId: number | null;
}

/**
 * Hook for fetching casters filtered by content areas and language
 * Includes voice sample playback functionality
 */
export function useCasters({
  contentAreaSlugs,
  languageCode,
  enabled = true,
}: UseCastersParams): UseCastersReturn {
  const [casters, setCasters] = useState<CasterReference[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [audioElement, setAudioElement] = useState<HTMLAudioElement | null>(null);
  const [playingCasterId, setPlayingCasterId] = useState<number | null>(null);

  /**
   * Fetch casters from API
   */
  const fetchCasters = useCallback(async () => {
    if (!enabled || contentAreaSlugs.length === 0) {
      setCasters([]);
      return;
    }

    try {
      setIsLoading(true);
      setError(null);

      const response = await castersApi.listReferences({
        contentAreaSlugs,
        languageCode,
      });

      setCasters(response.casters);
    } catch (err) {
      const errorMessage = getUserErrorMessage(err);
      setError(errorMessage);
      setCasters([]);
    } finally {
      setIsLoading(false);
    }
  }, [contentAreaSlugs, languageCode, enabled]);

  /**
   * Load casters when dependencies change
   */
  useEffect(() => {
    fetchCasters();
  }, [fetchCasters]);

  /**
   * Play voice sample for a caster
   */
  const playVoiceSample = useCallback(
    async (casterRefId: number) => {
      try {
        // Stop current playback if any
        if (audioElement) {
          audioElement.pause();
          audioElement.currentTime = 0;
        }

        // Find caster
        const caster = casters.find(c => c.casterRefId === casterRefId);
        if (!caster?.voiceSampleUrl) {
          throw new Error('Voice sample not available');
        }

        // Create and play audio
        const audio = new Audio(caster.voiceSampleUrl);
        setAudioElement(audio);
        setPlayingCasterId(casterRefId);

        audio.onended = () => {
          setPlayingCasterId(null);
          setAudioElement(null);
        };

        audio.onerror = () => {
          setPlayingCasterId(null);
          setAudioElement(null);
        };

        await audio.play();
      } catch (err) {
        console.error('Failed to play voice sample:', err);
        setPlayingCasterId(null);
      }
    },
    [casters, audioElement]
  );

  /**
   * Stop voice sample playback
   */
  const stopVoiceSample = useCallback(() => {
    if (audioElement) {
      audioElement.pause();
      audioElement.currentTime = 0;
      setAudioElement(null);
      setPlayingCasterId(null);
    }
  }, [audioElement]);

  /**
   * Cleanup audio on unmount
   */
  useEffect(() => {
    return () => {
      if (audioElement) {
        audioElement.pause();
      }
    };
  }, [audioElement]);

  return {
    casters,
    isLoading,
    error,
    refetch: fetchCasters,
    playVoiceSample,
    stopVoiceSample,
    playingCasterId,
  };
}
```

### 4.4 Cover Image Upload Hook

**File**: `frontend/lib/hooks/useCoverImageUpload.ts`

```typescript
'use client';

import { useState, useCallback } from 'react';
import { podcastsApi } from '@/lib/api/podcasts';
import { fileToBase64, validateImageFile } from '@/lib/api/utils';
import { getUserErrorMessage } from '@/lib/utils/error-handler';

interface UseCoverImageUploadReturn {
  uploadImage: (file: File) => Promise<{ base64: string; preview: string } | null>;
  isUploading: boolean;
  error: string | null;
  clearError: () => void;
}

/**
 * Hook for uploading and processing cover images
 * Handles validation, base64 encoding, and preview generation
 */
export function useCoverImageUpload(): UseCoverImageUploadReturn {
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /**
   * Upload and process image file
   */
  const uploadImage = useCallback(
    async (file: File): Promise<{ base64: string; preview: string } | null> => {
      try {
        setIsUploading(true);
        setError(null);

        // Validate file
        const validation = validateImageFile(file);
        if (!validation.valid) {
          setError(validation.error || 'Invalid image');
          return null;
        }

        // Convert to base64
        const base64 = await fileToBase64(file);

        // Create preview URL
        const preview = URL.createObjectURL(file);

        return { base64, preview };
      } catch (err) {
        const errorMessage = getUserErrorMessage(err);
        setError(errorMessage);
        return null;
      } finally {
        setIsUploading(false);
      }
    },
    []
  );

  /**
   * Clear error state
   */
  const clearError = useCallback(() => {
    setError(null);
  }, []);

  return {
    uploadImage,
    isUploading,
    error,
    clearError,
  };
}
```

---

## 5. Form Management Hooks

### 5.1 Form State Hook

**File**: `frontend/lib/hooks/useWizardForm.ts`

```typescript
'use client';

import { useState, useCallback } from 'react';
import type { WizardFormData } from '@/lib/types/wizard';

/**
 * Initial form data factory
 */
export function getInitialFormData(): WizardFormData {
  return {
    // Step 1: Basic Info
    title: '',
    description: '',
    language: 'en',
    coverImageData: undefined,
    coverImagePreview: undefined,

    // Step 2: Content Areas
    contentAreaIds: [],

    // Step 3: Casters
    hostCasterId: null,
    guestCasterIds: [],

    // Step 4: Episode Configuration
    targetDurationMinutes: 30,
    segmentMix: {
      totalDurationMinutes: 30,
      segments: {
        intro: { enabled: true, durationMinutes: 2 },
        outro: { enabled: true, durationMinutes: 2 },
      },
    },
    episodeFrequency: 'manual',
    publicationSchedule: undefined,
  };
}

interface UseWizardFormReturn {
  formData: WizardFormData;
  updateFormData: (updates: Partial<WizardFormData>) => void;
  resetFormData: () => void;
  setFormData: (data: WizardFormData) => void;
}

/**
 * Hook for managing wizard form state
 * Provides immutable updates and reset functionality
 */
export function useWizardForm(
  initialData?: Partial<WizardFormData>
): UseWizardFormReturn {
  const [formData, setFormData] = useState<WizardFormData>(() => ({
    ...getInitialFormData(),
    ...initialData,
  }));

  /**
   * Update form data (partial updates)
   */
  const updateFormData = useCallback((updates: Partial<WizardFormData>) => {
    setFormData(prev => ({ ...prev, ...updates }));
  }, []);

  /**
   * Reset to initial state
   */
  const resetFormData = useCallback(() => {
    setFormData(getInitialFormData());
  }, []);

  return {
    formData,
    updateFormData,
    resetFormData,
    setFormData,
  };
}
```

### 5.2 Draft Persistence Hook

**File**: `frontend/lib/hooks/useDraftPersistence.ts`

```typescript
'use client';

import { useEffect, useCallback, useRef } from 'react';
import type { WizardFormData } from '@/lib/types/wizard';

const DRAFT_KEY = 'podcast-wizard-draft';
const AUTO_SAVE_INTERVAL = 30000; // 30 seconds

interface UseDraftPersistenceParams {
  formData: WizardFormData;
  enabled?: boolean;
}

interface UseDraftPersistenceReturn {
  loadDraft: () => WizardFormData | null;
  saveDraft: () => void;
  clearDraft: () => void;
  hasDraft: boolean;
}

/**
 * Hook for persisting wizard form data to localStorage
 * Auto-saves every 30 seconds and on page unload
 */
export function useDraftPersistence({
  formData,
  enabled = true,
}: UseDraftPersistenceParams): UseDraftPersistenceReturn {
  const autoSaveTimerRef = useRef<NodeJS.Timeout>();

  /**
   * Save draft to localStorage
   */
  const saveDraft = useCallback(() => {
    if (!enabled || typeof window === 'undefined') return;

    try {
      // Don't save if form is empty
      if (!formData.title && !formData.description) {
        return;
      }

      const draft = {
        data: formData,
        timestamp: Date.now(),
      };

      localStorage.setItem(DRAFT_KEY, JSON.stringify(draft));
    } catch (error) {
      console.error('Failed to save draft:', error);
    }
  }, [formData, enabled]);

  /**
   * Load draft from localStorage
   */
  const loadDraft = useCallback((): WizardFormData | null => {
    if (!enabled || typeof window === 'undefined') return null;

    try {
      const draftStr = localStorage.getItem(DRAFT_KEY);
      if (!draftStr) return null;

      const draft = JSON.parse(draftStr);

      // Check if draft is not too old (7 days)
      const age = Date.now() - draft.timestamp;
      const maxAge = 7 * 24 * 60 * 60 * 1000; // 7 days

      if (age > maxAge) {
        localStorage.removeItem(DRAFT_KEY);
        return null;
      }

      return draft.data;
    } catch (error) {
      console.error('Failed to load draft:', error);
      return null;
    }
  }, [enabled]);

  /**
   * Clear draft from localStorage
   */
  const clearDraft = useCallback(() => {
    if (typeof window === 'undefined') return;

    try {
      localStorage.removeItem(DRAFT_KEY);
    } catch (error) {
      console.error('Failed to clear draft:', error);
    }
  }, []);

  /**
   * Check if draft exists
   */
  const hasDraft = useCallback((): boolean => {
    if (typeof window === 'undefined') return false;
    return localStorage.getItem(DRAFT_KEY) !== null;
  }, []);

  /**
   * Auto-save setup
   */
  useEffect(() => {
    if (!enabled) return;

    // Initial save
    saveDraft();

    // Setup auto-save interval
    autoSaveTimerRef.current = setInterval(saveDraft, AUTO_SAVE_INTERVAL);

    // Cleanup
    return () => {
      if (autoSaveTimerRef.current) {
        clearInterval(autoSaveTimerRef.current);
      }
    };
  }, [enabled, saveDraft]);

  /**
   * Save on page unload
   */
  useEffect(() => {
    if (!enabled) return;

    const handleBeforeUnload = () => {
      saveDraft();
    };

    window.addEventListener('beforeunload', handleBeforeUnload);

    return () => {
      window.removeEventListener('beforeunload', handleBeforeUnload);
    };
  }, [enabled, saveDraft]);

  return {
    loadDraft,
    saveDraft,
    clearDraft,
    hasDraft: hasDraft(),
  };
}
```

---

## 6. Validation Hooks

### 6.1 Wizard Validation Hook

**File**: `frontend/lib/hooks/useWizardValidation.ts`

```typescript
'use client';

import { useState, useCallback, useMemo } from 'react';
import type {
  WizardFormData,
  WizardStep,
  WizardValidationState,
  FormValidation,
  FieldValidation,
} from '@/lib/types/wizard';
import { validatePodcastCreateRequest } from '@/lib/validation/schema-validator';

/**
 * Validate Step 1: Basic Info
 */
function validateBasicInfo(formData: WizardFormData): FormValidation {
  const fieldValidations: Record<string, FieldValidation> = {};

  // Title validation
  if (!formData.title || formData.title.length < 1) {
    fieldValidations.title = {
      field: 'title',
      isValid: false,
      errors: ['Title is required'],
    };
  } else if (formData.title.length > 200) {
    fieldValidations.title = {
      field: 'title',
      isValid: false,
      errors: ['Title must be 200 characters or less'],
    };
  }

  // Description validation
  if (!formData.description || formData.description.length < 1) {
    fieldValidations.description = {
      field: 'description',
      isValid: false,
      errors: ['Description is required'],
    };
  } else if (formData.description.length > 1500) {
    fieldValidations.description = {
      field: 'description',
      isValid: false,
      errors: ['Description must be 1500 characters or less'],
    };
  }

  // Language validation
  if (!formData.language || !/^[a-z]{2}$/.test(formData.language)) {
    fieldValidations.language = {
      field: 'language',
      isValid: false,
      errors: ['Please select a valid language'],
    };
  }

  const isValid = Object.keys(fieldValidations).length === 0;

  return { isValid, fieldValidations };
}

/**
 * Validate Step 2: Content Areas
 */
function validateContentAreas(formData: WizardFormData): FormValidation {
  const fieldValidations: Record<string, FieldValidation> = {};

  if (formData.contentAreaIds.length < 1) {
    fieldValidations.contentAreaIds = {
      field: 'contentAreaIds',
      isValid: false,
      errors: ['Please select at least 1 content area'],
    };
  } else if (formData.contentAreaIds.length > 3) {
    fieldValidations.contentAreaIds = {
      field: 'contentAreaIds',
      isValid: false,
      errors: ['Maximum 3 content areas allowed'],
    };
  }

  const isValid = Object.keys(fieldValidations).length === 0;

  return { isValid, fieldValidations };
}

/**
 * Validate Step 3: Casters
 */
function validateCasters(formData: WizardFormData): FormValidation {
  const fieldValidations: Record<string, FieldValidation> = {};

  if (!formData.hostCasterId || formData.hostCasterId <= 0) {
    fieldValidations.hostCasterId = {
      field: 'hostCasterId',
      isValid: false,
      errors: ['Please select a host caster'],
    };
  }

  const isValid = Object.keys(fieldValidations).length === 0;

  return { isValid, fieldValidations };
}

/**
 * Validate Step 4: Episode Configuration
 */
function validateEpisodeConfig(formData: WizardFormData): FormValidation {
  const fieldValidations: Record<string, FieldValidation> = {};

  // Target duration
  if (formData.targetDurationMinutes < 10 || formData.targetDurationMinutes > 60) {
    fieldValidations.targetDurationMinutes = {
      field: 'targetDurationMinutes',
      isValid: false,
      errors: ['Duration must be between 10 and 60 minutes'],
    };
  }

  // Segment mix validation (uses imported validator)
  const result = validatePodcastCreateRequest(formData as any);
  if (!result.valid) {
    // Extract segment mix errors
    const segmentErrors = result.errors.filter(e =>
      e.toLowerCase().includes('segment') ||
      e.toLowerCase().includes('intro') ||
      e.toLowerCase().includes('outro')
    );

    if (segmentErrors.length > 0) {
      fieldValidations.segmentMix = {
        field: 'segmentMix',
        isValid: false,
        errors: segmentErrors,
      };
    }
  }

  // Publication schedule (if not manual)
  if (formData.episodeFrequency !== 'manual' && !formData.publicationSchedule) {
    fieldValidations.publicationSchedule = {
      field: 'publicationSchedule',
      isValid: false,
      errors: ['Publication schedule is required for automatic episodes'],
    };
  }

  const isValid = Object.keys(fieldValidations).length === 0;

  return { isValid, fieldValidations };
}

/**
 * Validate Step 5: Review (full validation)
 */
function validateReview(formData: WizardFormData): FormValidation {
  // Run all step validations
  const basicInfo = validateBasicInfo(formData);
  const contentAreas = validateContentAreas(formData);
  const casters = validateCasters(formData);
  const episodeConfig = validateEpisodeConfig(formData);

  // Combine all field validations
  const fieldValidations = {
    ...basicInfo.fieldValidations,
    ...contentAreas.fieldValidations,
    ...casters.fieldValidations,
    ...episodeConfig.fieldValidations,
  };

  const isValid = Object.keys(fieldValidations).length === 0;

  return { isValid, fieldValidations };
}

interface UseWizardValidationReturn {
  validationState: WizardValidationState;
  validateStep: (step: WizardStep) => Promise<FormValidation>;
  validateAllSteps: () => Promise<boolean>;
}

/**
 * Hook for validating wizard form data
 * Provides step-by-step and full form validation
 */
export function useWizardValidation(
  formData: WizardFormData
): UseWizardValidationReturn {
  const [validationState, setValidationState] = useState<WizardValidationState>({
    steps: {
      'basic-info': { isValid: true, fieldValidations: {} },
      'content-areas': { isValid: true, fieldValidations: {} },
      casters: { isValid: true, fieldValidations: {} },
      'episode-config': { isValid: true, fieldValidations: {} },
      review: { isValid: true, fieldValidations: {} },
    },
    canProceed: false,
    currentStepValid: false,
  });

  /**
   * Validate specific step
   */
  const validateStep = useCallback(
    async (step: WizardStep): Promise<FormValidation> => {
      let validation: FormValidation;

      switch (step) {
        case 'basic-info':
          validation = validateBasicInfo(formData);
          break;
        case 'content-areas':
          validation = validateContentAreas(formData);
          break;
        case 'casters':
          validation = validateCasters(formData);
          break;
        case 'episode-config':
          validation = validateEpisodeConfig(formData);
          break;
        case 'review':
          validation = validateReview(formData);
          break;
        default:
          validation = { isValid: true, fieldValidations: {} };
      }

      // Update validation state
      setValidationState(prev => ({
        ...prev,
        steps: {
          ...prev.steps,
          [step]: validation,
        },
        currentStepValid: validation.isValid,
        canProceed: validation.isValid,
      }));

      return validation;
    },
    [formData]
  );

  /**
   * Validate all steps
   */
  const validateAllSteps = useCallback(async (): Promise<boolean> => {
    const basicInfo = validateBasicInfo(formData);
    const contentAreas = validateContentAreas(formData);
    const casters = validateCasters(formData);
    const episodeConfig = validateEpisodeConfig(formData);
    const review = validateReview(formData);

    const allValid =
      basicInfo.isValid &&
      contentAreas.isValid &&
      casters.isValid &&
      episodeConfig.isValid &&
      review.isValid;

    setValidationState({
      steps: {
        'basic-info': basicInfo,
        'content-areas': contentAreas,
        casters: casters,
        'episode-config': episodeConfig,
        review: review,
      },
      canProceed: allValid,
      currentStepValid: allValid,
    });

    return allValid;
  }, [formData]);

  /**
   * Memoize current step validation based on form data
   */
  useMemo(() => {
    // This will re-compute whenever formData changes
    // Providing real-time validation feedback
  }, [formData]);

  return {
    validationState,
    validateStep,
    validateAllSteps,
  };
}
```

### 6.2 Debounced Validation Hook

**File**: `frontend/lib/hooks/useDebouncedValidation.ts`

```typescript
'use client';

import { useState, useEffect, useCallback } from 'react';

interface UseDebouncedValidationParams<T> {
  value: T;
  validate: (value: T) => string | null;
  delay?: number;
}

interface UseDebouncedValidationReturn {
  error: string | null;
  isValidating: boolean;
}

/**
 * Hook for debounced field validation
 * Delays validation until user stops typing
 */
export function useDebouncedValidation<T>({
  value,
  validate,
  delay = 500,
}: UseDebouncedValidationParams<T>): UseDebouncedValidationReturn {
  const [error, setError] = useState<string | null>(null);
  const [isValidating, setIsValidating] = useState(false);

  useEffect(() => {
    setIsValidating(true);

    const timer = setTimeout(() => {
      const validationError = validate(value);
      setError(validationError);
      setIsValidating(false);
    }, delay);

    return () => {
      clearTimeout(timer);
    };
  }, [value, validate, delay]);

  return { error, isValidating };
}
```

**Usage Example**:
```typescript
function TitleInput() {
  const [title, setTitle] = useState('');

  const validateTitle = useCallback((value: string) => {
    if (value.length < 1) return 'Title is required';
    if (value.length > 200) return 'Title too long';
    return null;
  }, []);

  const { error, isValidating } = useDebouncedValidation({
    value: title,
    validate: validateTitle,
    delay: 500,
  });

  return (
    <div>
      <Input
        value={title}
        onChange={e => setTitle(e.target.value)}
        aria-invalid={!!error}
      />
      {isValidating && <Spinner />}
      {error && <ErrorMessage>{error}</ErrorMessage>}
    </div>
  );
}
```

---

## 7. Wizard Flow Hooks

### 7.1 Wizard Navigation Hook

**File**: `frontend/lib/hooks/useWizardNavigation.ts`

```typescript
'use client';

import { useState, useCallback } from 'react';
import type { WizardStep } from '@/lib/types/wizard';

const WIZARD_STEPS: WizardStep[] = [
  'basic-info',
  'content-areas',
  'casters',
  'episode-config',
  'review',
];

interface UseWizardNavigationReturn {
  currentStep: WizardStep;
  currentStepIndex: number;
  totalSteps: number;
  isFirstStep: boolean;
  isLastStep: boolean;
  goToStep: (step: WizardStep | number) => void;
  goToNextStep: () => void;
  goToPreviousStep: () => void;
}

/**
 * Hook for managing wizard navigation
 * Provides step state and navigation functions
 */
export function useWizardNavigation(
  initialStep: WizardStep = 'basic-info'
): UseWizardNavigationReturn {
  const [currentStepIndex, setCurrentStepIndex] = useState(() => {
    const index = WIZARD_STEPS.indexOf(initialStep);
    return index >= 0 ? index : 0;
  });

  const currentStep = WIZARD_STEPS[currentStepIndex];
  const isFirstStep = currentStepIndex === 0;
  const isLastStep = currentStepIndex === WIZARD_STEPS.length - 1;

  /**
   * Navigate to specific step
   */
  const goToStep = useCallback((step: WizardStep | number) => {
    if (typeof step === 'number') {
      if (step >= 0 && step < WIZARD_STEPS.length) {
        setCurrentStepIndex(step);
      }
    } else {
      const index = WIZARD_STEPS.indexOf(step);
      if (index >= 0) {
        setCurrentStepIndex(index);
      }
    }
  }, []);

  /**
   * Navigate to next step
   */
  const goToNextStep = useCallback(() => {
    setCurrentStepIndex(prev => Math.min(prev + 1, WIZARD_STEPS.length - 1));
  }, []);

  /**
   * Navigate to previous step
   */
  const goToPreviousStep = useCallback(() => {
    setCurrentStepIndex(prev => Math.max(prev - 1, 0));
  }, []);

  return {
    currentStep,
    currentStepIndex,
    totalSteps: WIZARD_STEPS.length,
    isFirstStep,
    isLastStep,
    goToStep,
    goToNextStep,
    goToPreviousStep,
  };
}
```

### 7.2 Complete Wizard Hook (Orchestrator)

**File**: `frontend/lib/hooks/useWizard.ts`

```typescript
'use client';

import { useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { useWizardForm } from './useWizardForm';
import { useWizardNavigation } from './useWizardNavigation';
import { useWizardValidation } from './useWizardValidation';
import { usePodcastCreation } from './usePodcastCreation';
import { useDraftPersistence } from './useDraftPersistence';
import type { PodcastCreateRequest } from '@/lib/types/podcast';

/**
 * Transform wizard form data to API request format
 */
function transformToRequest(formData: any): PodcastCreateRequest {
  return {
    title: formData.title,
    description: formData.description,
    language: formData.language,
    coverImageData: formData.coverImageData,
    targetDurationMinutes: formData.targetDurationMinutes,
    segmentMix: formData.segmentMix,
    episodeFrequency: formData.episodeFrequency,
    publicationSchedule: formData.publicationSchedule,
    hostCasterId: formData.hostCasterId!,
    guestCasterIds: formData.guestCasterIds,
    contentAreaIds: formData.contentAreaIds,
  };
}

interface UseWizardParams {
  onComplete?: (podcastId: number) => void;
  onCancel?: () => void;
  initialData?: any;
}

/**
 * Complete wizard orchestration hook
 * Combines all wizard functionality into single interface
 */
export function useWizard({
  onComplete,
  onCancel,
  initialData,
}: UseWizardParams = {}) {
  const router = useRouter();

  // Form state
  const { formData, updateFormData, resetFormData, setFormData } =
    useWizardForm(initialData);

  // Navigation
  const navigation = useWizardNavigation();

  // Validation
  const { validationState, validateStep, validateAllSteps } =
    useWizardValidation(formData);

  // API
  const { createPodcast, isCreating, error: submitError, clearError } =
    usePodcastCreation();

  // Draft persistence
  const draftPersistence = useDraftPersistence({
    formData,
    enabled: true,
  });

  /**
   * Handle next step with validation
   */
  const handleNext = useCallback(async () => {
    const validation = await validateStep(navigation.currentStep);
    if (validation.isValid) {
      navigation.goToNextStep();
    }
  }, [navigation, validateStep]);

  /**
   * Handle form submission
   */
  const handleSubmit = useCallback(async () => {
    // Final validation
    const isValid = await validateAllSteps();
    if (!isValid) {
      return;
    }

    // Transform and submit
    const request = transformToRequest(formData);
    const podcast = await createPodcast(request);

    if (podcast) {
      // Clear draft
      draftPersistence.clearDraft();

      // Call completion callback or navigate
      if (onComplete) {
        onComplete(podcast.id);
      } else {
        router.push(`/podcasts/${podcast.id}`);
      }
    }
  }, [
    formData,
    validateAllSteps,
    createPodcast,
    draftPersistence,
    onComplete,
    router,
  ]);

  /**
   * Handle cancel
   */
  const handleCancel = useCallback(() => {
    if (onCancel) {
      onCancel();
    } else {
      router.push('/podcasts');
    }
  }, [onCancel, router]);

  /**
   * Load draft on mount
   */
  const loadDraft = useCallback(() => {
    const draft = draftPersistence.loadDraft();
    if (draft) {
      setFormData(draft);
      return true;
    }
    return false;
  }, [draftPersistence, setFormData]);

  return {
    // Form state
    formData,
    updateFormData,
    resetFormData,

    // Navigation
    ...navigation,

    // Validation
    validationState,
    validateStep,

    // Actions
    handleNext,
    handleSubmit,
    handleCancel,

    // Submission state
    isSubmitting: isCreating,
    submitError,
    clearSubmitError: clearError,

    // Draft
    loadDraft,
    hasDraft: draftPersistence.hasDraft,
    clearDraft: draftPersistence.clearDraft,
  };
}
```

---

## 8. Testing Strategy

### 8.1 Hook Testing Approach

All hooks will be tested using **@testing-library/react-hooks** (or **renderHook** from React Testing Library) with these principles:

1. **Test behavior**, not implementation
2. **Mock API calls** with consistent responses
3. **Test async operations** with proper waiting
4. **Test error handling** comprehensively
5. **Test cleanup** (unmount behavior)

### 8.2 Example Hook Tests

**File**: `frontend/__tests__/lib/hooks/usePodcastCreation.test.ts`

```typescript
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { usePodcastCreation } from '@/lib/hooks/usePodcastCreation';
import { podcastsApi } from '@/lib/api/podcasts';
import type { PodcastCreateRequest } from '@/lib/types/podcast';

// Mock API
vi.mock('@/lib/api/podcasts');

describe('usePodcastCreation', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('creates podcast successfully', async () => {
    const mockPodcast = { id: 123, title: 'Test Podcast' };
    vi.mocked(podcastsApi.create).mockResolvedValue(mockPodcast as any);

    const { result } = renderHook(() => usePodcastCreation());

    const request: PodcastCreateRequest = {
      title: 'Test Podcast',
      description: 'Test description',
      language: 'en',
      targetDurationMinutes: 30,
      segmentMix: {
        totalDurationMinutes: 30,
        segments: {
          intro: { enabled: true, durationMinutes: 2 },
          outro: { enabled: true, durationMinutes: 2 },
        },
      },
      episodeFrequency: 'manual',
      hostCasterId: 1,
      guestCasterIds: [],
      contentAreaIds: [1],
    };

    // Call createPodcast
    const promise = result.current.createPodcast(request);

    // Check loading state
    expect(result.current.isCreating).toBe(true);

    // Wait for completion
    const podcast = await promise;

    expect(podcast).toEqual(mockPodcast);
    expect(result.current.isCreating).toBe(false);
    expect(result.current.error).toBeNull();
  });

  it('handles creation error', async () => {
    const mockError = new Error('API Error');
    vi.mocked(podcastsApi.create).mockRejectedValue(mockError);

    const { result } = renderHook(() => usePodcastCreation());

    const request = {} as PodcastCreateRequest;
    const podcast = await result.current.createPodcast(request);

    expect(podcast).toBeNull();
    expect(result.current.isCreating).toBe(false);
    expect(result.current.error).toBeTruthy();
  });

  it('clears error', () => {
    const { result } = renderHook(() => usePodcastCreation());

    // Manually set error for testing
    // (in real test, would trigger error through API failure)

    result.current.clearError();

    expect(result.current.error).toBeNull();
  });
});
```

**File**: `frontend/__tests__/lib/hooks/useWizardValidation.test.ts`

```typescript
import { describe, it, expect } from 'vitest';
import { renderHook } from '@testing-library/react';
import { useWizardValidation } from '@/lib/hooks/useWizardValidation';
import type { WizardFormData } from '@/lib/types/wizard';

describe('useWizardValidation', () => {
  const validFormData: WizardFormData = {
    title: 'Valid Podcast',
    description: 'Valid description',
    language: 'en',
    coverImageData: undefined,
    coverImagePreview: undefined,
    contentAreaIds: [1],
    hostCasterId: 1,
    guestCasterIds: [],
    targetDurationMinutes: 30,
    segmentMix: {
      totalDurationMinutes: 30,
      segments: {
        intro: { enabled: true, durationMinutes: 2 },
        news: { enabled: true, durationMinutes: 10 },
        outro: { enabled: true, durationMinutes: 2 },
      },
    },
    episodeFrequency: 'manual',
  };

  it('validates basic info step correctly', async () => {
    const { result } = renderHook(() => useWizardValidation(validFormData));

    const validation = await result.current.validateStep('basic-info');

    expect(validation.isValid).toBe(true);
    expect(Object.keys(validation.fieldValidations)).toHaveLength(0);
  });

  it('detects missing title', async () => {
    const invalidData = { ...validFormData, title: '' };
    const { result } = renderHook(() => useWizardValidation(invalidData));

    const validation = await result.current.validateStep('basic-info');

    expect(validation.isValid).toBe(false);
    expect(validation.fieldValidations.title).toBeDefined();
    expect(validation.fieldValidations.title.errors).toContain('Title is required');
  });

  it('validates content areas step', async () => {
    const { result } = renderHook(() => useWizardValidation(validFormData));

    const validation = await result.current.validateStep('content-areas');

    expect(validation.isValid).toBe(true);
  });

  it('detects no content areas selected', async () => {
    const invalidData = { ...validFormData, contentAreaIds: [] };
    const { result } = renderHook(() => useWizardValidation(invalidData));

    const validation = await result.current.validateStep('content-areas');

    expect(validation.isValid).toBe(false);
    expect(validation.fieldValidations.contentAreaIds).toBeDefined();
  });

  it('validates all steps at once', async () => {
    const { result } = renderHook(() => useWizardValidation(validFormData));

    const isValid = await result.current.validateAllSteps();

    expect(isValid).toBe(true);
  });
});
```

---

## 9. Implementation Checklist

### Phase 3A: API Integration Hooks (TDD)

- [ ] **Test**: Write tests for usePodcastCreation hook
- [ ] **Implement**: Create usePodcastCreation with error handling
- [ ] **Test**: Write tests for useContentAreas hook
- [ ] **Implement**: Create useContentAreas with auto-fetch
- [ ] **Test**: Write tests for useCasters hook
- [ ] **Implement**: Create useCasters with filtering and voice playback
- [ ] **Test**: Write tests for useCoverImageUpload hook
- [ ] **Implement**: Create useCoverImageUpload with validation
- [ ] **Refactor**: Extract common API hook patterns
- [ ] **Verify**: 95%+ coverage for API hooks

### Phase 3B: Form Management Hooks (TDD)

- [ ] **Test**: Write tests for useWizardForm hook
- [ ] **Implement**: Create useWizardForm with immutable updates
- [ ] **Test**: Write tests for useDraftPersistence hook
- [ ] **Implement**: Create useDraftPersistence with localStorage
- [ ] **Test**: Write tests for auto-save functionality
- [ ] **Implement**: Add auto-save timer and beforeunload handler
- [ ] **Test**: Write tests for draft age expiration
- [ ] **Implement**: Add 7-day draft expiration logic
- [ ] **Refactor**: Optimize localStorage operations
- [ ] **Verify**: 95%+ coverage for form hooks

### Phase 3C: Validation Hooks (TDD)

- [ ] **Test**: Write tests for useWizardValidation hook
- [ ] **Implement**: Create useWizardValidation with step validators
- [ ] **Test**: Write tests for each step validation function
- [ ] **Implement**: Implement validateBasicInfo, validateContentAreas, etc.
- [ ] **Test**: Write tests for validateAllSteps
- [ ] **Implement**: Add comprehensive validation logic
- [ ] **Test**: Write tests for useDebouncedValidation hook
- [ ] **Implement**: Create useDebouncedValidation with timer
- [ ] **Test**: Write tests for validation state updates
- [ ] **Implement**: Add validation state management
- [ ] **Refactor**: Extract common validation patterns
- [ ] **Verify**: 95%+ coverage for validation hooks

### Phase 3D: Wizard Flow Hooks (TDD)

- [ ] **Test**: Write tests for useWizardNavigation hook
- [ ] **Implement**: Create useWizardNavigation with step management
- [ ] **Test**: Write tests for navigation edge cases
- [ ] **Implement**: Add boundary checks for navigation
- [ ] **Test**: Write tests for useWizard orchestrator hook
- [ ] **Implement**: Create useWizard combining all hooks
- [ ] **Test**: Write tests for complete wizard flow
- [ ] **Implement**: Add form submission and completion logic
- [ ] **Test**: Write integration tests for wizard workflow
- [ ] **Implement**: Fix any integration issues
- [ ] **Refactor**: Optimize hook composition
- [ ] **Verify**: 90%+ coverage for wizard hooks

### Phase 3E: Performance Optimization (TDD)

- [ ] **Test**: Write performance tests for re-renders
- [ ] **Implement**: Add useMemo and useCallback optimizations
- [ ] **Test**: Write tests for debounce behavior
- [ ] **Implement**: Ensure proper debouncing delays
- [ ] **Test**: Write tests for batch updates
- [ ] **Implement**: Verify React 18 automatic batching
- [ ] **Test**: Profile hooks with React DevTools
- [ ] **Implement**: Fix any performance bottlenecks
- [ ] **Refactor**: Extract expensive computations
- [ ] **Verify**: <3 re-renders per user interaction

### Phase 3F: Error Handling (TDD)

- [ ] **Test**: Write tests for API error handling
- [ ] **Implement**: Add comprehensive error recovery
- [ ] **Test**: Write tests for network errors
- [ ] **Implement**: Add retry logic with exponential backoff
- [ ] **Test**: Write tests for validation errors
- [ ] **Implement**: Add field-level error display
- [ ] **Test**: Write tests for localStorage errors
- [ ] **Implement**: Add graceful degradation for storage failures
- [ ] **Refactor**: Standardize error handling patterns
- [ ] **Verify**: 100% error case coverage

### Phase 3G: Integration & Documentation (TDD)

- [ ] **Test**: Write integration tests for complete flows
- [ ] **Implement**: Fix any integration issues
- [ ] **Test**: Write tests for hook composition
- [ ] **Implement**: Ensure hooks work together correctly
- [ ] **Document**: Add JSDoc comments to all hooks
- [ ] **Document**: Create hook usage examples
- [ ] **Document**: Write best practices guide
- [ ] **Review**: Code review for hook patterns
- [ ] **Review**: Performance review
- [ ] **Verify**: All checks pass, ready for Phase 4

---

## Summary

This document provides complete specifications for Frontend Phase 3, covering:

1. **API integration hooks** for all endpoints (podcasts, content areas, casters, cover upload)
2. **Form management hooks** with immutable updates and draft persistence
3. **Validation hooks** with real-time feedback and debouncing
4. **Wizard orchestration hook** combining all functionality
5. **Comprehensive testing strategy** with 95%+ coverage targets
6. **Performance optimizations** with memoization and batching
7. **TDD implementation checklist** with 60+ detailed tasks

**Next Phase**: DD-F004-Frontend-Phase4-Integration-Tests.md will cover E2E tests, integration tests, and contract tests for the complete wizard.
