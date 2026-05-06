/**
 * EpisodeCard Component Tests
 *
 * Tests for the episode card component ensuring proper title display
 * without truncation for better readability.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import React from 'react';
import { EpisodeCard } from '@/components/episodes/EpisodeCard';
import type { EpisodeListItem } from '@/lib/types/episode';

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn(),
  }),
}));

// Mock next/image
vi.mock('next/image', () => ({
  default: (props: { src: string; alt: string; fill?: boolean; className?: string }) =>
    React.createElement('img', {
      src: props.src,
      alt: props.alt,
      className: props.className,
      'data-testid': 'episode-cover-image',
    }),
}));

// Mock next/link
vi.mock('next/link', () => ({
  default: ({ children, href }: { children: React.ReactNode; href: string }) =>
    React.createElement('a', { href, 'data-testid': 'episode-link' }, children),
}));

// ============================================================================
// Mock Data
// ============================================================================

const mockEpisode: EpisodeListItem = {
  episodeId: 1,
  title: 'Test Episode Title',
  status: 'completed',
  audioDurationSeconds: 1200,
  audioFilePath: '/audio/ep1.mp3',
  episodeNumber: 1,
};

const mockLongTitleEpisode: EpisodeListItem = {
  episodeId: 2,
  title: 'Dec 13: AWS AI Frenzy: Are Enterprises Truly Ready?, eSIM: The Future of Travel Connectivity is Here, and More Breaking News Updates',
  status: 'completed',
  audioDurationSeconds: 1500,
  audioFilePath: '/audio/ep2.mp3',
  episodeNumber: 2,
};

const mockVeryLongTitleEpisode: EpisodeListItem = {
  episodeId: 3,
  title: 'Dec 13: Breaking Barriers: Real-Time Translation is Here, ChatGPT\'s Reign: AI Dominance, Rivals, and Washington\'s Watch, Plus Additional Coverage of Technology Trends and Industry Updates That Matter',
  status: 'completed',
  audioDurationSeconds: 1800,
  audioFilePath: '/audio/ep3.mp3',
  episodeNumber: 3,
};

// ============================================================================
// Tests
// ============================================================================

describe('EpisodeCard', () => {
  const mockOnPlayClick = vi.fn();
  const podcastId = 1;

  beforeEach(() => {
    vi.clearAllMocks();
  });

  // ============================================================================
  // Title Display Tests
  // ============================================================================

  describe('Title Display', () => {
    it('should render episode title', () => {
      render(
        <EpisodeCard
          episode={mockEpisode}
          podcastId={podcastId}
          onPlayClick={mockOnPlayClick}
        />
      );
      expect(screen.getByText('Test Episode Title')).toBeInTheDocument();
    });

    it('should NOT have line-clamp class on title for full display', () => {
      render(
        <EpisodeCard
          episode={mockEpisode}
          podcastId={podcastId}
          onPlayClick={mockOnPlayClick}
        />
      );
      const title = screen.getByRole('heading', { level: 3 });
      expect(title).not.toHaveClass('line-clamp-1');
      expect(title).not.toHaveClass('line-clamp-2');
      expect(title).not.toHaveClass('line-clamp-3');
    });

    it('should have break-words class for proper word wrapping', () => {
      render(
        <EpisodeCard
          episode={mockEpisode}
          podcastId={podcastId}
          onPlayClick={mockOnPlayClick}
        />
      );
      const title = screen.getByRole('heading', { level: 3 });
      expect(title).toHaveClass('break-words');
    });

    it('should display long titles completely without truncation', () => {
      render(
        <EpisodeCard
          episode={mockLongTitleEpisode}
          podcastId={podcastId}
          onPlayClick={mockOnPlayClick}
        />
      );
      const title = screen.getByRole('heading', { level: 3 });
      expect(title.textContent).toBe(mockLongTitleEpisode.title);
      expect(title).not.toHaveClass('line-clamp-1');
      expect(title).not.toHaveClass('line-clamp-2');
    });

    it('should display very long titles completely without truncation', () => {
      render(
        <EpisodeCard
          episode={mockVeryLongTitleEpisode}
          podcastId={podcastId}
          onPlayClick={mockOnPlayClick}
        />
      );
      const title = screen.getByRole('heading', { level: 3 });
      expect(title.textContent).toBe(mockVeryLongTitleEpisode.title);
      // Ensure no truncation classes
      expect(title.className).not.toContain('line-clamp');
      expect(title.className).not.toContain('truncate');
    });
  });

  // ============================================================================
  // Basic Rendering Tests
  // ============================================================================

  describe('Basic Rendering', () => {
    it('should render episode number', () => {
      render(
        <EpisodeCard
          episode={mockEpisode}
          podcastId={podcastId}
          onPlayClick={mockOnPlayClick}
        />
      );
      expect(screen.getByText(/Episode 1/)).toBeInTheDocument();
    });

    it('should render duration when available', () => {
      render(
        <EpisodeCard
          episode={mockEpisode}
          podcastId={podcastId}
          onPlayClick={mockOnPlayClick}
        />
      );
      // 1200 seconds = 20 minutes
      expect(screen.getByText(/20:00|20m/)).toBeInTheDocument();
    });
  });
});
