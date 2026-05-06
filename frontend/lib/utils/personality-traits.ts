/**
 * Utility functions for handling personality traits JSONB data
 */

import type { PersonalityTraits } from '@/lib/types/episode';

/**
 * Extract displayable text from personality traits JSONB
 *
 * After the security migration, personality_traits is stored as JSONB:
 * - Standard format: { description: "..." }
 * - May also contain additional fields
 *
 * @param traits - Personality traits JSONB object or legacy string
 * @returns Displayable string or null
 */
export function getPersonalityTraitsText(
  traits: PersonalityTraits | string | null | undefined
): string | null {
  if (!traits) {
    return null;
  }

  // Handle legacy string format (backward compatibility)
  if (typeof traits === 'string') {
    return traits;
  }

  // Handle JSONB object
  if (typeof traits === 'object') {
    // Prefer description field if present
    if (traits.description) {
      return traits.description;
    }

    // Fallback: serialize other fields if description is missing
    const otherFields = Object.entries(traits)
      .filter(([key]) => key !== 'description')
      .map(([_, value]) => String(value))
      .filter(Boolean);

    if (otherFields.length > 0) {
      return otherFields.join(', ');
    }
  }

  return null;
}

/**
 * Check if personality traits data exists and is displayable
 */
export function hasPersonalityTraits(
  traits: PersonalityTraits | string | null | undefined
): boolean {
  return getPersonalityTraitsText(traits) !== null;
}
