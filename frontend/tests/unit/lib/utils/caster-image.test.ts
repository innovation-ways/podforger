/**
 * Caster Image Utility Tests
 *
 * F105: Caster Profile Picture Refactor
 *
 * Tests for caster image URL handling and filename validation.
 */

import { describe, test, expect } from 'vitest';
import {
  getCasterImageUrl,
  isValidCasterImageFilename,
  getImageExtension,
  isValidImageExtension,
  DEFAULT_CASTER_AVATAR,
  CASTER_PICS_DIR,
} from '@/lib/utils/caster-image';

describe('caster-image utility', () => {
  describe('getCasterImageUrl', () => {
    test('returns correct URL for valid filename', () => {
      expect(getCasterImageUrl('john_smith.png')).toBe('/assets/caster_pics/john_smith.png');
    });

    test('returns correct URL for filename with hyphen', () => {
      expect(getCasterImageUrl('jane-doe.jpg')).toBe('/assets/caster_pics/jane-doe.jpg');
    });

    test('returns correct URL for filename with numbers', () => {
      expect(getCasterImageUrl('caster123.webp')).toBe('/assets/caster_pics/caster123.webp');
    });

    test('returns default avatar for null', () => {
      expect(getCasterImageUrl(null)).toBe(DEFAULT_CASTER_AVATAR);
    });

    test('returns default avatar for undefined', () => {
      expect(getCasterImageUrl(undefined)).toBe(DEFAULT_CASTER_AVATAR);
    });

    test('returns default avatar for empty string', () => {
      expect(getCasterImageUrl('')).toBe(DEFAULT_CASTER_AVATAR);
    });

    test('returns default avatar for whitespace only', () => {
      expect(getCasterImageUrl('   ')).toBe(DEFAULT_CASTER_AVATAR);
    });

    test('returns default avatar for path traversal attempt', () => {
      expect(getCasterImageUrl('../etc/passwd')).toBe(DEFAULT_CASTER_AVATAR);
    });

    test('returns default avatar for invalid extension', () => {
      expect(getCasterImageUrl('script.js')).toBe(DEFAULT_CASTER_AVATAR);
    });
  });

  describe('isValidCasterImageFilename', () => {
    describe('valid filenames', () => {
      test('accepts valid png filename', () => {
        expect(isValidCasterImageFilename('john_smith.png')).toBe(true);
      });

      test('accepts valid jpg filename', () => {
        expect(isValidCasterImageFilename('jane-doe.jpg')).toBe(true);
      });

      test('accepts valid jpeg filename', () => {
        expect(isValidCasterImageFilename('caster.jpeg')).toBe(true);
      });

      test('accepts valid webp filename', () => {
        expect(isValidCasterImageFilename('caster123.webp')).toBe(true);
      });

      test('accepts valid gif filename', () => {
        expect(isValidCasterImageFilename('avatar.gif')).toBe(true);
      });

      test('accepts filename with uppercase extension', () => {
        expect(isValidCasterImageFilename('photo.PNG')).toBe(true);
      });

      test('accepts filename with mixed case extension', () => {
        expect(isValidCasterImageFilename('photo.JpG')).toBe(true);
      });

      test('accepts filename with numbers', () => {
        expect(isValidCasterImageFilename('user123.png')).toBe(true);
      });

      test('accepts filename with underscores', () => {
        expect(isValidCasterImageFilename('first_last_name.png')).toBe(true);
      });

      test('accepts filename with hyphens', () => {
        expect(isValidCasterImageFilename('first-last-name.png')).toBe(true);
      });
    });

    describe('invalid filenames', () => {
      test('rejects null', () => {
        expect(isValidCasterImageFilename(null)).toBe(false);
      });

      test('rejects undefined', () => {
        expect(isValidCasterImageFilename(undefined)).toBe(false);
      });

      test('rejects empty string', () => {
        expect(isValidCasterImageFilename('')).toBe(false);
      });

      test('rejects path traversal attempt with ../', () => {
        expect(isValidCasterImageFilename('../etc/passwd')).toBe(false);
      });

      test('rejects path traversal attempt with forward slash', () => {
        expect(isValidCasterImageFilename('path/to/file.png')).toBe(false);
      });

      test('rejects path traversal attempt with backslash', () => {
        expect(isValidCasterImageFilename('path\\to\\file.png')).toBe(false);
      });

      test('rejects absolute path starting with /', () => {
        expect(isValidCasterImageFilename('/etc/passwd')).toBe(false);
      });

      test('rejects Windows absolute path', () => {
        expect(isValidCasterImageFilename('C:\\Users\\file.png')).toBe(false);
      });

      test('rejects filename with spaces', () => {
        expect(isValidCasterImageFilename('john smith.png')).toBe(false);
      });

      test('rejects filename without extension', () => {
        expect(isValidCasterImageFilename('filename')).toBe(false);
      });

      test('rejects non-image extension js', () => {
        expect(isValidCasterImageFilename('script.js')).toBe(false);
      });

      test('rejects non-image extension html', () => {
        expect(isValidCasterImageFilename('page.html')).toBe(false);
      });

      test('rejects non-image extension exe', () => {
        expect(isValidCasterImageFilename('program.exe')).toBe(false);
      });

      test('rejects non-image extension php', () => {
        expect(isValidCasterImageFilename('shell.php')).toBe(false);
      });

      test('rejects filename with special characters', () => {
        expect(isValidCasterImageFilename('file@name.png')).toBe(false);
      });

      test('rejects filename with parentheses', () => {
        expect(isValidCasterImageFilename('file(1).png')).toBe(false);
      });

      test('rejects filename too long (over 255 chars)', () => {
        const longName = 'a'.repeat(252) + '.png'; // 256 chars
        expect(isValidCasterImageFilename(longName)).toBe(false);
      });

      test('accepts filename at max length (255 chars)', () => {
        const maxName = 'a'.repeat(251) + '.png'; // 255 chars
        expect(isValidCasterImageFilename(maxName)).toBe(true);
      });
    });
  });

  describe('getImageExtension', () => {
    test('extracts png extension', () => {
      expect(getImageExtension('file.png')).toBe('png');
    });

    test('extracts jpg extension', () => {
      expect(getImageExtension('file.jpg')).toBe('jpg');
    });

    test('extracts extension with multiple dots', () => {
      expect(getImageExtension('my.file.name.png')).toBe('png');
    });

    test('returns lowercase extension', () => {
      expect(getImageExtension('file.PNG')).toBe('png');
    });

    test('returns empty string for null', () => {
      expect(getImageExtension(null)).toBe('');
    });

    test('returns empty string for undefined', () => {
      expect(getImageExtension(undefined)).toBe('');
    });

    test('returns empty string for no extension', () => {
      expect(getImageExtension('filename')).toBe('');
    });
  });

  describe('isValidImageExtension', () => {
    test('accepts png', () => {
      expect(isValidImageExtension('png')).toBe(true);
    });

    test('accepts jpg', () => {
      expect(isValidImageExtension('jpg')).toBe(true);
    });

    test('accepts jpeg', () => {
      expect(isValidImageExtension('jpeg')).toBe(true);
    });

    test('accepts webp', () => {
      expect(isValidImageExtension('webp')).toBe(true);
    });

    test('accepts gif', () => {
      expect(isValidImageExtension('gif')).toBe(true);
    });

    test('accepts uppercase PNG', () => {
      expect(isValidImageExtension('PNG')).toBe(true);
    });

    test('rejects js', () => {
      expect(isValidImageExtension('js')).toBe(false);
    });

    test('rejects html', () => {
      expect(isValidImageExtension('html')).toBe(false);
    });

    test('rejects exe', () => {
      expect(isValidImageExtension('exe')).toBe(false);
    });

    test('rejects empty string', () => {
      expect(isValidImageExtension('')).toBe(false);
    });
  });

  describe('constants', () => {
    test('DEFAULT_CASTER_AVATAR is correct', () => {
      expect(DEFAULT_CASTER_AVATAR).toBe('/assets/default_caster_logo.png');
    });

    test('CASTER_PICS_DIR is correct', () => {
      expect(CASTER_PICS_DIR).toBe('/assets/caster_pics');
    });
  });
});
