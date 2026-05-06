/**
 * Caster Image Utility Functions
 *
 * F105: Caster Profile Picture Refactor
 *
 * Handles caster profile picture URLs with fallback logic.
 * Profile pictures are stored in frontend/public/assets/caster_pics/
 * with filenames stored in the database profile_pic field.
 */

/**
 * Default caster avatar fallback path.
 */
export const DEFAULT_CASTER_AVATAR = '/assets/default_caster_logo.png';

/**
 * Directory where caster profile pictures are stored.
 */
export const CASTER_PICS_DIR = '/assets/caster_pics';

/**
 * Valid image extensions for caster profile pictures.
 */
const VALID_IMAGE_EXTENSIONS = ['png', 'jpg', 'jpeg', 'webp', 'gif'];

/**
 * Get the URL for a caster's profile picture.
 *
 * @param profilePic - The profile picture filename (or null/undefined)
 * @returns Full URL path to the image or default avatar
 *
 * @example
 * getCasterImageUrl('john_smith.png') // '/assets/caster_pics/john_smith.png'
 * getCasterImageUrl(null) // '/assets/default_caster_logo.png'
 * getCasterImageUrl('') // '/assets/default_caster_logo.png'
 */
export function getCasterImageUrl(profilePic: string | null | undefined): string {
  if (profilePic && profilePic.trim().length > 0 && isValidCasterImageFilename(profilePic)) {
    return `${CASTER_PICS_DIR}/${profilePic}`;
  }
  return DEFAULT_CASTER_AVATAR;
}

/**
 * Validate a caster profile pic filename.
 *
 * Security validation to prevent:
 * - Path traversal attacks (../, absolute paths)
 * - Invalid file extensions
 * - Malformed filenames
 *
 * @param filename - The filename to validate
 * @returns True if valid, false otherwise
 *
 * @example
 * isValidCasterImageFilename('john_smith.png') // true
 * isValidCasterImageFilename('../etc/passwd') // false
 * isValidCasterImageFilename('script.js') // false
 */
export function isValidCasterImageFilename(filename: string | null | undefined): boolean {
  if (!filename || typeof filename !== 'string') {
    return false;
  }

  // Check length
  if (filename.length === 0 || filename.length > 255) {
    return false;
  }

  // Security: Reject path traversal attempts
  if (filename.includes('..') || filename.includes('/') || filename.includes('\\')) {
    return false;
  }

  // Security: Reject absolute paths
  if (filename.startsWith('/') || /^[a-zA-Z]:/.test(filename)) {
    return false;
  }

  // Pattern: alphanumeric, underscore, hyphen, dot only
  // Must end with valid image extension
  const pattern = /^[a-zA-Z0-9_\-]+\.(png|jpg|jpeg|webp|gif)$/i;
  return pattern.test(filename);
}

/**
 * Get file extension from filename.
 *
 * @param filename - The filename to extract extension from
 * @returns The lowercase extension without the dot, or empty string
 */
export function getImageExtension(filename: string | null | undefined): string {
  if (!filename) return '';
  const parts = filename.split('.');
  if (parts.length < 2) return '';
  return parts[parts.length - 1].toLowerCase();
}

/**
 * Check if the extension is a valid image extension.
 *
 * @param extension - The file extension to check (without dot)
 * @returns True if valid image extension
 */
export function isValidImageExtension(extension: string): boolean {
  return VALID_IMAGE_EXTENSIONS.includes(extension.toLowerCase());
}
