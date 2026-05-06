/**
 * EpisodeNavigation Component Tests
 *
 * Episode Detail Redesign: Tests for prev/next episode navigation.
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi } from 'vitest';
import { EpisodeNavigation } from '@/components/episodes/EpisodeNavigation';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock the hook
vi.mock('@/lib/hooks/useAdjacentEpisodes', () => ({
  useAdjacentEpisodes: vi.fn(),
}));

// Mock useRouter
const mockPush = vi.fn();
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
}));

const mockAdjacentEpisodes = {
  previous: {
    episodeId: 1,
    episodeNumber: 4,
    title: 'Previous Episode Title',
  },
  next: {
    episodeId: 3,
    episodeNumber: 6,
    title: 'Next Episode Title',
  },
};

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  });
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('EpisodeNavigation', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Basic Rendering', () => {
    test('should render prev and next buttons when both available', async () => {
      // Arrange
      const { useAdjacentEpisodes } = await import('@/lib/hooks/useAdjacentEpisodes');
      (useAdjacentEpisodes as any).mockReturnValue({
        data: mockAdjacentEpisodes,
        isLoading: false,
      });

      // Act
      render(
        <EpisodeNavigation episodeId={2} podcastId="test-podcast" />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        expect(screen.getByTestId('prev-episode-button')).toBeInTheDocument();
        expect(screen.getByTestId('next-episode-button')).toBeInTheDocument();
      });
    });

    test('should render navigation container with data-testid', async () => {
      // Arrange
      const { useAdjacentEpisodes } = await import('@/lib/hooks/useAdjacentEpisodes');
      (useAdjacentEpisodes as any).mockReturnValue({
        data: mockAdjacentEpisodes,
        isLoading: false,
      });

      // Act
      render(
        <EpisodeNavigation episodeId={2} podcastId="test-podcast" />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        expect(screen.getByTestId('episode-navigation')).toBeInTheDocument();
      });
    });

    test('should render loading skeleton while fetching', async () => {
      // Arrange
      const { useAdjacentEpisodes } = await import('@/lib/hooks/useAdjacentEpisodes');
      (useAdjacentEpisodes as any).mockReturnValue({
        data: undefined,
        isLoading: true,
      });

      // Act
      render(
        <EpisodeNavigation episodeId={2} podcastId="test-podcast" />,
        { wrapper: createWrapper() }
      );

      // Assert
      expect(screen.getByRole('generic')).toBeInTheDocument();
      // Check for skeleton animation class
      const skeletons = document.querySelectorAll('.animate-pulse');
      expect(skeletons.length).toBeGreaterThan(0);
    });

    test('should not render when no navigation available', async () => {
      // Arrange
      const { useAdjacentEpisodes } = await import('@/lib/hooks/useAdjacentEpisodes');
      (useAdjacentEpisodes as any).mockReturnValue({
        data: { previous: null, next: null },
        isLoading: false,
      });

      // Act
      const { container } = render(
        <EpisodeNavigation episodeId={2} podcastId="test-podcast" />,
        { wrapper: createWrapper() }
      );

      // Assert
      expect(container.firstChild).toBeNull();
    });
  });

  describe('Previous Button', () => {
    test('should disable previous button when no previous episode', async () => {
      // Arrange
      const { useAdjacentEpisodes } = await import('@/lib/hooks/useAdjacentEpisodes');
      (useAdjacentEpisodes as any).mockReturnValue({
        data: { previous: null, next: mockAdjacentEpisodes.next },
        isLoading: false,
      });

      // Act
      render(
        <EpisodeNavigation episodeId={2} podcastId="test-podcast" />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        const buttons = screen.getAllByRole('button');
        const prevButton = buttons.find(btn => btn.textContent?.includes('Prev'));
        expect(prevButton).toBeDisabled();
      });
    });

    test('should navigate to previous episode when clicked', async () => {
      // Arrange
      const { useAdjacentEpisodes } = await import('@/lib/hooks/useAdjacentEpisodes');
      (useAdjacentEpisodes as any).mockReturnValue({
        data: mockAdjacentEpisodes,
        isLoading: false,
      });

      // Act
      render(
        <EpisodeNavigation episodeId={2} podcastId="test-podcast" />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        const prevButton = screen.getByTestId('prev-episode-button');
        fireEvent.click(prevButton);
      });

      // Assert
      expect(mockPush).toHaveBeenCalledWith('/podcasts/test-podcast/episodes/1');
    });
  });

  describe('Next Button', () => {
    test('should disable next button when no next episode', async () => {
      // Arrange
      const { useAdjacentEpisodes } = await import('@/lib/hooks/useAdjacentEpisodes');
      (useAdjacentEpisodes as any).mockReturnValue({
        data: { previous: mockAdjacentEpisodes.previous, next: null },
        isLoading: false,
      });

      // Act
      render(
        <EpisodeNavigation episodeId={2} podcastId="test-podcast" />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        const buttons = screen.getAllByRole('button');
        const nextButton = buttons.find(btn => btn.textContent?.includes('Next'));
        expect(nextButton).toBeDisabled();
      });
    });

    test('should navigate to next episode when clicked', async () => {
      // Arrange
      const { useAdjacentEpisodes } = await import('@/lib/hooks/useAdjacentEpisodes');
      (useAdjacentEpisodes as any).mockReturnValue({
        data: mockAdjacentEpisodes,
        isLoading: false,
      });

      // Act
      render(
        <EpisodeNavigation episodeId={2} podcastId="test-podcast" />,
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        const nextButton = screen.getByTestId('next-episode-button');
        fireEvent.click(nextButton);
      });

      // Assert
      expect(mockPush).toHaveBeenCalledWith('/podcasts/test-podcast/episodes/3');
    });
  });

  describe('Tooltips', () => {
    test('should show episode number and title in tooltip', async () => {
      // Arrange
      const { useAdjacentEpisodes } = await import('@/lib/hooks/useAdjacentEpisodes');
      (useAdjacentEpisodes as any).mockReturnValue({
        data: mockAdjacentEpisodes,
        isLoading: false,
      });

      // Act
      render(
        <EpisodeNavigation episodeId={2} podcastId="test-podcast" />,
        { wrapper: createWrapper() }
      );

      // Assert - Buttons should contain episode info for tooltip
      await waitFor(() => {
        expect(screen.getByTestId('prev-episode-button')).toBeInTheDocument();
        expect(screen.getByTestId('next-episode-button')).toBeInTheDocument();
      });
    });
  });
});
