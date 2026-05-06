/**
 * EpisodeRow Component Tests
 *
 * Tests for the dashboard episode row component ensuring proper title display
 * without truncation for better readability.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import React from 'react';
import { EpisodeRow } from '@/components/dashboard/EpisodeRow';

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn(),
  }),
}));

// Mock next/image
vi.mock('next/image', () => ({
  default: (props: { src: string; alt: string; fill?: boolean; className?: string; width?: number; height?: number }) =>
    React.createElement('img', {
      src: props.src,
      alt: props.alt,
      className: props.className,
      'data-testid': 'episode-thumbnail',
    }),
}));

// ============================================================================
// Mock Data
// ============================================================================

interface MockEpisode {
  episodeId: number;
  title: string;
  podcastId: number;
  podcastTitle: string;
  thumbnailUrl?: string;
  audioDurationSeconds?: number;
  isPublic?: boolean;
}

const mockEpisode: MockEpisode = {
  episodeId: 1,
  title: 'Test Episode Title',
  podcastId: 1,
  podcastTitle: 'Test Podcast',
  audioDurationSeconds: 1200,
  isPublic: false,
};

const mockLongTitleEpisode: MockEpisode = {
  episodeId: 2,
  title: 'Dec 13: AWS AI Frenzy: Are Enterprises Truly Ready?, eSIM: The Future of Travel Connectivity is Here, and More Breaking News Updates',
  podcastId: 1,
  podcastTitle: 'Tech News Daily',
  audioDurationSeconds: 1500,
  isPublic: true,
};

const mockVeryLongTitleEpisode: MockEpisode = {
  episodeId: 3,
  title: 'Dec 13: Breaking Barriers: Real-Time Translation is Here, ChatGPT\'s Reign: AI Dominance, Rivals, and Washington\'s Watch, Plus Additional Coverage of Technology Trends and Industry Updates That Matter to Everyone',
  podcastId: 1,
  podcastTitle: 'Daily Tech Update',
  audioDurationSeconds: 1800,
  isPublic: false,
};

// ============================================================================
// Tests
// ============================================================================

describe('EpisodeRow', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // ============================================================================
  // Title Display Tests
  // ============================================================================

  describe('Title Display', () => {
    it('should render episode title', () => {
      render(<EpisodeRow episode={mockEpisode} />);
      expect(screen.getByText('Test Episode Title')).toBeInTheDocument();
    });

    it('should NOT have line-clamp class on title for full display', () => {
      render(<EpisodeRow episode={mockEpisode} />);
      const title = screen.getByRole('heading', { level: 3 });
      expect(title).not.toHaveClass('line-clamp-1');
      expect(title).not.toHaveClass('line-clamp-2');
      expect(title).not.toHaveClass('line-clamp-3');
    });

    it('should have break-words class for proper word wrapping', () => {
      render(<EpisodeRow episode={mockEpisode} />);
      const title = screen.getByRole('heading', { level: 3 });
      expect(title).toHaveClass('break-words');
    });

    it('should display long titles completely without truncation', () => {
      render(<EpisodeRow episode={mockLongTitleEpisode} />);
      const title = screen.getByRole('heading', { level: 3 });
      expect(title.textContent).toBe(mockLongTitleEpisode.title);
      expect(title).not.toHaveClass('line-clamp-1');
      expect(title).not.toHaveClass('line-clamp-2');
    });

    it('should display very long titles completely without truncation', () => {
      render(<EpisodeRow episode={mockVeryLongTitleEpisode} />);
      const title = screen.getByRole('heading', { level: 3 });
      expect(title.textContent).toBe(mockVeryLongTitleEpisode.title);
      // Ensure no truncation classes
      expect(title.className).not.toContain('line-clamp');
      expect(title.className).not.toContain('truncate');
    });

    it('should show fallback title when title is empty', () => {
      const episodeWithoutTitle = { ...mockEpisode, title: '' };
      render(<EpisodeRow episode={episodeWithoutTitle} />);
      expect(screen.getByText('Untitled Episode')).toBeInTheDocument();
    });
  });

  // ============================================================================
  // Basic Rendering Tests
  // ============================================================================

  describe('Basic Rendering', () => {
    it('should render podcast title', () => {
      render(<EpisodeRow episode={mockEpisode} />);
      expect(screen.getByText('Test Podcast')).toBeInTheDocument();
    });

    it('should render public badge for public episodes', () => {
      render(<EpisodeRow episode={mockLongTitleEpisode} />);
      expect(screen.getByText('Public')).toBeInTheDocument();
    });

    it('should render private badge for private episodes', () => {
      render(<EpisodeRow episode={mockEpisode} />);
      expect(screen.getByText('Private')).toBeInTheDocument();
    });
  });
});
