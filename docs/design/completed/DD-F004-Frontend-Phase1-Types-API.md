# DD-F004-Frontend-Phase1-Types-API.md

**Design Document: Podcast Creation Wizard - Frontend Phase 1: TypeScript Types & API Client**

**Status**: Draft
**Created**: 2025-11-06
**Last Updated**: 2025-11-06
**Author**: Claude (AI Assistant)
**Related Documents**:
- DD-F004-Backend-Podcast-Creation-Wizard.md (Database & Models)
- DD-F004-Backend-Phase2-Schemas-Services.md (Schemas & Services)
- DD-F004-Backend-Phase3-API-Endpoints.md (API Endpoints)
- DD-F004-Backend-Phase4-Scheduling-Integration.md (Scheduling)

---

## Table of Contents

1. [Overview](#overview)
2. [Goals](#goals)
3. [TypeScript Type System](#typescript-type-system)
4. [API Client Implementation](#api-client-implementation)
5. [Error Handling](#error-handling)
6. [Contract Validation](#contract-validation)
7. [Testing Strategy](#testing-strategy)
8. [Implementation Checklist](#implementation-checklist)

---

## 1. Overview

### Purpose

This document specifies the TypeScript type system and API client implementation for the podcast creation wizard. It ensures type safety, contract compliance with backend schemas, and provides a robust foundation for frontend components.

### Scope

**In Scope**:
- Complete TypeScript type definitions matching backend Pydantic schemas
- API client with all 12+ endpoint implementations
- Request/response interfaces with camelCase conventions
- Error handling types and utilities
- File upload handling (cover images)
- Binary data streaming (avatars, voice samples)
- Contract validation utilities

**Out of Scope**:
- React components (Phase 2)
- State management hooks (Phase 3)
- Integration tests (Phase 4)
- Backend implementation

### Key Requirements

1. **Type Safety**: 100% TypeScript coverage with strict mode
2. **CamelCase Consistency**: All API interfaces use camelCase (frontend convention)
3. **Backend Contract Compliance**: Types match backend Pydantic schemas exactly
4. **Error Handling**: Comprehensive error types covering all failure modes
5. **File Handling**: Support for base64 image encoding/decoding
6. **Streaming**: Handle binary data streaming for avatars/voice samples
7. **Validation**: Client-side validation matching backend rules

---

## 2. Goals

### Success Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| Type Coverage | 100% | No `any` types in production code |
| Contract Compliance | 100% | All types match backend schemas |
| Error Handling | 100% | All API errors typed and handled |
| Test Coverage | 90%+ | Unit tests for all API functions |
| Documentation | 100% | JSDoc comments for all public APIs |

### Non-Goals

- Runtime type validation (use zod if needed later)
- GraphQL integration
- WebSocket support
- Offline caching

---

## 3. TypeScript Type System

### 3.1 Core Domain Types

#### 3.1.1 Podcast Types

**File**: `frontend/lib/types/podcast.ts`

```typescript
/**
 * Podcast creation request matching backend PodcastCreateRequest schema
 */
export interface PodcastCreateRequest {
  title: string;                           // 1-200 chars
  description: string;                     // 1-1500 chars
  language: string;                        // ISO 639-1 code (e.g., "en")
  coverImageData?: string;                 // Base64 encoded image, max 4MB
  targetDurationMinutes: number;           // 10-60 minutes
  segmentMix: SegmentMix;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule?: PublicationSchedule;
  hostCasterId: number;                    // Must be > 0
  guestCasterIds: number[];                // Unlimited selection
  contentAreaIds: number[];                // 1-3 content areas
}

/**
 * Podcast response from backend (includes generated fields)
 */
export interface PodcastResponse {
  id: number;
  userId: number;
  title: string;
  description: string;
  language: string;
  coverImageUrl?: string;                  // URL to GET /podcasts/{id}/cover
  targetDurationMinutes: number;
  segmentMix: SegmentMix;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule?: PublicationSchedule;
  hostCaster: CasterInstance;              // Full caster object
  guestCasters: CasterInstance[];
  contentAreas: ContentAreaResponse[];
  isPublic: boolean;
  isArchived: boolean;
  createdAt: string;                       // ISO 8601 datetime
  updatedAt: string;
  archivedAt?: string;
}

/**
 * Podcast update request (all fields optional)
 */
export interface PodcastUpdateRequest {
  title?: string;
  description?: string;
  language?: string;
  coverImageData?: string;
  targetDurationMinutes?: number;
  segmentMix?: SegmentMix;
  episodeFrequency?: EpisodeFrequency;
  publicationSchedule?: PublicationSchedule;
  hostCasterId?: number;
  guestCasterIds?: number[];
  contentAreaIds?: number[];
}

/**
 * Paginated podcast list response
 */
export interface PodcastListResponse {
  podcasts: PodcastResponse[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}
```

#### 3.1.2 Segment Mix Types

```typescript
/**
 * Segment configuration with duration
 */
export interface SegmentConfig {
  enabled: boolean;
  durationMinutes: number;                 // 1-30 minutes
}

/**
 * Complete segment mix configuration
 * Rules enforced:
 * 1. Intro and outro mandatory (always enabled)
 * 2. At least one of news OR topics must be enabled
 * 3. Intermission only if BOTH news and topics enabled
 * 4. Total duration: sum(enabled segments) + overhead ≤ totalDurationMinutes
 */
export interface SegmentMix {
  totalDurationMinutes: number;            // 10-60 minutes
  segments: {
    intro: SegmentConfig;                  // Mandatory
    news?: SegmentConfig;                  // Optional
    mainTransition?: SegmentConfig;        // Optional (if news → topics)
    topics?: SegmentConfig;                // Optional
    intermission?: SegmentConfig;          // Optional (requires news AND topics)
    quickTransition?: SegmentConfig;       // Optional (if intermission → outro)
    outro: SegmentConfig;                  // Mandatory
  };
}

/**
 * Validation result for segment mix
 */
export interface SegmentMixValidation {
  isValid: boolean;
  errors: string[];
  totalContentMinutes: number;
  totalWithOverhead: number;
}
```

#### 3.1.3 Publication Schedule Types

```typescript
/**
 * Episode frequency options
 */
export type EpisodeFrequency =
  | "daily"
  | "weekly"
  | "weekly_custom"
  | "monthly"
  | "manual";

/**
 * Day of week using ISO 8601 standard (1 = Monday, 7 = Sunday)
 * Matches backend Python convention for consistent scheduling
 */
export type DayOfWeek = 1 | 2 | 3 | 4 | 5 | 6 | 7;

/**
 * Convert JavaScript Date.getDay() (0=Sunday, 6=Saturday) to ISO 8601 (1=Monday, 7=Sunday)
 */
export function jsWeekdayToIso(jsDay: number): DayOfWeek {
  return (jsDay === 0 ? 7 : jsDay) as DayOfWeek;
}

/**
 * Convert ISO 8601 day (1=Monday, 7=Sunday) to JavaScript Date.getDay() (0=Sunday, 6=Saturday)
 */
export function isoWeekdayToJs(isoDay: DayOfWeek): number {
  return isoDay === 7 ? 0 : isoDay;
}

/**
 * Get human-readable day name from ISO 8601 day number
 */
export function getDayName(isoDay: DayOfWeek): string {
  const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
  return days[isoDay - 1];
}

/**
 * Publication schedule configuration
 * Required for all frequencies EXCEPT manual
 */
export interface PublicationSchedule {
  timeOfDay: string;                       // "HH:MM" format (24-hour)
  dayOfWeek?: DayOfWeek;                   // Required for weekly (1-7, ISO 8601)
  days?: DayOfWeek[];                      // Required for weekly_custom (1-7, ISO 8601)
  dayOfMonth?: number;                     // Required for monthly (1-31)
}

/**
 * Validation result for publication schedule
 */
export interface ScheduleValidation {
  isValid: boolean;
  errors: string[];
}
```

#### 3.1.4 Caster Types

```typescript
/**
 * Caster reference (master template)
 */
export interface CasterReference {
  casterRefId: number;
  contentAreaSlug: string;
  casterName: string;
  casterBio: string;
  personalityTraits?: string;
  expertiseAreas?: string[];
  voiceFilename: string;
  languageCode: string;
  isActive: boolean;
  avatarUrl?: string;                      // URL to GET /casters/references/{id}/avatar
  voiceSampleUrl?: string;                 // URL to GET /casters/references/{id}/voice-sample
  createdAt: string;
}

/**
 * Caster instance (podcast-specific)
 */
export interface CasterInstance {
  casterId: number;
  podcastId: number;
  casterRefId: number;
  casterType: "host" | "guest";
  reference: CasterReference;              // Embedded reference data
  avatarUrl?: string;                      // Custom avatar if uploaded
  voiceFilename?: string;                  // Custom voice if uploaded
  createdAt: string;
}

/**
 * Caster reference list response (filtered by content areas)
 */
export interface CasterReferenceListResponse {
  casters: CasterReference[];
  total: number;
}
```

#### 3.1.5 Content Area Types

```typescript
/**
 * Content area configuration
 */
export interface ContentAreaResponse {
  id: number;
  slug: string;                            // URL-safe identifier
  name: string;
  description: string;
  isActive: boolean;
  createdAt: string;
  updatedAt: string;
}

/**
 * Content area list response
 */
export interface ContentAreaListResponse {
  contentAreas: ContentAreaResponse[];
  total: number;
}
```

### 3.2 API Error Types

**File**: `frontend/lib/types/errors.ts`

```typescript
/**
 * HTTP status codes we handle
 */
export type HttpStatusCode =
  | 400  // Bad Request
  | 401  // Unauthorized
  | 403  // Forbidden
  | 404  // Not Found
  | 409  // Conflict
  | 413  // Payload Too Large
  | 422  // Unprocessable Entity
  | 500  // Internal Server Error
  | 503; // Service Unavailable

/**
 * Base API error structure
 */
export interface ApiErrorResponse {
  detail: string | ValidationErrorDetail[];
  statusCode: HttpStatusCode;
  timestamp?: string;
}

/**
 * Validation error detail (422 responses)
 */
export interface ValidationErrorDetail {
  loc: (string | number)[];                // Field path (e.g., ["body", "title"])
  msg: string;                             // Error message
  type: string;                            // Error type (e.g., "value_error.missing")
}

/**
 * Client-side error wrapper
 */
export class ApiError extends Error {
  constructor(
    public statusCode: HttpStatusCode,
    public detail: string | ValidationErrorDetail[],
    public timestamp?: string
  ) {
    super(typeof detail === 'string' ? detail : 'Validation error');
    this.name = 'ApiError';
  }

  /**
   * Check if error is validation error (422)
   */
  isValidationError(): this is ApiError & { detail: ValidationErrorDetail[] } {
    return this.statusCode === 422 && Array.isArray(this.detail);
  }

  /**
   * Get user-friendly error message
   */
  getUserMessage(): string {
    if (typeof this.detail === 'string') {
      return this.detail;
    }

    // Format validation errors for users
    const errors = this.detail.map(err => {
      const field = err.loc[err.loc.length - 1];
      return `${field}: ${err.msg}`;
    });
    return errors.join(', ');
  }
}

/**
 * Network error (no response from server)
 */
export class NetworkError extends Error {
  constructor(message: string, public originalError?: unknown) {
    super(message);
    this.name = 'NetworkError';
  }
}
```

### 3.3 Validation Types

**File**: `frontend/lib/types/validation.ts`

```typescript
/**
 * Field validation result
 */
export interface FieldValidation {
  field: string;
  isValid: boolean;
  errors: string[];
}

/**
 * Form validation result
 */
export interface FormValidation {
  isValid: boolean;
  fieldValidations: Record<string, FieldValidation>;
}

/**
 * Validation rule function
 */
export type ValidationRule<T> = (value: T) => string | null;

/**
 * Common validation rules
 */
export const ValidationRules = {
  required: <T>(value: T): string | null => {
    if (value === null || value === undefined || value === '') {
      return 'This field is required';
    }
    return null;
  },

  minLength: (min: number) => (value: string): string | null => {
    if (value.length < min) {
      return `Must be at least ${min} characters`;
    }
    return null;
  },

  maxLength: (max: number) => (value: string): string | null => {
    if (value.length > max) {
      return `Must be at most ${max} characters`;
    }
    return null;
  },

  range: (min: number, max: number) => (value: number): string | null => {
    if (value < min || value > max) {
      return `Must be between ${min} and ${max}`;
    }
    return null;
  },

  pattern: (regex: RegExp, message: string) => (value: string): string | null => {
    if (!regex.test(value)) {
      return message;
    }
    return null;
  },

  arrayLength: (min: number, max: number) => (value: unknown[]): string | null => {
    if (value.length < min || value.length > max) {
      return `Must select between ${min} and ${max} items`;
    }
    return null;
  },
};
```

### 3.4 Wizard State Types

**File**: `frontend/lib/types/wizard.ts`

```typescript
/**
 * Wizard step identifiers
 */
export type WizardStep =
  | "basic-info"
  | "content-areas"
  | "casters"
  | "episode-config"
  | "review";

/**
 * Wizard step status
 */
export type StepStatus = "pending" | "current" | "completed" | "error";

/**
 * Wizard step metadata
 */
export interface WizardStepInfo {
  step: WizardStep;
  title: string;
  description: string;
  status: StepStatus;
  isValid: boolean;
}

/**
 * Complete wizard form data
 */
export interface WizardFormData {
  // Step 1: Basic Info
  title: string;
  description: string;
  language: string;
  coverImageData?: string;
  coverImagePreview?: string;              // Data URL for preview

  // Step 2: Content Areas
  contentAreaIds: number[];

  // Step 3: Casters
  hostCasterId: number | null;
  guestCasterIds: number[];

  // Step 4: Episode Configuration
  targetDurationMinutes: number;
  segmentMix: SegmentMix;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule?: PublicationSchedule;
}

/**
 * Wizard validation state
 */
export interface WizardValidationState {
  steps: Record<WizardStep, FormValidation>;
  canProceed: boolean;
  currentStepValid: boolean;
}
```

---

## 4. API Client Implementation

### 4.1 Base Client Configuration

**File**: `frontend/lib/api/client.ts`

```typescript
import { ApiError, NetworkError } from '@/lib/types/errors';

/**
 * API client configuration
 */
export interface ApiClientConfig {
  baseUrl: string;
  timeout?: number;                        // Request timeout in ms (default: 30000)
  headers?: Record<string, string>;
  onUnauthorized?: () => void;             // Callback for 401 errors
}

/**
 * Default configuration
 */
const DEFAULT_CONFIG: Required<ApiClientConfig> = {
  baseUrl: process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
  onUnauthorized: () => {
    // Redirect to login page
    if (typeof window !== 'undefined') {
      window.location.href = '/login';
    }
  },
};

/**
 * Base API client class
 */
export class ApiClient {
  private config: Required<ApiClientConfig>;

  constructor(config?: Partial<ApiClientConfig>) {
    this.config = { ...DEFAULT_CONFIG, ...config };
  }

  /**
   * Make HTTP request with error handling
   */
  private async request<T>(
    method: string,
    path: string,
    options?: {
      body?: unknown;
      headers?: Record<string, string>;
      signal?: AbortSignal;
    }
  ): Promise<T> {
    const url = `${this.config.baseUrl}${path}`;
    const headers = { ...this.config.headers, ...options?.headers };

    // Create abort controller for timeout
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), this.config.timeout);

    try {
      const response = await fetch(url, {
        method,
        headers,
        body: options?.body ? JSON.stringify(options.body) : undefined,
        signal: options?.signal || controller.signal,
      });

      clearTimeout(timeoutId);

      // Handle error responses
      if (!response.ok) {
        await this.handleErrorResponse(response);
      }

      // Parse JSON response
      const data = await response.json();
      return data as T;
    } catch (error) {
      clearTimeout(timeoutId);

      // Handle network errors
      if (error instanceof Error) {
        if (error.name === 'AbortError') {
          throw new NetworkError('Request timeout', error);
        }
        throw new NetworkError('Network request failed', error);
      }

      throw error;
    }
  }

  /**
   * Handle error responses
   */
  private async handleErrorResponse(response: Response): Promise<never> {
    const statusCode = response.status as any;

    try {
      const errorData = await response.json();
      const apiError = new ApiError(
        statusCode,
        errorData.detail || 'Unknown error',
        errorData.timestamp
      );

      // Trigger unauthorized callback
      if (statusCode === 401 && this.config.onUnauthorized) {
        this.config.onUnauthorized();
      }

      throw apiError;
    } catch (error) {
      if (error instanceof ApiError) {
        throw error;
      }

      // Fallback error if JSON parsing fails
      throw new ApiError(statusCode, response.statusText);
    }
  }

  /**
   * GET request
   */
  async get<T>(path: string, signal?: AbortSignal): Promise<T> {
    return this.request<T>('GET', path, { signal });
  }

  /**
   * POST request
   */
  async post<T>(
    path: string,
    body: unknown,
    signal?: AbortSignal
  ): Promise<T> {
    return this.request<T>('POST', path, { body, signal });
  }

  /**
   * PATCH request
   */
  async patch<T>(
    path: string,
    body: unknown,
    signal?: AbortSignal
  ): Promise<T> {
    return this.request<T>('PATCH', path, { body, signal });
  }

  /**
   * DELETE request
   */
  async delete<T>(path: string, signal?: AbortSignal): Promise<T> {
    return this.request<T>('DELETE', path, { signal });
  }

  /**
   * POST multipart/form-data (for file uploads)
   */
  async postFormData<T>(
    path: string,
    formData: FormData,
    signal?: AbortSignal
  ): Promise<T> {
    const url = `${this.config.baseUrl}${path}`;
    const headers = { ...this.config.headers };
    delete headers['Content-Type']; // Let browser set boundary

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), this.config.timeout);

    try {
      const response = await fetch(url, {
        method: 'POST',
        headers,
        body: formData,
        signal: signal || controller.signal,
      });

      clearTimeout(timeoutId);

      if (!response.ok) {
        await this.handleErrorResponse(response);
      }

      const data = await response.json();
      return data as T;
    } catch (error) {
      clearTimeout(timeoutId);

      if (error instanceof Error && error.name === 'AbortError') {
        throw new NetworkError('Upload timeout', error);
      }

      throw error;
    }
  }

  /**
   * GET binary data (for images, audio)
   */
  async getBinary(
    path: string,
    signal?: AbortSignal
  ): Promise<{ blob: Blob; contentType: string }> {
    const url = `${this.config.baseUrl}${path}`;

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), this.config.timeout);

    try {
      const response = await fetch(url, {
        method: 'GET',
        signal: signal || controller.signal,
      });

      clearTimeout(timeoutId);

      if (!response.ok) {
        await this.handleErrorResponse(response);
      }

      const blob = await response.blob();
      const contentType = response.headers.get('Content-Type') || 'application/octet-stream';

      return { blob, contentType };
    } catch (error) {
      clearTimeout(timeoutId);

      if (error instanceof Error && error.name === 'AbortError') {
        throw new NetworkError('Download timeout', error);
      }

      throw error;
    }
  }
}

/**
 * Global API client instance
 */
export const apiClient = new ApiClient();
```

### 4.2 Podcast API Functions

**File**: `frontend/lib/api/podcasts.ts`

```typescript
import { apiClient } from './client';
import type {
  PodcastCreateRequest,
  PodcastResponse,
  PodcastUpdateRequest,
  PodcastListResponse,
} from '@/lib/types/podcast';

/**
 * Cover image upload response
 */
interface CoverImageUploadResponse {
  imageId: string;
  message: string;
}

/**
 * Podcast API namespace
 */
export const podcastsApi = {
  /**
   * Upload cover image
   * POST /api/v1/podcasts/upload-cover
   */
  uploadCoverImage: async (
    file: File,
    signal?: AbortSignal
  ): Promise<CoverImageUploadResponse> => {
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

    return apiClient.postFormData<CoverImageUploadResponse>(
      '/api/v1/podcasts/upload-cover',
      formData,
      signal
    );
  },

  /**
   * Get cover image URL
   * GET /api/v1/podcasts/{id}/cover
   */
  getCoverImageUrl: (podcastId: number): string => {
    return `${apiClient['config'].baseUrl}/api/v1/podcasts/${podcastId}/cover`;
  },

  /**
   * Get placeholder cover image URL
   * GET /api/v1/podcasts/placeholder-cover
   */
  getPlaceholderCoverUrl: (): string => {
    return `${apiClient['config'].baseUrl}/api/v1/podcasts/placeholder-cover`;
  },

  /**
   * Download cover image as blob
   */
  downloadCoverImage: async (
    podcastId: number,
    signal?: AbortSignal
  ): Promise<Blob> => {
    const { blob } = await apiClient.getBinary(
      `/api/v1/podcasts/${podcastId}/cover`,
      signal
    );
    return blob;
  },

  /**
   * Create new podcast
   * POST /api/v1/podcasts
   */
  create: async (
    data: PodcastCreateRequest,
    signal?: AbortSignal
  ): Promise<PodcastResponse> => {
    return apiClient.post<PodcastResponse>(
      '/api/v1/podcasts',
      data,
      signal
    );
  },

  /**
   * List podcasts with pagination
   * GET /api/v1/podcasts
   */
  list: async (
    params?: {
      page?: number;
      pageSize?: number;
      includeArchived?: boolean;
    },
    signal?: AbortSignal
  ): Promise<PodcastListResponse> => {
    const queryParams = new URLSearchParams();
    if (params?.page) queryParams.append('page', params.page.toString());
    if (params?.pageSize) queryParams.append('pageSize', params.pageSize.toString());
    if (params?.includeArchived) queryParams.append('includeArchived', 'true');

    const path = `/api/v1/podcasts${queryParams.toString() ? '?' + queryParams.toString() : ''}`;
    return apiClient.get<PodcastListResponse>(path, signal);
  },

  /**
   * Get podcast by ID
   * GET /api/v1/podcasts/{id}
   */
  getById: async (
    id: number,
    signal?: AbortSignal
  ): Promise<PodcastResponse> => {
    return apiClient.get<PodcastResponse>(
      `/api/v1/podcasts/${id}`,
      signal
    );
  },

  /**
   * Update podcast
   * PATCH /api/v1/podcasts/{id}
   */
  update: async (
    id: number,
    data: PodcastUpdateRequest,
    signal?: AbortSignal
  ): Promise<PodcastResponse> => {
    return apiClient.patch<PodcastResponse>(
      `/api/v1/podcasts/${id}`,
      data,
      signal
    );
  },

  /**
   * Archive podcast (soft delete)
   * DELETE /api/v1/podcasts/{id}
   */
  archive: async (
    id: number,
    signal?: AbortSignal
  ): Promise<{ message: string }> => {
    return apiClient.delete<{ message: string }>(
      `/api/v1/podcasts/${id}`,
      signal
    );
  },

  /**
   * Toggle public/private status
   * PATCH /api/v1/podcasts/{id}/publish
   */
  togglePublish: async (
    id: number,
    isPublic: boolean,
    signal?: AbortSignal
  ): Promise<PodcastResponse> => {
    return apiClient.patch<PodcastResponse>(
      `/api/v1/podcasts/${id}/publish`,
      { isPublic },
      signal
    );
  },

  /**
   * Trigger manual episode generation
   * POST /api/v1/podcasts/{id}/generate-episode
   */
  generateEpisode: async (
    id: number,
    signal?: AbortSignal
  ): Promise<{ message: string; episodeId: number }> => {
    return apiClient.post<{ message: string; episodeId: number }>(
      `/api/v1/podcasts/${id}/generate-episode`,
      {},
      signal
    );
  },
};
```

### 4.3 Content Areas API Functions

**File**: `frontend/lib/api/content-areas.ts`

```typescript
import { apiClient } from './client';
import type {
  ContentAreaResponse,
  ContentAreaListResponse,
} from '@/lib/types/podcast';

/**
 * Content Areas API namespace
 */
export const contentAreasApi = {
  /**
   * List all active content areas
   * GET /api/v1/content-areas
   */
  list: async (
    params?: {
      includeInactive?: boolean;
    },
    signal?: AbortSignal
  ): Promise<ContentAreaListResponse> => {
    const queryParams = new URLSearchParams();
    if (params?.includeInactive) {
      queryParams.append('includeInactive', 'true');
    }

    const path = `/api/v1/content-areas${queryParams.toString() ? '?' + queryParams.toString() : ''}`;
    return apiClient.get<ContentAreaListResponse>(path, signal);
  },

  /**
   * Get content area by ID
   * GET /api/v1/content-areas/{id}
   */
  getById: async (
    id: number,
    signal?: AbortSignal
  ): Promise<ContentAreaResponse> => {
    return apiClient.get<ContentAreaResponse>(
      `/api/v1/content-areas/${id}`,
      signal
    );
  },
};
```

### 4.4 Casters API Functions

**File**: `frontend/lib/api/casters.ts`

```typescript
import { apiClient } from './client';
import type {
  CasterReference,
  CasterReferenceListResponse,
} from '@/lib/types/podcast';

/**
 * Casters API namespace
 */
export const castersApi = {
  /**
   * List caster references filtered by content areas
   * GET /api/v1/casters/references
   */
  listReferences: async (
    params?: {
      contentAreaSlugs?: string[];
      languageCode?: string;
      includeInactive?: boolean;
    },
    signal?: AbortSignal
  ): Promise<CasterReferenceListResponse> => {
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

    const path = `/api/v1/casters/references${queryParams.toString() ? '?' + queryParams.toString() : ''}`;
    return apiClient.get<CasterReferenceListResponse>(path, signal);
  },

  /**
   * Get caster reference by ID
   * GET /api/v1/casters/references/{id}
   */
  getReferenceById: async (
    id: number,
    signal?: AbortSignal
  ): Promise<CasterReference> => {
    return apiClient.get<CasterReference>(
      `/api/v1/casters/references/${id}`,
      signal
    );
  },

  /**
   * Get avatar image URL
   * GET /api/v1/casters/references/{id}/avatar
   */
  getAvatarUrl: (casterRefId: number): string => {
    return `${apiClient['config'].baseUrl}/api/v1/casters/references/${casterRefId}/avatar`;
  },

  /**
   * Download avatar as blob
   */
  downloadAvatar: async (
    casterRefId: number,
    signal?: AbortSignal
  ): Promise<Blob> => {
    const { blob } = await apiClient.getBinary(
      `/api/v1/casters/references/${casterRefId}/avatar`,
      signal
    );
    return blob;
  },

  /**
   * Get voice sample URL
   * GET /api/v1/casters/references/{id}/voice-sample
   */
  getVoiceSampleUrl: (casterRefId: number): string => {
    return `${apiClient['config'].baseUrl}/api/v1/casters/references/${casterRefId}/voice-sample`;
  },

  /**
   * Download voice sample as blob
   */
  downloadVoiceSample: async (
    casterRefId: number,
    signal?: AbortSignal
  ): Promise<Blob> => {
    const { blob } = await apiClient.getBinary(
      `/api/v1/casters/references/${casterRefId}/voice-sample`,
      signal
    );
    return blob;
  },
};
```

### 4.5 Utility Functions

**File**: `frontend/lib/api/utils.ts`

```typescript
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

  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

/**
 * Build query string from params object
 */
export function buildQueryString(params: Record<string, any>): string {
  const queryParams = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null) {
      if (Array.isArray(value)) {
        value.forEach(v => queryParams.append(key, String(v)));
      } else {
        queryParams.append(key, String(value));
      }
    }
  });

  const queryString = queryParams.toString();
  return queryString ? `?${queryString}` : '';
}
```

---

## 5. Error Handling

### 5.1 Error Handler Utilities

**File**: `frontend/lib/utils/error-handler.ts`

```typescript
import { ApiError, NetworkError } from '@/lib/types/errors';

/**
 * Get user-friendly error message
 */
export function getUserErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    return error.getUserMessage();
  }

  if (error instanceof NetworkError) {
    return 'Network error. Please check your connection and try again.';
  }

  if (error instanceof Error) {
    return error.message;
  }

  return 'An unexpected error occurred. Please try again.';
}

/**
 * Check if error is specific status code
 */
export function isStatusCode(error: unknown, statusCode: number): boolean {
  return error instanceof ApiError && error.statusCode === statusCode;
}

/**
 * Extract field errors from validation error
 */
export function getFieldErrors(
  error: unknown
): Record<string, string[]> | null {
  if (!(error instanceof ApiError) || !error.isValidationError()) {
    return null;
  }

  const fieldErrors: Record<string, string[]> = {};

  error.detail.forEach(detail => {
    const field = detail.loc[detail.loc.length - 1].toString();
    if (!fieldErrors[field]) {
      fieldErrors[field] = [];
    }
    fieldErrors[field].push(detail.msg);
  });

  return fieldErrors;
}

/**
 * Log error for monitoring/debugging
 */
export function logError(error: unknown, context?: string): void {
  const timestamp = new Date().toISOString();
  const contextStr = context ? `[${context}]` : '';

  if (error instanceof ApiError) {
    console.error(
      `${timestamp} ${contextStr} API Error ${error.statusCode}:`,
      error.detail
    );
  } else if (error instanceof NetworkError) {
    console.error(
      `${timestamp} ${contextStr} Network Error:`,
      error.message,
      error.originalError
    );
  } else {
    console.error(`${timestamp} ${contextStr} Unknown Error:`, error);
  }

  // In production, send to error tracking service (e.g., Sentry)
  if (process.env.NODE_ENV === 'production') {
    // TODO: Integrate with error tracking service
  }
}
```

### 5.2 React Error Boundary

**File**: `frontend/components/error-boundary.tsx`

```typescript
'use client';

import React from 'react';
import { logError, getUserErrorMessage } from '@/lib/utils/error-handler';

interface ErrorBoundaryProps {
  children: React.ReactNode;
  fallback?: (error: Error, reset: () => void) => React.ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

/**
 * Error boundary component for catching React errors
 */
export class ErrorBoundary extends React.Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo): void {
    logError(error, 'ErrorBoundary');
    console.error('Error Info:', errorInfo);
  }

  reset = (): void => {
    this.setState({ hasError: false, error: null });
  };

  render(): React.ReactNode {
    if (this.state.hasError && this.state.error) {
      if (this.props.fallback) {
        return this.props.fallback(this.state.error, this.reset);
      }

      // Default error UI
      return (
        <div className="min-h-screen flex items-center justify-center bg-gray-50">
          <div className="max-w-md w-full bg-white shadow-lg rounded-lg p-6">
            <div className="flex items-center space-x-2 text-red-600 mb-4">
              <svg
                className="h-6 w-6"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
                />
              </svg>
              <h2 className="text-lg font-semibold">Something went wrong</h2>
            </div>

            <p className="text-gray-600 mb-4">
              {getUserErrorMessage(this.state.error)}
            </p>

            <button
              onClick={this.reset}
              className="w-full bg-blue-600 text-white rounded-md px-4 py-2 hover:bg-blue-700 transition-colors"
            >
              Try again
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
```

---

## 6. Contract Validation

### 6.1 Schema Validation Utilities

**File**: `frontend/lib/validation/schema-validator.ts`

```typescript
import type {
  PodcastCreateRequest,
  SegmentMix,
  PublicationSchedule,
  EpisodeFrequency,
} from '@/lib/types/podcast';

/**
 * Validate podcast creation request
 */
export function validatePodcastCreateRequest(
  data: Partial<PodcastCreateRequest>
): { valid: boolean; errors: string[] } {
  const errors: string[] = [];

  // Title validation
  if (!data.title || data.title.length < 1 || data.title.length > 200) {
    errors.push('Title must be between 1 and 200 characters');
  }

  // Description validation
  if (!data.description || data.description.length < 1 || data.description.length > 1500) {
    errors.push('Description must be between 1 and 1500 characters');
  }

  // Language validation (ISO 639-1)
  if (!data.language || !/^[a-z]{2}$/.test(data.language)) {
    errors.push('Language must be a valid ISO 639-1 code (e.g., "en")');
  }

  // Target duration validation
  if (!data.targetDurationMinutes || data.targetDurationMinutes < 10 || data.targetDurationMinutes > 60) {
    errors.push('Target duration must be between 10 and 60 minutes');
  }

  // Segment mix validation
  if (!data.segmentMix) {
    errors.push('Segment mix is required');
  } else {
    const segmentErrors = validateSegmentMix(data.segmentMix);
    errors.push(...segmentErrors);
  }

  // Episode frequency validation
  if (!data.episodeFrequency) {
    errors.push('Episode frequency is required');
  } else if (data.episodeFrequency !== 'manual' && !data.publicationSchedule) {
    errors.push('Publication schedule is required for non-manual frequencies');
  } else if (data.publicationSchedule) {
    const scheduleErrors = validatePublicationSchedule(
      data.episodeFrequency,
      data.publicationSchedule
    );
    errors.push(...scheduleErrors);
  }

  // Host caster validation
  if (!data.hostCasterId || data.hostCasterId <= 0) {
    errors.push('Host caster is required');
  }

  // Guest casters validation (optional but array if present)
  if (!data.guestCasterIds) {
    errors.push('Guest casters array is required (can be empty)');
  }

  // Content areas validation
  if (!data.contentAreaIds || data.contentAreaIds.length < 1 || data.contentAreaIds.length > 3) {
    errors.push('Must select between 1 and 3 content areas');
  }

  return { valid: errors.length === 0, errors };
}

/**
 * Validate segment mix configuration
 */
export function validateSegmentMix(segmentMix: SegmentMix): string[] {
  const errors: string[] = [];

  // Rule 1: Intro and outro must be enabled
  if (!segmentMix.segments.intro?.enabled) {
    errors.push('Intro segment must be enabled');
  }
  if (!segmentMix.segments.outro?.enabled) {
    errors.push('Outro segment must be enabled');
  }

  // Rule 2: At least one of news OR topics must be enabled
  const hasNews = segmentMix.segments.news?.enabled;
  const hasTopics = segmentMix.segments.topics?.enabled;
  if (!hasNews && !hasTopics) {
    errors.push('At least one of News or Topics must be enabled');
  }

  // Rule 3: Intermission only if BOTH news AND topics enabled
  const hasIntermission = segmentMix.segments.intermission?.enabled;
  if (hasIntermission && (!hasNews || !hasTopics)) {
    errors.push('Intermission requires both News and Topics to be enabled');
  }

  // Rule 4: Duration validation
  const overhead = 2; // minutes
  let totalContent = 0;

  Object.entries(segmentMix.segments).forEach(([type, config]) => {
    if (config?.enabled) {
      if (config.durationMinutes < 1 || config.durationMinutes > 30) {
        errors.push(`${type} duration must be between 1 and 30 minutes`);
      }
      totalContent += config.durationMinutes;
    }
  });

  const totalWithOverhead = totalContent + overhead;
  if (totalWithOverhead > segmentMix.totalDurationMinutes) {
    errors.push(
      `Total content duration (${totalContent}min) + overhead (${overhead}min) = ${totalWithOverhead}min exceeds target (${segmentMix.totalDurationMinutes}min)`
    );
  }

  return errors;
}

/**
 * Validate publication schedule
 */
export function validatePublicationSchedule(
  frequency: EpisodeFrequency,
  schedule: PublicationSchedule
): string[] {
  const errors: string[] = [];

  // Time validation (HH:MM format)
  if (!schedule.timeOfDay || !/^([01]\d|2[0-3]):([0-5]\d)$/.test(schedule.timeOfDay)) {
    errors.push('Time of day must be in HH:MM format (24-hour)');
  }

  // Frequency-specific validation
  switch (frequency) {
    case 'weekly':
      if (schedule.dayOfWeek === undefined || schedule.dayOfWeek < 1 || schedule.dayOfWeek > 7) {
        errors.push('Weekly frequency requires dayOfWeek (1-7, ISO 8601)');
      }
      break;

    case 'weekly_custom':
      if (!schedule.days || schedule.days.length < 1 || schedule.days.length > 7) {
        errors.push('Weekly custom requires 1-7 days');
      }
      if (schedule.days) {
        const invalidDays = schedule.days.filter(d => d < 1 || d > 7);
        if (invalidDays.length > 0) {
          errors.push('All days must be 1-7 (Monday-Sunday, ISO 8601)');
        }
      }
      break;

    case 'monthly':
      if (schedule.dayOfMonth === undefined || schedule.dayOfMonth < 1 || schedule.dayOfMonth > 31) {
        errors.push('Monthly frequency requires dayOfMonth (1-31)');
      }
      break;

    case 'daily':
      // No additional validation needed
      break;

    case 'manual':
      // Manual frequency should not have schedule
      if (schedule) {
        errors.push('Manual frequency should not have publication schedule');
      }
      break;
  }

  return errors;
}
```

### 6.2 Contract Testing Utilities

**File**: `frontend/lib/validation/contract-tester.ts`

```typescript
/**
 * Test if frontend types match backend schemas
 * This should be run in contract tests to ensure alignment
 */
export const contractTests = {
  /**
   * Test podcast creation request structure
   */
  testPodcastCreateRequest: () => {
    const sampleRequest = {
      title: "Test Podcast",
      description: "Test description",
      language: "en",
      coverImageData: "base64string...",
      targetDurationMinutes: 30,
      segmentMix: {
        totalDurationMinutes: 30,
        segments: {
          intro: { enabled: true, durationMinutes: 2 },
          news: { enabled: true, durationMinutes: 10 },
          mainTransition: { enabled: true, durationMinutes: 1 },
          topics: { enabled: true, durationMinutes: 10 },
          outro: { enabled: true, durationMinutes: 2 },
        },
      },
      episodeFrequency: "daily" as const,
      publicationSchedule: {
        timeOfDay: "09:00",
      },
      hostCasterId: 1,
      guestCasterIds: [2, 3],
      contentAreaIds: [1, 2],
    };

    // Type assertion to ensure structure is correct
    const _typeCheck: import('@/lib/types/podcast').PodcastCreateRequest = sampleRequest;
    return true;
  },

  /**
   * Test podcast response structure
   */
  testPodcastResponse: () => {
    const sampleResponse = {
      id: 1,
      userId: 1,
      title: "Test Podcast",
      description: "Test description",
      language: "en",
      coverImageUrl: "/api/v1/podcasts/1/cover",
      targetDurationMinutes: 30,
      segmentMix: {
        totalDurationMinutes: 30,
        segments: {
          intro: { enabled: true, durationMinutes: 2 },
          outro: { enabled: true, durationMinutes: 2 },
        },
      },
      episodeFrequency: "daily" as const,
      publicationSchedule: {
        timeOfDay: "09:00",
      },
      hostCaster: {
        casterId: 1,
        podcastId: 1,
        casterRefId: 1,
        casterType: "host" as const,
        reference: {
          casterRefId: 1,
          contentAreaSlug: "tech",
          casterName: "Alex",
          casterBio: "Tech expert",
          voiceFilename: "alex.wav",
          languageCode: "en",
          isActive: true,
          createdAt: "2025-01-01T00:00:00Z",
        },
        createdAt: "2025-01-01T00:00:00Z",
      },
      guestCasters: [],
      contentAreas: [
        {
          id: 1,
          slug: "tech",
          name: "Technology",
          description: "Tech news",
          isActive: true,
          createdAt: "2025-01-01T00:00:00Z",
          updatedAt: "2025-01-01T00:00:00Z",
        },
      ],
      isPublic: false,
      isArchived: false,
      createdAt: "2025-01-01T00:00:00Z",
      updatedAt: "2025-01-01T00:00:00Z",
    };

    const _typeCheck: import('@/lib/types/podcast').PodcastResponse = sampleResponse;
    return true;
  },
};
```

---

## 7. Testing Strategy

### 7.1 Unit Tests for API Client

**File**: `frontend/__tests__/lib/api/client.test.ts`

```typescript
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { ApiClient } from '@/lib/api/client';
import { ApiError, NetworkError } from '@/lib/types/errors';

describe('ApiClient', () => {
  let apiClient: ApiClient;

  beforeEach(() => {
    apiClient = new ApiClient({
      baseUrl: 'http://localhost:8000',
      timeout: 5000,
    });
    vi.clearAllMocks();
  });

  describe('GET requests', () => {
    it('should make successful GET request', async () => {
      const mockData = { id: 1, name: 'Test' };
      global.fetch = vi.fn().mockResolvedValue({
        ok: true,
        json: async () => mockData,
      });

      const result = await apiClient.get('/test');

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8000/test',
        expect.objectContaining({ method: 'GET' })
      );
      expect(result).toEqual(mockData);
    });

    it('should handle 404 error', async () => {
      global.fetch = vi.fn().mockResolvedValue({
        ok: false,
        status: 404,
        json: async () => ({ detail: 'Not found' }),
      });

      await expect(apiClient.get('/test')).rejects.toThrow(ApiError);
      await expect(apiClient.get('/test')).rejects.toMatchObject({
        statusCode: 404,
        detail: 'Not found',
      });
    });

    it('should handle network timeout', async () => {
      global.fetch = vi.fn().mockImplementation(() =>
        new Promise((_, reject) =>
          setTimeout(() => reject(new Error('AbortError')), 10000)
        )
      );

      await expect(apiClient.get('/test')).rejects.toThrow(NetworkError);
    });
  });

  describe('POST requests', () => {
    it('should make successful POST request', async () => {
      const mockData = { id: 1 };
      const requestBody = { name: 'Test' };

      global.fetch = vi.fn().mockResolvedValue({
        ok: true,
        json: async () => mockData,
      });

      const result = await apiClient.post('/test', requestBody);

      expect(fetch).toHaveBeenCalledWith(
        'http://localhost:8000/test',
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify(requestBody),
        })
      );
      expect(result).toEqual(mockData);
    });

    it('should handle validation error (422)', async () => {
      global.fetch = vi.fn().mockResolvedValue({
        ok: false,
        status: 422,
        json: async () => ({
          detail: [
            { loc: ['body', 'title'], msg: 'Field required', type: 'value_error.missing' },
          ],
        }),
      });

      await expect(apiClient.post('/test', {})).rejects.toThrow(ApiError);

      try {
        await apiClient.post('/test', {});
      } catch (error) {
        expect(error).toBeInstanceOf(ApiError);
        if (error instanceof ApiError) {
          expect(error.isValidationError()).toBe(true);
        }
      }
    });
  });

  describe('Binary requests', () => {
    it('should download binary data', async () => {
      const mockBlob = new Blob(['test'], { type: 'image/png' });

      global.fetch = vi.fn().mockResolvedValue({
        ok: true,
        blob: async () => mockBlob,
        headers: {
          get: (name: string) => (name === 'Content-Type' ? 'image/png' : null),
        },
      });

      const result = await apiClient.getBinary('/test/image');

      expect(result).toEqual({
        blob: mockBlob,
        contentType: 'image/png',
      });
    });
  });
});
```

### 7.2 Unit Tests for Validation

**File**: `frontend/__tests__/lib/validation/schema-validator.test.ts`

```typescript
import { describe, it, expect } from 'vitest';
import {
  validatePodcastCreateRequest,
  validateSegmentMix,
  validatePublicationSchedule,
} from '@/lib/validation/schema-validator';
import type { PodcastCreateRequest, SegmentMix } from '@/lib/types/podcast';

describe('Schema Validator', () => {
  describe('validatePodcastCreateRequest', () => {
    it('should validate correct request', () => {
      const validRequest: PodcastCreateRequest = {
        title: 'Test Podcast',
        description: 'Test description',
        language: 'en',
        targetDurationMinutes: 30,
        segmentMix: {
          totalDurationMinutes: 30,
          segments: {
            intro: { enabled: true, durationMinutes: 2 },
            news: { enabled: true, durationMinutes: 10 },
            outro: { enabled: true, durationMinutes: 2 },
          },
        },
        episodeFrequency: 'daily',
        publicationSchedule: { timeOfDay: '09:00' },
        hostCasterId: 1,
        guestCasterIds: [],
        contentAreaIds: [1],
      };

      const result = validatePodcastCreateRequest(validRequest);
      expect(result.valid).toBe(true);
      expect(result.errors).toHaveLength(0);
    });

    it('should reject title too long', () => {
      const request = {
        title: 'a'.repeat(201),
        // ... other valid fields
      } as any;

      const result = validatePodcastCreateRequest(request);
      expect(result.valid).toBe(false);
      expect(result.errors).toContain('Title must be between 1 and 200 characters');
    });

    it('should reject invalid language code', () => {
      const request = {
        title: 'Test',
        language: 'eng', // Should be 2-letter code
        // ... other fields
      } as any;

      const result = validatePodcastCreateRequest(request);
      expect(result.valid).toBe(false);
      expect(result.errors).toContain('Language must be a valid ISO 639-1 code (e.g., "en")');
    });
  });

  describe('validateSegmentMix', () => {
    it('should require intro and outro', () => {
      const segmentMix: SegmentMix = {
        totalDurationMinutes: 30,
        segments: {
          intro: { enabled: false, durationMinutes: 2 },
          outro: { enabled: true, durationMinutes: 2 },
        },
      };

      const errors = validateSegmentMix(segmentMix);
      expect(errors).toContain('Intro segment must be enabled');
    });

    it('should require at least news OR topics', () => {
      const segmentMix: SegmentMix = {
        totalDurationMinutes: 30,
        segments: {
          intro: { enabled: true, durationMinutes: 2 },
          outro: { enabled: true, durationMinutes: 2 },
        },
      };

      const errors = validateSegmentMix(segmentMix);
      expect(errors).toContain('At least one of News or Topics must be enabled');
    });

    it('should validate total duration', () => {
      const segmentMix: SegmentMix = {
        totalDurationMinutes: 10,
        segments: {
          intro: { enabled: true, durationMinutes: 5 },
          news: { enabled: true, durationMinutes: 10 },
          outro: { enabled: true, durationMinutes: 5 },
        },
      };

      const errors = validateSegmentMix(segmentMix);
      expect(errors.some(e => e.includes('exceeds target'))).toBe(true);
    });
  });

  describe('validatePublicationSchedule', () => {
    it('should validate weekly schedule', () => {
      const errors = validatePublicationSchedule('weekly', {
        timeOfDay: '09:00',
        dayOfWeek: 1,
      });

      expect(errors).toHaveLength(0);
    });

    it('should require dayOfWeek for weekly', () => {
      const errors = validatePublicationSchedule('weekly', {
        timeOfDay: '09:00',
      });

      expect(errors).toContain('Weekly frequency requires dayOfWeek (1-7, ISO 8601)');
    });

    it('should validate weekly_custom schedule', () => {
      const errors = validatePublicationSchedule('weekly_custom', {
        timeOfDay: '09:00',
        days: [1, 3, 5], // Monday, Wednesday, Friday (ISO 8601)
      });

      expect(errors).toHaveLength(0);
    });

    it('should reject invalid time format', () => {
      const errors = validatePublicationSchedule('daily', {
        timeOfDay: '25:00', // Invalid hour
      });

      expect(errors).toContain('Time of day must be in HH:MM format (24-hour)');
    });
  });
});
```

### 7.3 Integration Tests for API Functions

**File**: `frontend/__tests__/lib/api/podcasts.integration.test.ts`

```typescript
import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { podcastsApi } from '@/lib/api/podcasts';
import type { PodcastCreateRequest } from '@/lib/types/podcast';

// NOTE: These tests require backend server running
describe('Podcasts API Integration', () => {
  let createdPodcastId: number;

  const testRequest: PodcastCreateRequest = {
    title: 'Integration Test Podcast',
    description: 'Created by integration test',
    language: 'en',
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
    hostCasterId: 1,
    guestCasterIds: [],
    contentAreaIds: [1],
  };

  afterAll(async () => {
    // Cleanup: archive test podcast
    if (createdPodcastId) {
      await podcastsApi.archive(createdPodcastId);
    }
  });

  it('should create podcast', async () => {
    const response = await podcastsApi.create(testRequest);

    expect(response.id).toBeGreaterThan(0);
    expect(response.title).toBe(testRequest.title);
    expect(response.isArchived).toBe(false);

    createdPodcastId = response.id;
  });

  it('should get podcast by ID', async () => {
    const response = await podcastsApi.getById(createdPodcastId);

    expect(response.id).toBe(createdPodcastId);
    expect(response.title).toBe(testRequest.title);
  });

  it('should list podcasts', async () => {
    const response = await podcastsApi.list({ page: 1, pageSize: 10 });

    expect(response.podcasts).toBeInstanceOf(Array);
    expect(response.total).toBeGreaterThan(0);
    expect(response.page).toBe(1);
  });

  it('should update podcast', async () => {
    const updatedTitle = 'Updated Test Podcast';
    const response = await podcastsApi.update(createdPodcastId, {
      title: updatedTitle,
    });

    expect(response.title).toBe(updatedTitle);
    expect(response.id).toBe(createdPodcastId);
  });

  it('should archive podcast', async () => {
    const response = await podcastsApi.archive(createdPodcastId);

    expect(response.message).toContain('archived');

    // Verify archived
    const podcast = await podcastsApi.getById(createdPodcastId);
    expect(podcast.isArchived).toBe(true);
  });
});
```

---

## 8. Implementation Checklist

### Phase 1A: Type Definitions (TDD)

- [ ] **Test**: Write tests for type structure validation (contract tests)
- [ ] **Implement**: Create `frontend/lib/types/podcast.ts` with all interfaces
- [ ] **Test**: Write tests for error type utilities
- [ ] **Implement**: Create `frontend/lib/types/errors.ts` with error classes
- [ ] **Test**: Write tests for validation types
- [ ] **Implement**: Create `frontend/lib/types/validation.ts` with validation interfaces
- [ ] **Test**: Write tests for wizard state types
- [ ] **Implement**: Create `frontend/lib/types/wizard.ts` with wizard types
- [ ] **Refactor**: Ensure 100% type coverage, no `any` types
- [ ] **Verify**: All types compile with `tsc --noEmit`

### Phase 1B: Base API Client (TDD)

- [ ] **Test**: Write tests for GET requests (success, 404, timeout)
- [ ] **Implement**: Create `ApiClient` class with GET method
- [ ] **Test**: Write tests for POST requests (success, validation error)
- [ ] **Implement**: Add POST method to ApiClient
- [ ] **Test**: Write tests for PATCH and DELETE requests
- [ ] **Implement**: Add PATCH and DELETE methods
- [ ] **Test**: Write tests for FormData uploads
- [ ] **Implement**: Add `postFormData` method
- [ ] **Test**: Write tests for binary downloads
- [ ] **Implement**: Add `getBinary` method
- [ ] **Test**: Write tests for error handling
- [ ] **Implement**: Add error response handling with ApiError
- [ ] **Refactor**: Extract error handling logic, add timeout handling
- [ ] **Verify**: 90%+ code coverage for client.ts

### Phase 1C: Podcast API Functions (TDD)

- [ ] **Test**: Write tests for cover image upload validation
- [ ] **Implement**: Create `podcastsApi.uploadCoverImage` function
- [ ] **Test**: Write tests for podcast creation
- [ ] **Implement**: Create `podcastsApi.create` function
- [ ] **Test**: Write tests for podcast listing with pagination
- [ ] **Implement**: Create `podcastsApi.list` function
- [ ] **Test**: Write tests for get, update, archive operations
- [ ] **Implement**: Create remaining CRUD functions
- [ ] **Test**: Write tests for toggle publish
- [ ] **Implement**: Create `podcastsApi.togglePublish` function
- [ ] **Refactor**: Extract common query param building logic
- [ ] **Verify**: All podcast API functions tested and working

### Phase 1D: Content Areas & Casters API (TDD)

- [ ] **Test**: Write tests for content areas listing
- [ ] **Implement**: Create `contentAreasApi.list` function
- [ ] **Test**: Write tests for caster reference filtering
- [ ] **Implement**: Create `castersApi.listReferences` with query params
- [ ] **Test**: Write tests for avatar and voice sample URLs
- [ ] **Implement**: Create URL getter functions
- [ ] **Test**: Write tests for binary data downloads
- [ ] **Implement**: Create download functions for avatars/voice samples
- [ ] **Refactor**: Ensure consistent error handling across all functions
- [ ] **Verify**: 90%+ code coverage for all API modules

### Phase 1E: Validation Implementation (TDD)

- [ ] **Test**: Write tests for podcast request validation
- [ ] **Implement**: Create `validatePodcastCreateRequest` function
- [ ] **Test**: Write tests for segment mix validation (all 4 rules)
- [ ] **Implement**: Create `validateSegmentMix` function
- [ ] **Test**: Write tests for schedule validation (all frequencies)
- [ ] **Implement**: Create `validatePublicationSchedule` function
- [ ] **Test**: Write tests for field-level validation rules
- [ ] **Implement**: Create `ValidationRules` utility object
- [ ] **Refactor**: Extract common validation patterns
- [ ] **Verify**: All validation edge cases covered

### Phase 1F: Utility Functions (TDD)

- [ ] **Test**: Write tests for file to base64 conversion
- [ ] **Implement**: Create `fileToBase64` function
- [ ] **Test**: Write tests for base64 to blob conversion
- [ ] **Implement**: Create `base64ToBlob` and `base64ToObjectUrl` functions
- [ ] **Test**: Write tests for image validation
- [ ] **Implement**: Create `validateImageFile` function
- [ ] **Test**: Write tests for error message utilities
- [ ] **Implement**: Create error handler utilities
- [ ] **Refactor**: Ensure utilities are pure functions
- [ ] **Verify**: 95%+ coverage for utility modules

### Phase 1G: Error Handling Components (TDD)

- [ ] **Test**: Write tests for ErrorBoundary component
- [ ] **Implement**: Create `ErrorBoundary` React component
- [ ] **Test**: Write tests for error logging
- [ ] **Implement**: Add `logError` function with production integration hooks
- [ ] **Test**: Write tests for field error extraction
- [ ] **Implement**: Create `getFieldErrors` utility
- [ ] **Refactor**: Ensure error UI is accessible and user-friendly
- [ ] **Verify**: Error boundary catches all React errors

### Phase 1H: Contract Validation (TDD)

- [ ] **Test**: Write contract tests for all request types
- [ ] **Implement**: Create contract test suite in `contract-tester.ts`
- [ ] **Test**: Verify frontend types match backend schemas
- [ ] **Implement**: Add type assertion tests for all major types
- [ ] **Test**: Integration tests with real backend (if available)
- [ ] **Implement**: Run integration test suite
- [ ] **Refactor**: Document any schema mismatches found
- [ ] **Verify**: 100% contract compliance with backend

### Phase 1I: Documentation & Review

- [ ] **Document**: Add JSDoc comments to all public APIs
- [ ] **Document**: Create API usage examples in comments
- [ ] **Document**: Write README for lib/api directory
- [ ] **Review**: Ensure consistent naming conventions
- [ ] **Review**: Verify all error cases are handled
- [ ] **Review**: Check TypeScript strict mode compliance
- [ ] **Review**: Validate file/folder structure follows conventions
- [ ] **Verify**: All checks pass, ready for Phase 2

### Coverage Targets

| Module | Target Coverage | Current Status |
|--------|----------------|----------------|
| types/* | 100% | ⏳ Pending |
| api/client.ts | 90%+ | ⏳ Pending |
| api/podcasts.ts | 90%+ | ⏳ Pending |
| api/content-areas.ts | 90%+ | ⏳ Pending |
| api/casters.ts | 90%+ | ⏳ Pending |
| validation/* | 95%+ | ⏳ Pending |
| utils/* | 95%+ | ⏳ Pending |
| components/error-boundary.tsx | 85%+ | ⏳ Pending |

---

## Summary

This document provides complete specifications for Frontend Phase 1, covering:

1. **Complete TypeScript type system** matching backend schemas with 100% coverage
2. **Robust API client** with comprehensive error handling and binary data support
3. **All 12+ API endpoint implementations** with proper request/response typing
4. **Validation utilities** ensuring client-side contract compliance
5. **Error handling framework** with React error boundaries and logging
6. **Testing strategy** with unit, integration, and contract tests
7. **TDD implementation checklist** with 90%+ coverage targets

**Next Phase**: DD-F004-Frontend-Phase2-Wizard-Components.md will cover React component implementation for all 5 wizard steps.
