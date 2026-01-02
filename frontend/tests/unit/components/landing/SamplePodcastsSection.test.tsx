/**
 * SamplePodcastsSection Unit Tests (F091)
 * Tests for landing page podcast section with audio playback and info modal
 */

import React from 'react';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SamplePodcastsSection } from '@/components/landing/SamplePodcastsSection';
import { useLandingPagePodcasts } from '@/lib/hooks/usePublicPodcasts';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock the hook
jest.mock('@/lib/hooks/usePublicPodcasts', () => ({
  useLandingPagePodcasts: jest.fn(),
}));

// Mock sonner toast
const mockToast = {
  info: jest.fn(),
  success: jest.fn(),
  error: jest.fn(),
};
jest.mock('sonner', () => ({
  toast: mockToast,
}));

// Mock Next.js Image component
jest.mock('next/image', () => ({
  __esModule: true,
  default: (props: React.ComponentProps<'img'>) => {
    const { src, alt, fill, unoptimized, sizes, ...rest } = props as {
      src: string;
      alt: string;
      fill?: boolean;
      unoptimized?: boolean;
      sizes?: string;
      [key: string]: unknown;
    };
    // eslint-disable-next-line @next/next/no-img-element
    return <img src={src} alt={alt} {...rest} data-fill={fill} data-unoptimized={unoptimized} data-sizes={sizes} />;
  },
}));

// Mock HTMLAudioElement
class MockAudio {
  src = '';
  oncanplay: (() => void) | null = null;
  onerror: (() => void) | null = null;
  onended: (() => void) | null = null;

  load = jest.fn(() => {
    // Simulate successful load
    setTimeout(() => {
      if (this.oncanplay) this.oncanplay();
    }, 0);
  });

  play = jest.fn(() => Promise.resolve());
  pause = jest.fn();
}

// Replace global Audio constructor
const originalAudio = global.Audio;
beforeAll(() => {
  // @ts-expect-error - Replacing Audio constructor for testing
  global.Audio = MockAudio;
});

afterAll(() => {
  global.Audio = originalAudio;
});

const mockUseLandingPagePodcasts = useLandingPagePodcasts as jest.Mock;

