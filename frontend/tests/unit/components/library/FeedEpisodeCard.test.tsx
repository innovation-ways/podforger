/**
 * 🔴 RED PHASE: FeedEpisodeCard Component Tests
 * F083: Public Library Subscriptions
 *
 * Tests for the episode card with red dot indicator
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import React from 'react';
import { FeedEpisodeCard } from '@/components/library/FeedEpisodeCard';
import type { FeedEpisode } from '@/src/types/api/subscriptions.generated';

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn(),
  }),
}));

// Mock next/image
vi.mock('next/image', () => ({
  default: (props: { src: string; alt: string; fill?: boolean; className?: string }) => (
    React.createElement('img', {
      src: props.src,
      alt: props.alt,
      className: props.className,
      'data-testid': 'episode-cover-image',
    })
  ),
}));

// ============================================================================
// Mock Data
// ============================================================================

const mockNewEpisode: FeedEpisode = {
  episodeId: 100,
  title: 'AI Breakthrough in 2025',
  description: 'Latest AI developments and what they mean for the future of technology.',
  audioFilePath: '/audio/ep100.mp3',
  duration: 1800, // 30 minutes
  publishedAt: '2025-12-06T08:00:00Z',
  isNew: true,
  podcast: {
    podcastId: 10,
    title: 'Tech News Daily',
    coverImageUrl: '/covers/tech.jpg',
  },
};

const mockViewedEpisode: FeedEpisode = {
  episodeId: 101,
  title: 'Climate Change Update',
  description: 'Environmental news and sustainability updates.',
  audioFilePath: '/audio/ep101.mp3',
  duration: 2400, // 40 minutes
  publishedAt: '2025-12-05T12:00:00Z',
  isNew: false,
  podcast: {
    podcastId: 20,
    title: 'Science Hour',
    coverImageUrl: null,
  },
};

const mockEpisodeNoDuration: FeedEpisode = {
  episodeId: 102,
  title: 'Quick Update',
  description: null,
  audioFilePath: null,
  duration: null,
  publishedAt: '2025-12-04T10:00:00Z',
  isNew: true,
  podcast: {
    podcastId: 30,
    title: 'Daily Brief',
    coverImageUrl: '/covers/brief.jpg',
  },
};

// ============================================================================
// Tests
// ============================================================================

describe('FeedEpisodeCard', () => {
  const mockOnView = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  // ============================================================================
  // Rendering Tests
  // ============================================================================

  describe('Basic Rendering', () => {
    it('should render episode title', () => {
      render(<FeedEpisodeCard episode={mockNewEpisode} onView={mockOnView} />);
      expect(screen.getByText('AI Breakthrough in 2025')).toBeInTheDocument();
    });

    it('should render podcast title', () => {
      render(<FeedEpisodeCard episode={mockNewEpisode} onView={mockOnView} />);
      expect(screen.getByText('Tech News Daily')).toBeInTheDocument();
    });

    it('should render episode description', () => {
      render(<FeedEpisodeCard episode={mockNewEpisode} onView={mockOnView} />);
      expect(
        screen.getByText(/Latest AI developments/)
      ).toBeInTheDocument();
    });

    it('should render duration in minutes', () => {
      render(<FeedEpisodeCard episode={mockNewEpisode} onView={mockOnView} />);
      expect(screen.getByText('30 min')).toBeInTheDocument();
    });

    it('should render relative time', () => {
      render(<FeedEpisodeCard episode={mockNewEpisode} onView={mockOnView} />);
      // The exact text will depend on current date, but should contain time reference
      expect(screen.getByText(/ago/i)).toBeInTheDocument();
    });

    it('should render cover image when available', () => {
      render(<FeedEpisodeCard episode={mockNewEpisode} onView={mockOnView} />);
      const image = screen.getByTestId('episode-cover-image');
      expect(image).toHaveAttribute('src', '/covers/tech.jpg');
    });

    it('should render placeholder when no cover image', () => {
      render(<FeedEpisodeCard episode={mockViewedEpisode} onView={mockOnView} />);
      // Should not have an image with cover URL
      expect(screen.queryByTestId('episode-cover-image')).not.toBeInTheDocument();
    });
  });

  // ============================================================================
  // Red Dot Indicator Tests
  // ============================================================================

  describe('Red Dot Indicator', () => {
    it('should show red dot for new episodes', () => {
      render(<FeedEpisodeCard episode={mockNewEpisode} onView={mockOnView} />);
      const redDot = document.querySelector('.rounded-full.bg-red-500');
      expect(redDot).toBeInTheDocument();
    });

    it('should NOT show red dot for viewed episodes', () => {
      render(<FeedEpisodeCard episode={mockViewedEpisode} onView={mockOnView} />);
      const redDot = document.querySelector('.rounded-full.bg-red-500');
      expect(redDot).not.toBeInTheDocument();
    });

    it('should apply bold text to new episode titles', () => {
      render(<FeedEpisodeCard episode={mockNewEpisode} onView={mockOnView} />);
      const title = screen.getByText('AI Breakthrough in 2025');
      expect(title).toHaveClass('font-semibold');
    });
  });

  // ============================================================================
  // Interaction Tests
  // ============================================================================

  describe('Interactions', () => {
    it('should call onView when card is clicked', async () => {
      const user = userEvent.setup();
      render(<FeedEpisodeCard episode={mockNewEpisode} onView={mockOnView} />);

      const link = screen.getByRole('link');
      await user.click(link);

      expect(mockOnView).toHaveBeenCalledTimes(1);
    });

    it('should link to correct episode URL', () => {
      render(<FeedEpisodeCard episode={mockNewEpisode} onView={mockOnView} />);
      const link = screen.getByRole('link');
      expect(link).toHaveAttribute('href', '/podcasts/10/episodes/100');
    });
  });

  // ============================================================================
  // Edge Cases
  // ============================================================================

  describe('Edge Cases', () => {
    it('should handle episode without description', () => {
      render(<FeedEpisodeCard episode={mockEpisodeNoDuration} onView={mockOnView} />);
      expect(screen.getByText('Quick Update')).toBeInTheDocument();
      // Description should not be rendered
      expect(screen.queryByText(/description/i)).not.toBeInTheDocument();
    });

    it('should handle episode without duration', () => {
      render(<FeedEpisodeCard episode={mockEpisodeNoDuration} onView={mockOnView} />);
      // Should not show "null min" or crash
      expect(screen.queryByText(/min/)).not.toBeInTheDocument();
    });

    it('should handle very long titles with truncation', () => {
      const longTitleEpisode = {
        ...mockNewEpisode,
        title: 'This is a very long episode title that should be truncated in the UI for better display and user experience across different screen sizes',
      };
      render(<FeedEpisodeCard episode={longTitleEpisode} onView={mockOnView} />);
      const title = screen.getByText(/This is a very long episode title/);
      expect(title).toHaveClass('truncate');
    });

    it('should handle very long descriptions with line clamping', () => {
      const longDescEpisode = {
        ...mockNewEpisode,
        description: 'This is a very long description that goes on and on about various topics including technology, science, business, entertainment, and many other subjects that are covered in this comprehensive podcast episode which aims to inform and entertain listeners worldwide.',
      };
      render(<FeedEpisodeCard episode={longDescEpisode} onView={mockOnView} />);
      const desc = screen.getByText(/This is a very long description/);
      expect(desc).toHaveClass('line-clamp-2');
    });
  });

  // ============================================================================
  // Accessibility Tests
  // ============================================================================

  describe('Accessibility', () => {
    it('should have proper link structure', () => {
      render(<FeedEpisodeCard episode={mockNewEpisode} onView={mockOnView} />);
      const link = screen.getByRole('link');
      expect(link).toBeInTheDocument();
    });

    it('should render as interactive card', () => {
      render(<FeedEpisodeCard episode={mockNewEpisode} onView={mockOnView} />);
      // Card should be clickable
      const card = screen.getByRole('link');
      expect(card).toBeInTheDocument();
    });
  });
});
