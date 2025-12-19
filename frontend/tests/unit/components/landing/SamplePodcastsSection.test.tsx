/**
 * SamplePodcastsSection Unit Tests (F091)
 */

import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SamplePodcastsSection } from '@/components/landing/SamplePodcastsSection';
import { useLandingPagePodcasts } from '@/lib/hooks/usePublicPodcasts';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock the hook
jest.mock('@/lib/hooks/usePublicPodcasts', () => ({
  useLandingPagePodcasts: jest.fn(),
}));

// Mock sonner toast
jest.mock('sonner', () => ({
  toast: {
    info: jest.fn(),
  },
}));

// Mock Next.js Image component
jest.mock('next/image', () => ({
  __esModule: true,
  default: (props: React.ComponentProps<'img'>) => {
    const { src, alt, fill, ...rest } = props as { src: string; alt: string; fill?: boolean; [key: string]: unknown };
    // eslint-disable-next-line @next/next/no-img-element
    return <img src={src} alt={alt} {...rest} data-fill={fill} />;
  },
}));

const mockUseLandingPagePodcasts = useLandingPagePodcasts as jest.Mock;

const mockPodcasts = {
  podcasts: [
    {
      podcast_id: 1,
      title: 'Tech Daily',
      description: 'Daily tech news and updates',
      cover_image_url: '/images/podcast1.jpg',
      subscriber_count: 1500,
      total_play_count: 25000,
      latest_episode: {
        episode_id: 101,
        title: 'AI Trends 2025',
        description: 'Exploring AI trends',
        duration_seconds: 1200,
        audio_url: '/audio/episode101.mp3',
        published_at: '2025-12-18T08:00:00Z',
      },
    },
    {
      podcast_id: 2,
      title: 'Science Weekly',
      description: 'Weekly science discoveries',
      cover_image_url: '/images/podcast2.jpg',
      subscriber_count: 2000,
      total_play_count: 35000,
      latest_episode: {
        episode_id: 201,
        title: 'Space Exploration',
        description: 'New space missions',
        duration_seconds: 1800,
        audio_url: '/audio/episode201.mp3',
        published_at: '2025-12-17T08:00:00Z',
      },
    },
    {
      podcast_id: 3,
      title: 'Business Insights',
      description: 'Business trends and analysis',
      cover_image_url: null,
      subscriber_count: 1000,
      total_play_count: 15000,
      latest_episode: null,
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

    it('displays podcast descriptions', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      expect(screen.getByText('Daily tech news and updates')).toBeInTheDocument();
      expect(screen.getByText('Weekly science discoveries')).toBeInTheDocument();
    });

    it('displays latest episode titles when available', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      expect(screen.getByText('AI Trends 2025')).toBeInTheDocument();
      expect(screen.getByText('Space Exploration')).toBeInTheDocument();
    });

    it('displays subscriber counts', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      // Subscriber counts are displayed
      expect(screen.getByText('1500')).toBeInTheDocument();
      expect(screen.getByText('2000')).toBeInTheDocument();
    });

    it('displays carousel navigation buttons', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      // At least one navigation button should be visible
      const nextButton = screen.queryByTestId('carousel-next');
      expect(nextButton).toBeInTheDocument();
    });

    it('displays Create Your Own Podcast link', () => {
      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      expect(screen.getByRole('link', { name: 'Create Your Own Podcast' })).toBeInTheDocument();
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

  describe('Test IDs', () => {
    it('has the correct test id', () => {
      mockUseLandingPagePodcasts.mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      render(<SamplePodcastsSection />, { wrapper: createWrapper() });
      expect(screen.getByTestId('sample-podcasts-section')).toBeInTheDocument();
    });
  });
});
