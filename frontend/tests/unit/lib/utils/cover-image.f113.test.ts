/**
 * Unit Tests: F113 - Content Area Default Cover Utilities
 *
 * Tests for the new cover image utility functions added for F113:
 * - getDefaultCoverUrl: Construct URL from filename
 * - fetchImageAsBase64: Fetch image and convert to base64
 * - fetchDefaultCoverWithFallback: Fetch with fallback support
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import {
  getDefaultCoverUrl,
  fetchImageAsBase64,
  fetchDefaultCoverWithFallback,
} from '@/lib/utils/cover-image';

describe('F113: Cover Image Default Cover Utilities', () => {
  describe('getDefaultCoverUrl', () => {
    it('returns correct URL for valid filename', () => {
      const url = getDefaultCoverUrl('tech_ai.png');
      expect(url).toBe('/assets/podcast_covers/tech_ai.png');
    });

    it('returns correct URL for different content area filenames', () => {
      expect(getDefaultCoverUrl('society_culture.png')).toBe('/assets/podcast_covers/society_culture.png');
      expect(getDefaultCoverUrl('health_wellness.png')).toBe('/assets/podcast_covers/health_wellness.png');
      expect(getDefaultCoverUrl('science_discovery.png')).toBe('/assets/podcast_covers/science_discovery.png');
      expect(getDefaultCoverUrl('history_ideas.png')).toBe('/assets/podcast_covers/history_ideas.png');
      expect(getDefaultCoverUrl('business_career.png')).toBe('/assets/podcast_covers/business_career.png');
      expect(getDefaultCoverUrl('finance_investing.png')).toBe('/assets/podcast_covers/finance_investing.png');
      expect(getDefaultCoverUrl('lyfestyle_hobbies.png')).toBe('/assets/podcast_covers/lyfestyle_hobbies.png');
      expect(getDefaultCoverUrl('parenting_family.png')).toBe('/assets/podcast_covers/parenting_family.png');
      expect(getDefaultCoverUrl('arts_creativity.png')).toBe('/assets/podcast_covers/arts_creativity.png');
      expect(getDefaultCoverUrl('news_events.png')).toBe('/assets/podcast_covers/news_events.png');
    });

    it('returns null for null filename', () => {
      const url = getDefaultCoverUrl(null);
      expect(url).toBeNull();
    });

    it('returns null for undefined filename', () => {
      const url = getDefaultCoverUrl(undefined);
      expect(url).toBeNull();
    });

    it('returns null for empty string filename', () => {
      const url = getDefaultCoverUrl('');
      expect(url).toBeNull();
    });
  });

  describe('fetchImageAsBase64', () => {
    let originalFetch: typeof global.fetch;

    beforeEach(() => {
      originalFetch = global.fetch;
    });

    afterEach(() => {
      global.fetch = originalFetch;
      vi.restoreAllMocks();
    });

    it('returns base64 data URL for valid image', async () => {
      // Create a mock blob
      const mockBlob = new Blob(['test image data'], { type: 'image/png' });
      const mockResponse = {
        ok: true,
        blob: vi.fn().mockResolvedValue(mockBlob),
      };
      global.fetch = vi.fn().mockResolvedValue(mockResponse);

      const result = await fetchImageAsBase64('/assets/podcast_covers/tech_ai.png');

      // The result should be a data URL (starts with data:)
      expect(result).toMatch(/^data:/);
      expect(global.fetch).toHaveBeenCalledWith('/assets/podcast_covers/tech_ai.png');
    });

    it('throws error on 404 response', async () => {
      const mockResponse = {
        ok: false,
        status: 404,
      };
      global.fetch = vi.fn().mockResolvedValue(mockResponse);

      await expect(fetchImageAsBase64('/assets/podcast_covers/missing.png'))
        .rejects.toThrow('Failed to fetch image: 404');
    });

    it('throws error on 500 response', async () => {
      const mockResponse = {
        ok: false,
        status: 500,
      };
      global.fetch = vi.fn().mockResolvedValue(mockResponse);

      await expect(fetchImageAsBase64('/assets/podcast_covers/error.png'))
        .rejects.toThrow('Failed to fetch image: 500');
    });

    it('throws error on network failure', async () => {
      global.fetch = vi.fn().mockRejectedValue(new Error('Network error'));

      await expect(fetchImageAsBase64('/assets/podcast_covers/test.png'))
        .rejects.toThrow('Network error');
    });

    it('returns correct content type in data URL', async () => {
      const mockBlob = new Blob(['test'], { type: 'image/png' });
      const mockResponse = {
        ok: true,
        blob: vi.fn().mockResolvedValue(mockBlob),
      };
      global.fetch = vi.fn().mockResolvedValue(mockResponse);

      const result = await fetchImageAsBase64('/assets/podcast_covers/test.png');
      // jsdom FileReader produces application/octet-stream for Blob
      expect(result).toMatch(/^data:(image\/png|application\/octet-stream);base64,/);
    });
  });

  describe('fetchDefaultCoverWithFallback', () => {
    let originalFetch: typeof global.fetch;

    beforeEach(() => {
      originalFetch = global.fetch;
      vi.spyOn(console, 'warn').mockImplementation(() => {});
    });

    afterEach(() => {
      global.fetch = originalFetch;
      vi.restoreAllMocks();
    });

    it('returns base64 from primary URL when successful', async () => {
      const mockBlob = new Blob(['test'], { type: 'image/png' });

      global.fetch = vi.fn().mockResolvedValue({
        ok: true,
        blob: () => Promise.resolve(mockBlob),
      });

      const result = await fetchDefaultCoverWithFallback('/assets/podcast_covers/tech_ai.png');
      expect(result).toMatch(/^data:/);
    });

    it('returns null when primary URL is null and fallback fails', async () => {
      global.fetch = vi.fn().mockResolvedValue({ ok: false, status: 404 });

      const result = await fetchDefaultCoverWithFallback(null);
      expect(result).toBeNull();
      expect(console.warn).toHaveBeenCalled();
    });

    it('returns null when both primary and fallback fail', async () => {
      global.fetch = vi.fn().mockResolvedValue({ ok: false, status: 404 });

      const result = await fetchDefaultCoverWithFallback('/assets/podcast_covers/missing.png');
      expect(result).toBeNull();
    });

    it('attempts fallback when primary URL fails', async () => {
      const mockBlob = new Blob(['test'], { type: 'image/png' });

      let callCount = 0;
      global.fetch = vi.fn().mockImplementation(() => {
        callCount++;
        if (callCount === 1) {
          // Primary fails
          return Promise.resolve({ ok: false, status: 404 });
        }
        // Fallback succeeds
        return Promise.resolve({
          ok: true,
          blob: () => Promise.resolve(mockBlob),
        });
      });

      const result = await fetchDefaultCoverWithFallback(
        '/assets/podcast_covers/missing.png',
        '/assets/podcast_covers/default.png'
      );

      expect(result).toMatch(/^data:/);
      expect(global.fetch).toHaveBeenCalledTimes(2);
      expect(console.warn).toHaveBeenCalledWith(
        expect.stringContaining('Failed to load default cover')
      );
    });

    it('uses default fallback URL when not specified', async () => {
      const mockBlob = new Blob(['test'], { type: 'image/png' });

      let callCount = 0;
      global.fetch = vi.fn().mockImplementation((url: string) => {
        callCount++;
        if (callCount === 1) {
          // Primary fails
          return Promise.resolve({ ok: false, status: 404 });
        }
        // Fallback succeeds - verify it's the default URL
        expect(url).toBe('/assets/podcast_covers/default.png');
        return Promise.resolve({
          ok: true,
          blob: () => Promise.resolve(mockBlob),
        });
      });

      const result = await fetchDefaultCoverWithFallback('/assets/podcast_covers/missing.png');
      expect(result).toMatch(/^data:/);
    });

    it('tries fallback when primary URL is null', async () => {
      const mockBlob = new Blob(['test'], { type: 'image/png' });

      global.fetch = vi.fn().mockResolvedValue({
        ok: true,
        blob: () => Promise.resolve(mockBlob),
      });

      const result = await fetchDefaultCoverWithFallback(null);
      expect(result).toMatch(/^data:/);
      expect(global.fetch).toHaveBeenCalledWith('/assets/podcast_covers/default.png');
    });
  });
});