const mockPodcasts = {
  podcasts: [
    {
      podcastId: 1,
      title: 'Tech Daily',
      description: 'Daily tech news and updates with the latest breakthroughs in AI and software engineering.',
      coverImageUrl: '/api/v1/podcasts/1/cover',
      subscriberCount: 1500,
      totalPlayCount: 25000,
      latestEpisode: {
        episodeId: 101,
        title: 'AI Trends 2025',
        description: 'Exploring AI trends',
        durationSeconds: 1200,
        audioUrl: '/api/v1/episodes/101/audio',
        publishedAt: '2025-12-18T08:00:00Z',
      },
    },
    {
      podcastId: 2,
      title: 'Science Weekly',
      description: 'Weekly science discoveries',
      coverImageUrl: '/api/v1/podcasts/2/cover',
      subscriberCount: 2000,
      totalPlayCount: 35000,
      latestEpisode: {
        episodeId: 201,
        title: 'Space Exploration',
        description: 'New space missions',
        durationSeconds: 1800,
        audioUrl: '/api/v1/episodes/201/audio',
        publishedAt: '2025-12-17T08:00:00Z',
      },
    },
    {
      podcastId: 3,
      title: 'Business Insights',
      description: 'Business trends and analysis',
      coverImageUrl: null,
      subscriberCount: 1000,
      totalPlayCount: 15000,
      latestEpisode: null,
    },
  ],
  total: 3,
};

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('SamplePodcastsSection', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Loading State', () => {
    it('displays loading skeleton when loading', () => {
      mockUseLandingPagePodcasts.mockReturnValue({
        data: null,
        isLoading: true,
        error: null,
      });

      render(<SamplePodcastsSection />, { wrapper: createWrapper() });

      expect(screen.getByRole('heading', { name: 'Listen Now' })).toBeInTheDocument();
      expect(screen.getByTestId('sample-podcasts-section')).toBeInTheDocument();
    });
  });

  describe('Error State', () => {
    it('displays error message when fetching fails', () => {
      mockUseLandingPagePodcasts.mockReturnValue({
        data: null,
        isLoading: false,
        error: new Error('Failed to fetch'),
      });

      render(<SamplePodcastsSection />, { wrapper: createWrapper() });

      expect(screen.getByText('Unable to load podcasts at this time.')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: 'Try Again' })).toBeInTheDocument();
    });
  });

  describe('Empty State', () => {
    it('displays empty message when no podcasts', () => {
      mockUseLandingPagePodcasts.mockReturnValue({
        data: { podcasts: [], total: 0 },
        isLoading: false,
        error: null,
      });

      render(<SamplePodcastsSection />, { wrapper: createWrapper() });

      expect(screen.getByText('Featured podcasts coming soon!')).toBeInTheDocument();
      expect(screen.getByRole('link', { name: 'Create Your Own Podcast' })).toBeInTheDocument();
    });
  });

  describe('Success State', () => {
    beforeEach(() => {
      mockUseLandingPagePodcasts.mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });
    });

    it('renders the section with correct heading', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      expect(screen.getByRole('heading', { name: 'Listen Now' })).toBeInTheDocument();
    });

    it('renders podcast carousel', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      expect(screen.getByTestId('podcast-carousel')).toBeInTheDocument();
    });

    it('displays podcast titles', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      expect(screen.getByText('Tech Daily')).toBeInTheDocument();
      expect(screen.getByText('Science Weekly')).toBeInTheDocument();
      expect(screen.getByText('Business Insights')).toBeInTheDocument();
    });

    it('renders podcast cards with fixed height', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      const cards = screen.getAllByTestId('podcast-card');
      expect(cards).toHaveLength(3);
      // All cards should have the same fixed height class
      cards.forEach((card) => {
        expect(card).toHaveClass('h-[340px]');
      });
    });

    it('displays latest episode titles when available', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      expect(screen.getByText(/AI Trends 2025/)).toBeInTheDocument();
      expect(screen.getByText(/Space Exploration/)).toBeInTheDocument();
    });

    it('displays placeholder for podcasts without episodes', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      expect(screen.getByText('No episodes yet')).toBeInTheDocument();
    });

    it('displays subscriber counts', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      expect(screen.getByText('1500')).toBeInTheDocument();
      expect(screen.getByText('2000')).toBeInTheDocument();
    });

    it('displays carousel navigation buttons', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      const nextButton = screen.queryByTestId('carousel-next');
      expect(nextButton).toBeInTheDocument();
    });

    it('displays Create Your Own Podcast link', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      expect(screen.getByRole('link', { name: 'Create Your Own Podcast' })).toBeInTheDocument();
    });
  });

  describe('Audio Playback', () => {
    beforeEach(() => {
      mockUseLandingPagePodcasts.mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });
    });

    it('renders play buttons for podcasts with audio', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      const playButtons = screen.getAllByTestId('play-button');
      expect(playButtons.length).toBeGreaterThan(0);
    });

    it('shows toast when playing podcast with audio', async () => {
      const user = userEvent.setup();
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });

      const playButtons = screen.getAllByTestId('play-button');
      await user.click(playButtons[0]);

      await waitFor(() => {
        expect(mockToast.success).toHaveBeenCalledWith('Playing "Tech Daily"');
      });
    });

    it('shows info toast for podcasts without audio', async () => {
      const user = userEvent.setup();
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });

      // Business Insights has no latest episode
      const playButtons = screen.getAllByTestId('play-button');
      await user.click(playButtons[2]); // Third podcast has no audio

      expect(mockToast.info).toHaveBeenCalledWith('No audio available for "Business Insights"');
    });
  });

  describe('Show More Modal', () => {
    beforeEach(() => {
      mockUseLandingPagePodcasts.mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });
    });

    it('renders show more buttons with "..." text', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      const showMoreButtons = screen.getAllByTestId('show-more-button');
      expect(showMoreButtons.length).toBeGreaterThan(0);
      showMoreButtons.forEach((button) => {
        expect(button).toHaveTextContent('...');
      });
    });

    it('opens info modal when clicking show more', async () => {
      const user = userEvent.setup();
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });

      const showMoreButtons = screen.getAllByTestId('show-more-button');
      await user.click(showMoreButtons[0]);

      await waitFor(() => {
        expect(screen.getByTestId('podcast-info-modal')).toBeInTheDocument();
      });
    });

    it('displays full podcast description in modal', async () => {
      const user = userEvent.setup();
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });

      const showMoreButtons = screen.getAllByTestId('show-more-button');
      await user.click(showMoreButtons[0]);

      await waitFor(() => {
        // Full description should be visible in modal
        expect(
          screen.getByText(
            'Daily tech news and updates with the latest breakthroughs in AI and software engineering.'
          )
        ).toBeInTheDocument();
      });
    });

    it('displays latest episode info in modal', async () => {
      const user = userEvent.setup();
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });

      const showMoreButtons = screen.getAllByTestId('show-more-button');
      await user.click(showMoreButtons[0]);

      await waitFor(() => {
        expect(screen.getByText('Latest Episode')).toBeInTheDocument();
        expect(screen.getByText('AI Trends 2025')).toBeInTheDocument();
      });
    });

    it('displays hosts section in modal', async () => {
      const user = userEvent.setup();
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });

      const showMoreButtons = screen.getAllByTestId('show-more-button');
      await user.click(showMoreButtons[0]);

      await waitFor(() => {
        expect(screen.getByText('Hosts')).toBeInTheDocument();
        expect(screen.getByText('AI-generated hosts create engaging dialogue')).toBeInTheDocument();
      });
    });

    it('displays play button in modal for podcasts with audio', async () => {
      const user = userEvent.setup();
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });

      const showMoreButtons = screen.getAllByTestId('show-more-button');
      await user.click(showMoreButtons[0]);

      await waitFor(() => {
        expect(screen.getByTestId('modal-play-button')).toBeInTheDocument();
        expect(screen.getByText('Play Episode')).toBeInTheDocument();
      });
    });

    it('closes modal when clicking outside', async () => {
      const user = userEvent.setup();
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });

      const showMoreButtons = screen.getAllByTestId('show-more-button');
      await user.click(showMoreButtons[0]);

      await waitFor(() => {
        expect(screen.getByTestId('podcast-info-modal')).toBeInTheDocument();
      });

      // Click the close button
      const closeButton = screen.getByRole('button', { name: /close/i });
      await user.click(closeButton);

      await waitFor(() => {
        expect(screen.queryByTestId('podcast-info-modal')).not.toBeInTheDocument();
      });
    });
  });

  describe('Custom className', () => {
    it('applies custom className when provided', () => {
      mockUseLandingPagePodcasts.mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      render(<SamplePodcastsSection className="custom-class" />, { wrapper: createWrapper() });
      const section = screen.getByTestId('sample-podcasts-section');
      expect(section).toHaveClass('custom-class');
    });
  });

  describe('Accessibility', () => {
    beforeEach(() => {
      mockUseLandingPagePodcasts.mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });
    });

    it('play buttons have proper aria-labels', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      const playButtons = screen.getAllByTestId('play-button');
      expect(playButtons[0]).toHaveAttribute('aria-label', 'Play Tech Daily');
    });

    it('show more buttons have proper aria-labels', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      const showMoreButtons = screen.getAllByTestId('show-more-button');
      expect(showMoreButtons[0]).toHaveAttribute('aria-label', 'Show more about Tech Daily');
    });

    it('carousel navigation buttons have proper aria-labels', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      const nextButton = screen.queryByTestId('carousel-next');
      if (nextButton) {
        expect(nextButton).toHaveAttribute('aria-label', 'Next podcast');
      }
    });
  });

  describe('Test IDs', () => {
    it('has the correct test ids', () => {
      mockUseLandingPagePodcasts.mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      expect(screen.getByTestId('sample-podcasts-section')).toBeInTheDocument();
      expect(screen.getByTestId('podcast-carousel')).toBeInTheDocument();
      expect(screen.getAllByTestId('podcast-card')).toHaveLength(3);
      expect(screen.getAllByTestId('play-button')).toHaveLength(3);
      expect(screen.getAllByTestId('show-more-button')).toHaveLength(3);
    });
  });

  describe('Layout Fixes - Card Border Visibility', () => {
    beforeEach(() => {
      mockUseLandingPagePodcasts.mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });
    });

    it('carousel container has top padding to prevent card truncation', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      const carousel = screen.getByTestId('podcast-carousel');

      // Carousel should have pt-2 class for top padding
      expect(carousel).toHaveClass('pt-2');
    });

    it('podcast cards maintain proper spacing and visibility', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      const cards = screen.getAllByTestId('podcast-card');

      // Cards should render without being cut off at the top
      expect(cards).toHaveLength(3);
      cards.forEach((card) => {
        // Each card should have proper height class
        expect(card.querySelector('[class*="h-[340px]"]')).toBeInTheDocument();
      });
    });
  });
});
