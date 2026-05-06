/**
 * Unit Tests: Cover Image URL Utility
 *
 * Tests for the getCoverImageUrl utility function that converts backend API
 * paths to Next.js proxy routes for authenticated cover image access.
 *
 * Issue Fixed: Cover images were returning 404 because the frontend used
 * backend URLs directly (/api/v1/podcasts/{id}/cover) instead of the
 * Next.js proxy route (/api/podcasts/{id}/cover).
 */

import { describe, it, expect } from 'vitest';
import { getCoverImageUrl, getCoverImageUrlWithFallback } from '@/lib/utils/cover-image';

describe('getCoverImageUrl', () => {
  describe('null/undefined handling', () => {
    it('returns null for undefined input', () => {
      expect(getCoverImageUrl(undefined)).toBeNull();
    });

    it('returns null for null input', () => {
      expect(getCoverImageUrl(null)).toBeNull();
    });

    it('returns null for empty string', () => {
      expect(getCoverImageUrl('')).toBeNull();
    });
  });

  describe('backend API path conversion', () => {
    it('converts /api/v1/podcasts/{id}/cover to /api/podcasts/{id}/cover', () => {
      const backendPath = '/api/v1/podcasts/9/cover';
      const expected = '/api/podcasts/9/cover';
      expect(getCoverImageUrl(backendPath)).toBe(expected);
    });

    it('preserves query string when converting paths', () => {
      const backendPath = '/api/v1/podcasts/9/cover?v=1765746614';
      const expected = '/api/podcasts/9/cover?v=1765746614';
      expect(getCoverImageUrl(backendPath)).toBe(expected);
    });

    it('handles different podcast IDs correctly', () => {
      expect(getCoverImageUrl('/api/v1/podcasts/1/cover')).toBe('/api/podcasts/1/cover');
      expect(getCoverImageUrl('/api/v1/podcasts/123/cover')).toBe('/api/podcasts/123/cover');
      expect(getCoverImageUrl('/api/v1/podcasts/999/cover')).toBe('/api/podcasts/999/cover');
    });

    it('handles complex query strings', () => {
      const backendPath = '/api/v1/podcasts/42/cover?v=123456&format=png';
      const expected = '/api/podcasts/42/cover?v=123456&format=png';
      expect(getCoverImageUrl(backendPath)).toBe(expected);
    });
  });

  describe('direct backend URL conversion', () => {
    it('converts http://localhost:8000 URLs to proxy paths', () => {
      const directUrl = 'http://localhost:8000/api/v1/podcasts/9/cover';
      const expected = '/api/podcasts/9/cover';
      expect(getCoverImageUrl(directUrl)).toBe(expected);
    });

    it('preserves query string from direct backend URLs', () => {
      const directUrl = 'http://localhost:8000/api/v1/podcasts/9/cover?v=123';
      const expected = '/api/podcasts/9/cover?v=123';
      expect(getCoverImageUrl(directUrl)).toBe(expected);
    });
  });

  describe('passthrough cases', () => {
    it('returns localhost:3000 URLs unchanged', () => {
      const frontendUrl = 'http://localhost:3000/api/podcasts/9/cover';
      expect(getCoverImageUrl(frontendUrl)).toBe(frontendUrl);
    });

    it('returns https URLs unchanged', () => {
      const httpsUrl = 'https://example.com/images/cover.png';
      expect(getCoverImageUrl(httpsUrl)).toBe(httpsUrl);
    });

    it('returns non-matching paths unchanged', () => {
      const otherPath = '/assets/default_podcast_logo.png';
      expect(getCoverImageUrl(otherPath)).toBe(otherPath);
    });

    it('returns external CDN URLs unchanged', () => {
      const cdnUrl = 'https://cdn.podforger.com/covers/podcast-9.png';
      expect(getCoverImageUrl(cdnUrl)).toBe(cdnUrl);
    });
  });

  describe('edge cases', () => {
    it('handles paths without query string', () => {
      const backendPath = '/api/v1/podcasts/5/cover';
      expect(getCoverImageUrl(backendPath)).toBe('/api/podcasts/5/cover');
    });

    it('does not convert non-cover API paths', () => {
      const otherApiPath = '/api/v1/podcasts/9/episodes';
      expect(getCoverImageUrl(otherApiPath)).toBe(otherApiPath);
    });
  });
});

describe('getCoverImageUrlWithFallback', () => {
  it('returns converted URL when valid cover URL provided', () => {
    const backendPath = '/api/v1/podcasts/9/cover';
    expect(getCoverImageUrlWithFallback(backendPath)).toBe('/api/podcasts/9/cover');
  });

  it('returns default fallback when null provided', () => {
    expect(getCoverImageUrlWithFallback(null)).toBe('/placeholder-podcast.png');
  });

  it('returns default fallback when undefined provided', () => {
    expect(getCoverImageUrlWithFallback(undefined)).toBe('/placeholder-podcast.png');
  });

  it('returns custom fallback when provided', () => {
    const customFallback = '/assets/custom-placeholder.png';
    expect(getCoverImageUrlWithFallback(null, customFallback)).toBe(customFallback);
  });

  it('returns custom fallback for empty string', () => {
    const customFallback = '/assets/default_podcast_logo.png';
    expect(getCoverImageUrlWithFallback('', customFallback)).toBe(customFallback);
  });
});
