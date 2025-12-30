/**
 * Episodes API Client Tests - F101 Episode-Driven Visibility
 *
 * RED PHASE: Tests for episode publish/unpublish with podcast visibility
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { publishEpisode, unpublishEpisode } from '@/lib/api/episodes';
import type { EpisodePublishResponse } from '@/lib/types/episode';

// Mock the API client
vi.mock('@/lib/api/client', () => ({
  apiClient: vi.fn(),
  API_BASE_URL: 'http://localhost:8000/api/v1',
}));

// ============================================================================
// Mock Data
// ============================================================================

const mockPublishResponse: EpisodePublishResponse = {
  episodeId: 1,
  isPublic: true,
  publishedAt: '2025-12-29T10:00:00Z',
  message: 'Episode published successfully',
  requiresPodcastPublic: false,
  podcastVisibilityChanged: true,
  podcastIsPublic: true,
};

const mockRequiresPodcastPublicResponse: EpisodePublishResponse = {
  episodeId: 1,
  isPublic: false,
  publishedAt: null,
  message: 'Podcast is private',
  requiresPodcastPublic: true,
  podcastVisibilityChanged: false,
  podcastIsPublic: false,
};

const mockUnpublishResponse: EpisodePublishResponse = {
  episodeId: 1,
  isPublic: false,
  publishedAt: null,
  message: 'Episode unpublished',
  requiresPodcastPublic: false,
  podcastVisibilityChanged: true,
  podcastIsPublic: false,
};

// ============================================================================
// Tests
// ============================================================================

describe('Episodes API F101', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('publishEpisode', () => {
    it('should send POST request to correct endpoint', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockPublishResponse);

      await publishEpisode(1);

      expect(apiClient).toHaveBeenCalledWith(
        '/episodes/1/publish',
        expect.objectContaining({
          method: 'POST',
        })
      );
    });

    it('should send request without body when no options provided', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockRequiresPodcastPublicResponse);

      await publishEpisode(1);

      // Verify no body is sent when no options
      expect(apiClient).toHaveBeenCalledWith(
        '/episodes/1/publish',
        expect.objectContaining({
          method: 'POST',
        })
      );
      // Check that body is undefined or not present
      const callArgs = vi.mocked(apiClient).mock.calls[0];
      expect(callArgs[1]?.body).toBeFalsy();
    });

    it('should send makePodcastPublic in body when provided', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockPublishResponse);

      await publishEpisode(1, { makePodcastPublic: true });

      expect(apiClient).toHaveBeenCalledWith(
        '/episodes/1/publish',
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({ makePodcastPublic: true }),
        })
      );
    });

    it('should not send makePodcastPublic when false', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockPublishResponse);

      await publishEpisode(1, { makePodcastPublic: false });

      // When makePodcastPublic is false, don't send body
      const callArgs = vi.mocked(apiClient).mock.calls[0];
      expect(callArgs[1]?.body).toBeFalsy();
    });

    it('should return response with F101 fields', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockPublishResponse);

      const result = await publishEpisode(1);

      expect(result).toEqual(mockPublishResponse);
      expect(result.requiresPodcastPublic).toBe(false);
      expect(result.podcastVisibilityChanged).toBe(true);
      expect(result.podcastIsPublic).toBe(true);
    });

    it('should return requiresPodcastPublic true when podcast is private', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockRequiresPodcastPublicResponse);

      const result = await publishEpisode(1);

      expect(result.requiresPodcastPublic).toBe(true);
      expect(result.podcastVisibilityChanged).toBe(false);
      expect(result.podcastIsPublic).toBe(false);
    });
  });

  describe('unpublishEpisode', () => {
    it('should send POST request to correct endpoint', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockUnpublishResponse);

      await unpublishEpisode(1);

      expect(apiClient).toHaveBeenCalledWith(
        '/episodes/1/unpublish',
        expect.objectContaining({
          method: 'POST',
        })
      );
    });

    it('should return response with F101 podcast visibility fields', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockUnpublishResponse);

      const result = await unpublishEpisode(1);

      expect(result.podcastVisibilityChanged).toBe(true);
      expect(result.podcastIsPublic).toBe(false);
    });

    it('should return podcastVisibilityChanged false when other episodes remain', async () => {
      const { apiClient } = await import('@/lib/api/client');
      const responseWithOthers: EpisodePublishResponse = {
        ...mockUnpublishResponse,
        podcastVisibilityChanged: false,
        podcastIsPublic: true,
      };
      vi.mocked(apiClient).mockResolvedValue(responseWithOthers);

      const result = await unpublishEpisode(1);

      expect(result.podcastVisibilityChanged).toBe(false);
      expect(result.podcastIsPublic).toBe(true);
    });
  });

  describe('Type safety', () => {
    it('publishEpisode should accept PublishEpisodeOptions', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockPublishResponse);

      // Type check: should compile without errors
      const options = { makePodcastPublic: true };
      await publishEpisode(1, options);

      expect(apiClient).toHaveBeenCalled();
    });

    it('publishEpisode should work without options', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockPublishResponse);

      // Type check: should compile without errors
      await publishEpisode(1);

      expect(apiClient).toHaveBeenCalled();
    });
  });
});
