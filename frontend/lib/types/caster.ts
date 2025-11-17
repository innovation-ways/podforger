/**
 * Caster Management Types
 *
 * ✅ UPDATED: Using generated types from OpenAPI contract
 * Contract: api-contracts/v1/casters-api.yaml
 * Generated: frontend/src/types/api/casters.generated.ts
 */

// ========================================
// Import Generated Types from Contract
// ========================================

import type { components } from '@/src/types/api/casters.generated';

// Request Types
export type CasterCreateRequest = components['schemas']['CasterCreateRequest'];
export type CasterUpdateRequest = components['schemas']['CasterUpdateRequest'];

// Response Types
export type CasterResponse = components['schemas']['CasterResponse'];
export type CasterList = components['schemas']['CasterList'];
export type CasterReferenceSummary = components['schemas']['CasterReferenceSummary'];
export type CasterReferenceListResponse = components['schemas']['CasterReferenceListResponse'];
export type CasterReferenceStatistics = components['schemas']['CasterReferenceStatistics'];

// Error Types
export type ErrorResponse = components['schemas']['ErrorResponse'];

// ========================================
// Type Aliases for Backward Compatibility
// ========================================

/**
 * @deprecated Use CasterResponse instead
 */
export type Caster = CasterResponse;

// ========================================
// Role Enum
// ========================================

export type CasterRole = 'host' | 'guest';

// ========================================
// Filter Types
// ========================================

export interface CasterFilters {
  isActive?: boolean;
  role?: CasterRole;
  languageCode?: string;
  podcastId?: number;
}

// ========================================
// Utility Functions
// ========================================

export function formatCasterRole(role: CasterRole): string {
  return role.charAt(0).toUpperCase() + role.slice(1);
}

export function formatVoiceSpeed(speed: number): string {
  if (speed === 100) return 'Normal';
  if (speed < 100) return `Slow (${speed}%)`;
  return `Fast (${speed}%)`;
}

export function formatVoicePitch(pitch: number): string {
  if (pitch === 100) return 'Normal';
  if (pitch < 100) return `Low (${pitch}%)`;
  return `High (${pitch}%)`;
}

/**
 * Helper to create FormData from CasterCreateRequest
 */
export function casterCreateRequestToFormData(
  data: CasterCreateRequest & { voiceFile?: File }
): FormData {
  const formData = new FormData();

  formData.append('casterName', data.casterName);
  formData.append('casterBio', data.casterBio);
  formData.append('role', data.role);
  formData.append('voiceProvider', data.voiceProvider);
  formData.append('voiceFilename', data.voiceFilename);
  formData.append('voiceSpeed', String(data.voiceSpeed || 100));
  formData.append('voicePitch', String(data.voicePitch || 100));
  formData.append('languageCode', data.languageCode || 'en');
  formData.append('isActive', String(data.isActive ?? true));
  formData.append('podcastId', String(data.podcastId));

  if (data.personalityTraits) {
    formData.append('personalityTraits', data.personalityTraits);
  }

  if (data.expertiseAreas) {
    formData.append('expertiseAreas', data.expertiseAreas.join(','));
  }

  if (data.voiceFile) {
    formData.append('voiceFile', data.voiceFile);
  }

  return formData;
}

/**
 * Helper to create FormData from CasterUpdateRequest
 */
export function casterUpdateRequestToFormData(
  data: CasterUpdateRequest & { voiceFile?: File }
): FormData {
  const formData = new FormData();

  if (data.casterName !== undefined && data.casterName !== null) {
    formData.append('casterName', data.casterName);
  }
  if (data.casterBio !== undefined && data.casterBio !== null) {
    formData.append('casterBio', data.casterBio);
  }
  if (data.role !== undefined && data.role !== null) {
    formData.append('role', data.role);
  }
  if (data.voiceProvider !== undefined && data.voiceProvider !== null) {
    formData.append('voiceProvider', data.voiceProvider);
  }
  if (data.voiceFilename !== undefined && data.voiceFilename !== null) {
    formData.append('voiceFilename', data.voiceFilename);
  }
  if (data.voiceSpeed !== undefined) {
    formData.append('voiceSpeed', String(data.voiceSpeed));
  }
  if (data.voicePitch !== undefined) {
    formData.append('voicePitch', String(data.voicePitch));
  }
  if (data.languageCode !== undefined && data.languageCode !== null) {
    formData.append('languageCode', data.languageCode);
  }
  if (data.isActive !== undefined) {
    formData.append('isActive', String(data.isActive));
  }
  if (data.personalityTraits !== undefined && data.personalityTraits !== null) {
    formData.append('personalityTraits', data.personalityTraits);
  }
  if (data.expertiseAreas !== undefined && data.expertiseAreas !== null) {
    formData.append('expertiseAreas', data.expertiseAreas.join(','));
  }
  if (data.voiceFile) {
    formData.append('voiceFile', data.voiceFile);
  }

  return formData;
}
