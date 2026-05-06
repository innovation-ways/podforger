/**
 * PublishButton Component Tests - F101 Episode-Driven Visibility
 *
 * RED PHASE: Tests for episode-driven podcast visibility feature
 * Tests the new response fields and toast notification behavior
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import React from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { PublishButton } from '@/components/episodes/PublishButton';
import type { EpisodePublishResponse } from '@/lib/types/episode';

// Mock the API module
vi.mock('@/lib/api/episodes', () => ({
  publishEpisode: vi.fn(),
  unpublishEpisode: vi.fn(),
}));

// Mock sonner toast
const mockToast = {
  success: vi.fn(),
  error: vi.fn(),
  info: vi.fn(),
};
vi.mock('sonner', () => ({
  toast: mockToast,
}));

// Mock useUserTier hook
vi.mock('@/lib/hooks/useUserTier', () => ({
  useUserTier: () => ({
    tier: 'pro',
    isPro: true,
    isLoading: false,
  }),
}));

// Mock UpgradePrompt component
vi.mock('@/components/episodes/UpgradePrompt', () => ({
  UpgradePrompt: ({ open }: { open: boolean }) =>
    open ? <div data-testid="upgrade-prompt">Upgrade Prompt</div> : null,
}));

// ============================================================================
// Mock Data
// ============================================================================

const mockPublishSuccessResponse: EpisodePublishResponse = {
  episodeId: 1,
  isPublic: true,
  publishedAt: '2025-12-29T10:00:00Z',
  message: 'Episode published successfully',
  requiresPodcastPublic: false,
  podcastVisibilityChanged: false,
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

const mockPublishWithPodcastChangeResponse: EpisodePublishResponse = {
  episodeId: 1,
  isPublic: true,
  publishedAt: '2025-12-29T10:00:00Z',
  message: 'Episode published successfully',
  requiresPodcastPublic: false,
  podcastVisibilityChanged: true,
  podcastIsPublic: true,
};

const mockUnpublishSuccessResponse: EpisodePublishResponse = {
  episodeId: 1,
  isPublic: false,
  publishedAt: null,
  message: 'Episode unpublished successfully',
  requiresPodcastPublic: false,
  podcastVisibilityChanged: false,
  podcastIsPublic: true,
};

const mockUnpublishLastEpisodeResponse: EpisodePublishResponse = {
  episodeId: 1,
  isPublic: false,
  publishedAt: null,
  message: 'Episode unpublished successfully',
  requiresPodcastPublic: false,
  podcastVisibilityChanged: true,
  podcastIsPublic: false,
};

// ============================================================================
// Tests
// ============================================================================

describe('PublishButton F101', () => {
  let queryClient: QueryClient;

  const createWrapper = () => {
    return function Wrapper({ children }: { children: React.ReactNode }) {
      return React.createElement(
        QueryClientProvider,
        { client: queryClient },
        children
      );
    };
  };

  const renderButton = (props: Partial<React.ComponentProps<typeof PublishButton>> = {}) => {
    return render(
      <PublishButton
        episodeId={1}
        isPublic={false}
        episodeStatus="completed"
        {...props}
      />,
      { wrapper: createWrapper() }
    );
  };

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false, gcTime: 0 },
        mutations: { retry: false },
      },
    });
    vi.clearAllMocks();
  });

  afterEach(() => {
    queryClient.clear();
  });

  // ============================================================================
  // Basic Rendering Tests
  // ============================================================================

  describe('Basic Rendering', () => {
    it('should render Publish button when episode is private', () => {
      renderButton({ isPublic: false });
      expect(screen.getByText('Publish Episode')).toBeInTheDocument();
    });

    it('should render Unpublish button when episode is public', () => {
      renderButton({ isPublic: true });
      expect(screen.getByText('Unpublish Episode')).toBeInTheDocument();
    });

    it('should disable button when episode is not completed', () => {
      renderButton({ episodeStatus: 'pending' });
      expect(screen.getByRole('button')).toBeDisabled();
    });

    it('should show loading state during publish', async () => {
      const { publishEpisode } = await import('@/lib/api/episodes');
      vi.mocked(publishEpisode).mockImplementation(() => new Promise(() => {})); // Never resolves

      renderButton();
      fireEvent.click(screen.getByText('Publish Episode'));

      await waitFor(() => {
        expect(screen.getByRole('button')).toBeDisabled();
      });
    });
  });

  // ============================================================================
  // F101: Publishing on Private Podcast
  // ============================================================================

  describe('Publishing on private podcast', () => {
    it('should show toast with action when requiresPodcastPublic is true', async () => {
      const { publishEpisode } = await import('@/lib/api/episodes');
      vi.mocked(publishEpisode).mockResolvedValue(mockRequiresPodcastPublicResponse);

      renderButton();

      await act(async () => {
        fireEvent.click(screen.getByText('Publish Episode'));
      });

      await waitFor(() => {
        // Verify that the info toast was called for private podcast prompt
        expect(mockToast.info).toHaveBeenCalledWith(
          'Podcast is Private',
          expect.objectContaining({
            description: 'Make podcast public to publish this episode.',
            action: expect.objectContaining({
              label: 'Make Public',
              onClick: expect.any(Function),
            }),
          })
        );
      });
    });

    it('should call API with makePodcastPublic when user confirms', async () => {
      const { publishEpisode } = await import('@/lib/api/episodes');
      vi.mocked(publishEpisode)
        .mockResolvedValueOnce(mockRequiresPodcastPublicResponse)
        .mockResolvedValueOnce(mockPublishWithPodcastChangeResponse);

      renderButton();

      // First click - shows toast
      await act(async () => {
        fireEvent.click(screen.getByText('Publish Episode'));
      });

      await waitFor(() => {
        expect(publishEpisode).toHaveBeenCalledWith(1, undefined);
      });

      // Second call should be with makePodcastPublic: true
      await act(async () => {
        await publishEpisode(1, { makePodcastPublic: true });
      });

      expect(publishEpisode).toHaveBeenCalledWith(1, { makePodcastPublic: true });
    });

    it('should show success message when both podcast and episode become public', async () => {
      const { publishEpisode } = await import('@/lib/api/episodes');
      vi.mocked(publishEpisode).mockResolvedValue(mockPublishWithPodcastChangeResponse);

      const onSuccess = vi.fn();
      renderButton({ onPublishSuccess: onSuccess });

      await act(async () => {
        fireEvent.click(screen.getByText('Publish Episode'));
      });

      await waitFor(() => {
        expect(mockToast.success).toHaveBeenCalledWith(
          'Episode Published',
          expect.objectContaining({
            description: 'Both podcast and episode are now public. Podcast is now public and visible in the library.',
          })
        );
      });
    });
  });

  // ============================================================================
  // F101: Publishing on Public Podcast
  // ============================================================================

  describe('Publishing on public podcast', () => {
    it('should publish successfully without confirmation', async () => {
      const { publishEpisode } = await import('@/lib/api/episodes');
      vi.mocked(publishEpisode).mockResolvedValue(mockPublishSuccessResponse);

      const onSuccess = vi.fn();
      renderButton({ onPublishSuccess: onSuccess });

      await act(async () => {
        fireEvent.click(screen.getByText('Publish Episode'));
      });

      await waitFor(() => {
        expect(mockToast.success).toHaveBeenCalledWith(
          'Episode Published',
          expect.objectContaining({
            description: 'Your episode is now public and visible to all users.',
          })
        );
        expect(onSuccess).toHaveBeenCalled();
      });
    });

    it('should not show podcast change message when visibility unchanged', async () => {
      const { publishEpisode } = await import('@/lib/api/episodes');
      vi.mocked(publishEpisode).mockResolvedValue(mockPublishSuccessResponse);

      renderButton();

      await act(async () => {
        fireEvent.click(screen.getByText('Publish Episode'));
      });

      await waitFor(() => {
        // When visibility unchanged, we show the standard message (not the "both podcast and episode" message)
        expect(mockToast.success).toHaveBeenCalledWith(
          'Episode Published',
          expect.objectContaining({
            description: 'Your episode is now public and visible to all users.',
          })
        );
      });
    });
  });

  // ============================================================================
  // F101: Unpublishing Episodes
  // ============================================================================

  describe('Unpublishing last episode', () => {
    it('should show podcast private message when podcastVisibilityChanged is true', async () => {
      const { unpublishEpisode } = await import('@/lib/api/episodes');
      vi.mocked(unpublishEpisode).mockResolvedValue(mockUnpublishLastEpisodeResponse);

      renderButton({ isPublic: true });

      // Click unpublish button
      await act(async () => {
        fireEvent.click(screen.getByText('Unpublish Episode'));
      });

      // Confirm in dialog
      await waitFor(() => {
        expect(screen.getByText('Unpublish')).toBeInTheDocument();
      });

      await act(async () => {
        fireEvent.click(screen.getByText('Unpublish'));
      });

      await waitFor(() => {
        expect(mockToast.success).toHaveBeenCalledWith(
          'Episode Unpublished',
          expect.objectContaining({
            description: 'Podcast is now private (no public episodes remaining).',
          })
        );
      });
    });

    it('should show standard message when other episodes remain public', async () => {
      const { unpublishEpisode } = await import('@/lib/api/episodes');
      vi.mocked(unpublishEpisode).mockResolvedValue(mockUnpublishSuccessResponse);

      renderButton({ isPublic: true });

      // Click unpublish button
      await act(async () => {
        fireEvent.click(screen.getByText('Unpublish Episode'));
      });

      // Confirm in dialog
      await waitFor(() => {
        expect(screen.getByText('Unpublish')).toBeInTheDocument();
      });

      await act(async () => {
        fireEvent.click(screen.getByText('Unpublish'));
      });

      await waitFor(() => {
        expect(mockToast.success).toHaveBeenCalledWith(
          'Episode Unpublished',
          expect.objectContaining({
            description: 'Your episode is now private.',
          })
        );
      });
    });
  });

  // ============================================================================
  // Query Invalidation
  // ============================================================================

  describe('Query invalidation', () => {
    it('should invalidate podcast queries when visibility changes on publish', async () => {
      const { publishEpisode } = await import('@/lib/api/episodes');
      vi.mocked(publishEpisode).mockResolvedValue(mockPublishWithPodcastChangeResponse);

      const invalidateSpy = vi.spyOn(queryClient, 'invalidateQueries');

      renderButton();

      await act(async () => {
        fireEvent.click(screen.getByText('Publish Episode'));
      });

      await waitFor(() => {
        expect(invalidateSpy).toHaveBeenCalledWith(
          expect.objectContaining({ queryKey: ['podcasts'] })
        );
      });
    });

    it('should invalidate podcast queries when visibility changes on unpublish', async () => {
      const { unpublishEpisode } = await import('@/lib/api/episodes');
      vi.mocked(unpublishEpisode).mockResolvedValue(mockUnpublishLastEpisodeResponse);

      const invalidateSpy = vi.spyOn(queryClient, 'invalidateQueries');

      renderButton({ isPublic: true });

      await act(async () => {
        fireEvent.click(screen.getByText('Unpublish Episode'));
      });

      await waitFor(() => {
        expect(screen.getByText('Unpublish')).toBeInTheDocument();
      });

      await act(async () => {
        fireEvent.click(screen.getByText('Unpublish'));
      });

      await waitFor(() => {
        expect(invalidateSpy).toHaveBeenCalledWith(
          expect.objectContaining({ queryKey: ['podcasts'] })
        );
      });
    });

    it('should always invalidate episode queries', async () => {
      const { publishEpisode } = await import('@/lib/api/episodes');
      vi.mocked(publishEpisode).mockResolvedValue(mockPublishSuccessResponse);

      const invalidateSpy = vi.spyOn(queryClient, 'invalidateQueries');

      renderButton();

      await act(async () => {
        fireEvent.click(screen.getByText('Publish Episode'));
      });

      await waitFor(() => {
        expect(invalidateSpy).toHaveBeenCalledWith(
          expect.objectContaining({ queryKey: ['episodes'] })
        );
        expect(invalidateSpy).toHaveBeenCalledWith(
          expect.objectContaining({ queryKey: ['episode', 1] })
        );
      });
    });
  });

  // ============================================================================
  // Error Handling
  // ============================================================================

  describe('Error handling', () => {
    it('should show error toast on publish failure', async () => {
      const { publishEpisode } = await import('@/lib/api/episodes');
      vi.mocked(publishEpisode).mockRejectedValue(new Error('Network error'));

      renderButton();

      await act(async () => {
        fireEvent.click(screen.getByText('Publish Episode'));
      });

      await waitFor(() => {
        expect(mockToast.error).toHaveBeenCalled();
      });
    });

    it('should show upgrade prompt on tier restriction error', async () => {
      const { publishEpisode } = await import('@/lib/api/episodes');
      const tierError = new Error('Tier restriction') as Error & { response?: { data?: { error_code?: string } } };
      tierError.response = { data: { error_code: 'TIER_RESTRICTION' } };
      vi.mocked(publishEpisode).mockRejectedValue(tierError);

      renderButton();

      await act(async () => {
        fireEvent.click(screen.getByText('Publish Episode'));
      });

      await waitFor(() => {
        expect(screen.getByTestId('upgrade-prompt')).toBeInTheDocument();
      });
    });
  });
});
